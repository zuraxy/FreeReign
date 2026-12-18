"""How one song hands over to the next, as things a listener hears (ENG-057).

`rule-3` shapes every blend the same way: B's instrumental is at 75% halfway through the
preparation, A drops to 85% for it and mostly stops dead at the reveal. Listeners hear that as B
stealing the spotlight and A leaving badly (E31). This module keeps `rule-3`'s moments, clock and
routes and makes the two halves separate decisions:

- **preparation** (`with_prep`): B starts at silence, stays a backing while A leads, and grows
  towards its own pickup. Only B's gain changes.
- **release** (`with_release`): A stops on the accent, or its instrumental fades under B once its
  last word is out. Only A's own actions change, on a clock that both versions share.

`situation` says what kind of moment it is, `audible` names the events a listener should notice,
`heard` finds them again in the rendered decks, and `contrast` proves that two plans differ in
one deck only. The numbers are first settings to test, not measured taste.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any

import numpy as np

from rdj import rule3
from rdj.events import clarity
from rdj.mixplan import SR, MixPlan, Timeline, envelope
from rdj.plan import Primitive
from rdj.rule3 import Moment

SITUATIONS = ("vocal_pickup", "competing_hook", "post_chorus", "strong_to_strong")
NEAR_FULL_DB = 2.5  # a passage this close to the song's full level is a strong one
LEAD_BARS = 4  # of A before the reveal that say who leads
RIFF = 0.35  # pitched backing this clear can take the attention
HOOK = 0.35
PICKUP_S = 0.15
FLOOR_DB = -48.0
NULL_DB = -60.0  # what two renders of the same deck may differ by


@dataclass(frozen=True)
class Policy:
    """The settings of `rule-4`'s handover, by situation. `digest` goes into every record."""

    name: str = "v4-h1"
    # B's gain halfway through the preparation, and just before its pickup
    middle: dict[str, float] = field(
        default_factory=lambda: {
            "vocal_pickup": 0.35,
            "competing_hook": 0.25,
            "post_chorus": 0.40,
            "strong_to_strong": 0.45,
        }
    )
    before_pickup: float = 0.60
    a_level: float = 1.0  # A's level while it leads
    # bars that A's backing takes to leave after the accent; 0 = a dry stop
    release: dict[str, int] = field(
        default_factory=lambda: {
            "vocal_pickup": 1,
            "competing_hook": 0,
            "post_chorus": 2,
            "strong_to_strong": 1,
        }
    )
    echo: dict[str, float] = field(
        default_factory=lambda: {"delay_beats": 0.5, "feedback": 0.25, "wet": 0.25}
    )
    echo_tail_beats: float = 2.0

    @property
    def digest(self) -> str:
        from dataclasses import asdict

        from rdj.lab import digest

        return digest(asdict(self))[:16]


DEFAULT = Policy()


# --------------------------------------------------------------------------- the moment


def _near_full(side: Any, lo: int, hi: int) -> bool:
    level = side.level(max(lo, 0), hi)
    return level is not None and level - side.t.full >= -NEAR_FULL_DB


def riff(side: Any, lo_s: float, hi_s: float) -> float:
    """How much of a melody or chord riff the song's backing plays: the clarity of its harmony
    on each beat, weighted by how strong it is. Drums alone score near 0."""
    e = side.e
    i, j = e.beat_index(lo_s), max(e.beat_index(hi_s), e.beat_index(lo_s) + 1)
    rows = e.chroma[i:j]
    if not len(rows):
        return 0.0
    return round(float(np.mean([clarity(r) * min(float(r.max()), 1.0) for r in rows])), 4)


def pulse(side: Any, lo_s: float, hi_s: float) -> float:
    """The share of beats with a clear attack."""
    e = side.e
    i, j = e.beat_index(lo_s), max(e.beat_index(hi_s), e.beat_index(lo_s) + 1)
    return round(float(np.mean([s >= 0.3 for s in e.strength[i:j]] or [0.0])), 4)


