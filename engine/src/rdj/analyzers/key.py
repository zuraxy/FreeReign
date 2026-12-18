"""Musical key (light tier, ENG-004).

Runs on the instrumental stem when the track has one, because vocals carry melody notes outside
the harmony and pull chroma toward them; otherwise on the full mix. Chroma is librosa's CQT
chroma, averaged over the track with each frame weighted by its loudness, then matched against
key templates in `rdj.keys` (Krumhansl-Kessler). The input and the stems it came from are in the
stamp, so a track re-runs on the stem once stems exist for it.

Essentia's KeyExtractor (named in the original ENG-004 row) is AGPL-3.0 and has no current wheel
for Python 3.11; this keeps the engine permissively licensed. See Experiments for how it compares.
"""

from __future__ import annotations

from importlib.metadata import version as pkg_version
from pathlib import Path
from typing import Any

import numpy as np

from rdj import audio, keys
from rdj.analyzers.base import Analyzer, TrackContext, dependency_tag, load_dependency
from rdj.store import Stamp

SAMPLE_RATE = 22_050
HOP = 2048  # ~93 ms; key is a whole-track property, finer frames only cost time


class KeyAnalyzer(Analyzer):
    name = "key"
    version = "1"

    @property
    def model_fingerprint(self) -> str:
        return f"librosa=={pkg_version('librosa')}:chroma_cqt:{keys.PROFILE_NAME}"

    def _input(self, ctx: TrackContext) -> tuple[str, Path, dict[str, Any] | None]:
        stems = load_dependency(ctx, "stems", artifact="instrumental")
        if stems is not None:
            return "instrumental", ctx.track_dir / stems["artifacts"]["instrumental"], stems
        return "mix", ctx.source_path, None

    def stamp(self, ctx: TrackContext) -> Stamp:
        kind, _, stems = self._input(ctx)
        params: dict[str, Any] = {"input": kind}
        if stems is not None:
            params["stems_from"] = dependency_tag(stems)
        return Stamp(self.name, self.version, self.model_fingerprint, ctx.source_hash, params)

    def run(self, ctx: TrackContext) -> dict[str, Any]:
        import librosa

        kind, path, _ = self._input(ctx)
        x, sr = audio.load(path, sample_rate=SAMPLE_RATE, mono=True)
        y = x[0]
        chroma = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=HOP)
        rms = librosa.feature.rms(y=y, frame_length=2 * HOP, hop_length=HOP)[0]
        n = min(chroma.shape[1], rms.size)
        weights = rms[:n]
        if float(weights.sum()) > 0:
            profile = (chroma[:, :n] * weights).sum(axis=1) / float(weights.sum())
        else:
            profile = np.zeros(12)
        return {
            **keys.key_from_chroma(profile),
            "input": kind,
            "chroma": [round(float(v), 4) for v in profile],  # C..B, loudness-weighted mean
        }
