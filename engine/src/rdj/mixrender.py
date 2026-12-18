"""Renderer for `mix-1` plans (ENG-041/046): a compiled timeline and two sources → audio.

It executes `mixplan.Timeline` and decides nothing. The effects are the schema 1 renderer's own
(`render.py`: echo, high-pass sweep, zero-phase low band, limiter), so the two sound alike where
they do the same thing. What differs:

- **Exact stretching.** Rubber Band's fine engine, as pedalboard exposes it, runs up to 1.3 ms
  per second off the speed it is asked for (E26): B slides 20-35 ms against A during a long
  blend, which is heard as doubled drums. `stretch_exact` measures that error for the speed in
  use, on a click track, and takes it out with a resampling of at most 0.2% (3 cents). The end
  of the tempo ramp is then lined up with B's original by correlation before the splice.
- **Routes.** A deck can move between its original, its instrumental and its vocals, with a
  linear crossfade (the signals are correlated, so an equal-power one would swell).
- **Buses.** The result keeps both decks as they were before the limiter, because the checks in
  `diagnostics.py` must hear each deck as it really was, not a rerender.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import numpy as np

from rdj import render as legacy
from rdj.mixplan import RENDERER, SR, Timeline, envelope
from rdj.plan import Primitive

FADE_S = legacy.FADE_S
MARGIN_S = 0.25  # source fed to the stretcher around what is kept, so its edges aren't heard
CALIBRATE_S = 24.0
MAX_CORRECTION = 0.002
BLOCK = 64  # samples per step of a gain envelope, interpolated in between


@dataclass(frozen=True)
class Source:
    """One deck's audio, all (2, n) float32 at SR on the same samples. Stems may be missing."""

    full: np.ndarray
    vocals: np.ndarray | None
    instrumental: np.ndarray | None

    def bus(self, name: str) -> np.ndarray:
        x = getattr(self, name)
        if x is None:
            raise ValueError(f"this deck has no {name} bus")
        return x


@dataclass(frozen=True)
class MixRender:
    segment: np.ndarray
    a_bus: np.ndarray  # A as it went into the sum
    b_bus: np.ndarray
    timeline: Timeline
    limited: bool
    peak_dbfs: float
    limiter_db: float  # the deepest gain reduction
    b_next: int  # the sample of B's original that follows the segment

    @property
    def start_s(self) -> float:
        """The segment's start, in seconds from the reveal."""
        return self.timeline.start / SR

    @property
    def a_until_s(self) -> float:
        return self.timeline.a_until_s

    @property
    def b_from_s(self) -> float:
        return self.b_next / SR

    def preview(self, a: Source, b: Source, context_s: float) -> np.ndarray:
        n = int(round(context_s * SR))
        i, j = legacy._idx(self.a_until_s), self.b_next
        return np.concatenate(
            [legacy._take(a.full, i - n, n), self.segment, legacy._take(b.full, j, n)], axis=1
        )

    def info(self) -> dict[str, Any]:
        return {
            "renderer": RENDERER,
            "sample_rate": SR,
            "segment_s": round(self.segment.shape[1] / SR, 4),
            "start_s": round(self.start_s, 4),
            "a_until_s": round(self.a_until_s, 4),
            "b_from_s": round(self.b_from_s, 4),
            "b_map": self.timeline.b_map.to_dict(),
            "limited": self.limited,
            "limiter_db": round(self.limiter_db, 2),
            "peak_dbfs": round(self.peak_dbfs, 2),
        }


# --------------------------------------------------------------------------- stretching


def _rubber(x: np.ndarray, factor: float | np.ndarray) -> np.ndarray:
    from pedalboard import time_stretch

    if isinstance(factor, np.ndarray):
        factor = factor.astype(np.float64)
    return time_stretch(np.ascontiguousarray(x, dtype=np.float32), SR, factor, high_quality=True)


@lru_cache(maxsize=64)
def rate_error(rate: float) -> float:
    """By how much the stretcher runs slow at this speed (its output is 1 + error times as long
    as asked, measured between clicks, not from its total length)."""
    beat = 0.5
    n = int(CALIBRATE_S * SR)
    k = np.arange(2000) / SR
    one = np.exp(-k / 0.004) * np.sin(2 * np.pi * 2000 * k)
    times = np.arange(1.0, CALIBRATE_S - 1.0, beat)
    x = 0.01 * np.sin(2 * np.pi * 220 * np.arange(n) / SR)
    for t in times:
        i = int(round(t * SR))
        x[i : i + 2000] += 0.6 * one
    y = np.abs(_rubber(np.stack([x, x]), rate).mean(axis=0))
    want = times / rate
    got = []
    for t in want:
        a = max(int((t - 0.06) * SR), 0)
        seg = y[a : int((t + 0.06) * SR)]
        # the click's centre of energy: steadier than its first or highest sample
        w = np.where(seg > 0.3 * seg.max(), seg, 0.0) if seg.size and seg.max() > 0 else None
        got.append(
            np.nan if w is None else (a + float(np.dot(w, np.arange(seg.size)) / w.sum())) / SR
        )
    ok = np.isfinite(got)
    slope = float(np.polyfit(want[ok], np.asarray(got)[ok], 1)[0]) - 1.0
    return slope if abs(slope) <= MAX_CORRECTION else 0.0


