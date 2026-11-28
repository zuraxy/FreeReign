"""Word-timestamped lyrics with WhisperX, run on the separated vocal stem (heavy tier, D2).

Transcribing the vocal stem instead of the full mix improves accuracy and cuts hallucinations
over instrumental passages. Word timings come from WhisperX forced alignment (wav2vec2). For
languages without a default alignment model (e.g. Tagalog), segment-level timings are kept and
the result is marked `aligned: false`.
"""

from __future__ import annotations

import warnings
from importlib.metadata import version as pkg_version
from typing import Any

from rdj import audio
from rdj.analyzers.base import Analyzer, TrackContext
from rdj.store import Stamp

# pyannote (pulled in by WhisperX) warns loudly when torchcodec can't find system FFmpeg. We
# always pass decoded arrays, never file paths, so that decoder is never used.
warnings.filterwarnings("ignore", message=r".*torchcodec is not installed correctly.*")

WHISPER_SR = 16_000
DEFAULT_MODEL = "large-v3"


class LyricsAnalyzer(Analyzer):
    name = "lyrics"
    version = "1"

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        batch_size: int = 8,
        compute_type: str | None = None,
        language: str | None = None,
    ):
        self.model_name = model
        self.batch_size = batch_size
        self.compute_type = compute_type  # None = float16 on CUDA, int8 on CPU
        self.language = language
        self._asr = None
        self._align_cache: dict[str, Any] = {}
        self._device = "cpu"

    # ------------------------------------------------------------------ contract

    @property
    def model_fingerprint(self) -> str:
        return f"whisperx=={pkg_version('whisperx')}:{self.model_name}"

    def _stems_result(self, ctx: TrackContext) -> dict[str, Any] | None:
        res = ctx.library.load_analysis(ctx.track_id, "stems")
        if not res or res.get("stamp", {}).get("source_hash") != ctx.source_hash:
            return None
        if not (ctx.track_dir / res.get("artifacts", {}).get("vocals", "_missing")).is_file():
            return None
        return res

    def blocked_reason(self, ctx: TrackContext) -> str | None:
        return None if self._stems_result(ctx) else "needs stems (run the stems pass first)"

    def stamp(self, ctx: TrackContext) -> Stamp | None:
        stems = self._stems_result(ctx)
        if stems is None:
            return None
        s = stems["stamp"]
        # Lyrics become stale when the vocal stem they were computed from changes.
        params = {
            "batch_size": self.batch_size,
            "language": self.language,
            "vocals_from": f"{s['model']}@v{s['version']}",
        }
        return Stamp(self.name, self.version, self.model_fingerprint, ctx.source_hash, params)

    def setup(self, device: str) -> None:
        import whisperx

        self._device = device
        compute_type = self.compute_type or ("float16" if device == "cuda" else "int8")
        self._asr = whisperx.load_model(
            self.model_name, device, compute_type=compute_type, language=self.language
        )

    def teardown(self) -> None:
        self._asr = None
        self._align_cache.clear()
        from rdj.analyzers.stems import _free_gpu

        _free_gpu()

    def _align_model(self, language: str):
        if language not in self._align_cache:
            import whisperx

            try:
                self._align_cache[language] = whisperx.load_align_model(
                    language_code=language, device=self._device
                )
            except Exception:  # noqa: BLE001 - no default alignment model for this language
                self._align_cache[language] = None
        return self._align_cache[language]

    def run(self, ctx: TrackContext) -> dict[str, Any]:
        import whisperx

        assert self._asr is not None, "setup() was not called"
        stems = self._stems_result(ctx)
        assert stems is not None
        vocals, _ = audio.load(
            ctx.track_dir / stems["artifacts"]["vocals"], sample_rate=WHISPER_SR, mono=True
        )
        samples = vocals[0]

        result = self._asr.transcribe(samples, batch_size=self.batch_size)
        language = result.get("language")
        segments = result.get("segments", [])

        aligned = False
        if segments and language:
            align = self._align_model(language)
            if align is not None:
                model_a, metadata = align
                result = whisperx.align(
                    segments, model_a, metadata, samples, self._device, return_char_alignments=False
                )
                segments = result.get("segments", [])
                aligned = True

        out_segments = []
        words = []
        for seg in segments:
            seg_words = [
                {
                    "word": w.get("word", "").strip(),
                    "start": _r(w.get("start")),
                    "end": _r(w.get("end")),
                    "score": _r(w.get("score")),
                }
                for w in seg.get("words", [])
            ]
            out_segments.append(
                {
                    "start": _r(seg.get("start")),
                    "end": _r(seg.get("end")),
                    "text": seg.get("text", "").strip(),
                    "words": seg_words,
                }
            )
            words.extend(seg_words)

        return {
            "language": language,
            "aligned": aligned,
            "segments": out_segments,
            "word_count": len(words),
            "timed_word_count": sum(1 for w in words if w["start"] is not None),
        }


def _r(x: Any) -> float | None:
    return None if x is None else round(float(x), 3)
