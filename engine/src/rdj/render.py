"""Segment renderer (ENG-006, D5): a plan's primitives → the audio of the transition segment.

Only the transition is rendered. The app plays A's original up to `a_until_s`, then the
segment, then B's original from `b_from_s` (D5: gapless, sample-accurate). Invariants:

1. **No choices here.** The renderer executes the plan's primitives (D3, D4); where to cut and
   which move are the planner's. An unknown primitive is an error, never skipped.
2. **Deterministic:** the same plan and the same source audio give the same samples.
3. **Seamless splices:** the segment starts with A's original samples at `a_until_s` and ends
   with B's original samples just before `b_from_s`, at unity gain. Loudness matching only
   lives inside the segment, ramping B's gain back to 0 dB by its end.

Timeline (plan schema 1): beat 0 is A's exit downbeat, which is also where B's entry downbeat
lands. A-deck primitives count A's beats; B-deck primitives count B's. The segment starts
`PRE_BEATS` before the earliest primitive and ends `SETTLE_BEATS` of B after B's start (or after
B's tempo ramp), or when A's last tail ends, whichever is later.

Primitives: `stop` (A's dry signal ends, with a 10 ms fade), `start` (B from `params.from_s`,
faded in over 10 ms just before its downbeat), `echo` (tempo-synced delay fed by A from
`start_beat` until the stop, its tail fading out over the last beat before `end_beat`),
`filter` (`hpf`: a 24 dB/octave ladder high-pass on A's bus, swept exponentially from `from_hz`
to `to_hz` over the primitive),
`stretch` (B played at `from_ratio` × its own speed, ramping to `to_ratio` over `end_beat -
start_beat` of B's beats, with Rubber Band through pedalboard; several run back to back, so a
blend holds B at A's tempo through the overlap, then ramps it home). A peak limiter acts only
around samples over full scale, so the splices stay exact.

Overlapping moves (ENG-034, `rule-2`) add: `start` before beat 0 (B enters under A; beats before
0 are A's, since B is stretched to A's tempo there), `gain` (a deck's level from `from` to `to`,
linear amplitude, `curve` linear or equal_power), `eq` (a band's gain from `from_db` to `to_db`;
band `low` = under `hz`, split by a zero-phase crossover whose two halves sum back to the input,
so a bass swap at 0 dB on both sides is exact), `filter` type `lpf`, `reverb` (fed by A like the
echo, tail until `end_beat`) and `brake` (A's playback slows to a stop over [`start_beat`, the
stop], like a turntable losing power). Outside a primitive's span its value holds: before
`start_beat` the `from` value, after `end_beat` the `to` value. Primitive times convert to
segment time with A's beat.

pedalboard (GPL-3.0, with Rubber Band) is imported lazily, so the rest of the engine works
without the `render` extra.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from rdj.plan import Plan, Primitive

SR = 44_100
FADE_S = 0.010
PRE_BEATS = 1.0
SETTLE_BEATS = 8.0  # B plays this long in the segment, while its loudness gain returns to 0 dB
MIN_MATCH_DB = 1.0  # smaller loudness gaps are left alone
MAX_MATCH_DB = 6.0
CEILING = 1.0  # the limiter only touches samples over full scale, so the splices stay exact
LIMIT_EDGE_S = 0.020  # no gain reduction this close to either splice (overs there are clipped)
LIMIT_HOLD_S = 0.010  # gain reduction is held ±5 ms around an over and smoothed over 5 ms
FILTER_BLOCK = 256  # samples per filter-cutoff step in a sweep
KINDS = frozenset({"stop", "start", "echo", "filter", "stretch", "gain", "eq", "reverb", "brake"})
LOW_HZ = 150.0  # the low band of `eq` when a primitive names no `hz`
EQ_FLOOR_DB = -80.0  # a band at or under this is silent


@dataclass(frozen=True)
class Deck:
    audio: np.ndarray  # (2, n) float32 at SR
    beat_s: float  # one beat in seconds, 60 / BPM, as the plan used it
    lufs: float | None  # integrated loudness (energy.json)


@dataclass(frozen=True)
class Render:
    segment: np.ndarray  # (2, n) float32 at SR
    start_s: float  # where the segment starts, in seconds from the transition point (≤ 0)
    a_until_s: float  # A's original plays up to here (A's own time), then the segment
    b_from_s: float  # after the segment, B's original from here (B's own time)
    b_gain_db: float  # loudness match applied to B at its start, back to 0 dB by the end
    limited: bool
    peak_dbfs: float
    params: dict[str, Any] = field(default_factory=dict)

    def preview(self, a: Deck, b: Deck, context_s: float = 15.0) -> np.ndarray:
        """A's original for `context_s` before the segment, the segment, B's original after."""
        n = int(round(context_s * SR))
        i = _idx(self.a_until_s)
        j = _idx(self.b_from_s)
        return np.concatenate(
            [_take(a.audio, i - n, n), self.segment, _take(b.audio, j, n)], axis=1
        )

    def info(self) -> dict[str, Any]:
        return {
            "sample_rate": SR,
            "segment_s": round(self.segment.shape[1] / SR, 4),
            "start_s": round(self.start_s, 4),
            "a_until_s": round(self.a_until_s, 4),
            "b_from_s": round(self.b_from_s, 4),
            "b_gain_db": round(self.b_gain_db, 2),
            "limited": self.limited,
            "peak_dbfs": round(self.peak_dbfs, 2),
            **self.params,
        }


def _idx(t: float) -> int:
    return int(round(t * SR))


def _take(audio: np.ndarray, start: int, n: int) -> np.ndarray:
    """`n` samples from `start`, zero-padded where the track has none."""
    out = np.zeros((audio.shape[0], max(n, 0)), dtype=np.float32)
    lo, hi = max(start, 0), min(start + n, audio.shape[1])
    if hi > lo:
        out[:, lo - start : hi - start] = audio[:, lo:hi]
    return out


def _ramp(n: int, up: bool) -> np.ndarray:
    r = np.linspace(0.0, 1.0, n, dtype=np.float32) if n > 0 else np.zeros(0, np.float32)
    return r if up else r[::-1]


def _one(prims: list[Primitive], deck: str, kind: str) -> Primitive:
    found = [p for p in prims if p.deck == deck and p.kind == kind]
    if len(found) != 1:
        raise ValueError(f"a plan needs exactly one {deck} {kind}, found {len(found)}")
    return found[0]


def _echo(bus_in: np.ndarray, p: Primitive, beat_s: float, start: int, stop: int, end: int):
    from pedalboard import Delay

    feed = np.zeros_like(bus_in)
    feed[:, start:stop] = bus_in[:, start:stop]
    k = min(_idx(0.005), max(stop - start, 0))
    feed[:, start : start + k] *= _ramp(k, up=True)
    delay = Delay(
        delay_seconds=float(p.params["delay_beats"]) * beat_s,
        feedback=float(p.params["feedback"]),
        mix=1.0,
    )
    wet = delay(feed, SR) * float(p.params["wet"])
    fade = min(_idx(beat_s), max(end - start, 0))
    wet[:, end - fade : end] *= _ramp(fade, up=False)
    wet[:, end:] = 0.0
    return wet


def _hpf_sweep(bus: np.ndarray, p: Primitive, start: int, end: int) -> np.ndarray:
    from pedalboard import LadderFilter

    modes = {"hpf": LadderFilter.Mode.HPF24, "lpf": LadderFilter.Mode.LPF24}
    if p.params.get("type") not in modes:
        raise ValueError(f"filter type {p.params.get('type')!r} is not supported")
    f0, f1 = float(p.params["from_hz"]), float(p.params["to_hz"])
    hpf = LadderFilter(mode=modes[p.params["type"]], cutoff_hz=f0, resonance=0.0, drive=1.0)
    out = bus.copy()
    span = max(end - start, 1)
    for i in range(max(start, 0), bus.shape[1], FILTER_BLOCK):
        frac = min(max((i + FILTER_BLOCK / 2 - start) / span, 0.0), 1.0)
        hpf.cutoff_hz = f0 * (f1 / f0) ** frac
        block = np.ascontiguousarray(bus[:, i : i + FILTER_BLOCK])
        out[:, i : i + FILTER_BLOCK] = hpf(block, SR, reset=False)
    return out


def _curve(n: int, i0: int, i1: int, v0: float, v1: float, shape: str = "linear") -> np.ndarray:
    """A per-sample value over a segment of `n` samples: `v0` before `i0`, `v1` from `i1`."""
    out = np.full(n, v0, dtype=np.float64)
    lo, hi = max(i0, 0), min(max(i1, i0), n)
    if i1 > i0:
        x = (np.arange(lo, hi) - i0) / (i1 - i0)
        if shape == "equal_power":
            x = np.sin(0.5 * np.pi * x) if v1 >= v0 else 1.0 - np.cos(0.5 * np.pi * x)
        elif shape != "linear":
            raise ValueError(f"curve {shape!r} is not supported")
        out[lo:hi] = v0 + (v1 - v0) * x
    out[max(i1, 0) :] = v1
    return out


def _low_band(bus: np.ndarray, hz: float) -> np.ndarray:
    """The part of `bus` under `hz`: a zero-phase 4th-order low-pass, so `bus - low` is its exact
    complement and the two always sum back to `bus`."""
    from scipy.signal import butter, sosfiltfilt

    sos = butter(4, hz, btype="lowpass", fs=SR, output="sos")
    return sosfiltfilt(sos, bus, axis=1).astype(np.float32)


def _eq(bus: np.ndarray, p: Primitive, i0: int, i1: int) -> np.ndarray:
    if p.params.get("band") != "low":
        raise ValueError(f"eq band {p.params.get('band')!r} is not supported")
    db = _curve(bus.shape[1], i0, i1, float(p.params["from_db"]), float(p.params["to_db"]))
    g = np.where(db <= EQ_FLOOR_DB, 0.0, 10 ** (db / 20.0)).astype(np.float32)
    if np.all(g == 1.0):
        return bus
    low = _low_band(bus, float(p.params.get("hz", LOW_HZ)))
    return (bus - low) + low * g


def _reverb(bus_in: np.ndarray, p: Primitive, start: int, stop: int, end: int, beat_s: float):
    from pedalboard import Reverb

    feed = np.zeros_like(bus_in)
    feed[:, start:stop] = bus_in[:, start:stop]
    k = min(_idx(0.005), max(stop - start, 0))
    feed[:, start : start + k] *= _ramp(k, up=True)
    verb = Reverb(
        room_size=float(p.params.get("room_size", 0.8)),
        damping=float(p.params.get("damping", 0.5)),
        wet_level=1.0,
        dry_level=0.0,
        width=1.0,
    )
    wet = verb(feed, SR) * float(p.params.get("wet", 0.5))
    fade = min(_idx(2 * beat_s), max(end - start, 0))
    wet[:, end - fade : end] *= _ramp(fade, up=False)
    wet[:, end:] = 0.0
    return wet.astype(np.float32)


def _brake(src: np.ndarray, i0: int, i1: int) -> np.ndarray:
    """`src` from `i0` on, slowing linearly from full speed to a stop at `i1`; silent after."""
    out = src.copy()
    i0 = max(i0, 0)
    n = max(i1 - i0, 0)
    if n == 0:
        return out
    speed = 1.0 - np.arange(n) / n
    pos = i0 + np.concatenate([[0.0], np.cumsum(speed)[:-1]])
    lo = np.floor(pos).astype(int)
    frac = (pos - lo).astype(np.float32)
    hi = np.minimum(lo + 1, src.shape[1] - 1)
    out[:, i0:i1] = src[:, lo] * (1 - frac) + src[:, hi] * frac
    out[:, i1:] = 0.0
    k = min(_idx(0.01), n)  # the last 10 ms fade to silence
    out[:, i1 - k : i1] *= _ramp(k, up=False)
    return out


def _limit(seg: np.ndarray) -> tuple[np.ndarray, bool]:
    """Peak limiter: gain below 1 only near samples over the ceiling. The gain at any sample
    is at most the ceiling over that sample's peak (a centered min-hold, then a centered moving
    average half as wide), so the output never exceeds the ceiling, and samples farther than
    ~7.5 ms from an over are left untouched."""
    peak = np.max(np.abs(seg), axis=0)
    if peak.size == 0 or float(peak.max()) <= CEILING:
        return seg, False
    g = np.minimum(1.0, CEILING / np.maximum(peak, 1e-12))
    # The segment's first and last samples are the originals: overs there are only clipped,
    # as a player clips the original, so the gain at the splices stays exactly 1.
    edge = min(_idx(LIMIT_EDGE_S), g.size // 2)
    g[:edge] = 1.0
    g[g.size - edge :] = 1.0
    hold = max(_idx(LIMIT_HOLD_S) | 1, 3)  # odd window
    pad = hold // 2
    padded = np.pad(g, pad, mode="edge")
    held = np.lib.stride_tricks.sliding_window_view(padded, hold).min(axis=1)
    avg = max((hold // 2) | 1, 3)
    kernel = np.ones(avg) / avg
    smooth = np.convolve(np.pad(held, avg // 2, mode="edge"), kernel, mode="valid")
    out = seg * np.minimum(smooth, g).astype(np.float32)
    return np.clip(out, -CEILING, CEILING).astype(np.float32), True


def _stretch(audio: np.ndarray, from_ratio: float, to_ratio: float) -> np.ndarray:
    from pedalboard import time_stretch

    factor = np.linspace(from_ratio, to_ratio, audio.shape[1], dtype=np.float64)
    return time_stretch(np.ascontiguousarray(audio), SR, factor, high_quality=True)


def render(plan: Plan, a: Deck, b: Deck) -> Render:
    prims = list(plan.primitives)
    unknown = sorted({p.kind for p in prims} - KINDS)
    if unknown:
        raise ValueError(f"the renderer has no primitive {', '.join(unknown)}")
    stop = _one(prims, "A", "stop")
    start = _one(prims, "B", "start")
    stretches = sorted((p for p in prims if p.kind == "stretch"), key=lambda p: p.start_beat)
    if any(p.deck != "B" for p in stretches):
        raise ValueError("stretch is a deck B primitive")
    if any(x.end_beat != y.start_beat for x, y in zip(stretches, stretches[1:], strict=False)):
        raise ValueError("B's stretches must run back to back")
    if any(p.deck != "A" for p in prims if p.kind in ("echo", "filter", "reverb", "brake")):
        raise ValueError("echo, filter, reverb and brake are deck A primitives")

    a_beat, b_beat = a.beat_s, b.beat_s
    t0 = (min(p.start_beat for p in prims) - PRE_BEATS) * a_beat  # segment start, ≤ 0
    t_b = start.start_beat * a_beat  # B's entry downbeat in the segment

    # B's bus: an optional tempo ramp over its first input beats, then B at its own speed.
    entry = _idx(float(start.params["from_s"]))
    fade = _idx(FADE_S)
    head = _take(b.audio, entry - fade, fade)
    head *= _ramp(fade, up=True)
    parts, used = [head], 0  # `used`: B input samples consumed after its entry
    for s in stretches:
        n_in = _idx((s.end_beat - s.start_beat) * b_beat)
        ramped = _stretch(
            _take(b.audio, entry + used, n_in),
            float(s.params["from_ratio"]),
            float(s.params["to_ratio"]),
        )
        parts.append(ramped.astype(np.float32))
        used += n_in
    b_head_len = sum(x.shape[1] for x in parts) - fade  # B output samples after its downbeat
    settle = _idx(SETTLE_BEATS * b_beat)

    # Segment length: until B has settled, or A's last tail has ended.
    a_ends = [p.end_beat for p in prims if p.deck == "A" and p.end_beat is not None]
    t_tail = max([stop.start_beat, *a_ends]) * a_beat
    n_b_start = _idx(t_b - t0)
    n = max(n_b_start + b_head_len + settle, _idx(t_tail - t0) + 1)
    n_native = n - n_b_start - b_head_len  # B samples at its own speed after the ramp
    parts.append(_take(b.audio, entry + used, n_native))
    b_bus = np.zeros((2, n), dtype=np.float32)
    b_part = np.concatenate(parts, axis=1)
    lo = n_b_start - fade
    b_bus[:, max(lo, 0) : lo + b_part.shape[1]] = b_part[:, max(-lo, 0) : n - lo]
    b_from_s = (entry + used + n_native) / SR

    # Loudness match: B's gain starts at the gap and returns to 0 dB by the end of the segment.
    gain_db = 0.0
    if a.lufs is not None and b.lufs is not None:
        gap = float(np.clip(a.lufs - b.lufs, -MAX_MATCH_DB, MAX_MATCH_DB))
        gain_db = gap if abs(gap) >= MIN_MATCH_DB else 0.0
    if gain_db:
        g = np.ones(n, dtype=np.float32)
        lo = max(n_b_start - fade, 0)
        g[lo:] = 10 ** (np.linspace(gain_db, 0.0, n - lo) / 20.0)
        b_bus *= g

    def at(beat: float | None, default: float) -> int:
        return _idx((default if beat is None else beat) * a_beat - t0)

    # A's bus: the dry signal until the stop (slowing to it in a brake), plus effects.
    a_start = _idx(plan.exit.time_s + t0)
    a_src = _take(a.audio, a_start, n)
    i_stop = _idx(stop.start_beat * a_beat - t0)
    brakes = [p for p in prims if p.kind == "brake"]
    if len(brakes) > 1:
        raise ValueError("at most one brake")
    if brakes:
        dry = _brake(a_src, at(brakes[0].start_beat, 0.0), i_stop)
    else:
        dry = a_src.copy()
        dry[:, i_stop:] = 0.0
        dry[:, max(i_stop - fade, 0) : i_stop] *= _ramp(min(fade, i_stop), up=False)
    a_bus = dry
    for p in prims:
        if p.deck == "A" and p.kind == "echo":
            i0 = _idx(p.start_beat * a_beat - t0)
            i1 = _idx((p.end_beat if p.end_beat is not None else stop.start_beat) * a_beat - t0)
            a_bus = a_bus + _echo(dry, p, a_beat, i0, i_stop, min(i1, n))
        if p.deck == "A" and p.kind == "reverb":
            i0, i1 = at(p.start_beat, 0.0), at(p.end_beat, stop.start_beat)
            a_bus = a_bus + _reverb(dry, p, i0, i_stop, min(i1, n), a_beat)
    for p in prims:
        if p.deck == "A" and p.kind == "filter":
            i0 = _idx(p.start_beat * a_beat - t0)
            i1 = _idx((p.end_beat if p.end_beat is not None else p.start_beat) * a_beat - t0)
            a_bus = _hpf_sweep(a_bus, p, i0, i1)

    # Level and band moves on either deck (blends, bass swaps, fades).
    buses = {"A": a_bus, "B": b_bus}
    for p in prims:
        if p.kind == "eq":
            buses[p.deck] = _eq(
                buses[p.deck], p, at(p.start_beat, 0.0), at(p.end_beat, p.start_beat)
            )
    for p in prims:
        if p.kind == "gain":
            g = _curve(
                n,
                at(p.start_beat, 0.0),
                at(p.end_beat, p.start_beat),
                float(p.params["from"]),
                float(p.params["to"]),
                str(p.params.get("curve", "linear")),
            )
            buses[p.deck] = buses[p.deck] * g.astype(np.float32)
    a_bus, b_bus = buses["A"], buses["B"]

    seg = (a_bus + b_bus).astype(np.float32)
    seg, limited = _limit(seg)
    peak = float(np.max(np.abs(seg))) if seg.size else 0.0
    return Render(
        segment=seg,
        start_s=t0,
        a_until_s=a_start / SR,
        b_from_s=b_from_s,
        b_gain_db=gain_db,
        limited=limited,
        peak_dbfs=20 * np.log10(peak) if peak > 0 else -120.0,
        params={"pre_beats": PRE_BEATS, "settle_beats": SETTLE_BEATS, "fade_s": FADE_S},
    )


# --------------------------------------------------------------------------- files


class StaleAnalysis(ValueError):
    """The analysis a plan was built from doesn't belong to the audio on disk."""


