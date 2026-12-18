"""Automatic transition critic (ENG-033): measure a rendered transition from its audio, so the
engine flags its own bad output without a listener (the collaborator, 15 Dec: "let's make it so
that the engine is too good that you don't need me checking every mistake you make").

The critic hears the *rendered preview* (A's original, the segment, B's original), not the plan,
so it also catches what the renderer or the analysis got wrong. Faults it names:

- `silence`: a 0.3 s stretch under -50 dBFS inside the transition.
- `level_dip`: the level inside the transition falls far under both songs' own level around it
  (an empty intro after a full A, both songs fading at once).
- `level_jump`: B settles far louder or quieter than A was.
- `bass_dropout`: the low end (< 150 Hz) collapses after the transition point while A had one.
- `beat_break`: across the transition point, a beat interval far off the local beat, a half or
  twice it (the groove stumbles). Halves and doubles are allowed: trackers switch octave, and an
  echo tail drops a beat on purpose.
- `trainwreck`: during an overlap, A's and B's beats land apart. Measured on A and B rendered
  alone (`a_beats`, `b_beats`: the offset of each beat of the slower grid from the faster grid);
  without them, from the irregularity of the mixed beats (weaker: half a beat apart looks like
  double time).
- `clipping`: samples at full scale inside the segment (the songs' own masters around it are
  not the renderer's doing).

Beats come from beat_this on the preview (`BeatTracker`); tests pass beats directly. Thresholds
are here, not in callers; changing one changes what the critic means: bump `VERSION`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

VERSION = "3"
WIN_S = 1.0  # level windows (long enough to ride over gaps between beats)
HOP_S = 0.1
SILENCE_WIN_S = 0.3
SILENCE_DB = -50.0
DIP_DB = 8.0
JUMP_DB = 6.0
BASS_DROP_DB = 10.0
BASS_PRESENT_DB = 25.0  # A "had a low end" if its low band was within this of its full level
LOW_HZ = 150.0
BREAK_OCTAVES = (0.5, 1.0, 2.0)  # beat intervals may be these × the local beat
BREAK_DEV = 0.2  # ... within this share; anything else is a break
WRECK_MEDIAN_MS = 35.0  # overlap, A and B tracked alone: median offset above this is a trainwreck
WRECK_P90_MS = 70.0  # ... or p90 above this
WRECK_SPREAD = 0.15  # overlap: p90 of |interval / local beat - 1| above this is a trainwreck
CLIP_LEVEL = 0.999
CLIP_SHARE = 1e-3

WEIGHTS = {
    "silence": 0.4,
    "trainwreck": 0.4,
    "level_dip": 0.3,
    "beat_break": 0.3,
    "bass_dropout": 0.25,
    "level_jump": 0.15,
    "clipping": 0.1,
}


@dataclass
class Critique:
    score: float  # 1 = nothing found; each fault subtracts its weight
    faults: list[str]
    measures: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "critic_version": VERSION,
            "score": self.score,
            "faults": self.faults,
            **self.measures,
        }


def _mono(audio: np.ndarray) -> np.ndarray:
    return audio.mean(axis=0) if audio.ndim == 2 else audio


def _levels(x: np.ndarray, sr: int, win_s: float = WIN_S) -> tuple[np.ndarray, np.ndarray]:
    """(times of window centres, RMS in dBFS) for windows of `win_s` every HOP_S."""
    win, hop = max(int(win_s * sr), 1), max(int(HOP_S * sr), 1)
    if x.size < win:
        return np.array([x.size / sr / 2]), np.array([_db(np.sqrt(np.mean(x**2)) if x.size else 0)])
    sq = np.concatenate([[0.0], np.cumsum(x.astype(np.float64) ** 2)])
    starts = np.arange(0, x.size - win + 1, hop)
    rms = np.sqrt((sq[starts + win] - sq[starts]) / win)
    return (starts + win / 2) / sr, _db(rms)


def _db(x):
    return 20.0 * np.log10(np.maximum(x, 1e-6))


def _median(t: np.ndarray, v: np.ndarray, lo: float, hi: float) -> float | None:
    m = (t >= lo) & (t <= hi)
    return float(np.median(v[m])) if m.any() else None


def _low(x: np.ndarray, sr: int) -> np.ndarray:
    from scipy.signal import butter, sosfilt

    return sosfilt(butter(4, LOW_HZ, btype="lowpass", fs=sr, output="sos"), x)


def critique(
    audio: np.ndarray,
    sr: int,
    seg_start_s: float,
    seg_end_s: float,
    swap_s: float,
    beats: list[float] | None = None,
    overlap: bool = False,
    a_beats: list[float] | None = None,
    b_beats: list[float] | None = None,
) -> Critique:
    """Measure one rendered transition. `audio` is the preview (channels × samples); the segment
    spans [seg_start_s, seg_end_s] in it and A is gone at `swap_s`. `overlap`: B plays under A
    between seg_start_s and swap_s (blends); `a_beats`/`b_beats`: beats tracked on the preview
    rendered with only A or only B, for the trainwreck check."""
    x = _mono(np.asarray(audio, dtype=np.float32))
    t, lvl = _levels(x, sr)
    faults: list[str] = []
    m: dict[str, Any] = {}

    ref_a = _median(t, lvl, max(0.0, seg_start_s - 8.0), seg_start_s)
    ref_b = _median(t, lvl, seg_end_s, seg_end_s + 8.0)
    inside = (t >= seg_start_s) & (t <= seg_end_s)
    if ref_a is not None and ref_b is not None and inside.any():
        dip = min(ref_a, ref_b) - float(lvl[inside].min())
        m |= {"level_a_db": round(ref_a, 1), "level_b_db": round(ref_b, 1), "dip_db": round(dip, 1)}
        m["jump_db"] = round(ref_b - ref_a, 1)
        if dip > DIP_DB:
            faults.append("level_dip")
        if abs(ref_b - ref_a) > JUMP_DB:
            faults.append("level_jump")

    ts, ls = _levels(x, sr, SILENCE_WIN_S)
    near = (ts >= seg_start_s) & (ts <= seg_end_s + 1.0)
    if near.any():
        m["quietest_db"] = round(float(ls[near].min()), 1)
        if ls[near].min() < SILENCE_DB:
            faults.append("silence")

    tl, low = _levels(_low(x, sr), sr)
    low_a = _median(tl, low, swap_s - 6.0, swap_s - 1.0)
    low_b = _median(tl, low, swap_s + 1.0, swap_s + 6.0)
    full_a = _median(t, lvl, swap_s - 6.0, swap_s - 1.0)
    if low_a is not None and low_b is not None and full_a is not None:
        m["bass_drop_db"] = round(low_a - low_b, 1)
        if low_a - low_b > BASS_DROP_DB and low_a > full_a - BASS_PRESENT_DB:
            faults.append("bass_dropout")

    if beats is not None and len(beats) >= 4:
        b = np.asarray(sorted(beats), dtype=float)
        ioi = np.diff(b)
        mid = (b[:-1] + b[1:]) / 2
        before = ioi[(mid >= swap_s - 12.0) & (mid < swap_s - 2.0)]
        after = ioi[(mid > swap_s + 2.0) & (mid <= swap_s + 12.0)]
        if before.size and after.size:
            local = (np.median(before) + np.median(after)) / 2
            raw = ioi[(mid >= swap_s - 2.0) & (mid <= swap_s + 2.0)]
            across = raw / local
            m["tempo_change_pct"] = round((np.median(before) / np.median(after) - 1) * 100, 1)
            # judged against A's beat and against B's (either may be tracked at another octave)
            devs = [
                min(_octave_dev(x / np.median(before)), _octave_dev(x / np.median(after)))
                for x in raw
            ]
            if across.size == 0 or max(devs) > BREAK_DEV:
                faults.append("beat_break")
            m["beat_ratio_across"] = [round(float(r), 2) for r in across]
            if overlap and a_beats is None:
                span = ioi[(mid >= seg_start_s) & (mid <= swap_s)] / np.median(before)
                if span.size >= 4:
                    spread = float(np.percentile(np.abs(span - 1.0), 90))
                    m["overlap_beat_spread"] = round(spread, 3)
                    if spread > WRECK_SPREAD:
                        faults.append("trainwreck")

    if overlap and a_beats is not None and b_beats is not None:
        off = _grid_offsets(a_beats, b_beats, seg_start_s + 1.0, swap_s - 0.5)
        if off.size >= 4:
            med, p90 = float(np.median(off)) * 1000, float(np.percentile(off, 90)) * 1000
            m["overlap_offset_ms"] = [round(med), round(p90)]
            if med > WRECK_MEDIAN_MS or p90 > WRECK_P90_MS:
                faults.append("trainwreck")

    raw = np.asarray(audio)
    raw = raw.reshape(1, -1) if raw.ndim == 1 else raw
    seg = raw[:, max(0, int(seg_start_s * sr)) : int(seg_end_s * sr)]
    clipped = float(np.mean(np.abs(seg) >= CLIP_LEVEL)) if seg.size else 0.0
    m["clipped_share"] = round(clipped, 5)
    if clipped > CLIP_SHARE:
        faults.append("clipping")

    score = max(0.0, 1.0 - sum(WEIGHTS[f] for f in faults))
    return Critique(round(score, 3), faults, m)


def _octave_dev(r: float) -> float:
    return min(abs(r / k - 1.0) for k in BREAK_OCTAVES)


def _grid_offsets(a: list[float], b: list[float], lo: float, hi: float) -> np.ndarray:
    """|offset| of each beat of the slower grid from the nearest beat of the faster one, in
    [lo, hi]. Comparing against the faster grid lets one track run at double time."""
    ga = np.asarray(sorted(t for t in a if lo - 2.0 <= t <= hi + 2.0), dtype=float)
    gb = np.asarray(sorted(t for t in b if lo - 2.0 <= t <= hi + 2.0), dtype=float)
    if ga.size < 3 or gb.size < 3:
        return np.zeros(0)
    fast, slow = (ga, gb) if np.median(np.diff(ga)) <= np.median(np.diff(gb)) else (gb, ga)
    slow = slow[(slow >= lo) & (slow <= hi)]
    if slow.size == 0:
        return np.zeros(0)
    idx = np.clip(np.searchsorted(fast, slow), 1, fast.size - 1)
    return np.minimum(np.abs(slow - fast[idx - 1]), np.abs(slow - fast[idx]))


class BeatTracker:
    """beat_this on rendered audio (the `light` extra); loads its model once."""

    def __init__(self, device: str = "cpu", checkpoint: str = "final0"):
        from beat_this.inference import Audio2Beats

        self._model = Audio2Beats(checkpoint_path=checkpoint, device=device, dbn=False)

    def __call__(self, audio: np.ndarray, sr: int) -> list[float]:
        import soxr

        x = _mono(np.asarray(audio, dtype=np.float32))
        if sr != 22_050:
            x = soxr.resample(x, sr, 22_050)
        beats, _ = self._model(x, 22_050)
        return [float(v) for v in beats]
