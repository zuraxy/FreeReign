"""Experimental planner `rule-3` (ENG-045): choose the musical moment first, then the sequence of
moves that serves it. Opt-in; `rule-2` stays the default.

`rule-2` gives every pair of stored bars the same templates. The listening audit (E23) and the
replay (E24) found what that costs: the better cue is often the bar next to the stored one, a
pickup starts before the bar, the bass changes hands halfway through a blend whatever the drums
do, and two singers overlap. Here `cues.py` proposes the moments, and for each one this module
builds legal prepare → transfer → resolve sequences:

- **prepare:** B's rhythm under A for 2-16 bars, an A-only filter build, or nothing;
- **transfer:** the bass swap where B really has a low end, B's pickup kept whole, and A's voice
  released at the end of its line, dropped before its next one, or left to finish alone;
- **resolve:** a clean stop, an echo, or A's instrumental fading under B.

Each is compiled (`mixplan.py` refuses what can't be played) and given predicted costs in named
parts from the event inventory. Rendering and measuring the finalists is `mixsearch.py`.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, replace
from typing import Any

import numpy as np

from rdj import events as ev_mod
from rdj import planner, rule2
from rdj.cues import (
    COSTS,
    LEAD_TIME_S,
    SPREAD,
    WINDOW_BUDGET,
    Side,
    Window,
    WindowSet,
    find,
    structure_cost,
    windows,
)
from rdj.events import TrackEvents
from rdj.mixplan import IllegalPlan, MixPlan, SourceMap, compile_plan, envelope
from rdj.plan import Primitive
from rdj.planner import TrackView

VERSION = "rule-3"
PREP_BARS = (2, 4, 8, 16)
RESOLVE_BARS = (0, 2, 4, 8)
BUILD_BARS = (1, 2, 4, 8)
GAP_PCT = rule2.BLEND_GAP_PCT
MAX_OVERLAP_S = rule2.MAX_OVERLAP_S
VOICE_LEAD_S = 0.03  # B starts this long before its pickup, so the consonant survives
B_UNDER = 0.75  # B's level while A leads
A_UNDER = 0.85  # A's level with B under it: the sum stays near one song's level
RAMP_BEATS = 8.0
BASS_GONE_HZ = 50.0  # a rising 24 dB/oct high-pass has taken the kick away by here
ECHO = {"delay_beats": 0.5, "feedback": 0.5, "wet": 0.6}


@dataclass(frozen=True)
class Planned:
    plans: list[MixPlan]
    log: dict[str, Any]
    reason: str | None = None


@dataclass(frozen=True)
class Moment:
    """Everything a sequence builder needs about one window."""

    a: Side
    b: Side
    w: Window
    beat_a: float
    beat_b: float
    gap_pct: float
    fold: float
    resid_ms: float
    can_match: bool
    stems: dict[str, bool]

    @property
    def a0(self) -> float:
        return self.w.exit.anchor.time_s

    @property
    def b0(self) -> float:
        return self.w.entry.anchor.time_s

    def a_src(self, beat: float) -> float:
        return self.a0 + beat * self.beat_a

    def b_src(self, beat: float, matched: bool) -> float:
        return self.b0 + beat * (self.beat_b if matched else self.beat_a)


def moment(a: Side, b: Side, w: Window, stems: dict[str, bool]) -> Moment:
    ga = a.grid(w.exit.bar - 8, w.exit.bar + 4)
    gb = b.grid(w.entry.bar - 4, w.entry.bar + 8)
    steady = bool(ga and gb and ga.steady and gb.steady)
    beat_a = ga.period_s if ga and ga.steady else 60.0 / a.v.bpm
    beat_b = gb.period_s if gb and gb.steady else 60.0 / b.v.bpm
    gap, fold = planner.tempo_gap(60.0 / beat_a, 60.0 / beat_b)
    spreads = [s for s in (a.v.grid_spread, b.v.grid_spread) if s is not None]
    steady = steady and all(s <= rule2.GRID_STEADY for s in spreads)
    return Moment(
        a=a,
        b=b,
        w=w,
        beat_a=beat_a,
        beat_b=beat_b,
        gap_pct=gap,
        fold=fold,
        resid_ms=max(ga.resid_ms if ga else 99.0, gb.resid_ms if gb else 99.0),
        can_match=steady and fold == 1.0 and abs(gap) <= GAP_PCT,
        stems=stems,
    )


# --------------------------------------------------------------------------- building blocks


def _low(deck: str, beat: float, up: bool) -> Primitive:
    lo, hi = (-80.0, 0.0) if up else (0.0, -80.0)
    return Primitive(deck, "eq", beat, beat + 0.25, {"band": "low", "from_db": lo, "to_db": hi})


def _gain(deck: str, s: float, e: float, a: float, b: float) -> Primitive:
    return Primitive(deck, "gain", s, e, {"from": a, "to": b, "curve": "linear"})


def _route(deck: str, beat: float, a: str, b: str, length: float = 0.15) -> Primitive:
    return Primitive(deck, "route", round(beat, 3), round(beat + length, 3), {"from": a, "to": b})


def _hpf(s: float, e: float, to_hz: float) -> Primitive:
    return Primitive("A", "filter", s, e, {"type": "hpf", "from_hz": 20.0, "to_hz": to_hz})


def _base(m: Moment, matched: bool) -> dict[str, Any]:
    va, vb = m.a.v, m.b.v
    gain = 0.0
    if va.lufs is not None and vb.lufs is not None:
        gain = float(np.clip(va.lufs - vb.lufs, -6.0, 6.0))
        gain = round(gain, 2) if abs(gain) >= 1.0 else 0.0
    return {
        "planner_version": VERSION,
        "a": va.track_id,
        "b": vb.track_id,
        "reveal_a": m.w.exit.anchor,
        "reveal_b": m.w.entry.anchor,
        "beat_a_s": round(m.beat_a, 7),
        "beat_b_s": round(m.beat_b, 7),
        "matched": matched,
        "ramp_beats": RAMP_BEATS,
        "b_gain_db": gain,
    }


def _pickup(m: Moment, matched: bool) -> tuple[float, float]:
    """(seconds of B, beats) that must sound before the reveal for its pickup to be whole."""
    s = m.w.entry.features["pickup_s"]
    if s <= 0.02:
        return 0.0, 0.0
    s = min(s + VOICE_LEAD_S, m.b0)
    return round(s, 4), round(s / (m.beat_b if matched else m.beat_a), 4)


def releases(m: Moment, resolve: int) -> list[tuple[str, float]]:
    """Ways to let go of A's voice: (name, the beat at which it goes silent)."""
    cut = m.w.exit.features["cut"]
    if not cut or cut["lost_s"] <= 0.05:
        return [("at_reveal", 0.0)]
    out = []
    end = cut["lost_s"] / m.beat_a
    if m.stems["A"] and end <= 5.0 and m.b.sung_s(m.b0, m.b0 + cut["lost_s"]) < 0.2:
        out.append(("finish_line", round(end + 0.1, 3)))
    if cut["sung_s"] <= 4 * m.beat_a and (m.stems["A"] or resolve == 0):
        out.append(("before_next_line", round(-cut["sung_s"] / m.beat_a - 0.1, 3)))
    return out or [("at_reveal", 0.0)]


