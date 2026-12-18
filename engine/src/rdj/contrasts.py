"""Controlled contrasts for listening tests (ENG-042): small, declared changes to one transition.

A recipe starts from an archived plan's own moment and changes one thing: where the bass changes
hands, how long B's rhythm plays first, whether a pickup is whole. Recipes live in JSON
(`review_sets/*.json`) and name a file of a listening set, so nothing here knows any song.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import numpy as np

from rdj import rule2, rule3
from rdj.buses import Buses
from rdj.cues import Cue, Side, Window, entry_cue, exit_cue
from rdj.mixplan import MixPlan
from rdj.plan import Plan

VERSION = "contrast-1"


class BadRecipe(ValueError):
    """The recipe can't be built on this pair; the arm is shown as unavailable."""


def moment_of(p: Plan | MixPlan) -> tuple[int, int]:
    """(A's bar, B's bar) at beat 0, where A has handed over."""
    if isinstance(p, MixPlan):
        return p.reveal_a.bar, p.reveal_b.bar
    return p.exit.bar, p.entry.bar + _overlap_bars(p)


def _overlap_bars(p: Plan) -> int:
    start = next(x for x in p.primitives if x.deck == "B" and x.kind == "start")
    return int(round(-start.start_beat / 4))


def _cue(make, side: Side, bar: int) -> Cue:
    v = side.v
    near = {b: "phrase" for b in v.phrase_starts} | {b: "section" for b in v.sections}
    if not 0 <= bar < v.n_bars or not near:
        raise BadRecipe(f"there is no bar {bar}")
    at = min(near, key=lambda b: (abs(b - bar), b))
    return make(side, bar, at, near[at])


def low_swap(p: Plan, at: float | str, a: Side, b: Side) -> Plan:
    """A schema 1 blend with its bass exchange moved, everything else as it was."""
    eqs = [x for x in p.primitives if x.kind == "eq"]
    bars = _overlap_bars(p)
    if len(eqs) != 2 or bars < 1:
        raise BadRecipe("this plan has no bass exchange to move")
    if at == "event":
        at = best_swap(a, b, p.exit.bar, p.entry.bar + bars, bars)
    if not -4 * bars <= at <= 0:
        raise BadRecipe(f"the overlap has no beat {at:g}")
    prims = tuple(
        replace(x, start_beat=float(at), end_beat=float(at) + (x.end_beat - x.start_beat))
        if x.kind == "eq"
        else x
        for x in p.primitives
    )
    if prims == p.primitives:
        raise BadRecipe("the bass already changes hands there")
    return replace(p, planner_version=VERSION, primitives=prims)


def best_swap(a: Side, b: Side, x: int, y: int, bars: int) -> float:
    """The bar of the overlap where handing over the bass leaves the fewest bars without any,
    the latest one when several do."""
    has_a = np.array([a.low_bars(x - bars + k, 1) for k in range(bars)])
    has_b = np.array([b.low_bars(y - bars + k, 1) for k in range(bars)])
    kept = [has_a[:k].sum() + has_b[k:].sum() for k in range(bars + 1)]
    best = max(kept)
    return -4.0 * (bars - max(k for k, v in enumerate(kept) if v >= best - 0.5))


def build(recipe: dict[str, Any], a: Buses, b: Buses, archived: Plan | MixPlan) -> Plan | MixPlan:
    sa, sb = Side(a.view, a.events), Side(b.view, b.events)
    if recipe.get("archived"):
        if "low_swap" in recipe:
            if not isinstance(archived, Plan):
                raise BadRecipe("only schema 1 blends can have their bass exchange moved")
            return low_swap(archived, recipe["low_swap"], sa, sb)
        return archived
    x, y = moment_of(archived)
    w = Window(
        _cue(exit_cue, sa, x + recipe.get("exit_off", 0)),
        _cue(entry_cue, sb, y + recipe.get("entry_off", 0)),
        0.0,
        "contrast",
    )
    ok = recipe.get("stems", True)
    stems = {k: ok and d.stem_check["usable"] for k, d in (("A", a), ("B", b))}
    if "cut" in recipe:
        r = recipe["cut"]
        if r.get("plain"):  # exactly at the bar: the cue is what is being compared
            w = replace(w, entry=replace(w.entry, features=w.entry.features | {"pickup_s": 0.0}))
        m = rule3.moment(sa, sb, w, stems)
        p = rule3.cut(m, bool(r.get("echo")), int(r.get("build", 0)))
    elif "bridge" in recipe:
        r = recipe["bridge"]
        m = rule3.moment(sa, sb, w, stems)
        if not m.can_match:
            raise BadRecipe("the two beats can't run together here")
        prep = r["prep"]
        if prep == "archived":
            prep = _overlap_bars(archived) if isinstance(archived, Plan) else 4
        resolve = int(r.get("resolve", 0))
        release = rule3.releases(m, resolve)[0]
        p = rule3.bridge(m, int(prep), resolve, float(r.get("swap", 0)), release)
    else:
        raise BadRecipe("a recipe is archived, cut or bridge")
    if p is None:
        raise BadRecipe("there isn't enough regular music around this moment")
    p = replace(p, planner_version=VERSION)
    return rule3.finish(m, p, rule2._vibe(a.view, b.view))
