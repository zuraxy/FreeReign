"""A focused duel set: both sides are an engine's best, on songs that fit (ENG-053).

The first batch asked what teaches a model most, on random songs. Its listener rejected half of
the pairs, mostly for the songs themselves, and asked for more bars. So this set crosses two
things, to tell a bad choice of songs from a bad transition:

- **where the pair comes from:** `reel`, two songs a real DJ mixed in a reference reel, in that
  order; or `matched`, the planner's best next song among those close in tempo, years, mood and
  style (`close`);
- **what the duel asks:** `length`, a short against a long blend at the same moment; or
  `planner`, what rule-3 and rule-2 would each really play.

A later question, asked only about pairs from reels: `moment`, rule-3 at the moment where the DJ
changed songs (`dj_plans`) against rule-3 at the moment it picks itself (`rdj learn focus --ask
moment`). It may ask about a pair again, because the transition is new.

Every version is the best of several measured renders. In the first two questions, no song is in two pairs, none was in an
earlier duel, and nothing repeats. Pairs aren't drawn with stated odds, so this set is for
judging, not for off-policy estimates. The limits in `close` are hand-set from one listener's 22
pairs and the reels: a hypothesis, not a rule of the planner.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from rdj import lab

POLICY = "focus-1"
QUESTIONS = ("length", "planner")
MAX_YEARS = 4
MAX_MOOD = 0.13  # RMS difference of the mood probabilities; half of the reels' pairs are below 0.1
MIN_STYLE = 0.66  # cosine of the style embeddings
MAX_TEMPO = 0.03
SHORT_BEATS = 20.0  # B under A until A is gone
LONG_BEATS = 36.0
MOMENTS = 2  # moments rendered for a length question
DJ_GAP_S = 8.0  # between the last word of A and the first of B in a reel: more is too vague
DJ_TEMPO = 0.05  # blends need 3%; a little more still works for a cut
DJ_SONG_ROUNDS = 3  # a few songs are in many reels
DJ, OWN = "dj-moment", "own-moment"  # the two versions of a moment question

Pair = tuple[str, str]


@dataclass(frozen=True)
class About:
    bpm: float
    year: int | None
    moods: dict[str, float]
    style: list[float] | None


def distance(a: About, b: About) -> dict[str, float | None]:
    both = a.moods.keys() & b.moods.keys()
    mood = (
        math.sqrt(sum((a.moods[k] - b.moods[k]) ** 2 for k in both) / len(both)) if both else None
    )
    style = (
        sum(x * y for x, y in zip(a.style, b.style, strict=True)) if a.style and b.style else None
    )
    return {
        "tempo": round(abs(b.bpm / a.bpm - 1), 4),
        "years": abs(a.year - b.year) if a.year and b.year else None,
        "mood": None if mood is None else round(mood, 3),
        "style": None if style is None else round(style, 3),
    }


def close(a: About, b: About) -> bool:
    d = distance(a, b)
    return (
        None not in d.values()
        and d["tempo"] <= MAX_TEMPO
        and d["years"] <= MAX_YEARS
        and d["mood"] <= MAX_MOOD
        and d["style"] >= MIN_STYLE
    )


def fresh(pairs: list[Pair], rated: set[Pair], used: set[str], rng) -> list[Pair]:
    """Pairs nobody was asked about, in either order, with no song twice."""
    asked = {frozenset(p) for p in rated}
    taken, out = set(used), []
    options = sorted(set(pairs))
    for i in rng.permutation(len(options)):
        a, b = options[int(i)]
        if a == b or frozenset((a, b)) in asked or {a, b} & taken:
            continue
        taken |= {a, b}
        out.append((a, b))
    return out


def lengths(plans: list[Any]) -> list[tuple[Any, Any]]:
    """(short, long) blends at the same moment, the moment with the best weaker version first."""
    at: dict[Any, dict[str, Any]] = {}
    for p in plans:
        if p.technique != "bridge" or not p.matched:
            continue
        beats = p.stop_beat - p.launch_beat
        kind = "short" if beats <= SHORT_BEATS else "long" if beats >= LONG_BEATS else None
        if kind:
            here = at.setdefault((p.reveal_a.bar, p.reveal_b.bar), {})
            if kind not in here or p.score > here[kind].score:
                here[kind] = p
    both = [(x["short"], x["long"]) for x in at.values() if len(x) == 2]
    return sorted(both, key=lambda x: -min(p.score for p in x))


def dj_cuts(rows: list[dict[str, Any]], first: set[Pair], asked: set[Pair]) -> list[dict[str, Any]]:
    """One trusted reel cut per pair, the one known best. Pairs in `first` come first; the others
    need a precise cut, and no song may fill the set. `asked` had this question already."""
    best: dict[Pair, dict[str, Any]] = {}
    for r in sorted(rows, key=lambda r: (r["gap_s"], r["reel"])):
        if r["trusted"] and r["a"] != r["b"] and (r["a"], r["b"]) not in asked:
            best.setdefault((r["a"], r["b"]), r)
    out: list[dict[str, Any]] = []
    uses: dict[str, int] = {}
    for p, r in sorted(best.items(), key=lambda x: (x[0] not in first, x[1]["gap_s"], x[0])):
        new = p not in first
        if new and (r["gap_s"] > DJ_GAP_S or max(uses.get(t, 0) for t in p) >= DJ_SONG_ROUNDS):
            continue
        for t in p:
            uses[t] = uses.get(t, 0) + 1
        out.append(r)
    return out


def dj_windows(a: Any, b: Any, cut: dict[str, Any]) -> list[Any]:
    """Bars where A can hand over to B as in the reel: A's bar inside the DJ's window, a bar of
    grace around it, and B's bar the one the DJ had reached by then. `rule-3`'s own limits on how
    early to leave or how late to enter don't apply: the DJ was there."""
    from rdj import cues

    (a0, a1), (b0, _) = cut["a_window"], cut["b_window"]
    bar_a, bar_b = 240.0 / a.v.bpm, 240.0 / b.v.bpm
    pace = cut["speeds"][1] / cut["speeds"][0]

    def near(side: Any, lo: float, hi: float) -> list[int]:
        d = np.asarray(side.v.downbeats)
        return [int(i) for i in np.flatnonzero((d >= lo) & (d <= hi)) if i < side.v.n_bars]

    def cue(make: Callable[..., Any], side: Any, bar: int) -> Any:
        known = cues._structural(side.v) or {bar: "phrase"}
        s = min(known, key=lambda k: (abs(k - bar), k))
        return make(side, bar, s, known[s])

    out = []
    for x in near(a, a0 - bar_a, a1 + bar_a):
        at = b0 + (a.v.downbeats[x] - a0) * pace
        for y in near(b, at - bar_b, at + bar_b):
            ex, en = cue(cues.exit_cue, a, x), cue(cues.entry_cue, b, y)
            value = cues._pair_value(a, b, ex, en, "hold")
            out.append(cues.Window(ex, en, value, "reel"))
    return sorted(out, key=lambda w: (-w.value, w.exit.bar, w.entry.bar))


