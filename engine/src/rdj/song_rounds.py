"""Round 2 of the v4 study (ENG-064): which song comes next.

Every pair starts from one song A, and its two versions go to different songs B. Each B is the
first choice of one selector on the same pool of fresh songs:

- `legacy`: the old retrieval, `planner.next_tracks`, the songs the default planner ranks first.
- `v4`: the next-song selector, `next_song.decide`.

Both versions are planned by `rule-3`, the handover that Round 1 kept. The round has two halves:

- `select`: A leaves at the same moment with the same kind of handover (technique, and for a
  bridge the length of the preparation), so what differs is mostly the song.
- `whole`: each selector's own best transition into its own song.

Each half asks 6 pairs to keep the energy, 3 to raise it and 3 to lower it. When both selectors
choose the same song, that agreement is counted and another A is drawn. No song is picked by hand,
or at random among the good ones (Yin, 18 Dec 2026: "the engine is all you need").
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable
from typing import Any

import numpy as np

from rdj import lab, mixsearch, rule3
from rdj.planner import RouteBlocked
from rdj.render import SR

POLICY = "v4-round-2"
HALVES = ("select", "whole")
DIRECTIONS = {"hold": 6, "up": 3, "down": 3}  # of 12 pairs in each half
PLANNER = "rule-3"  # the handover Round 1 kept
LABELS = ("legacy", "v4")
TRIES = 3  # plan pairs rendered in the song half before the songs are given up
SAME_DB = -60.0  # the clips are the same until their difference rises above this
BLOCK_MS = 50


def cells(count: int) -> dict[tuple[str, str], int]:
    """How many pairs each half and direction gets. A round is balanced or it isn't built."""
    n = len(HALVES) * sum(DIRECTIONS.values())
    if count % n:
        raise ValueError(f"a round needs a multiple of {n} pairs")
    return {(h, d): m * count // n for h in HALVES for d, m in DIRECTIONS.items()}


def same_exit(old: list[Any], new: list[Any]) -> list[tuple[int, int]]:
    """Pairs of plans, one per song, that leave A at the same bar with the same kind of handover;
    the best ranked together first."""

    def kind(p: Any) -> tuple:
        prep = round(p.launch_beat, 3) if p.technique == "bridge" else None
        return (p.reveal_a.bar, p.technique, prep)

    found = [(i, j) for i, p in enumerate(old) for j, q in enumerate(new) if kind(p) == kind(q)]
    return sorted(found, key=lambda x: (x[0] + x[1], x[0]))


def first_difference_ms(x: np.ndarray, y: np.ndarray) -> int | None:
    """Where two clips stop being the same, or None if they never do."""
    n = min(len(x), len(y))
    block = int(SR * BLOCK_MS / 1000)
    ref = max(float(np.sqrt(np.mean(np.square(x[:n], dtype=np.float64)))), 1e-9)
    for i in range(0, n, block):
        d = (x[i : i + block] - y[i : i + block]).astype(np.float64)
        level = float(np.sqrt(np.mean(np.square(d)))) if d.size else 0.0
        if 20 * np.log10(max(level, 1e-12) / ref) > SAME_DB:
            return int(round(1000 * i / SR))
    return None


# --------------------------------------------------------------------------- one pair


def _held(da: Any, dl: Any, dv: Any, direction: str, tracker: Any) -> tuple[list | None, str]:
    """Both songs entered from the same moment of A with the same kind of handover."""
    found = []
    for db in (dl, dv):
        usable = {"A": da.stem_check["usable"], "B": db.stem_check["usable"]}
        found.append(rule3.plan(da.view, da.events, db.view, db.events, usable, direction).plans)
    pairs = same_exit(*found)
    if not pairs:
        return None, "no moment of A where both songs can come in the same way"
    for i, j in pairs[:TRIES]:
        made = [
            mixsearch.measure_plan(found[0][i], da, dl, tracker),
            mixsearch.measure_plan(found[1][j], da, dv, tracker),
        ]
        if not any(c.rejected for c in made):
            return made, ""
    return None, "a technical defect"


def _best(da: Any, dl: Any, dv: Any, direction: str, tracker: Any, known: Any) -> tuple:
    """Each song with its own best transition."""
    made = []
    for db, got in ((dl, None), (dv, known)):
        got = got or mixsearch.choose(da, db, direction, tracker=tracker, version=PLANNER)
        if got.best is None:
            return None, got.reason or "no safe transition into one of the songs"
        made.append(got.best)
    return made, ""


def options(
    studio: Any, a: str, picks: dict[str, Any], cell: tuple[str, str]
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """One pair of versions into the two chosen songs, or why there is none. `picks` holds the
    songs as `legacy` and `v4`, and may hold `choice`: the selector's own rendered plan."""
    import soundfile

    from rdj import duel_sampler, reviewset

    half, direction = cell
    da, dl, dv = studio.load(a, picks["legacy"], picks["v4"])
    try:
        if half == "select":
            made, why = _held(da, dl, dv, direction, studio.tracker)
        else:
            made, why = _best(da, dl, dv, direction, studio.tracker, picks.get("choice"))
    except RouteBlocked as e:
        return None, {"left_out": f"a route rule: {e}"}
    if made is None:
        return None, {"left_out": why}
    d = duel_sampler.matched(
        studio.lab_root, da, dl, made, f"{half}:{direction}", list(LABELS), bs=[dl, dv]
    )
    if d["status"] != "ready" or d["same_sound"]:
        return None, {"left_out": "the clips couldn't be matched"}
    clips = [
        soundfile.read(reviewset.clips_dir(studio.lab_root) / x["clip"]["file"], dtype="float32")[0]
        for x in d["arms"]
    ]
    start = first_difference_ms(*clips)
    if start is None:
        return None, {"left_out": "the two versions sound the same"}
    return d | {
        "half": half,
        "direction": direction,
        "situation": None,
        "repeat_of": None,
        "stratum": f"{half}:{direction}",
        "changed_ms": [start, d["duration_ms"]],
        "windows_ms": {},
        "chosen": {"legacy": picks["legacy"], "v4": picks["v4"]},
        "sampling": {"policy": POLICY},
    }, {}


# --------------------------------------------------------------------------- one round


def build(
    name: str,
    count: int,
    seed: int,
    starts: dict[str, str],
    choose: Callable[[str, list[str], str], dict[str, Any]],
    make: Callable[[str, dict[str, Any], tuple[str, str]], tuple[dict[str, Any] | None, dict]],
    about: dict[str, Any] | None = None,
    say: Callable[[str], None] = lambda s: None,
    limit: int = 200,
) -> dict[str, Any]:
    """`starts` are the fresh songs with their families. `choose(a, pool, direction)` gives each
    selector's first song from the pool (or None); `make` renders the pair. Every song that was
    drawn or chosen uses up its family, whether its pair was made or not."""
    rng = np.random.default_rng(seed)
    want = cells(count)
    have: Counter[tuple[str, str]] = Counter()
    used: set[str] = set()
    made: list[dict[str, Any]] = []
    looked: list[dict[str, Any]] = []
    agreed = nothing = 0
    while len(made) < count and len(looked) < limit:
        need = [c for c in want if have[c] < want[c]]
        free = sorted(t for t, f in starts.items() if f not in used)
        if len(free) < 3:
            break
        a = free[int(rng.integers(len(free)))]
        used.add(starts[a])
        order = {c: int(i) for i, c in enumerate(need[k] for k in rng.permutation(len(need)))}
        cell = min(need, key=lambda c: (have[c] / want[c], order[c]))
        pool = [t for t in free if starts[t] not in used]
        picks = choose(a, pool, cell[1])
        songs = _unique(picks.get(k) for k in LABELS)
        used.update(starts[t] for t in songs)
        row = {"a": a, "half": cell[0], "direction": cell[1], "songs": songs}
        row |= {k: picks.get(k) for k in LABELS} | {"log": picks.get("log")}
        if None in (picks.get("legacy"), picks.get("v4")):
            nothing += 1
            looked.append(row | {"left_out": "a selector chose no song"})
            continue
        if picks["legacy"] == picks["v4"]:
            agreed += 1
            looked.append(row | {"left_out": "both selectors chose the same song"})
            continue
        d, left_out = make(a, picks, cell)
        if d is None:
            looked.append(row | left_out)
            continue
        have[cell] += 1
        made.append(d)
        looked.append(row | {"made": d["duel_id"]})
        say(f"{len(made)}/{count} {cell[0]}, {cell[1]}: {d.get('a_label', a)}")
    short = {f"{h}:{d}": n - have[h, d] for (h, d), n in want.items() if have[h, d] < n}
    return {
        "set": name,
        "cohort": "discovery",
        "study": "v4",
        "round": 2,
        "halves": list(HALVES),
        "created": lab.now(),
        "seed": seed,
        "asked_for": count,
        "policy": POLICY,
        "planner": PLANNER,
        "model": None,
        "source": lab.source_state(),
        "versions": lab.dependency_versions(),
        **(about or {}),
        "agreement": {"same_song": agreed, "no_song": nothing, "looked": len(looked)},
        "unfilled": short,
        "contexts": looked,
        "support": {"duels": len(made), "why": "each selector's first song, balanced by design"},
        "duels": made,
    }


def _unique(xs: Iterable[str | None]) -> list[str]:
    return list(dict.fromkeys(x for x in xs if x))


__all__ = ["build", "cells", "first_difference_ms", "options", "same_exit"]