def _respeed(x: np.ndarray, factor: float) -> np.ndarray:
    """`x` played `factor` times as fast (a plain resampling: for corrections under 0.2%)."""
    if abs(factor - 1.0) < 1e-7:
        return x
    import soxr

    return soxr.resample(x.T, SR * factor, SR, quality="VHQ").T.astype(np.float32)


def stretch_exact(audio: np.ndarray, src0: int, rate: float, n_out: int) -> np.ndarray:
    """`n_out` samples of `audio` from source sample `src0`, at a constant speed, on time."""
    margin = int(MARGIN_S * SR)
    n_in = int(np.ceil(n_out * rate)) + 2 * margin
    y = _rubber(legacy._take(audio, src0 - margin, n_in), float(rate))
    y = _respeed(y, 1.0 + rate_error(round(float(rate), 6)))
    return legacy._take(y, int(round(margin / rate)), n_out)


def _lag(ref: np.ndarray, x: np.ndarray, most: int) -> int:
    """Samples by which `x` is late against `ref`."""
    from scipy.signal import correlate

    r, y = np.diff(ref.mean(axis=0)), np.diff(x.mean(axis=0))
    if not r.any() or not y.any():
        return 0
    c = correlate(y, r, mode="full", method="fft")
    mid = r.size - 1
    return int(np.argmax(c[mid - most : mid + most + 1])) - most


def _ramp_home(audio: np.ndarray, src0: int, n_src: int, rate: float, n_out: int) -> np.ndarray:
    """B's tempo ramp from `rate` to 1, its last sample lined up with the original after it."""
    margin, after = int(MARGIN_S * SR), int(0.5 * SR)
    factor = np.concatenate(
        [np.full(margin, rate), np.linspace(rate, 1.0, max(n_src, 1)), np.ones(after)]
    )
    y = _rubber(legacy._take(audio, src0 - margin, factor.size), factor)
    head = int(round(margin / rate))
    tail = legacy._take(y, head + n_out, after)
    native = legacy._take(audio, src0 + n_src, after)
    late = _lag(native, tail, int(0.008 * SR))
    y = _respeed(legacy._take(y, head, n_out + late + 8), (n_out + late) / n_out)
    return legacy._take(y, 0, n_out)


def _place(out: np.ndarray, x: np.ndarray, at: int, fade: int) -> None:
    """Write `x` at `at`, crossfading over `fade` samples centred on the join with what is
    already there."""
    n = x.shape[1]
    lo, hi = max(at, 0), min(at + n, out.shape[1])
    if hi <= lo:
        return
    seg = x[:, lo - at : hi - at]
    k = min(fade, hi - lo)
    up = np.linspace(0.0, 1.0, k, dtype=np.float32)
    out[:, lo : lo + k] = out[:, lo : lo + k] * (1 - up) + seg[:, :k] * up
    out[:, lo + k : hi] = seg[:, k:]


def _deck_b(t: Timeline, audio: np.ndarray) -> tuple[np.ndarray, int]:
    """One of B's buses on the output timeline before any gain, and the source sample that
    follows its last one."""
    n, m = t.end - t.start, t.b_map
    out = np.zeros((2, n), dtype=np.float32)
    fade = legacy._idx(FADE_S)
    first = t.launch - t.start - fade  # faded in just before its first wanted sample
    src = lambda i: int(round(m.to_src((i + t.start) / SR) * SR))  # noqa: E731
    if m.rate == 1.0:
        _place(out, legacy._take(audio, src(first), n - first), first, fade)
        return out, src(first) + n - first
    ramp0 = int(round(m.ramp_start_s * SR)) - t.start
    ramp1 = int(round(m.ramp_end_s * SR)) - t.start
    half = fade // 2
    if ramp0 > first:
        _place(out, stretch_exact(audio, src(first), m.rate, ramp0 + half - first), first, fade)
    s0, s1 = src(ramp0), src(ramp1)
    body = _ramp_home(audio, s0, s1 - s0, m.rate, ramp1 - ramp0)
    # overlap each join by half a fade on both sides, with audio that continues the same beat
    _place(out, body, ramp0, half if ramp0 > first else fade)
    out[:, ramp1:] = legacy._take(audio, s1, n - ramp1)
    k = min(fade, ramp1 - ramp0)
    down = np.linspace(1.0, 0.0, k, dtype=np.float32)
    native = legacy._take(audio, s1 - k, k)
    out[:, ramp1 - k : ramp1] = out[:, ramp1 - k : ramp1] * down + native * (1 - down)
    return out, s1 + n - ramp1


# --------------------------------------------------------------------------- gains