def _swaps(m: Moment, prep: int, resolve: int) -> list[float]:
    """Beats where the bass can change hands: the reveal if B has a low end there, else the first
    bar where it arrives while A is still around; also earlier if A's own bass has left."""
    out = [0.0]
    x, y = m.w.exit.bar, m.w.entry.bar
    if m.w.entry.features["low"] < 0.4:
        for k in range(1, resolve + 1):
            if m.b.low_bars(y + k, 1) >= 0.6:
                out = [4.0 * k]
                break
    if prep >= 4 and m.a.low_bars(x - 2, 2) < 0.35:
        for k in range(prep // 2, 0, -1):
            if m.a.low_bars(x - k, k) < 0.35 and m.b.low_bars(y - k, 1) >= 0.6:
                out.append(-4.0 * k)
                break
    return out


# --------------------------------------------------------------------------- sequences


def bridge(
    m: Moment, prep: int, resolve: int, swap: float, release: tuple[str, float]
) -> MixPlan | None:
    """B's rhythm under A for `prep` bars, the handover, then A's way out over `resolve` bars."""
    pickup_s, pickup = _pickup(m, True)
    launch = -max(4.0 * prep, pickup)
    if m.b_src(launch, True) < 0:
        return None
    name, a_off = release
    stop = max(4.0 * resolve, swap)
    if name == "finish_line":
        stop = max(stop, a_off)
    after = math.ceil(stop / 4)
    for side, bar in ((m.a, m.w.exit.bar), (m.b, m.w.entry.bar)):
        if not rule2._regular(side.v, max(bar - prep, 0), min(bar + after, side.v.n_bars - 1)):
            return None

    rise = min(2.0 * prep, 16.0)
    lift = min(swap, -0.15 - pickup if pickup else 0.0)  # B at full level from its pickup on
    acts = [
        _gain("B", launch, launch + rise, 0.0, B_UNDER),
        _gain("B", max(lift - 0.5, launch + rise), max(lift, launch + rise), B_UNDER, 1.0),
        _low("B", swap, up=True),
        _gain("A", launch, launch + rise, 1.0, A_UNDER),
    ]
    if stop > swap + 0.5:
        acts.append(_low("A", swap, up=False))

    # B's voice waits for its own pickup.
    b_on = launch
    if m.stems["B"] and m.b.sung_s(m.b_src(launch, True), m.b0 - pickup_s) > 0.3:
        b_on = -pickup
        acts.append(_route("B", b_on - 0.15, "instrumental", "full"))

    # A's voice leaves, with or without the rest of A.
    alone = name == "finish_line" and stop <= a_off + 0.01
    if alone:
        acts.append(_route("A", 0.0, "full", "vocals"))
    elif m.a.sung_s(m.a_src(a_off), m.a_src(stop)) > 0.1:
        if m.stems["A"]:
            acts.append(_route("A", a_off - 0.1, "full", "instrumental", 0.2))
        elif name == "before_next_line":
            stop = a_off  # without stems all of A goes before the new line
            acts = [x for x in acts if not (x.deck == "A" and x.kind == "eq")]
        else:
            a_off = stop
    fade_from = max(swap, 0.0, launch + rise)
    if stop > fade_from + 0.5 and not alone:
        acts.append(_gain("A", fade_from, stop, A_UNDER, 0.0))
    out = "a_cappella" if alone else "fade" if stop > 0.5 else "stop"
    at = f"@{swap:g}" if swap else ""
    return MixPlan(
        **_base(m, True),
        technique="bridge",
        steps=(
            f"prepare:rhythm_under:{prep}",
            f"transfer:bass_swap{at}:{name}",
            f"resolve:{out}:{max(stop, 0.0) / 4:g}",
        ),
        launch_beat=launch,
        stop_beat=stop,
        ramp_beat=max(stop, 0.0),
        actions=tuple(acts),
        low=((launch, swap, "A"), (swap, max(stop, 0.0) + 16.0, "B")),
        lead=((launch, a_off, "A"), (b_on, max(stop, 0.0) + 16.0, "B")),
        pickup_s=pickup_s,
    )


def cut(m: Moment, echo: bool, build: int = 0) -> MixPlan | None:
    """A stops and B starts: straight, out of an echo, or after `build` bars of A-only filter."""
    matched = m.can_match
    pickup_s, pickup = _pickup(m, matched)
    launch, stop, a_off = -pickup, 0.0, 0.0
    if m.b_src(launch, matched) < -1e-6:
        return None
    acts: list[Primitive] = []
    intent: list[tuple[float, float, str, str]] = []
    a_sings = m.a.sung_s(m.a_src(launch), m.a0) > 0.1 if pickup else False
    if pickup and ((a_sings and not m.stems["A"]) or (not matched and not m.stems["B"])):
        stop = a_off = launch  # B's pickup plays in the space A leaves
    elif pickup:
        if matched:
            acts.append(_low("B", -0.1, up=True))
        else:  # two tempos: only B's voice may lead in over A's beat
            acts.append(_route("B", -0.1, "vocals", "full", 0.1))
        if a_sings:
            a_off = launch - 0.1
            acts.append(_route("A", a_off, "full", "instrumental", 0.1))
    if build:
        first = stop - 4.0 * build
        acts.append(_hpf(first, stop, 500.0))
        thin = first + (stop - first) * math.log(BASS_GONE_HZ / 20) / math.log(500 / 20)
        intent.append((thin - 0.5, 0.5, "gap", "a filter build takes A's bass away first"))
    if echo:
        acts.append(Primitive("A", "echo", stop - 1.0, stop + 4.0, dict(ECHO)))
        if not build:
            acts.append(_hpf(stop - 1.0, stop + 4.0, 800.0))
            intent.append((stop - 1.0, 0.5, "gap", "the echo rises out of the low end"))
    return MixPlan(
        **_base(m, matched),
        technique="reset" if build else "cut",
        steps=(
            f"prepare:filter_build:{build}" if build else "prepare:none:0",
            "transfer:cut",
            "resolve:echo:1" if echo else "resolve:stop:0",
        ),
        launch_beat=launch,
        stop_beat=stop,
        ramp_beat=0.0,
        actions=tuple(acts),
        low=((stop - 4.0, stop, "A"), (stop, 16.0, "B")),
        lead=((stop - 4.0, a_off, "A"), (launch, 16.0, "B")),
        pickup_s=pickup_s,
        intent=tuple(intent),
    )


def _sequences(m: Moment) -> list[MixPlan]:
    out = [cut(m, False), cut(m, True), *(cut(m, True, build) for build in BUILD_BARS)]
    if m.can_match:
        for prep in PREP_BARS:
            for resolve in RESOLVE_BARS:
                if resolve > prep or 4 * (prep + resolve) * m.beat_a > MAX_OVERLAP_S:
                    continue
                for swap in _swaps(m, prep, resolve):
                    for release in releases(m, resolve):
                        out.append(bridge(m, prep, resolve, swap, release))
    return [p for p in out if p is not None]


# --------------------------------------------------------------------------- predicted cost


def _low_power(side: Side, p: MixPlan, deck: str, i: np.ndarray, g: np.ndarray, t: np.ndarray):
    db = side.low[i] + envelope(p.actions, deck, "eq", t)
    if deck == "A":
        for f in (x for x in p.actions if x.kind == "filter"):
            frac = np.clip((t - f.start_beat) / (f.end_beat - f.start_beat), 0, 1)
            hz = f.params["from_hz"] * (f.params["to_hz"] / f.params["from_hz"]) ** frac
            db = db - np.maximum(0.0, 24.0 * np.log2(np.maximum(hz, 1.0) / 80.0))
    return g**2 * 10 ** (db / 10)


def predict(
    m: Moment, p: MixPlan, b_map: SourceMap, vibe: float, direction: str
) -> tuple[dict[str, Any], dict[str, float]]:
    """(Features, named costs) of one sequence, from the two event inventories."""
    a, b, c = m.a, m.b, COSTS
    step = 0.25
    lo, hi = min(p.launch_beat, p.stop_beat), max(p.stop_beat, 0.0)
    t = np.arange(lo - 32.0, hi + 24.0, step)
    sa = p.reveal_a.time_s + t * p.beat_a_s
    sb = np.array([b_map.to_src(x * p.beat_a_s) for x in t])
    ga = envelope(p.actions, "A", "gain", t) * (t < p.stop_beat)
    gb = envelope(p.actions, "B", "gain", t) * (t >= p.launch_beat)
    a_off, b_on = min(p.lead[0][1], p.stop_beat), p.lead[1][0]

    # the two singers
    voice_a = a.sung(sa) * (t < a_off)
    voice_b = b.sung(sb) * (t >= b_on) * (gb > 0.1)
    collide = float(np.sum(np.minimum(voice_a, voice_b))) * step * p.beat_a_s
    left = a.e.voice.cut_at(p.reveal_a.time_s + a_off * p.beat_a_s)
    came = b.e.voice.cut_at(b_map.to_src(b_on * p.beat_a_s))
    a_lost = left["lost_s"] * left["confidence"] if left else 0.0
    b_lost = came["sung_s"] * came["confidence"] if came and came["lost_s"] > 0.05 else 0.0
    nxt = b.e.voice.next_line(p.reveal_b.time_s - max(p.pickup_s, 0.1), 0.3)
    wait = (nxt.start - p.reveal_b.time_s) / p.beat_b_s if nxt else 99.0
    dropout = bool(voice_a[t < a_off].any()) and wait > 32.0

    # one low end
    ia, ib = a.beat_at(sa), b.beat_at(sb)
    power = _low_power(a, p, "A", ia, ga, t) + _low_power(b, p, "B", ib, gb, t)
    ref = min(a.e.low_full, b.e.low_full) - 9.0
    declared = np.zeros(t.shape, dtype=bool)
    for x0, x1, what, _why in p.intent:
        if what == "gap":
            declared |= (t >= x0) & (t <= x1)
    thin = 10 * np.log10(power + 1e-12) < ref
    hole = float(np.sum(thin & ~declared & (t >= lo) & (t < hi + 16.0))) * step
    gap = float(np.sum(thin & declared)) * step

    # harmony while both are heard; one after the other counts less
    both = (ga > 0.25) & (gb > 0.25)
    overlap = float(np.sum(both)) * step
    on = np.flatnonzero(both)[:: int(1 / step)]
    if on.size >= 4:
        fit, conf = ev_mod.harmony(a.e.chroma[ia[on]], b.e.chroma[ib[on]])
        exposure = min(on.size / 16.0, 1.5)
    else:
        i, j = a.e.beat_index(p.reveal_a.time_s), b.e.beat_index(p.reveal_b.time_s)
        fit, conf = ev_mod.harmony(a.e.chroma[max(i - 8, 0) : i], b.e.chroma[j : j + 8])
        exposure = 0.3
    wheel_d = planner.camelot_distance(a.v.camelot, b.v.camelot)
    wheel_conf = min(a.v.key_confidence, b.v.key_confidence)
    wheel = planner._key_component(wheel_d, wheel_conf)  # 0.5 when the keys aren't sure
    tension = conf * max(0.0, 1.0 - 2.0 * fit) + 0.15 * max(0.0, 0.5 - wheel)

    x, y = m.w.exit, m.w.entry
    la, lb = a.level(x.bar - 4, x.bar), b.level(y.bar, y.bar + 4)
    delta = lb - la if la is not None and lb is not None else 0.0
    timing = rule2._timing(x.bar / a.v.n_bars, p.reveal_b.time_s)
    prime = 0.0
    if p.technique == "bridge":
        prime = float(np.sum((t < 0) & (gb > 0.2) & (voice_b < 0.2))) * step
    filters = [q for q in p.actions if q.kind == "filter"]
    build = filters[0].end_beat - filters[0].start_beat if p.technique == "reset" else 0.0
    effects = len(filters) + sum(q.kind == "echo" for q in p.actions)
    routes = sum(q.kind == "route" for q in p.actions)
    if p.matched:
        pulse = min(m.resid_ms / 100.0, 0.3)
        pulse += 4.0 * abs(b_map.rate - 1.0) * min(overlap / 16.0, 1.0)
    else:
        cover = 0.4 if build else 0.7 if effects else 1.0
        pulse = cover * (1.0 - math.exp(-abs(m.gap_pct) / 4.0))
    sure = [z.confidence for s in (a, b) for z in s.e.voice.lines]
    doubt = 1.0 - float(np.mean(sure)) if sure else 0.0

    features = {
        "voice_known": left is not None and came is not None,
        "a_lost_s": round(a_lost, 3),
        "b_lost_s": round(b_lost, 3),
        "collide_s": round(collide, 3),
        "b_first_line_beats": round(wait, 2) if nxt else None,
        "low_hole_beats": round(hole, 2),
        "low_gap_beats": round(gap, 2),  # declared: a filter build or an echo
        "a_low": a.low_bars(x.bar - 2, 2),
        "b_low": y.features["low"],
        "harmony_fit": fit,
        "harmony_conf": conf,
        "camelot_distance": wheel_d,
        "key_confidence": round(wheel_conf, 4),
        "overlap_beats": round(overlap, 2),
        "prime_beats": round(prime, 2),
        "build_beats": round(build, 2),
        "bpm_a": round(60 / m.beat_a, 3),
        "bpm_b": round(60 / m.beat_b, 3),
        "bpm_gap_pct": m.gap_pct,
        "tempo_fold": m.fold,
        "stretch_pct": round(100 * (b_map.rate - 1.0), 3),
        "grid_resid_ms": round(m.resid_ms, 1),
        "energy_delta_db": round(delta, 2),
        "exit_position": round(x.bar / a.v.n_bars, 3),
        "entry_s": round(p.reveal_b.time_s, 2),
        "exit_offset_bars": x.bar - x.anchor_bar,
        "entry_offset_bars": y.bar - y.anchor_bar,
        "payoff": y.features["payoff"],
        "hook": y.features["hook"],
        "attack": y.features["attack"],
        "pickup_s": p.pickup_s,
        "effects": effects,
        "routes": routes,
        "vibe": round(vibe, 4),
        "direction": direction,
        "reserved": m.w.reserved,
    }
    costs = {
        "structure": structure_cost(x) + structure_cost(y),
        "timing": c["timing"] * (1.0 - timing),
        "quiet": c["quiet"] * (x.features["quiet"] + y.features["quiet"]),
        "lead": c["a_lost"] * min(a_lost, 1.5)
        + c["b_lost"] * min(b_lost, 1.5)
        + c["collide"] * min(collide, 4.0)
        + c["dropout"] * dropout,
        "low": c["low_hole"] * min(hole, 12.0) + c["low_gap"] * max(0.0, gap - 4.0),
        "harmony": c["harmony"] * tension * exposure,
        "pulse": c["pulse"] * pulse + c["half_time"] * (m.fold != 1.0),
        "energy": c["energy"] * (1.0 - rule2._energy(delta, direction)),
        "unprimed": c["unprimed"] * (1.0 - min(prime + 0.5 * min(build, 16.0), 16.0) / 16.0),
        "length": c["long"] * max(0.0, overlap - 32.0) / 32.0,
        "processing": c["effect"] * effects + c["stem"] * routes,
        "uncertainty": c["unknown"] * ((left is None) + (came is None)) + 0.03 * doubt,
        "vibe": c["vibe"] * (1.0 - vibe),
        "payoff": -c["payoff"] * y.features["payoff"]
        - c["hook"] * y.features["hook"]
        - c["attack"] * bool(y.features["attack"]),
    }
    return features, {k: round(float(v) + 0.0, 5) for k, v in costs.items()}


WORDS = {
    "structure": "it sits off the phrase grid",
    "timing": "it is late in A or deep into B",
    "quiet": "one side is quiet",
    "lead": "a vocal line is cut or shared",
    "low": "the low end thins out",
    "harmony": "the harmony may rub",
    "pulse": "the beats don't line up by themselves",
    "energy": "the energy moves against the direction",
    "uncertainty": "the singing isn't known for sure",
}


def _why(m: Moment, p: MixPlan) -> str:
    mm = planner._mmss
    name = {"cut": "Cut", "bridge": "Bridge", "reset": "Reset"}[p.technique]
    parts = [
        f"{name}: B takes over at A bar {p.reveal_a.bar} ({mm(p.reveal_a.time_s)}) with its bar "
        f"{p.reveal_b.bar} ({mm(p.reveal_b.time_s)})",
        " → ".join(s.replace("_", " ") for s in p.steps),
    ]
    if p.pickup_s:
        parts.append(f"B's pickup starts {p.pickup_s:.1f} s earlier")
    for deck, x in (("A", m.w.exit), ("B", m.w.entry)):
        if x.shifted:
            parts.append(
                f"{deck}'s cue is {x.bar - x.anchor_bar:+d} from phrase bar {x.anchor_bar}"
            )
    bad = sorted((-v, k) for k, v in p.components.items() if k in WORDS and v >= 0.05)
    if bad:
        parts.append("but " + ", ".join(WORDS[k] for _, k in bad[:3]))
    return "; ".join(parts) + "."


# --------------------------------------------------------------------------- planning


def finish(m: Moment, p: MixPlan, vibe: float, direction: str = "hold") -> MixPlan:
    """Check that a sequence can be played (`IllegalPlan` if not), then give it its predicted
    costs, score, provenance and reasons."""
    t = compile_plan(p, m.a.e.duration_s, m.b.e.duration_s, m.stems)
    features, costs = predict(m, p, t.b_map, vibe, direction)
    va, vb = m.a.v, m.b.v
    done = replace(
        p,
        features=features,
        components=costs,
        score=round(1.0 - sum(costs.values()), 4),
        inputs={"a": va.stamps, "b": vb.stamps, "events": ev_mod.VERSION},
        labels={"a": planner._labels_dict(va.labels), "b": planner._labels_dict(vb.labels)},
    )
    return replace(done, why=_why(m, done))


def plan(
    va: TrackView,
    ea: TrackEvents,
    vb: TrackView,
    eb: TrackEvents,
    stems: dict[str, bool],
    direction: str = "hold",
    playhead_s: float = 0.0,
    budget: int | None = WINDOW_BUDGET,
    spread: int = SPREAD,
) -> Planned:
    """Every legal sequence on the shortlisted windows, best predicted first. An empty list
    comes with a reason: the caller keeps playing A."""
    if direction not in ("hold", "up", "down"):
        raise ValueError("direction must be hold, up or down")
    blocked = planner.block_reason(va.labels, vb.labels)
    if blocked:
        raise planner.RouteBlocked(blocked)
    a, b = Side(va, ea), Side(vb, eb)
    found = find(a, b, direction, playhead_s, budget, spread)
    log: dict[str, Any] = {"windows": found.log, "sequences": 0, "legal": 0, "refused": {}}
    if not found.windows:
        if found.log["passed_by_playhead"] and found.log["entries"]:
            return Planned([], log, "the playhead is past every exit")
        return Planned([], log, "no exit or entry leaves enough music on both sides")
    vibe = rule2._vibe(va, vb)
    refused: Counter[str] = Counter()
    plans: dict[str, MixPlan] = {}
    for w in found.windows:
        m = moment(a, b, w, stems)
        for p in _sequences(m):
            log["sequences"] += 1
            first = min([p.launch_beat, p.stop_beat, *(x.start_beat for x in p.actions)])
            begins = p.reveal_a.time_s + first * p.beat_a_s
            if playhead_s > 0 and begins < playhead_s + LEAD_TIME_S:
                refused["past_playhead"] += 1
                continue
            try:
                done = finish(m, p, vibe, direction)
            except IllegalPlan as e:
                refused[e.code] += 1
                continue
            plans.setdefault(done.plan_id, done)
    log |= {"legal": len(plans), "refused": dict(sorted(refused.items()))}
    out = sorted(
        plans.values(),
        key=lambda p: (-p.score, p.technique, p.reveal_a.bar, p.reveal_b.bar, p.plan_id),
    )
    return Planned(out, log, None if out else f"every sequence was refused: {log['refused']}")


def finalists(plans: list[MixPlan], n: int) -> list[MixPlan]:
    """The plans worth rendering: the best one, then the best that differ from those already
    chosen in moment, in technique or clearly in preparation."""

    def alike(p: MixPlan, q: MixPlan) -> bool:
        near = (
            abs(p.reveal_a.bar - q.reveal_a.bar) <= 2 and abs(p.reveal_b.bar - q.reveal_b.bar) <= 2
        )
        same = p.technique == q.technique and (
            p.technique != "bridge" or abs(p.launch_beat - q.launch_beat) < 12
        )
        return near and same

    out: list[MixPlan] = []
    for p in plans:
        if len(out) == n:
            break
        if not any(alike(p, q) for q in out):
            out.append(p)
    return out


__all__ = [
    "VERSION",
    "Planned",
    "Moment",
    "Window",
    "WindowSet",
    "bridge",
    "cut",
    "finalists",
    "finish",
    "moment",
    "plan",
    "predict",
    "windows",
]
