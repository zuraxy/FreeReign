"""Which song comes next (experimental, ENG-059): destinations first, transitions second.

`planner.next_tracks` ranks songs by their best old plan, so an easy cut into the wrong song wins.
Here the two questions are asked apart:

1. `allowed`: one pool for every selector, with the reason why each other song is out.
2. `retrieve`: some 40 different candidates from light analysis, with a lane for the old
   planner's own list, to see what either one misses.
3. `fit`: how well B's next phrase follows this A, in the direction that was asked for. Nothing
   is rendered.
4. `decide`: the first three are planned and rendered one after another. **Execution** is the
   best verified handover. Both scores count half. No safe handover means that song is out.

Waiting for A's next phrase is a choice too, once per decision. The weights and limits are set by
hand: a start to test, not learned taste. A score here is never a listener's answer.
"""

from __future__ import annotations

import math
import time
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from rdj import planner, rule2
from rdj.planner import TrackView

VERSION = "song-1"
CANDIDATES = 40
LEGACY = 10  # of those, for the old planner's own favourites
ROLES = 12  # compared phrase by phrase
FINALISTS = 3  # planned and rendered
PER_ARTIST = 4
REDUNDANT = 0.15  # what a song loses for being just like one that is already a candidate
MIN_BARS = 24
END_BARS = 24  # fewer bars of A than this: the last chance to leave well
WAIT_BELOW = 0.5  # a best option this weak is worth one wait
MIN_WAIT_BARS = 4
FULL_VERIFIED = 1.3  # the most a verified rule-4 plan can come to, about
TIE = 0.02
LIKENESS = {  # for retrieval
    "tempo": 0.24,
    "style": 0.20,
    "mood": 0.16,
    "energy": 0.12,
    "color": 0.10,
    "voice": 0.08,
    "era": 0.10,
}
PHRASE = {"trajectory": 0.4, "stays": 0.4, "low_end": 0.2}
SONG_SHARE = 0.5  # of fit: the two songs; the rest is the best phrase


@dataclass(frozen=True)
class Song:
    view: TrackView
    family: str
    year: int | None = None
    moods: dict[str, float] = field(default_factory=dict)
    artist: str = ""

    @property
    def id(self) -> str:
        return self.view.track_id


def _clip(x: float) -> float:
    return float(np.clip(x, 0.0, 1.0))


def _median(x: list[float] | None) -> float | None:
    return float(np.median(x)) if x else None


def _sung(v: TrackView) -> float | None:
    """The share of bars in which the voice carries the song."""
    if not v.vocals_db or not v.instrumental_db:
        return None
    return float(np.mean(np.array(v.vocals_db) > np.array(v.instrumental_db) - 9.0))


def _color(v: TrackView) -> float | None:
    """How much of the sound is low end: the closest thing to production that is measured."""
    low, level = _median(v.low_db), _median(v.rms_db)
    return None if low is None or level is None else low - level


# --------------------------------------------------------------------------- the pool


def allowed(
    a: Song, pool: Iterable[Song], played: Iterable[str] = ()
) -> tuple[list[Song], dict[str, int]]:
    """The songs every selector may choose from, and how many are out for what."""
    heard = set(played)
    left, out = [], Counter()
    for b in sorted(pool, key=lambda s: s.id):
        if b.family == a.family:
            out["same_song"] += 1
        elif planner.block_reason(a.view.labels, b.view.labels):
            out["blocked_route"] += 1
        elif b.family in heard:
            out["already_played"] += 1
        elif b.view.n_bars < MIN_BARS:
            out["too_short"] += 1
        else:
            left.append(b)
    return left, dict(sorted(out.items()))


# --------------------------------------------------------------------------- how songs fit


