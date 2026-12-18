"""Planner `rule-4` (experimental, ENG-057/058/061): `rule-3`'s clock and checks, other choices.

Listeners said of `rule-3` that B steals the spotlight, that A leaves badly, and that songs arrive
at a weak place (E29, E31). Three things differ here:

- **Moments.** The shortlist keeps places for a finished phrase, the way into B's hook, a strong
  passage into a strong passage, and something different, next to `rule-2`'s own favourites. What
  was dropped is counted by reason.
- **Handover.** B is a backing while A leads, and A leaves dry or over one or two bars
  (`musical_handover`). Echoes are quieter and shorter.
- **Order.** Six musical scores between 0 and 1 are added to `rule-3`'s predicted costs. Evidence
  that is missing pulls a score to 0.5, never to clean.

The weights and levels are settings to test, not learned taste. `rule-3` is not changed by
anything here, and nothing falls back to an older planner: no plan means continue A.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import replace
from typing import Any

import numpy as np

from rdj import cues, planner, rule2, rule3
from rdj import musical_handover as hand
from rdj.cues import SPREAD, WINDOW_BUDGET, Cue, Side, Window
from rdj.events import TrackEvents
from rdj.mixplan import IllegalPlan, MixPlan
from rdj.planner import TrackView
from rdj.rule3 import Moment, Planned

VERSION = "rule-4"
PREP_BARS = (2, 4, 8)
WEIGHTS = {
    "completion": 0.22,
    "arrival": 0.22,
    "trajectory": 0.14,
    "foreground": 0.17,
    "groove": 0.15,
    "low_end": 0.10,
}
MUSICAL = 0.6  # how much the six scores count next to the predicted costs
RESERVED = {"incumbent": 3, "phrase": 7, "hook": 6, "strong": 4, "contrast": 4}


def shrink(x: float, confidence: float) -> float:
    """A score pulled towards 0.5 as its evidence gets weaker."""
    return 0.5 + (float(np.clip(x, 0.0, 1.0)) - 0.5) * float(np.clip(confidence, 0.0, 1.0))


# --------------------------------------------------------------------------- scores


def completion(c: Cue) -> tuple[float, float]:
    """(Does A get to finish?, how sure)."""
    cut = c.features["cut"]
    grid = {"section": 1.0, "start": 0.8, "phrase": 0.8}[c.kind] - 0.2 * abs(c.bar - c.anchor_bar)
    if cut is None:
        return max(grid, 0.0), 0.3
    whole = 1.0 - min(cut["lost_s"], 1.0) if cut["lost_s"] > 0.05 else 1.0
    return 0.7 * whole + 0.3 * max(grid, 0.0), max(cut["confidence"], 0.5)


def arrival(side: Side, c: Cue) -> tuple[float, float]:
    """(Does B arrive somewhere that matters and stays?, how sure)."""
    f = c.features
    lasts = hand.persistence(side, c.bar)
    lands = 0.5 * f["hook"] + 0.25 * bool(f["attack"]) + 0.25 * f["payoff"]
    missed = f["cut"] is not None and f["cut"]["lost_s"] > 0.05 and not f["pickup_s"]
    return 0.6 * lasts + 0.4 * lands - 0.3 * missed, 0.9 if f["cut"] is not None else 0.6


def scores(m: Moment, p: MixPlan, direction: str) -> dict[str, float]:
    """The six musical scores of a finished plan."""
    f = p.features
    voices = 0.9 if f["voice_known"] else 0.3
    riff = 0.0
    if p.technique == "bridge":
        riff = hand.riff(m.b, m.b_src(p.launch_beat, True), m.b0)
    sung = min(m.a.sung_s(m.a_src(min(p.launch_beat, -4.0)), m.a0) / (4 * m.beat_a), 1.0)
    level = float(max((x.params["to"] for x in hand._gains(p, "B")[:1]), default=0.0))
    clash = f["collide_s"] / 2.0 + riff * sung * level
    off_beat = p.components["pulse"] / cues.COSTS["pulse"]
    return {
        "completion": shrink(*completion(m.w.exit)),
        "arrival": shrink(*arrival(m.b, m.w.entry)),
        "trajectory": shrink(rule2._energy(f["energy_delta_db"], direction), 0.9),
        "foreground": shrink(1.0 - clash, voices),
        "groove": shrink(1.0 - off_beat, 0.9),
        "low_end": shrink(1.0 - f["low_hole_beats"] / 8.0, 0.9),
    }


def _rank(m: Moment, p: MixPlan, direction: str) -> MixPlan:
    s = scores(m, p, direction)
    total = sum(WEIGHTS[k] * v for k, v in s.items())
    even = sum(s.values()) / len(s)  # the same scores without the hand-set weights
    more = {f"music_{k}": round(v, 4) for k, v in s.items()}
    more |= {"music": round(total, 4), "music_even": round(even, 4)}
    return replace(p, features=p.features | more, score=round(p.score + MUSICAL * (total - 0.5), 4))


# --------------------------------------------------------------------------- moments


class Shortlist:
    """Keeps places for different kinds of moment, then fills up by score. `log` says what was
    kept for what, and why the rest wasn't."""

    def __init__(self) -> None:
        self.log: dict[str, Any] = {}

    def __call__(
        self, pool: list[Window], budget: int, musts: list[tuple[int, int]], a: Side, b: Side
    ) -> list[Window]:
        exits = {w.exit.bar: w.exit for w in pool}
        entries = {w.entry.bar: w.entry for w in pool}
        done = {x: shrink(*completion(c)) for x, c in exits.items()}
        land = {y: shrink(*arrival(b, c)) for y, c in entries.items()}
        loud_a = {x: hand._near_full(a, x - 4, x) for x in exits}
        loud_b = {y: hand._near_full(b, y, y + 8) for y in entries}
        value = lambda w: w.value + 0.3 * (done[w.exit.bar] + land[w.entry.bar] - 1.0)  # noqa: E731
        order = sorted(pool, key=lambda w: (-value(w), w.exit.bar, w.entry.bar))
        kinds = {
            "incumbent": lambda w: (w.exit.bar, w.entry.bar) in musts,
            "phrase": lambda w: done[w.exit.bar] >= 0.75,
            "hook": lambda w: w.entry.features["hook"] >= 0.35 and land[w.entry.bar] >= 0.6,
            "strong": lambda w: loud_a[w.exit.bar] and loud_b[w.entry.bar],
            "contrast": lambda w: abs(w.entry.features["rise_db"]) >= 3.0,
        }
        kept: dict[tuple[int, int], Window] = {}
        per_x: Counter[int] = Counter()
        per_y: Counter[int] = Counter()
        cap = max(2, budget // 6)

        def add(w: Window, why: str, limit: int) -> bool:
            x, y = key = (w.exit.bar, w.entry.bar)
            if key in kept or len(kept) >= budget or per_x[x] >= limit or per_y[y] >= limit:
                return False
            kept[key] = replace(w, reserved=why)
            per_x[x] += 1
            per_y[y] += 1
            return True

        for name, fits in kinds.items():
            left = max(1, round(RESERVED[name] * budget / WINDOW_BUDGET))
            for w in order:
                if left == 0:
                    break
                if fits(w):
                    left -= add(w, name, budget if name == "incumbent" else cap)
        for limit in (cap, 2 * cap, budget):
            for w in order:
                add(w, "score", limit)
        dropped: Counter[str] = Counter()
        for w in pool:
            if (w.exit.bar, w.entry.bar) not in kept:
                full = per_x[w.exit.bar] >= cap or per_y[w.entry.bar] >= cap
                dropped["its_bar_has_enough" if full else "lower_score"] += 1
        self.log = {
            "reserved": dict(Counter(w.reserved for w in kept.values())),
            "not_kept": dict(dropped),
        }
        return sorted(kept.values(), key=lambda w: (-value(w), w.exit.bar, w.entry.bar))


# --------------------------------------------------------------------------- handovers


def _quiet_echo(p: MixPlan, policy: hand.Policy) -> MixPlan:
    """The same cut with a shorter, quieter echo."""
    end = p.stop_beat + policy.echo_tail_beats
    acts = []
    for x in p.actions:
        if x.kind == "echo":
            x = replace(x, end_beat=end, params=dict(policy.echo))
        elif x.kind == "filter" and x.end_beat > end:
            x = replace(x, end_beat=end)
        acts.append(x)
    return replace(p, actions=tuple(acts))


def _sequences(m: Moment, policy: hand.Policy) -> list[MixPlan]:
    cuts = [rule3.cut(m, False), rule3.cut(m, True)]
    cuts += [rule3.cut(m, True, build) for build in rule3.BUILD_BARS]
    out = [_quiet_echo(p, policy) for p in cuts if p is not None]
    if m.can_match:
        kind = (hand.situations(m) or ["vocal_pickup"])[0]
        for prep in PREP_BARS:
            for bars in sorted({0, policy.release[kind]}):
                for swap in rule3._swaps(m, prep, bars):
                    for release in rule3.releases(m, bars):
                        p = rule3.bridge(m, prep, bars, swap, release)
                        if p is None:
                            continue
                        try:
                            p = hand.with_prep(p, policy.middle[kind], policy.before_pickup)
                        except ValueError:
                            continue  # its pickup takes up the whole preparation
                        out.append(hand.keep_a(p, policy.a_level))
    return [replace(p, planner_version=VERSION) for p in out]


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
    policy: hand.Policy = hand.DEFAULT,
) -> Planned:
    """Every legal handover on the shortlisted moments, best first. An empty list comes with a
    reason: the caller keeps playing A."""
    if direction not in ("hold", "up", "down"):
        raise ValueError("direction must be hold, up or down")
    blocked = planner.block_reason(va.labels, vb.labels)
    if blocked:
        raise planner.RouteBlocked(blocked)
    a, b = Side(va, ea), Side(vb, eb)
    keep = Shortlist()
    found = cues.find(a, b, direction, playhead_s, budget, spread, shortlist=keep)
    log: dict[str, Any] = {
        "policy": {"name": policy.name, "digest": policy.digest},
        "windows": found.log,
        "sequences": 0,
        "legal": 0,
        "refused": {},
    } | keep.log
    if not found.windows:
        if found.log["passed_by_playhead"] and found.log["entries"]:
            return Planned([], log, "the playhead is past every exit")
        return Planned([], log, "no exit or entry leaves enough music on both sides")
    vibe = rule2._vibe(va, vb)
    refused: Counter[str] = Counter()
    plans: dict[str, MixPlan] = {}
    for w in found.windows:
        m = rule3.moment(a, b, w, stems)
        for p in _sequences(m, policy):
            log["sequences"] += 1
            first = min([p.launch_beat, p.stop_beat, *(x.start_beat for x in p.actions)])
            if playhead_s > 0 and m.a_src(first) < playhead_s + cues.LEAD_TIME_S:
                refused["past_playhead"] += 1
                continue
            try:
                done = _rank(m, rule3.finish(m, p, vibe, direction), direction)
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


