"""Beats and downbeats with beat_this (light tier, ENG-004), on the full mix.

beat_this (CPJKU, ISMIR 2024, MIT) predicts beat and downbeat activations from a log-mel
spectrogram at 22.05 kHz; the "minimal" postprocessor peak-picks them (no madmom DBN), so tempo
changes are followed rather than smoothed out. The result keeps the raw times and a summary:
BPM from the median beat interval, beats per bar and how consistent that is. Downstream analyzers
(`energy`, `structure`) count bars from the first downbeat.
"""

from __future__ import annotations

from importlib.metadata import version as pkg_version
from typing import Any

import numpy as np

from rdj import audio, rhythm
from rdj.analyzers.base import Analyzer, TrackContext
from rdj.store import Stamp

SAMPLE_RATE = 22_050  # beat_this's own rate; resampling here keeps it out of the model call
DEFAULT_CHECKPOINT = "final0"


class BeatsAnalyzer(Analyzer):
    name = "beats"
    version = "2"  # 2: BPM fitted over the beat grid, not the 20 ms-quantized median interval

    def __init__(self, checkpoint: str = DEFAULT_CHECKPOINT):
        self.checkpoint = checkpoint
        self._model = None

    @property
    def model_fingerprint(self) -> str:
        return f"beat_this=={pkg_version('beat-this')}:{self.checkpoint}:minimal"

    def stamp(self, ctx: TrackContext) -> Stamp:
        return Stamp(self.name, self.version, self.model_fingerprint, ctx.source_hash, {})

    def setup(self, device: str) -> None:
        from beat_this.inference import Audio2Beats

        self._model = Audio2Beats(checkpoint_path=self.checkpoint, device=device, dbn=False)

    def teardown(self) -> None:
        self._model = None
        from rdj.analyzers.stems import _free_gpu

        _free_gpu()

    def run(self, ctx: TrackContext) -> dict[str, Any]:
        assert self._model is not None, "setup() was not called"
        x, sr = audio.load(ctx.source_path, sample_rate=SAMPLE_RATE, mono=True)
        signal = x[0]
        beats, downbeats = self._model(signal, sr)
        beats = np.round(np.asarray(beats, dtype=float), 3)
        downbeats = np.round(np.asarray(downbeats, dtype=float), 3)
        bpm, spread = rhythm.bpm_from_beats(beats)
        meter, consistency = rhythm.beats_per_bar(beats, downbeats)
        return {
            "duration_s": round(signal.size / sr, 3),
            "bpm": bpm,
            "ibi_spread": spread,  # (p90 - p10) / median beat interval; ~0 = steady grid
            "beats_per_bar": meter,
            "meter_consistency": consistency,
            "first_downbeat_s": float(downbeats[0]) if downbeats.size else None,
            "n_beats": int(beats.size),
            "n_bars": int(downbeats.size),
            "beats": beats.tolist(),
            "downbeats": downbeats.tolist(),
        }
