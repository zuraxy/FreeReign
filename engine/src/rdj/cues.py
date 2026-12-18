"""Cues and windows for `rule-3` (ENG-040/045): where a transition could leave A and enter B.

`planner._points` offers only stored phrase and section bars. Here every such bar also offers its
neighbours (±1 bar; ±2 where a vocal line ends or starts there), each judged by what leaving or
arriving there does to the singing, the structure, the low end and the payoff. The structural bar
stays recorded as the anchor, so a shifted cue can always be explained.

A window is one exit with one entry. All of them are scored with what both songs do around them,
then cut to a budget spread over different moments. The moments `rule-2` likes best are always
among them, so the experiment can't lose to the incumbent only by never looking there. Every cut
is counted in the log.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

import numpy as np

from rdj import events as ev_mod
from rdj import planner, rule2
from rdj.events import TrackEvents
from rdj.mixplan import Anchor
from rdj.planner import TrackView

WINDOW_BUDGET = 24
SPREAD = 2  # bars around a structural bar
LEAD_TIME_S = 5.0  # after the playhead: time to render and queue
INCUMBENTS = 3  # rule-2's favourite moments kept in every shortlist
VOICE_STEP_S = 0.05

# Hand-set priors about what goes wrong (E23 and the handbook), not learned taste. Unknown
# evidence costs a little instead of passing as clean.
COSTS = {
    "timing": 0.15,
    "quiet": 0.12,
    "a_lost": 0.30,  # per second of A's line cut off
    "b_lost": 0.35,  # per second of B's line missed
    "collide": 0.22,  # per second of two singers
    "dropout": 0.08,
    "low_hole": 0.025,  # per beat without a low end
    "low_gap": 0.008,  # per beat of a declared gap after the first bar of it
    "harmony": 0.30,
    "pulse": 0.25,
    "half_time": 0.10,
    "energy": 0.15,
    "unprimed": 0.15,  # the benchmark blend (07) prepares for 16 bars
    "long": 0.04,
    "effect": 0.02,
    "stem": 0.015,
    "unknown": 0.08,
    "vibe": 0.20,
    "payoff": 0.12,
    "hook": 0.06,
    "attack": 0.05,
}


@dataclass(frozen=True)
class Cue:
    bar: int
    anchor_bar: int  # the stored phrase or section bar it was proposed from
    kind: str  # that bar's kind
    anchor: Anchor
    cost: float
    features: dict[str, Any]

    @property
    def shifted(self) -> bool:
        return self.bar != self.anchor_bar


@dataclass(frozen=True)
class Window:
    exit: Cue
    entry: Cue
    value: float
    reserved: str = "score"  # why it was kept: incumbent | stored | neighbour | score


@dataclass(frozen=True)
class WindowSet:
    windows: list[Window]
    log: dict[str, Any]


class Side:
    """One track with the numbers the search asks for many times."""

    def __init__(self, v: TrackView, e: TrackEvents):
        self.v, self.e = v, e
        self.t = rule2._track(v)
        self.beats = np.asarray(e.beats, dtype=float)
        self.low = np.asarray(e.low_db, dtype=float)
        self.singing = np.zeros(int(e.duration_s / VOICE_STEP_S) + 2)
        for x in e.voice.lines:
            i, j = int(x.start / VOICE_STEP_S), int(math.ceil(x.end / VOICE_STEP_S))
            self.singing[i:j] = np.maximum(self.singing[i:j], x.confidence)
        self.hooks = hooks(v, e)
        self._grids: dict[tuple[int, int], ev_mod.Grid | None] = {}

    def grid(self, lo_bar: int, hi_bar: int) -> ev_mod.Grid | None:
        key = (max(lo_bar, 0), min(hi_bar, self.v.n_bars - 1))
        if key not in self._grids:
            d = self.v.downbeats
            self._grids[key] = self.e.grid(d[key[0]] - 0.2, d[key[1]] + 0.2)
        return self._grids[key]

    def sung(self, t: np.ndarray) -> np.ndarray:
        """How surely someone sings at each time (0 = no)."""
        i = np.clip((np.asarray(t) / VOICE_STEP_S).astype(int), 0, self.singing.size - 1)
        return self.singing[i]

    def sung_s(self, lo: float, hi: float) -> float:
        return float(np.sum(self.sung(np.arange(lo, hi, VOICE_STEP_S)))) * VOICE_STEP_S

    def beat_at(self, t: np.ndarray) -> np.ndarray:
        i = np.searchsorted(self.beats, np.asarray(t) + 0.02) - 1
        return np.clip(i, 0, self.beats.size - 1)

    def level(self, bar0: int, bar1: int) -> float | None:
        return rule2._mean(self.t.prefix, bar0, bar1)

    def low_bars(self, bar: int, bars: int) -> float:
        d = self.v.downbeats
        if not 0 <= bar < len(d):
            return 0.0
        i = self.e.beat_index(d[bar])
        return self.e.low_state(i, i + 4 * bars)


def _bar_row(chroma: np.ndarray, i: int) -> np.ndarray:
    seg = chroma[i : i + 4]
    if len(seg) < 4:
        seg = np.concatenate([seg, np.zeros((4 - len(seg), 12))])
    return seg.ravel()


def hooks(v: TrackView, e: TrackEvents, bars: int = 4) -> np.ndarray:
    """How much each bar looks like the start of something the song repeats: its next 4 bars of
    harmony recur at least 8 bars away, at a level near the song's full one. An estimate of
    salience from repetition, not a detected hook."""
    n = v.n_bars
    out = np.zeros(n)
    if n < 3 * bars or e.chroma.shape[0] < 4 * n - 4:
        return out
    rows = np.stack([_bar_row(e.chroma, e.beat_index(t)) for t in v.downbeats])
    rows = rows - rows.mean(axis=1, keepdims=True)
    norm = np.linalg.norm(rows, axis=1)
    if np.median(norm) < 1e-3:
        return out
    x = rows / np.maximum(norm, 1e-9)[:, None]
    s = x @ x.T
    m = n - bars
    runs = sum(s[q : q + m, q : q + m] for q in range(bars)) / bars
    full = rule2._track(v).full
    for k in range(m):
        far = np.abs(np.arange(m) - k) >= 8
        if not far.any():
            continue
        repeat = float(np.mean(np.sort(runs[k][far])[-3:]))
        loud = 1.0 + (float(np.mean(v.rms_db[k : k + bars])) - full) / 6.0
        out[k] = max(0.0, (repeat - 0.5) * 2.0) * float(np.clip(loud, 0.0, 1.0))
    return out


# --------------------------------------------------------------------------- cues


def _structural(v: TrackView) -> dict[int, str]:
    out = {b: "phrase" for b in v.phrase_starts}
    out |= {b: "section" for b in v.sections}
    if 0 in out:
        out[0] = "start"
    return {b: k for b, k in out.items() if 0 <= b < v.n_bars}


def _sung_bars(side: Side) -> set[int]:
    """Bars where a vocal line has just ended, or starts (or is picked up into)."""
    d = np.asarray(side.v.downbeats)
    out: set[int] = set()
    for x in side.e.voice.lines:
        out.add(int(np.searchsorted(d, x.end - 0.05)))
        out.add(int(np.searchsorted(d, x.start - 0.05)))
    return out


def cue_bars(side: Side, lo: int, hi: int, spread: int) -> dict[int, tuple[int, str]]:
    """{bar: (its structural bar, that bar's kind)} for structural bars and their neighbours."""
    rank = {"section": 0, "start": 0, "phrase": 1}
    sung = _sung_bars(side)
    best: dict[int, tuple[int, int, int, str]] = {}
    for s, kind in sorted(_structural(side.v).items()):
        for d in range(-spread, spread + 1):
            b = s + d
            if not (lo <= b <= hi and 0 <= b < side.v.n_bars):
                continue
            if abs(d) >= 2 and b not in sung:
                continue
            key = (abs(d), rank[kind], s, kind)
            if b not in best or key < best[b]:
                best[b] = key
    return {b: (k[2], k[3]) for b, k in sorted(best.items())}


def anchor(side: Side, bar: int, kind: str) -> Anchor:
    """The downbeat where it is heard: on the local grid, which sits on the attacks."""
    t = side.v.downbeats[bar]
    g = side.grid(bar - 8, bar + 8)
    heard = t
    if g is not None and g.steady and abs(g.near(t) - t) <= 0.06:
        heard = g.near(t)
    return Anchor(bar, round(max(heard, 0.0), 5), round(t, 5), kind)


def structure_cost(c: Cue) -> float:
    return _structure(c.bar, c.anchor_bar, c.kind)


def _structure(bar: int, anchor_bar: int, kind: str) -> float:
    return {"section": 0.0, "start": 0.02, "phrase": 0.04}[kind] + 0.04 * abs(bar - anchor_bar)


def exit_cue(side: Side, bar: int, anchor_bar: int, kind: str) -> Cue:
    a = anchor(side, bar, kind if bar == anchor_bar else "downbeat")
    cut = side.e.voice.cut_at(a.time_s)
    lost = 0.0
    if cut and cut["lost_s"] > 0:
        # a line that has only just begun can be dropped whole, before its pickup
        fresh = cut["sung_s"] <= 240.0 / side.v.bpm
        lost = min(cut["lost_s"], 1.5) * cut["confidence"] * (0.3 if fresh else 1.0)
    level = side.level(bar - 4, bar)
    quiet = level is not None and level - side.t.full < rule2.QUIET_DB
    cost = (
        _structure(bar, anchor_bar, kind)
        + COSTS["a_lost"] * lost
        + COSTS["quiet"] * quiet
        + COSTS["unknown"] * (cut is None)
    )
    return Cue(bar, anchor_bar, kind, a, round(cost, 4), {"cut": cut, "quiet": quiet})


def entry_cue(side: Side, bar: int, anchor_bar: int, kind: str) -> Cue:
    voice = side.e.voice
    a = anchor(side, bar, kind if bar == anchor_bar else "downbeat")
    bar_s = 240.0 / side.v.bpm
    cut = voice.cut_at(a.time_s)
    pickup = voice.pickup(a.time_s, bar_s)
    missed = 0.0
    if cut and cut["lost_s"] > 0 and pickup is None:
        missed = min(cut["sung_s"], 1.5) * cut["confidence"]
    before, after = side.level(bar - 4, bar), side.level(bar, bar + 4)
    rise = after - before if before is not None and after is not None else 0.0
    quiet = after is not None and after - side.t.full < rule2.QUIET_DB
    low = side.low_bars(bar, 2)
    first = voice.next_line(a.time_s - 0.1, 0.3)
    attack = pickup is not None or (first is not None and first.start - a.time_s <= bar_s / 4)
    hook = float(side.hooks[bar]) if bar < side.hooks.size else 0.0
    payoff = float(np.clip(rise / 6.0, 0.0, 1.0)) * (0.5 + 0.5 * low)
    cost = (
        _structure(bar, anchor_bar, kind)
        + COSTS["b_lost"] * missed
        + COSTS["quiet"] * quiet
        + COSTS["unknown"] * (cut is None)
        - COSTS["payoff"] * payoff
        - COSTS["hook"] * hook
        - COSTS["attack"] * attack
    )
    features = {
        "cut": cut,
        "pickup_s": round(a.time_s - pickup.start, 4) if pickup else 0.0,
        "rise_db": round(rise, 2),
        "payoff": round(payoff, 3),
        "hook": round(hook, 3),
        "attack": attack,
        "low": low,
        "quiet": quiet,
    }
    return Cue(bar, anchor_bar, kind, a, round(cost, 4), features)


# --------------------------------------------------------------------------- windows


def _pair_value(a: Side, b: Side, x: Cue, y: Cue, direction: str) -> float:
    la, lb = a.level(x.bar - 4, x.bar), b.level(y.bar, y.bar + 4)
    delta = lb - la if la is not None and lb is not None else 0.0
    timing = rule2._timing(x.bar / a.v.n_bars, y.anchor.time_s)
    ia, ib = a.e.beat_index(x.anchor.time_s), b.e.beat_index(y.anchor.time_s)
    fit, conf = ev_mod.harmony(a.e.chroma[max(ia - 8, 0) : ia], b.e.chroma[ib : ib + 8])
    hole = max(0.0, a.low_bars(x.bar - 2, 2) - y.features["low"])
    return round(
        1.0
        - x.cost
        - y.cost
        - COSTS["energy"] * (1.0 - rule2._energy(delta, direction))
        - COSTS["timing"] * (1.0 - timing)
        - 0.5 * COSTS["harmony"] * max(0.0, 1.0 - 2.0 * fit) * conf
        - 0.10 * hole,
        5,
    )


def incumbents(va: TrackView, vb: TrackView, direction: str) -> list[tuple[int, int]]:
    """The moments rule-2 likes best, as (exit, entry) bars where B takes over: for a blend,
    halfway, where its bass swap is."""
    out: list[tuple[int, int]] = []
    for c in rule2.candidates(va, vb, direction)[:60]:
        half = c.bars // 2
        pair = (c.ex.bar - half, c.en.bar + half)
        if pair not in out:
            out.append(pair)
        if len(out) == INCUMBENTS:
            break
    return out


def find(
    a: Side,
    b: Side,
    direction: str = "hold",
    playhead_s: float = 0.0,
    budget: int | None = WINDOW_BUDGET,
    spread: int = SPREAD,
    shortlist: Callable[..., list[Window]] | None = None,
) -> WindowSet:
    """Exit and entry moments worth building on, best first, at most `budget` (None = all).
    `shortlist(pool, budget, musts, a, b)` replaces `rule-3`'s own way of keeping to it."""
    va, vb = a.v, b.v
    x_hi = va.n_bars - planner.EXIT_MIN_BARS_LEFT
    y_hi = min(int(planner.ENTRY_UNTIL * vb.n_bars), vb.n_bars - planner.ENTRY_MIN_BARS_LEFT)
    xs = cue_bars(a, math.ceil(planner.EXIT_FROM * va.n_bars), x_hi, spread)
    ys = cue_bars(b, 0, y_hi, spread)
    exits = [exit_cue(a, n, *k) for n, k in xs.items()]
    entries = [entry_cue(b, n, *k) for n, k in ys.items()]
    ahead = [x for x in exits if playhead_s <= 0 or x.anchor.time_s >= playhead_s + LEAD_TIME_S]
    log: dict[str, Any] = {
        "exits": len(exits),
        "entries": len(entries),
        "stored_pairs": len(planner.exit_points(va)) * len(planner.entry_points(vb)),
        "generated": len(exits) * len(entries),
        "passed_by_playhead": len(exits) - len(ahead),
    }
    pool = [Window(x, y, _pair_value(a, b, x, y, direction)) for x in ahead for y in entries]
    pool.sort(key=lambda w: (-w.value, w.exit.bar, w.entry.bar))
    if budget is None:
        kept = pool
    elif shortlist is None:
        kept = _shortlist(pool, budget, incumbents(va, vb, direction))
    else:
        kept = shortlist(pool, budget, incumbents(va, vb, direction), a, b)
    log |= {
        "ahead": len(pool),
        "kept": len(kept),
        "kept_shifted": sum(w.exit.shifted or w.entry.shifted for w in kept),
    }
    return WindowSet(kept, log)


def _shortlist(pool: list[Window], budget: int, musts: list[tuple[int, int]]) -> list[Window]:
    """The budget's worth of windows, spread over different moments: rule-2's favourites, then
    the best stored bars, the best neighbours, then whatever scores highest. No bar may take more
    than a few places, so one good cue can't hide all others."""
    by = {(w.exit.bar, w.entry.bar): w for w in pool}
    kept: dict[tuple[int, int], Window] = {}
    uses_x: Counter[int] = Counter()
    uses_y: Counter[int] = Counter()

    def add(w: Window, why: str, cap: int) -> bool:
        x, y = key = (w.exit.bar, w.entry.bar)
        if key in kept or len(kept) >= budget or uses_x[x] >= cap or uses_y[y] >= cap:
            return False
        kept[key] = replace(w, reserved=why)
        uses_x[x] += 1
        uses_y[y] += 1
        return True

    for key in musts:
        if key in by:
            add(by[key], "incumbent", budget)
    cap = max(2, budget // 6)
    stored = [w for w in pool if not (w.exit.shifted or w.entry.shifted)]
    moved = [w for w in pool if w.exit.shifted or w.entry.shifted]
    for group, why in ((stored, "stored"), (moved, "neighbour")):
        left = budget // 3
        for w in group:
            if left == 0:
                break
            left -= add(w, why, cap)
    for limit in (cap, 2 * cap, budget):
        for w in pool:
            add(w, "score", limit)
    return sorted(kept.values(), key=lambda w: (-w.value, w.exit.bar, w.entry.bar))


def windows(va: TrackView, ea: TrackEvents, vb: TrackView, eb: TrackEvents, **kw: Any) -> WindowSet:
    reason = planner.block_reason(va.labels, vb.labels)
    if reason:
        raise planner.RouteBlocked(reason)
    return find(Side(va, ea), Side(vb, eb), **kw)