def about(m: Moment, prep_bars: int = 4) -> dict[str, Any]:
    """What both songs do around the moment, measured from their inventories."""
    x, y = m.w.exit, m.w.entry
    cut = x.features["cut"]
    a_from = m.a0 - 4 * LEAD_BARS * m.beat_a
    b_from = max(m.b0 - 4 * prep_bars * m.beat_b, 0.0)
    before, after = m.a.level(x.bar - 4, x.bar), m.a.level(x.bar, x.bar + 4)
    hooks = m.a.hooks[max(x.bar - 8, 0) : x.bar]
    return {
        "a_sung": round(m.a.sung_s(a_from, m.a0) / max(m.a0 - a_from, 1e-6), 3),
        "a_lost_s": cut["lost_s"] if cut else None,
        "a_hook": round(float(hooks.max()), 3) if hooks.size else 0.0,
        "a_strong": _near_full(m.a, x.bar - 4, x.bar),
        "a_falls_db": round(before - after, 2) if None not in (before, after) else None,
        "b_pickup_s": y.features["pickup_s"],
        "b_riff": riff(m.b, b_from, m.b0),
        "b_pulse": pulse(m.b, b_from, m.b0),
        "b_hook": y.features["hook"],
        "b_strong": _near_full(m.b, y.bar, y.bar + 4),
    }


def situations(m: Moment, prep_bars: int = 4) -> list[str]:
    """The kinds of moment this is, the most specific first. Empty when none fits well."""
    f = about(m, prep_bars)
    out = []
    if f["b_pickup_s"] >= PICKUP_S:
        out.append("vocal_pickup")
    if f["a_sung"] >= 0.4 and f["b_riff"] >= RIFF:
        out.append("competing_hook")
    complete = f["a_lost_s"] is not None and f["a_lost_s"] <= 0.05
    falls = f["a_falls_db"] is not None and f["a_falls_db"] >= 1.0
    if f["a_strong"] and f["a_hook"] >= HOOK and complete and falls:
        out.append("post_chorus")
    if f["a_strong"] and f["b_strong"]:
        out.append("strong_to_strong")
    return out


# --------------------------------------------------------------------------- one change at a time


def _gains(p: MixPlan, deck: str) -> list[Primitive]:
    return [x for x in p.actions if x.deck == deck and x.kind == "gain"]


def _step(steps: tuple[str, ...], n: int, text: str) -> tuple[str, ...]:
    return (*steps[:n], text, *steps[n + 1 :])


def with_prep(p: MixPlan, middle: float, before: float) -> MixPlan:
    """The same bridge with B as a backing: silence at its launch, `middle` halfway to its
    pickup, `before` just ahead of it, and full level when the pickup starts."""
    old = _gains(p, "B")
    if p.technique != "bridge" or len(old) != 2:
        raise ValueError("only a bridge has a preparation to shape")
    start, lift0, full = p.launch_beat, old[1].start_beat, old[1].end_beat
    half = start + (full - start) / 2
    if not start < half < lift0:
        raise ValueError("the preparation is too short to shape")
    curve = [
        rule3._gain("B", start, half, 0.0, middle),
        rule3._gain("B", half, lift0, middle, before),
        rule3._gain("B", lift0, full, before, 1.0),
    ]
    rest = [x for x in p.actions if x not in old]
    return replace(p, actions=(*curve, *rest), steps=_step(p.steps, 0, f"{p.steps[0]}:backing"))


