"""Word-timestamped lyrics with WhisperX, run on the separated vocal stem (heavy tier, D2).

Transcribing the vocal stem instead of the full mix improves accuracy and cuts hallucinations
over instrumental passages. Word timings come from WhisperX forced alignment (wav2vec2). For
languages without a default alignment model (e.g. Tagalog), segment-level timings are kept and
the result is marked `aligned: false`.

Official lyrics (Decisions Q7 (b)): when the library holds a cached reference for the track
(`_lyrics_ref/lrclib/<id>.json`, from `scripts/lyrics_reference.py`), the official lines are
placed using Whisper's own timed words and aligned instead, so the words come from the reference
and the timing from the audio. Whisper's words stay when the reference looks like another version,
too few official words can be timed, or they align clearly worse than Whisper's own. The result
says which (`text_source`, `reference`, `reference_rejected`). An `overrides.json` with
`"lyrics_reference": false` switches it off for a track.
"""

from __future__ import annotations

import hashlib
import warnings
from importlib.metadata import version as pkg_version
from typing import Any

from rdj import audio, lyrics_text
from rdj.analyzers.base import Analyzer, TrackContext
from rdj.store import Stamp

# pyannote (pulled in by WhisperX) warns loudly when torchcodec can't find system FFmpeg. We
# always pass decoded arrays, never file paths, so that decoder is never used.
warnings.filterwarnings("ignore", message=r".*torchcodec is not installed correctly.*")

WHISPER_SR = 16_000
DEFAULT_MODEL = "large-v3"
# Alignment models kept on the GPU at once. Some are ~1.2 GB; keeping one per detected language
# filled an 8 GB card after a few dozen tracks (E4, ENG-019). Two covers English plus the latest.
ALIGN_CACHE_SIZE = 2
# Official text is kept only if at least this share of its words get timings, and its mean
# alignment score is no more than REF_MAX_SCORE_DROP below Whisper's own words'. Official text
# fills lines Whisper skipped, which tend to be harder audio, so it scores lower even when right:
# 0.1 turned down 131 songs in E11, and a listen found 5 of 5 sampled near misses (up to 0.17)
# complete (ENG-024). Raising the limit only accepts more, so results under 0.1 stay valid.
REF_MIN_TIMED = 0.8
REF_MAX_SCORE_DROP = 0.2


