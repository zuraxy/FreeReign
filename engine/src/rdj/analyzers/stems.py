"""Stem separation with Demucs (heavy tier, D2).

Default output is two stems: `vocals` and `instrumental` (everything else summed). These are
required for wordplay/toneplay and `vocal_over` mashups. `stems=4` additionally keeps drums, bass
and other for later `stem_swap` work, at roughly double the disk cost.
"""

from __future__ import annotations

from importlib.metadata import version as pkg_version
from typing import Any

import numpy as np

from rdj import audio
from rdj.analyzers.base import Analyzer, TrackContext
from rdj.store import Stamp

DEFAULT_MODEL = "htdemucs_ft"


class StemsAnalyzer(Analyzer):
    name = "stems"
    version = "1"

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        stems: int = 2,
        opus_level: float = audio.DEFAULT_OPUS_LEVEL,
        shifts: int = 1,
        overlap: float = 0.25,
    ):
        if stems not in (2, 4):
            raise ValueError("stems must be 2 or 4")
        self.model_name = model
        self.stems = stems
        self.opus_level = opus_level
        self.shifts = shifts
        self.overlap = overlap
        self._model = None
        self._device = "cpu"

    # ------------------------------------------------------------------ contract

    @property
    def params(self) -> dict[str, Any]:
        return {
            "stems": self.stems,
            "opus_level": self.opus_level,
            "shifts": self.shifts,
            "overlap": self.overlap,
        }

    @property
    def model_fingerprint(self) -> str:
        return f"demucs=={pkg_version('demucs')}:{self.model_name}"

    def stamp(self, ctx: TrackContext) -> Stamp:
        return Stamp(self.name, self.version, self.model_fingerprint, ctx.source_hash, self.params)

    def setup(self, device: str) -> None:
        from demucs.pretrained import get_model

        self._device = device
        model = get_model(self.model_name)
        model.to(device)
        model.eval()
        self._model = model

    def teardown(self) -> None:
        self._model = None
        _free_gpu()

    def run(self, ctx: TrackContext) -> dict[str, Any]:
        import torch
        from demucs.apply import apply_model

        model = self._model
        assert model is not None, "setup() was not called"
        wav_np, sr = audio.load(ctx.source_path, sample_rate=model.samplerate)
        if wav_np.shape[0] == 1:  # Demucs expects stereo.
            wav_np = np.repeat(wav_np, 2, axis=0)
        wav = torch.from_numpy(wav_np)

        # Same normalization as `demucs.separate`.
        ref = wav.mean(0)
        mean, std = ref.mean(), ref.std() + 1e-8
        with torch.inference_mode():
            sources = apply_model(
                model,
                ((wav - mean) / std)[None],
                device=self._device,
                shifts=self.shifts,
                split=True,
                overlap=self.overlap,
                progress=False,
            )[0]
        sources = (sources * std + mean).cpu().numpy()  # (n_sources, channels, samples)
        by_name = dict(zip(model.sources, sources, strict=True))

        outputs: dict[str, np.ndarray] = {"vocals": by_name["vocals"]}
        if self.stems == 2:
            outputs["instrumental"] = sum(v for k, v in by_name.items() if k != "vocals")
        else:
            outputs.update({k: v for k, v in by_name.items() if k != "vocals"})

        artifacts: dict[str, str] = {}
        levels: dict[str, float] = {}
        for stem, data in outputs.items():
            rel = f"stems/{stem}.opus"
            audio.write_opus(ctx.track_dir / rel, data, sr, level=self.opus_level)
            artifacts[stem] = rel
            levels[stem] = _rms_db(data)

        return {
            "artifacts": artifacts,
            "sample_rate": audio.OPUS_SAMPLE_RATE,
            "duration_s": round(wav_np.shape[1] / sr, 3),
            "model_sources": list(model.sources),
            "rms_db": levels,  # Vocals far below instrumental => likely instrumental track.
        }


def _rms_db(x: np.ndarray) -> float:
    rms = float(np.sqrt(np.mean(np.square(x)))) if x.size else 0.0
    return round(20 * np.log10(max(rms, 1e-9)), 2)


def _free_gpu() -> None:
    import gc

    gc.collect()
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except ImportError:
        pass