def with_release(m: Moment, p: MixPlan, bars: int) -> MixPlan | None:
    """The same bridge with another way out for A: a dry stop on the accent (0 bars), or its
    instrumental fading under B. B's part is `p`'s own, whatever it is."""
    prep = round(-p.launch_beat / 4)
    name = p.steps[1].split(":")[2]
    release = next(r for r in rule3.releases(m, bars) if r[0] == name)
    swap = p.low[0][1]
    made = rule3.bridge(m, prep, bars, swap, release)
    if made is None or made.launch_beat != p.launch_beat:
        return None
    a = [
        replace(x, params=x.params | {"curve": "equal_power"})
        if x.kind == "gain" and x.params["to"] == 0.0
        else x
        for x in made.actions
        if x.deck == "A"
    ]
    return replace(
        made,
        actions=(*[x for x in p.actions if x.deck == "B"], *a),
        steps=(p.steps[0], p.steps[1], made.steps[2]),
    )


def same_clock(*plans: MixPlan) -> list[MixPlan]:
    """The plans with B's way back to its own speed put after the latest stop of any of them, so
    that A's release can't move B."""
    ramp = max([0.0, *(p.stop_beat for p in plans), *(p.ramp_beat for p in plans)])
    tail = lambda spans: (*spans[:-1], (spans[-1][0], ramp + 16.0, spans[-1][2]))  # noqa: E731
    return [replace(p, ramp_beat=ramp, low=tail(p.low), lead=tail(p.lead)) for p in plans]


def keep_a(p: MixPlan, level: float) -> MixPlan:
    """A at `level` while it leads, in place of the dip that makes room for B."""
    out = []
    for x in p.actions:
        if x.deck == "A" and x.kind == "gain":
            to = {rule3.A_UNDER: level, 1.0: level}
            x = replace(
                x, params=x.params | {k: to.get(x.params[k], x.params[k]) for k in ("from", "to")}
            )
        out.append(x)
    flat = [
        x
        for x in out
        if not (x.deck == "A" and x.kind == "gain" and x.params["from"] == x.params["to"] == 1.0)
    ]
    return replace(p, actions=tuple(flat))


# --------------------------------------------------------------------------- what should be heard


def _event(name: str, t: Timeline, beat: float, deck: str, conf: float, how: str) -> dict[str, Any]:
    out = beat * t.plan.beat_a_s
    src = (t.a_map if deck == "A" else t.b_map).to_src(out)
    return {
        "event": name,
        "beat": round(beat, 3),
        "out_s": round(out, 4),
        "sample": int(round(out * SR)) - t.start,
        "deck": deck,
        "source_s": round(src, 4),
        "confidence": round(float(conf), 3),
        "from": how,
    }


def audible(m: Moment, t: Timeline) -> list[dict[str, Any]]:
    """The edges a listener should notice, where the plan puts them. `beat` counts from the
    reveal; a confidence of 0 means the edge is a guess."""
    p, e = t.plan, m.b.e
    a_off = min(p.lead[0][1], p.stop_beat)
    lines = [x for x in m.a.e.voice.lines if x.start < t.a_map.to_src(a_off * p.beat_a_s)]
    if lines:
        end = min((lines[-1].end - p.reveal_a.time_s) / p.beat_a_s, a_off)
        last = _event("a_last_word", t, end, "A", lines[-1].confidence, "vocal line")
    else:
        last = _event("a_last_word", t, a_off, "A", 0.0, "no line before the release")
    beats = np.arange(np.ceil(p.launch_beat), 0.0)
    level = envelope(p.actions, "B", "gain", beats)
    strong = [
        b
        for b, g in zip(beats, level, strict=True)
        if g >= 0.2 and e.strength[e.beat_index(t.b_map.to_src(b * p.beat_a_s))] >= 0.3
    ]
    echo = [x.end_beat for x in p.actions if x.kind == "echo"]
    low = p.low[1][0]
    out = [last]
    if strong:
        out.append(_event("b_backing", t, float(strong[0]), "B", 0.7, "attack and gain"))
    pickup = p.launch_beat if p.technique != "bridge" else -p.pickup_s / (p.rate * p.beat_a_s)
    out += [
        _event("b_pickup", t, pickup if p.pickup_s else 0.0, "B", 0.9, "vocal line or downbeat"),
        _event("low_transfer", t, low, "B", m.b.low_bars(p.reveal_b.bar, 1), "low end per bar"),
        _event("a_lead_off", t, a_off, "A", 0.9, "plan"),
        _event("a_dry_stop", t, p.stop_beat, "A", 1.0, "plan"),
        _event("a_last_sound", t, max([p.stop_beat, *echo]), "A", 1.0, "plan"),
        _event("b_established", t, 16.0, "B", persistence(m.b, p.reveal_b.bar), "bar levels"),
    ]
    return sorted(out, key=lambda x: x["beat"])