def _release_gpu() -> None:
    from rdj.analyzers.stems import _free_gpu

    _free_gpu()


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
        self._align_cache: dict[str, Any] = {}  # insertion order = least recently used first
        self._no_align_model: set[str] = set()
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

    def _overrides(self, ctx: TrackContext) -> tuple[str | None, bool]:
        """Manual corrections from the track's `overrides.json` (D10), which always win:
        `lyrics_language` replaces detection and `--language`; `instrumental: true` = no lyrics.
        """
        o = ctx.library.load_overrides(ctx.track_id)
        return o.get("lyrics_language") or None, bool(o.get("instrumental"))

    def _reference(self, ctx: TrackContext) -> dict[str, Any] | None:
        """The cached official lyrics for this track (Q7), unless an override switches them off
        (`"lyrics_reference": false`) or the track is marked instrumental."""
        o = ctx.library.load_overrides(ctx.track_id)
        if o.get("lyrics_reference") is False or o.get("instrumental"):
            return None
        return ctx.library.load_reference_lyrics(ctx.track_id)

    @staticmethod
    def _reference_tag(ref: dict[str, Any]) -> str:
        digest = hashlib.sha256(ref["plainLyrics"].encode("utf-8")).hexdigest()[:12]
        algo = lyrics_text.REFERENCE_ALGO
        return f"{ref.get('source', 'lrclib')}:{ref.get('id')}:{digest}:a{algo}"

    def stamp(self, ctx: TrackContext) -> Stamp | None:
        stems = self._stems_result(ctx)
        if stems is None:
            return None
        s = stems["stamp"]
        forced_language, instrumental = self._overrides(ctx)
        # Lyrics become stale when the vocal stem they were computed from changes. An override
        # enters the stamp only when set, so tracks without one keep their existing stamp.
        params: dict[str, Any] = {
            "batch_size": self.batch_size,
            "language": forced_language or self.language,
            "vocals_from": f"{s['model']}@v{s['version']}",
        }
        if instrumental:
            params["instrumental"] = True
        # Likewise a reference: only tracks that have one re-run when references are added.
        ref = self._reference(ctx)
        if ref is not None:
            params["reference"] = self._reference_tag(ref)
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
        self._no_align_model.clear()
        from rdj.analyzers.stems import _free_gpu

        _free_gpu()

    def _align_model(self, language: str):
        """The alignment model for `language`, or None if WhisperX has none.

        At most ALIGN_CACHE_SIZE models stay loaded; the least recently used is dropped (and its
        GPU memory released) to make room. Dropping a model never changes results: it is
        reloaded on demand.
        """
        if language in self._no_align_model:
            return None
        if language in self._align_cache:
            self._align_cache[language] = self._align_cache.pop(language)  # mark most recent
            return self._align_cache[language]

        import whisperx

        try:
            model = whisperx.load_align_model(language_code=language, device=self._device)
        except Exception:  # noqa: BLE001 - no default alignment model for this language
            self._no_align_model.add(language)
            return None
        evicted = False
        while len(self._align_cache) >= ALIGN_CACHE_SIZE:
            del self._align_cache[next(iter(self._align_cache))]
            evicted = True
        if evicted:
            _release_gpu()
        self._align_cache[language] = model
        return model

    def run(self, ctx: TrackContext) -> dict[str, Any]:
        # Release torch's cached GPU blocks after every track, even a failed one. Otherwise
        # alignment/VAD leftovers stay reserved and squeeze Whisper until the 8 GB card fills
        # (E4: crashes every few dozen tracks, or the driver spills to system RAM and crawls).
        try:
            return self._run(ctx)
        finally:
            _release_gpu()

    def _run(self, ctx: TrackContext) -> dict[str, Any]:
        import whisperx

        assert self._asr is not None, "setup() was not called"
        forced_language, instrumental = self._overrides(ctx)
        if instrumental:
            # Whisper invents text (subtitle credits, "...") on near-silent vocal stems (ENG-021).
            return {
                "language": None,
                "aligned": False,
                "segments": [],
                "word_count": 0,
                "timed_word_count": 0,
                "instrumental": True,
            }
        stems = self._stems_result(ctx)
        assert stems is not None
        vocals, _ = audio.load(
            ctx.track_dir / stems["artifacts"]["vocals"], sample_rate=WHISPER_SR, mono=True
        )
        samples = vocals[0]

        result = self._asr.transcribe(samples, batch_size=self.batch_size, language=forced_language)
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

        out_segments, words = _format(segments)
        out: dict[str, Any] = {
            "language": language,
            "aligned": aligned,
            "segments": out_segments,
            "word_count": len(words),
            "timed_word_count": sum(1 for w in words if w["start"] is not None),
        }
        if forced_language:
            out["language_from"] = "override"
        ref = self._reference(ctx)
        if ref is not None:
            self._apply_reference(out, ref, samples)
        return out

    def _apply_reference(self, out: dict[str, Any], ref: dict[str, Any], samples) -> None:
        """Replace Whisper's words in `out` with the official text if it fits (Q7 (b));
        otherwise leave them and record why."""
        import whisperx

        info: dict[str, Any] = {"source": ref.get("source", "lrclib"), "id": ref.get("id")}
        out["text_source"] = "whisper"
        out["reference"] = info

        def reject(reason: str) -> None:
            out["reference_rejected"] = reason

        lines = lyrics_text.reference_lines(ref["plainLyrics"])
        whisper_words = [w for seg in out["segments"] for w in seg["words"]]
        ref_tokens = [t for line in lines for t in lyrics_text.normalize_words(line)]
        hyp_tokens = [t for w in whisper_words for t in lyrics_text.normalize_words(w["word"])]
        ok, stats, reason = lyrics_text.reference_gate(ref_tokens, hyp_tokens)
        info.update(stats)
        if not ok:
            return reject(reason)
        language = out["language"]
        align = self._align_model(language) if out["aligned"] and language else None
        if align is None:
            return reject(f"no word alignment for language {language}")

        model_a, metadata = align
        planned = lyrics_text.plan_segments(
            lines,
            [(w["word"], w["start"], w["end"]) for w in whisper_words],
            song_end=len(samples) / WHISPER_SR,
        )
        result = whisperx.align(
            planned, model_a, metadata, samples, self._device, return_char_alignments=False
        )
        ref_segments, ref_words = _format(result.get("segments", []))
        timed = sum(1 for w in ref_words if w["start"] is not None)
        share = timed / len(ref_words) if ref_words else 0.0
        ref_mean = _mean([w["score"] for w in ref_words])
        whisper_mean = _mean([w["score"] for w in whisper_words])
        info.update(
            {
                "timed_share": round(share, 3),
                "mean_score": ref_mean,
                "whisper_mean_score": whisper_mean,
            }
        )
        if share < REF_MIN_TIMED:
            return reject(f"too few official words could be timed ({share:.0%})")
        if ref_mean is None or (
            whisper_mean is not None and ref_mean < whisper_mean - REF_MAX_SCORE_DROP
        ):
            return reject(
                f"official words align worse than Whisper's (mean score {ref_mean} vs "
                f"{whisper_mean})"
            )
        out["whisper_segments"] = out["segments"]
        out["segments"] = ref_segments
        out["word_count"] = len(ref_words)
        out["timed_word_count"] = timed
        out["text_source"] = "reference"


def _format(segments: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """WhisperX segments → stored segments (rounded times) and the flat word list."""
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
    return out_segments, words


def _mean(scores: list[float | None]) -> float | None:
    vals = [s for s in scores if s is not None]
    return round(sum(vals) / len(vals), 3) if vals else None


def _r(x: Any) -> float | None:
    return None if x is None else round(float(x), 3)