def _per_sample(t: Timeline, f, n: int) -> np.ndarray:
    """A function of beats, evaluated every BLOCK samples and interpolated."""
    grid = np.arange(0, n + BLOCK, BLOCK)
    v = f((grid + t.start) / SR / t.plan.beat_a_s)
    return np.interp(np.arange(n), grid, v).astype(np.float32)


def _routes(t: Timeline, deck: str) -> dict[str, Any]:
    """Each bus's share of a deck over time: {bus: None for all of it, or a function}."""
    acts = sorted(
        (p for p in t.plan.actions if p.deck == deck and p.kind == "route"),
        key=lambda p: p.start_beat,
    )
    if not acts:
        return {"full": None}
    shares: dict[str, list[Primitive]] = {}
    for p in acts:
        for k in ("from", "to"):
            shares.setdefault(str(p.params[k]), [])

    def share(name):
        def f(beats):
            out = np.full(beats.shape, 1.0 if acts[0].params["from"] == name else 0.0)
            for p in acts:
                x = np.clip((beats - p.start_beat) / max(p.end_beat - p.start_beat, 1e-6), 0, 1)
                a, b = float(p.params["from"] == name), float(p.params["to"] == name)
                out = np.where(beats >= p.start_beat, a + (b - a) * x, out)
            return out

        return f

    return {name: share(name) for name in shares}


def _mix_deck(t: Timeline, deck: str, source: Source, place) -> np.ndarray:
    n = t.end - t.start
    out = np.zeros((2, n), dtype=np.float32)
    for name, share in _routes(t, deck).items():
        bus = place(source.bus(name))
        out += bus if share is None else bus * _per_sample(t, share, n)
    if any(p.deck == deck and p.kind == "gain" for p in t.plan.actions):
        out *= _per_sample(t, lambda b: envelope(t.plan.actions, deck, "gain", b), n)
    return out


def _low_eq(t: Timeline, deck: str, bus: np.ndarray) -> np.ndarray:
    if not any(p.deck == deck and p.kind == "eq" for p in t.plan.actions):
        return bus

    def g(beats):
        db = envelope(t.plan.actions, deck, "eq", beats)
        return np.where(db <= legacy.EQ_FLOOR_DB, 0.0, 10 ** (db / 20.0))

    low = legacy._low_band(bus, legacy.LOW_HZ)
    return (bus - low) + low * _per_sample(t, g, bus.shape[1])


# --------------------------------------------------------------------------- render


def render(t: Timeline, a: Source, b: Source) -> MixRender:
    p, n = t.plan, t.end - t.start
    at = lambda beats: int(round(beats * p.beat_a_s * SR)) - t.start  # noqa: E731

    a0 = int(round(t.a_map.to_src(t.start / SR) * SR))
    a_bus = _mix_deck(t, "A", a, lambda x: legacy._take(x, a0, n))
    stop, fade = t.stop - t.start, legacy._idx(FADE_S)
    a_bus[:, stop:] = 0.0
    k = min(fade, stop)
    a_bus[:, stop - k : stop] *= np.linspace(1.0, 0.0, k, dtype=np.float32)
    dry = a_bus
    for x in p.actions:
        if x.kind == "echo":
            a_bus = a_bus + legacy._echo(
                dry, x, p.beat_a_s, at(x.start_beat), stop, min(at(x.end_beat), n)
            )
    for x in p.actions:
        if x.kind == "filter":
            a_bus = legacy._hpf_sweep(a_bus, x, at(x.start_beat), at(x.end_beat))
    a_bus = _low_eq(t, "A", a_bus)
    a_bus[:, max(t.stop, t.tail_end) - t.start :] = 0.0

    nexts: list[int] = []

    def deck_b(x: np.ndarray) -> np.ndarray:
        bus, after = _deck_b(t, x)
        nexts.append(after)
        return bus

    b_bus = _low_eq(t, "B", _mix_deck(t, "B", b, deck_b))
    b_bus[:, : max(t.launch - t.start - fade, 0)] = 0.0  # the zero-phase low band rings early
    if p.b_gain_db:
        held = max(t.b_map.ramp_end_s, p.stop_beat * p.beat_a_s, 0.0)
        i0, i1 = int(round(held * SR)) - t.start, t.gain_home - t.start
        db = legacy._curve(n, i0, i1, p.b_gain_db, 0.0)
        b_bus *= (10 ** (db / 20.0)).astype(np.float32)

    raw = (a_bus + b_bus).astype(np.float32)
    seg, limited = legacy._limit(raw)
    worst = 0.0
    if limited:
        loud = np.abs(raw) > 0.05
        ratio = np.abs(seg[loud]) / np.abs(raw[loud])
        worst = 20 * float(np.log10(max(float(ratio.min()), 1e-3)))
    peak = float(np.max(np.abs(seg))) if seg.size else 0.0
    return MixRender(
        segment=seg,
        a_bus=a_bus,
        b_bus=b_bus,
        timeline=t,
        limited=limited,
        peak_dbfs=20 * float(np.log10(peak)) if peak > 0 else -120.0,
        limiter_db=worst,
        b_next=nexts[0],
    )