def persistence(side: Any, bar: int, bars: int = 8) -> float:
    """How much of the song's full level and low end is still there over the next phrase: an
    arrival that is gone after four bars scores low."""
    first, then = side.level(bar, bar + bars // 2), side.level(bar + bars // 2, bar + bars)
    if first is None or then is None:
        return 0.5
    level = min(first, then) - side.t.full
    low = 0.5 * (side.low_bars(bar, bars // 2) + side.low_bars(bar + bars // 2, bars // 2))
    return round(float(np.clip(1.0 + level / 9.0, 0.0, 1.0)) * (0.6 + 0.4 * low), 4)


def windows(m: Moment, t: Timeline) -> dict[str, tuple[float, float]]:
    """The parts of a transition a listener has to hear to judge them, in seconds from the
    reveal."""
    at = {x["event"]: x["beat"] for x in audible(m, t)}
    p = t.plan
    pick, off, gone = at["b_pickup"], at["a_lead_off"], at["a_last_sound"]
    beats = {
        "preparation": (min(p.launch_beat, pick), pick),
        "a_ending": (min(at["a_last_word"], off) - 8.0, off + 0.5),
        "b_pickup": (pick - 1.0, max(pick, 0.0) + 2.0),
        "transfer": (min(at["low_transfer"], 0.0) - 2.0, max(at["low_transfer"], 0.0) + 4.0),
        "a_tail": (min(off, 0.0), max(gone, 0.0) + 1.0),
        "b_landing": (0.0, 16.0),
    }
    return {
        k: (round(x * p.beat_a_s, 3), round(y * p.beat_a_s, 3))
        for k, (x, y) in beats.items()
        if y - x > 0.25
    }


# --------------------------------------------------------------------------- what is heard


def _mid_db(x: np.ndarray, hop: int) -> np.ndarray:
    """Level above the bass, per hop: what makes a deck noticeable under another."""
    from scipy.signal import butter, sosfiltfilt

    mono = np.asarray(x, dtype=np.float64).mean(axis=0)
    if mono.size < 4 * hop:
        return np.full(1, -120.0)
    y = sosfiltfilt(butter(2, 200.0, btype="highpass", fs=SR, output="sos"), mono)
    n = y.size // hop
    return 20 * np.log10(np.sqrt(np.mean(y[: n * hop].reshape(n, hop) ** 2, axis=1)) + 1e-7)


def heard(a_bus: np.ndarray, b_bus: np.ndarray, start_s: float, beat_s: float) -> dict[str, Any]:
    """Where each deck can really be noticed in a render: B's first sound that isn't buried, how
    far B sits under A while A leads, and A's last sound. Seconds from the reveal."""
    hop = max(int(round(beat_s * SR / 2)), 1)
    a, b = _mid_db(a_bus, hop), _mid_db(b_bus, hop)
    n = min(a.size, b.size)
    a, b, at = a[:n], b[:n], start_s + np.arange(n) * hop / SR
    b_on = (b > FLOOR_DB) & (b > a - 18.0)
    a_on = (a > FLOOR_DB) & (a > b - 24.0)
    runs = np.flatnonzero(b_on[:-1] & b_on[1:]) if n > 1 else np.zeros(0, int)
    under = (at < 0) & (b > FLOOR_DB) & (a > FLOOR_DB)
    gone = np.flatnonzero(a_on)
    return {
        "b_first_s": round(float(at[runs[0]]), 3) if runs.size else None,
        "b_under_a_db": round(float(np.median((b - a)[under])), 1) if under.any() else None,
        "a_last_s": round(float(at[gone[-1]] + hop / SR), 3) if gone.size else None,
    }


# --------------------------------------------------------------------------- one control, proved


def diff(p: MixPlan, q: MixPlan) -> dict[str, Any]:
    """Every action that only one of two plans has, and the clock they use."""
    show = lambda x: {  # noqa: E731
        "deck": x.deck,
        "kind": x.kind,
        "beats": [x.start_beat, x.end_beat],
        "params": x.params,
    }
    fields = ("launch_beat", "stop_beat", "ramp_beat", "beat_a_s", "beat_b_s", "b_gain_db")
    return {
        "only_first": [show(x) for x in p.actions if x not in q.actions],
        "only_second": [show(x) for x in q.actions if x not in p.actions],
        "plan": {
            k: [getattr(p, k), getattr(q, k)] for k in fields if getattr(p, k) != getattr(q, k)
        },
    }


def changed(p: MixPlan, q: MixPlan, deck: str) -> tuple[float, float] | None:
    """The first and last beat where a deck's level, bass or route differs by plan."""
    lo = min(p.launch_beat, q.launch_beat) - 8.0
    hi = max(p.stop_beat, q.stop_beat, p.ramp_beat, q.ramp_beat) + 8.0
    t = np.arange(lo, hi, 0.05)

    def state(x: MixPlan) -> np.ndarray:
        on = t < x.stop_beat if deck == "A" else t >= x.launch_beat
        gain = envelope(x.actions, deck, "gain", t) * on
        low = np.where(gain > 0.01, envelope(x.actions, deck, "eq", t), 0.0) / 80.0
        route = np.zeros(t.size)
        for r in sorted(
            (r for r in x.actions if r.deck == deck and r.kind == "route"),
            key=lambda r: r.start_beat,
        ):
            route = np.where(
                t >= r.start_beat, {"full": 1, "vocals": 2}.get(r.params["to"], 3), route
            )
        return np.stack([gain, low, route * (gain > 0.01)])

    off = np.flatnonzero(np.any(np.abs(state(p) - state(q)) > 0.03, axis=0))
    return (round(float(t[off[0]]), 2), round(float(t[off[-1]]), 2)) if off.size else None


def bus_gap_db(x: np.ndarray, x0: int, y: np.ndarray, y0: int) -> float:
    """How far two renders of one deck differ, against its own level, on the samples they share.
    `x0` and `y0` are their first samples, counted from the reveal."""
    lo, hi = max(x0, y0), min(x0 + x.shape[1], y0 + y.shape[1])
    if hi <= lo:
        return 0.0
    u, v = x[:, lo - x0 : hi - x0], y[:, lo - y0 : hi - y0]
    ref = float(np.sqrt(np.mean(np.square(u, dtype=np.float64)))) + 1e-9
    gap = float(np.sqrt(np.mean(np.square(u - v, dtype=np.float64))))
    return round(20 * float(np.log10(gap / ref + 1e-9)), 1)


def contrast(x: Any, y: Any, deck: str) -> dict[str, Any]:
    """Two renders that should differ in `deck` only: the proof, and how big the change is.
    `x` and `y` are `mixrender.MixRender`s."""
    other = "b_bus" if deck == "A" else "a_bus"
    mine = "a_bus" if deck == "A" else "b_bus"
    at = lambda r: r.timeline.start  # noqa: E731
    still = bus_gap_db(getattr(x, other), at(x), getattr(y, other), at(y))
    moved = bus_gap_db(getattr(x, mine), at(x), getattr(y, mine), at(y))
    clock = x.timeline.b_map == y.timeline.b_map
    return {
        "deck": deck,
        "other_deck_null_db": still,
        "changed_deck_db": moved,
        "same_clock": clock,
        "ok": bool(clock and still <= NULL_DB and moved > -30.0),
    }