def load_deck(
    songs_root: Path,
    record: dict[str, Any],
    bpm: float,
    lufs: float | None,
    stamps: dict[str, dict[str, Any]],
) -> Deck:
    """A track's audio as a stereo deck at SR. Refuses audio whose hash differs from the one
    its analysis was stamped with (D10), since beats and cut points would then be wrong."""
    from rdj import audio

    sha = (record.get("primary_source") or {}).get("sha256")
    stale = sorted(n for n, st in stamps.items() if st.get("source_hash") != sha)
    if stale:
        raise StaleAnalysis(f"{record['track_id']}: {', '.join(stale)} stamped for other audio")
    data, _ = audio.load(songs_root / record["primary_source"]["path"], sample_rate=SR)
    if data.shape[0] == 1:
        data = np.repeat(data, 2, axis=0)
    return Deck(np.ascontiguousarray(data[:2]), 60.0 / bpm, lufs)


def write_wav(path: Path, plan: Plan, r: Render, audio: np.ndarray, extra: dict[str, Any]) -> Path:
    """16-bit WAV plus a JSON sidecar with the plan and the render's numbers. Atomic: audio
    first, JSON last (engine invariant 3)."""
    import soundfile as sf

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.stem + ".tmp.wav")
    sf.write(str(tmp), audio.T, SR, subtype="PCM_16")
    os.replace(tmp, path)
    meta = {"plan": plan.to_dict(), "render": {**r.info(), **extra}}
    side = path.with_suffix(".json")
    tmp_json = side.with_name(side.stem + ".tmp.json")
    tmp_json.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp_json, side)
    return path


def mix_path(library_root: Path, plan: Plan, kind: str = "preview") -> Path:
    return (
        library_root / "_mixes" / f"{plan.a}__{plan.b}" / f"{plan.move}-{plan.plan_id}-{kind}.wav"
    )