def dj_plans(va, ea, vb, eb, stems: dict[str, bool], cut: dict[str, Any]) -> list[Any]:
    """rule-3's legal sequences at the DJ's moment, best predicted first."""
    from rdj import cues, rule2, rule3
    from rdj.mixplan import IllegalPlan

    a, b = cues.Side(va, ea), cues.Side(vb, eb)
    vibe = rule2._vibe(va, vb)
    plans: dict[str, Any] = {}
    for w in dj_windows(a, b, cut):
        m = rule3.moment(a, b, w, stems)
        for p in rule3._sequences(m):
            try:
                done = rule3.finish(m, p, vibe)
            except IllegalPlan:
                continue
            plans.setdefault(done.plan_id, done)
    return sorted(
        plans.values(), key=lambda p: (-p.score, p.reveal_a.bar, p.reveal_b.bar, p.plan_id)
    )


def build(
    name: str,
    count: int,
    seed: int,
    reels: list[Pair],
    matched: Callable[[set[str]], Pair | None],
    options: Callable[[str, str, str], tuple[list[Any], dict[str, int]]],
    render: Callable[[str, str, list[Any], str], dict[str, Any]],
    match: Callable[[str, str], dict[str, Any]],
    say: Callable[[str], None] = lambda s: None,
    questions: tuple[str, ...] = QUESTIONS,
    from_reels: int | None = None,
) -> dict[str, Any]:
    """`reels` are used up to `from_reels` (half of the set), `matched` gives one more pair without the songs
    that are taken. A pair that can't be asked one question is asked the other."""
    made: list[dict[str, Any]] = []
    looked: list[dict[str, Any]] = []
    taken: set[str] = {t for p in reels for t in p}

    def ask(a: str, b: str, source: str) -> None:
        mine = [d["stratum"] for d in made if d["song_source"] == source]
        for question in sorted(questions, key=mine.count):
            seen = {"a": a, "b": b, "song_source": source, "stratum": question}
            found, left_out = options(a, b, question)
            if len(found) < 2:
                looked.append(seen | {"left_out": left_out or "fewer than two versions"})
                continue
            d = render(a, b, found, question)
            if d["status"] != "ready" or d["same_sound"]:
                looked.append(seen | {"left_out": "the clips couldn't be matched"})
                continue
            looked.append(seen | {"made": d["duel_id"]})
            made.append(
                d
                | {"stratum": question, "repeat_of": None, "song_source": source}
                | {"match": match(a, b), "sampling": {"policy": POLICY}}
            )
            say(f"{len(made)}: {source}, {question}, {d['a_label']} -> {d['b_label']}")
            return

    for a, b in reels:
        if len(made) >= (count // 2 if from_reels is None else from_reels):
            break
        ask(a, b, "reel")
    while len(made) < count:
        pair = matched(taken)
        if pair is None:
            break
        taken |= set(pair)
        ask(*pair, "matched")
    return {
        "set": name,
        "cohort": "discovery",
        "created": lab.now(),
        "seed": seed,
        "asked_for": count,
        "policy": POLICY,
        "model": None,
        "source": lab.source_state(),
        "contexts": looked,
        "support": {"duels": len(made), "why": "chosen, not drawn with stated odds"},
        "duels": made,
    }


# --------------------------------------------------------------------------- the real engine


def year(path: Path) -> int | None:
    """The release year in the file's tags. A re-release carries its own year."""
    import mutagen

    try:
        tags = mutagen.File(path).tags or {}
        text = next(str(tags[k]) for k in ("TDOR", "TDRC", "TYER") if k in tags)
        return int(text[:4])
    except (AttributeError, StopIteration, ValueError, OSError, mutagen.MutagenError):
        return None


def options(studio: Any, a: str, b: str, question: str) -> tuple[list[Any], dict[str, int]]:
    """Two measured versions for a question, or why there aren't two."""
    from rdj import mixsearch, planner, reviewset

    da, db = studio.decks(a, b)
    try:
        if question == "planner":
            arms = [
                reviewset.version_arm(v, da, db, studio.tracker) for v in (studio.version, "rule-2")
            ]
            got = [x.candidate for x in arms if x.candidate and not x.candidate.rejected]
            return got, {} if len(got) == 2 else {"a planner has no sound version": 1}
        usable = {"A": da.stem_check["usable"], "B": db.stem_check["usable"]}
        policy = mixsearch.POLICIES[studio.version]
        plans = policy.plan(da.view, da.events, db.view, db.events, usable).plans
    except planner.RouteBlocked:
        return [], {"blocked": 1}
    best: list[Any] = []
    for two in lengths(plans)[:MOMENTS]:
        both = [mixsearch.measure_plan(p, da, db, studio.tracker) for p in two]
        if any(c.rejected for c in both):
            continue
        if not best or min(c.verified for c in both) > min(c.verified for c in best):
            best = both
    return best, {} if best else {"no short and long blend at one moment": 1}


def moment_options(studio: Any, cut: dict[str, Any]) -> tuple[list[Any], dict[str, int]]:
    """rule-3 at the DJ's moment, then rule-3 at its own: the same planner, search and checks."""
    from rdj import mixsearch, planner, reviewset, rule3

    da, db = studio.decks(cut["a"], cut["b"])
    if planner.block_reason(da.view.labels, db.view.labels):
        return [], {"blocked": 1}
    usable = {"A": da.stem_check["usable"], "B": db.stem_check["usable"]}
    plans = dj_plans(da.view, da.events, db.view, db.events, usable, cut)
    made = [
        mixsearch.measure_plan(p, da, db, studio.tracker)
        for p in rule3.finalists(plans, mixsearch.MAX_RENDERS)
    ]
    sound = [c for c in made if not c.rejected]
    if not sound:
        return [], {"no sound version at the DJ's moment": 1}
    own = reviewset.version_arm("rule-3", da, db, studio.tracker).candidate
    if own is None:
        return [], {"rule-3 has no sound version": 1}
    dj = max(sound, key=lambda c: (c.verified, c.plan.plan_id))
    x, y = dj.plan, own.plan
    if max(abs(x.reveal_a.bar - y.reveal_a.bar), abs(x.reveal_b.bar - y.reveal_b.bar)) <= 1:
        return [], {"rule-3 picks the DJ's moment itself": 1}
    return [dj, own], {}