def likeness(a: Song, b: Song, direction: str) -> tuple[dict[str, float], list[str]]:
    """(How close two songs are in seven ways, 0 to 1; what isn't known, which counts as 0.5)."""
    both = a.moods.keys() & b.moods.keys()
    ca, cb, sa, sb = _color(a.view), _color(b.view), _sung(a.view), _sung(b.view)
    la, lb = _median(a.view.rms_db), _median(b.view.rms_db)
    parts = {
        "tempo": 1.0 - abs(planner.tempo_gap(a.view.bpm, b.view.bpm)[0]) / 12.0,
        "style": rule2._vibe(a.view, b.view) if a.view.style and b.view.style else None,
        "mood": 1.0 - math.sqrt(sum((a.moods[k] - b.moods[k]) ** 2 for k in both) / len(both)) / 0.3
        if both
        else None,
        "energy": None if la is None or lb is None else rule2._energy(lb - la, direction),
        "color": None if ca is None or cb is None else 1.0 - abs(ca - cb) / 9.0,
        "voice": None if sa is None or sb is None else 1.0 - abs(sa - sb),
        "era": 1.0 - abs(a.year - b.year) / 15.0 if a.year and b.year else None,
    }
    missing = sorted(k for k, v in parts.items() if v is None)
    return {k: 0.5 if v is None else round(_clip(v), 4) for k, v in parts.items()}, missing


def _song_score(a: Song, b: Song, direction: str) -> float:
    parts, _ = likeness(a, b, direction)
    return sum(LIKENESS[k] * v for k, v in parts.items())


