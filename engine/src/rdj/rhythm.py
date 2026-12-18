"""Pure light-tier helpers (ENG-004): tempo and meter from beat times, bar spans, levels per bar,
and section novelty and phrase grids over bar-level features. numpy only, no audio I/O.

Bars are the spans between consecutive downbeats. Anything before the first downbeat (a pickup)
belongs to no bar. Bar indices in `structure` results count from that first downbeat.
"""

from __future__ import annotations

from collections import Counter

import numpy as np

SILENCE_DB = -120.0


GRID_TOLERANCE = 0.10  # an interval within ±10% of the median continues the beat grid
GRID_MIN_RUN = 4  # intervals in a run before it counts for the tempo fit


def bpm_from_beats(beats: np.ndarray) -> tuple[float | None, float | None]:
    """(BPM, spread = (p90 - p10) / median of the inter-beat intervals).

    The beat tracker reports beats on a 20 ms frame grid, so single intervals are coarse: their
    median snaps to a few tempos (E14: 42 distinct values in 1,111 tracks). The BPM is instead
    the slope of beat time against beat number, fitted over every run of steady intervals
    (within ±10% of the median) with one intercept per run, so missed, doubled or shifted beats
    only split runs. With no run long enough it falls back to the median interval.
    A spread near 0 is a steady grid; a large one means tempo changes or an unreliable grid
    (live recordings, rubato)."""
    beats = np.asarray(beats, dtype=float)
    if beats.size < 2:
        return None, None
    ibis = np.diff(beats)
    med = float(np.median(ibis))
    if med <= 0:
        return None, None
    spread = float(np.percentile(ibis, 90) - np.percentile(ibis, 10)) / med

    steady = np.abs(ibis - med) <= GRID_TOLERANCE * med
    num = den = 0.0
    start = None
    for i, ok in enumerate([*steady, False]):  # runs of steady intervals → beat spans
        if ok and start is None:
            start = i
        elif not ok and start is not None:
            if i - start >= GRID_MIN_RUN:
                t = beats[start : i + 1]
                k = np.arange(t.size, dtype=float)
                num += float(np.sum((k - k.mean()) * (t - t.mean())))
                den += float(np.sum((k - k.mean()) ** 2))
            start = None
    period = num / den if den > 0 else med
    return round(60.0 / period, 2), round(spread, 4)


def beats_per_bar(beats: np.ndarray, downbeats: np.ndarray) -> tuple[int | None, float]:
    """(Most common number of beats between consecutive downbeats, share of bars with it)."""
    beats = np.asarray(beats, dtype=float)
    downbeats = np.asarray(downbeats, dtype=float)
    if downbeats.size < 2 or beats.size < 2:
        return None, 0.0
    tol = 0.25 * float(np.median(np.diff(beats)))
    counts = [
        int(np.count_nonzero((beats >= a - tol) & (beats < b - tol)))
        for a, b in zip(downbeats[:-1], downbeats[1:], strict=True)
    ]
    meter, n = Counter(counts).most_common(1)[0]
    return meter, round(n / len(counts), 3)


def bar_bounds(downbeats: np.ndarray, duration: float) -> list[tuple[float, float]]:
    """(start, end) of every bar. The last bar gets the median bar length, capped at the end."""
    d = np.sort(np.asarray(downbeats, dtype=float))
    if d.size == 0:
        return []
    bars = [(float(a), float(b)) for a, b in zip(d[:-1], d[1:], strict=True)]
    last_end = duration if d.size < 2 else min(d[-1] + float(np.median(np.diff(d))), duration)
    if last_end > d[-1]:
        bars.append((float(d[-1]), float(round(last_end, 3))))
    return bars


def to_db(rms: float) -> float:
    return round(max(20.0 * float(np.log10(max(rms, 1e-12))), SILENCE_DB), 2)


def rms_db_per_bar(x: np.ndarray, sr: int, bars: list[tuple[float, float]]) -> list[float]:
    """RMS level in dBFS of a mono signal over each bar (SILENCE_DB for silence or no samples)."""
    out = []
    for start, end in bars:
        seg = x[int(start * sr) : int(end * sr)]
        out.append(to_db(float(np.sqrt(np.mean(np.square(seg))))) if seg.size else SILENCE_DB)
    return out


def band_rms_db(seg: np.ndarray, sr: int, lo: float, hi: float) -> float:
    """RMS level in dBFS of the part of `seg` between `lo` and `hi` Hz (Parseval on the rFFT)."""
    n = seg.size
    if n == 0:
        return SILENCE_DB
    spec = np.abs(np.fft.rfft(seg)) ** 2
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    weight = np.full(spec.size, 2.0)
    weight[0] = 1.0
    if n % 2 == 0:
        weight[-1] = 1.0
    band = (freqs >= lo) & (freqs < hi)
    mean_square = float(np.sum(spec[band] * weight[band])) / (n * n)
    return to_db(float(np.sqrt(mean_square)))


def novelty(features: np.ndarray, width: int = 8) -> np.ndarray:
    """Foote-style novelty per bar: how different the `width` bars before each bar are from the
    `width` bars after it, on cosine similarity of z-scored feature rows. Index i scores a
    boundary at the start of bar i. Windows shrink at the edges; fewer than 2 bars a side = 0."""
    f = np.asarray(features, dtype=float)
    n = f.shape[0]
    out = np.zeros(n)
    if n < 4:
        return out
    f = (f - f.mean(axis=0)) / (f.std(axis=0) + 1e-9)
    f = f / (np.linalg.norm(f, axis=1, keepdims=True) + 1e-9)
    sim = f @ f.T
    for i in range(2, n - 1):
        a, b = max(0, i - width), min(n, i + width)
        if i - a < 2 or b - i < 2:
            continue
        before = sim[a:i, a:i].mean()
        after = sim[i:b, i:b].mean()
        across = sim[a:i, i:b].mean()
        out[i] = max(0.0, before + after - 2.0 * across)
    return out


def boundaries(nov: np.ndarray, min_gap: int = 4, z: float = 1.0) -> list[int]:
    """Section starts as bar indices: 0, the novelty peaks above mean + z·std that are at least
    `min_gap` bars from each other and from both ends (strongest first), and len(nov) as the end."""
    nov = np.asarray(nov, dtype=float)
    n = nov.size
    if n == 0:
        return [0]
    thr = float(nov.mean() + z * nov.std())
    picked: list[int] = []
    for i in np.argsort(-nov, kind="stable"):
        i = int(i)
        if nov[i] <= 0 or nov[i] < thr:
            break
        if i < min_gap or n - i < min_gap:
            continue
        if all(abs(i - j) >= min_gap for j in picked):
            picked.append(i)
    return [0, *sorted(picked), n]


def phrase_offset(nov: np.ndarray, length: int = 8) -> int:
    """The bar offset (0..length-1) whose every-`length`-bars grid lands on the most novelty."""
    nov = np.asarray(nov, dtype=float)
    if nov.size == 0:
        return 0
    scores = [float(nov[o::length].mean()) for o in range(min(length, nov.size))]
    return int(np.argmax(scores))


def phrase_starts(n_bars: int, offset: int, length: int = 8) -> list[int]:
    """Phrase start bars: bar 0 (the first downbeat) and every `length` bars from `offset`."""
    return sorted({0, *range(offset, n_bars, length)}) if n_bars > 0 else []