# --------------------------------------------------------------------------- what to render


def handover_kind(p: MixPlan) -> tuple[Any, ...]:
    """What a listener would call another way of handing over: the technique, its length, and
    whether A stops or fades."""
    length = 0 if p.technique != "bridge" else 1 if p.launch_beat >= -12 else 2
    return p.technique, length, p.stop_beat > 0.5, any(x.kind == "echo" for x in p.actions)


def _far(p: MixPlan, q: MixPlan) -> bool:
    return abs(p.reveal_a.bar - q.reveal_a.bar) > 2 or abs(p.reveal_b.bar - q.reveal_b.bar) > 2


def _other(p: MixPlan, q: MixPlan) -> bool:
    here = (p.reveal_a.bar, p.reveal_b.bar) == (q.reveal_a.bar, q.reveal_b.bar)
    return here and handover_kind(p) != handover_kind(q)


def finalists(plans: list[MixPlan], n: int) -> list[MixPlan]:
    """The plans worth rendering: the best; the best that leaves or arrives somewhere else; the
    best other handover at the first one's moment; then whatever else differs from all of them."""
    out = list(plans[: min(n, 1)])
    for test in (_far, _other):
        if out and len(out) < n:
            out += [p for p in plans if test(p, out[0])][:1]
    for p in plans:
        if len(out) >= n:
            break
        if all(_far(p, q) or _other(p, q) for q in out):
            out.append(p)
    return out


__all__ = ["VERSION", "WEIGHTS", "Shortlist", "finalists", "handover_kind", "plan", "scores"]