def retrieve(
    a: Song, pool: list[Song], direction: str, k: int = CANDIDATES, legacy: Iterable[str] = ()
) -> list[dict[str, Any]]:
    """Up to `k` candidates: the old planner's first ones, then songs that fit and differ from
    each other."""
    by_id = {s.id: s for s in pool}
    score = {t: _song_score(a, s, direction) for t, s in by_id.items()}
    out: list[dict[str, Any]] = []
    artists: Counter[str] = Counter()

    def add(t: str, lane: str) -> None:
        out.append({"b": t, "lane": lane, "likeness": round(score[t], 4)})
        artists[by_id[t].artist] += 1

    for t in [t for t in legacy if t in by_id][: min(LEGACY, max(k // 4, 1))]:
        add(t, "legacy")
    near = dict.fromkeys(by_id, 0.0)  # how much each song is like a chosen one
    last = [r["b"] for r in out]
    left = sorted(set(by_id) - set(last))
    while left and len(out) < k:
        for t in left:
            for c in last:
                x, y = by_id[t].view, by_id[c].view
                same = rule2._vibe(x, y) if x.style and y.style else 0.0
                near[t] = max(near[t], same)
        best = max(
            (t for t in left if artists[by_id[t].artist] < PER_ARTIST),
            key=lambda t: (score[t] - REDUNDANT * near[t], t),
            default=None,
        )
        if best is None:
            break
        add(best, "fit")
        left.remove(best)
        last = [best]
    return out


# --------------------------------------------------------------------------- how phrases fit


def _level(x: list[float] | None, lo: int, hi: int) -> float | None:
    part = (x or [])[max(lo, 0) : hi]
    return float(np.mean(part)) if part else None


def _starts(v: TrackView, lo: int, hi: int) -> list[int]:
    return sorted({b for b in (*v.sections, *v.phrase_starts) if lo <= b <= hi and b < v.n_bars})


def _bar_at(v: TrackView, at_s: float) -> int:
    return int(np.searchsorted(v.downbeats, at_s - 1e-6))


def phrase(a: TrackView, x: int, b: TrackView, y: int, direction: str) -> dict[str, float]:
    """How B from bar `y` follows A up to bar `x`."""
    full = float(np.percentile(b.rms_db, rule2.FULL_PCT))
    before, after = _level(a.rms_db, x - 4, x), _level(b.rms_db, y, y + 8)
    later = _level(b.rms_db, y + 8, y + 16)
    weakest = min(z for z in (after, later) if z is not None) if after is not None else None
    low_a, low_b = _level(a.low_db, x - 4, x), _level(b.low_db, y, y + 4)
    known = before is not None and after is not None
    return {
        "trajectory": rule2._energy(after - before, direction) if known else 0.5,
        "stays": 0.5 if weakest is None else _clip(1.0 + (weakest - full) / 9.0),
        "low_end": 0.5
        if low_a is None or low_b is None
        else _clip(1.0 - max(low_a - low_b, 0.0) / 9.0),
    }


def fit(a: Song, b: Song, direction: str, playhead_s: float = 0.0) -> dict[str, Any]:
    """How good a next song B is: the two songs, and the best phrase of B after one of A's next
    phrase ends."""
    parts, missing = likeness(a, b, direction)
    start = _bar_at(a.view, playhead_s)
    outs = _starts(a.view, max(start + 2, 8), a.view.n_bars - 4) or [a.view.n_bars - 1]
    ins = _starts(b.view, 0, int(0.6 * b.view.n_bars)) or [0]
    best, where = -1.0, (outs[0], ins[0])
    roles: dict[str, float] = {}
    for x in outs[:6]:
        for y in ins:
            p = phrase(a.view, x, b.view, y, direction)
            s = sum(PHRASE[k] * v for k, v in p.items())
            if s > best:
                best, where, roles = s, (x, y), p
    like = sum(LIKENESS[k] * v for k, v in parts.items())
    return {
        "fit": round(SONG_SHARE * like + (1.0 - SONG_SHARE) * best, 4),
        "likeness": parts,
        "phrase": {k: round(v, 4) for k, v in roles.items()},
        "bars": list(where),
        "missing": missing,
    }


# --------------------------------------------------------------------------- the decision


def next_anchor(v: TrackView, after_s: float) -> int | None:
    """The next bar where a phrase of A starts, with the voice not carrying on over it if there
    is such a bar within 16 bars."""
    first = _bar_at(v, after_s) + MIN_WAIT_BARS
    bars = _starts(v, first, v.n_bars - END_BARS)
    soon = [b for b in bars if b <= first + 16]
    free = [b for b in soon if v.vocals_db and v.vocals_db[b] <= v.vocals_db[b - 1]]
    return (free or soon or bars or [None])[0]


def _windows(c: Any) -> int:
    """How many really different moments came out sound. More templates at one moment don't add."""
    return len({(x.plan.reveal_a.bar, x.plan.reveal_b.bar) for x in c.candidates if not x.rejected})


def _option(b: Song, how: dict[str, Any], rank: int, c: Any) -> dict[str, Any]:
    best = c.best
    row: dict[str, Any] = {
        "b": b.id,
        "family": b.family,
        "label": b.view.label,
        "fit_rank": rank,
        **how,
        "execution": None,
        "combined": None,
        "plan_id": None,
        "windows": _windows(c),
    }
    if best is None:
        return row | {"why_not": c.reason or "no safe handover"}
    made = _clip(best.verified / FULL_VERIFIED)
    return row | {
        "execution": round(made, 4),
        "combined": round(0.5 * how["fit"] + 0.5 * made, 4),
        "plan_id": best.plan.plan_id,
        "technique": best.plan.technique,
        "a_s": best.plan.reveal_a.time_s,
        "b_s": best.plan.reveal_b.time_s,
        "verified": best.verified,
    }


def _order(x: dict[str, Any]) -> tuple:
    """Best first. A near tie goes to the song with a second sound moment, then to the one that
    more is known about."""
    return (
        -round(x["combined"] / TIE),
        x["windows"] < 2,
        len(x["missing"]),
        -x["combined"],
        x["b"],
    )


def _lost(top: dict[str, Any], x: dict[str, Any]) -> str:
    """Why a song that was rendered isn't the one, from its own weakest part."""
    if top["execution"] - x["execution"] >= top["fit"] - x["fit"]:
        return f"its best handover is weaker ({x['execution']:.2f} against {top['execution']:.2f})"
    parts = x["phrase"] | x["likeness"]
    worst = min(parts, key=lambda k: (parts[k], k))
    return f"it fits less well, mostly in {worst} ({parts[worst]:.2f})"


def decide(
    a: Song,
    pool: Iterable[Song],
    evaluate: Callable[[str, float], Any],
    direction: str = "hold",
    playhead_s: float = 0.0,
    played: Iterable[str] = (),
    legacy: Iterable[str] = (),
    waited: bool = False,
    candidates: int = CANDIDATES,
) -> dict[str, Any]:
    """Play a song, wait for A's next phrase, or keep A going. `evaluate(b, playhead_s)` plans and
    renders one song and gives a `mixsearch.Choice`; it is called for three songs, in turn."""
    if direction not in ("hold", "up", "down"):
        raise ValueError("direction must be hold, up or down")
    t0 = time.perf_counter()
    free, removed = allowed(a, pool, played)
    by_id = {s.id: s for s in free}
    legacy = [t for t in legacy if t in by_id]
    found = retrieve(a, free, direction, candidates, legacy)
    ahead = sorted(found, key=lambda r: (-r["likeness"], r["b"]))[:ROLES]
    fits = {r["b"]: fit(a, by_id[r["b"]], direction, playhead_s) for r in ahead}
    order = sorted(fits, key=lambda t: (-fits[t]["fit"], t))
    took = {"choose": round(time.perf_counter() - t0, 3), "songs": []}
    options, results = [], {}
    for rank, t in enumerate(order[:FINALISTS], 1):
        t1 = time.perf_counter()
        results[t] = evaluate(t, playhead_s)
        took["songs"].append(round(time.perf_counter() - t1, 3))
        options.append(_option(by_id[t], fits[t], rank, results[t]))
    good = sorted((x for x in options if x["combined"] is not None), key=_order)
    bad = [x for x in options if x["combined"] is None]
    for x in good[1:]:
        x["why_not"] = _lost(good[0], x)
    took["total"] = round(time.perf_counter() - t0, 3)
    out: dict[str, Any] = {
        "selector": VERSION,
        "a": a.id,
        "a_family": a.family,
        "playhead_s": playhead_s,
        "direction": direction,
        "pool": len(free),
        "removed": removed,
        "candidates": found,
        "compared": [{"b": t, "fit": fits[t]["fit"]} for t in order],
        "options": [*good, *bad],
        "ranks": {
            "combined": [x["b"] for x in good],
            "execution_only": [
                x["b"] for x in sorted(good, key=lambda x: (-x["execution"], x["b"]))
            ],
            "fit_only": order,
            "legacy": legacy,
        },
        "waited": waited,
        "forced": False,
        "warning": None,
        "latency_s": took,
    }
    here = _bar_at(a.view, playhead_s)
    ending = a.view.n_bars - here < END_BARS
    anchor = None if waited or ending else next_anchor(a.view, playhead_s)
    if anchor is not None and (not good or good[0]["combined"] < WAIT_BELOW):
        why = "no safe handover yet" if not good else "the best option is weak"
        at = {"bar": anchor, "a_s": a.view.downbeats[anchor], "why": why}
        return out | {"action": "wait", "b": None, "plan_id": None, "wait_for": at}
    if good:
        weak = good[0]["combined"] < WAIT_BELOW
        note = "the best option is weak, also after waiting" if weak else None
        pick = {"b": good[0]["b"], "plan_id": good[0]["plan_id"]}
        return out | {"action": "play", **pick, "warning": note}
    last = [(c, t) for t, r in results.items() for c in r.candidates]
    if ending and last:
        c, t = min(last, key=lambda x: (len(x[0].diagnostics["faults"]), -x[0].verified, x[1]))
        note = "A is ending: this is the safest way out that was found, and it has faults"
        pick = {"b": t, "plan_id": c.plan.plan_id}
        return out | {"action": "play", **pick, "forced": True, "warning": note}
    note = "no song could be joined safely: A goes on"
    return out | {"action": "continue", "b": None, "plan_id": None, "warning": note}
