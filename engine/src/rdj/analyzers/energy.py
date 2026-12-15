"""Loudness and per-bar levels (light tier, ENG-004). Needs `beats`; uses `stems` when present.

- `lufs`: integrated loudness of the full mix (ITU-R BS.1770 via pyloudnorm), for loudness
  matching in the renderer (D6 "LUFS match"). `peak_dbfs`: sample peak.
- Per bar (bars = spans between downbeats, see `rdj.rhythm`): `rms_db` of the mix, `low_db`
  below LOW_HZ (low-end collision when two kick/bass lines overlap), and `vocals_db` /
  `instrumental_db` from the stems (vocal-on-vocal clash, D6 scoring). The stem levels are
  null when the track has no stems.

Raw levels only: thresholds such as "this bar has vocals" belong to the planner, so tuning them
doesn't re-run analysis.
"""

from __future__ import annotations

from importlib.metadata import version as pkg_version
from typing import Any

import numpy as np

from rdj import audio, rhythm
from rdj.analyzers.base import Analyzer, TrackContext, dependency_tag, load_dependency
from rdj.store import Stamp

LOW_HZ = 150.0


class EnergyAnalyzer(Analyzer):
    name = "energy"
    version = "1"

    @property
    def model_fingerprint(self) -> str:
        return f"pyloudnorm=={pkg_version('pyloudnorm')}"

    def blocked_reason(self, ctx: TrackContext) -> str | None:
        return None if load_dependency(ctx, "beats") else "needs beats (run the beats pass first)"

    def _stems(self, ctx: TrackContext) -> dict[str, Any] | None:
        stems = load_dependency(ctx, "stems", artifact="vocals")
        if stems is None or load_dependency(ctx, "stems", artifact="instrumental") is None:
            return None
        return stems

    def stamp(self, ctx: TrackContext) -> Stamp | None:
        beats = load_dependency(ctx, "beats")
        if beats is None:
            return None
        params: dict[str, Any] = {"beats_from": dependency_tag(beats), "low_hz": LOW_HZ}
        stems = self._stems(ctx)
        if stems is not None:
            params["stems_from"] = dependency_tag(stems)
        return Stamp(self.name, self.version, self.model_fingerprint, ctx.source_hash, params)

    def run(self, ctx: TrackContext) -> dict[str, Any]:
        import pyloudnorm

        beats = load_dependency(ctx, "beats")
        assert beats is not None, "blocked_reason() should have caught this"
        x, sr = audio.load(ctx.source_path)  # native rate, all channels
        duration = x.shape[1] / sr
        bars = rhythm.bar_bounds(np.asarray(beats["downbeats"]), duration)
        mono = x.mean(axis=0)

        try:
            lufs = float(pyloudnorm.Meter(sr).integrated_loudness(x.T))
        except ValueError:  # shorter than one 400 ms gating block
            lufs = float("-inf")
        peak = float(np.max(np.abs(x))) if x.size else 0.0

        result: dict[str, Any] = {
            "duration_s": round(duration, 3),
            "lufs": round(lufs, 2) if np.isfinite(lufs) else None,
            "peak_dbfs": rhythm.to_db(peak),
            "bar_starts": [round(a, 3) for a, _ in bars],
            "rms_db": rhythm.rms_db_per_bar(mono, sr, bars),
            "low_db": [
                rhythm.band_rms_db(mono[int(a * sr) : int(b * sr)], sr, 0.0, LOW_HZ)
                for a, b in bars
            ],
            "vocals_db": None,
            "instrumental_db": None,
        }
        stems = self._stems(ctx)
        if stems is not None:
            for name in ("vocals", "instrumental"):
                s, ssr = audio.load(ctx.track_dir / stems["artifacts"][name], mono=True)
                result[f"{name}_db"] = rhythm.rms_db_per_bar(s[0], ssr, bars)
        return result
