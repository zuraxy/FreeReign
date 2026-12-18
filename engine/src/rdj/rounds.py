"""The listening rounds of the v4 study (ENG-057/062): controlled pairs, and what they say.

Round 1 asks about one half of a handover at a time. Every pair keeps the songs, both moments,
the clock, the routes and the bass swap, and changes one deck only:

- `prep`: how loudly B plays under A before its own pickup. A is the same in both versions.
- `release`: how A leaves after the accent. B is the same in both versions.

The reference is `rule-3`'s own plan wherever the change allows it. A longer way out for A needs
B to stay on A's tempo for longer; then both versions get that clock, and the reference is called
`v3-clock` instead of `v3`. Each pair is rendered, and the deck that should be the same must
cancel out to below -60 dB, or the pair isn't used.

Pairs are drawn from development families that nobody has used, each family once. Every context
that was looked at stays in the set with the reason it was left out. A place that can't be filled
is reported, not lowered.

`analyze` counts what people said they would play. It never turns a missing answer, a diagnostic
or a critic score into a preference.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Callable, Collection
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import numpy as np

from rdj import cohorts, cues, duels, evidence, lab, mixplan, mixrender, mixsearch, rule2, rule3
from rdj import musical_handover as hand
from rdj.buses import Buses
from rdj.mixplan import IllegalPlan, MixPlan
from rdj.planner import RouteBlocked
from rdj.render import SR
from rdj.reviewdb import covered

POLICY = "v4-round-1"
HALVES = ("prep", "release")
PER_CELL = 3  # pairs per half and situation, for a round of 24
TRIES = 3  # renders of one pair of songs before it is given up
FOLLOWERS = 8  # of the best next songs, how many may be drawn
MIN_CHANGE_DB = (
    -17.0
)  # the difference in its loudest half second, next to the music: less is guessing
EXPOSED = 0.9  # of every changed stretch, on both sides
SAID_HEARD = "said-heard.jsonl"  # in learn/: listeners who said they heard a set in full
ENOUGH_CONTEXTS = 20  # of 24, heard by both listeners
ENOUGH_KEEPS = 8  # decided answers per listener and half


@dataclass(frozen=True)
class Contrast:
    half: str
    situation: str
    moment: rule3.Moment
    old: MixPlan
    new: MixPlan
    reference: str  # v3 | v3-clock

    @property
    def deck(self) -> str:
        return "B" if self.half == "prep" else "A"


# --------------------------------------------------------------------------- making a contrast


def _usable(a: Buses, b: Buses) -> dict[str, bool]:
    return {"A": a.stem_check["usable"], "B": b.stem_check["usable"]}


def contrast(
    m: rule3.Moment,
    p: MixPlan,
    half: str,
    situation: str,
    vibe: float,
    policy: hand.Policy = hand.DEFAULT,
) -> Contrast | None:
    """`rule-3`'s plan against the same plan with one half changed. None when they would be the
    same or the change can't be played."""
    if p.technique != "bridge":
        return None
    try:
        if half == "prep":
            old, new = p, hand.with_prep(p, policy.middle[situation], policy.before_pickup)
        else:
            changed = hand.with_release(m, p, policy.release[situation])
            if changed is None or abs(changed.stop_beat - p.stop_beat) < 1.0:
                return None
            old, new = hand.same_clock(p, changed)
        moved = old.ramp_beat != p.ramp_beat
        old = rule3.finish(m, old, vibe) if moved else p
        new = rule3.finish(m, replace(new, planner_version="rule-4"), vibe)
    except (IllegalPlan, ValueError):
        return None
    return Contrast(half, situation, m, old, new, "v3-clock" if moved else "v3")


def find(
    a: Buses, b: Buses, need: list[tuple[str, str]], policy: hand.Policy = hand.DEFAULT
) -> tuple[list[Contrast], dict[str, int]]:
    """Possible contrasts for two songs, the most needed kind first, each at its best moment."""
    try:
        found = rule3.plan(a.view, a.events, b.view, b.events, _usable(a, b))
    except RouteBlocked:
        return [], {"blocked": 1}
    bridges = [p for p in found.plans if p.technique == "bridge"]
    if not bridges:
        return [], {"the tempos can't meet": 1}
    sa, sb = cues.Side(a.view, a.events), cues.Side(b.view, b.events)
    windows = {(w.exit.bar, w.entry.bar): w for w in cues.find(sa, sb).windows}
    moments = {k: rule3.moment(sa, sb, w, _usable(a, b)) for k, w in windows.items()}
    kinds = {k: hand.situations(m) for k, m in moments.items()}
    vibe = rule2._vibe(a.view, b.view)
    out: list[Contrast] = []
    left_out: Counter[str] = Counter()
    for half, situation in need:
        here = [p for p in bridges if situation in kinds[p.reveal_a.bar, p.reveal_b.bar]]
        if not here:
            left_out[f"no {situation} moment"] += 1
            continue
        for p in here[:40]:
            c = contrast(moments[p.reveal_a.bar, p.reveal_b.bar], p, half, situation, vibe, policy)
            if c is not None:
                out.append(c)
                break
        else:
            left_out[f"no different {half} for {situation}"] += 1
    return out, dict(left_out)


def prove(c: Contrast, a: Buses, b: Buses) -> dict[str, Any]:
    """Render both decks of both versions and check that only one deck changed."""
    src = [mixrender.Source(x.full, x.vocals, x.instrumental) for x in (a, b)]
    t = [mixplan.compile_plan(p, a.duration_s, b.duration_s, _usable(a, b)) for p in (c.old, c.new)]
    x, y = (mixrender.render(q, *src) for q in t)
    got = hand.contrast(x, y, c.deck)
    beat = c.old.beat_a_s
    span = hand.changed(c.old, c.new, c.deck)
    return got | {
        "reference": c.reference,
        "diff": hand.diff(c.old, c.new),
        "changed_s": [round(v * beat, 3) for v in span] if span else None,
        "events": {k: hand.audible(c.moment, q) for k, q in zip(("old", "new"), t, strict=True)},
        "heard": {
            k: hand.heard(r.a_bus, r.b_bus, r.start_s, beat)
            for k, r in zip(("old", "new"), (x, y), strict=True)
        },
        "windows_s": {k: hand.windows(c.moment, q) for k, q in zip(("old", "new"), t, strict=True)},
    }


def _in_clip(d: dict[str, Any], lo_s: float, hi_s: float) -> list[int]:
    """Seconds from the reveal as milliseconds of the clip, kept inside it."""
    lo, hi = (int(round(d["event_ms"] + 1000 * s)) for s in (lo_s, hi_s))
    return [max(lo, 0), min(hi, d["duration_ms"])]


def loudest_change(x: np.ndarray, y: np.ndarray, changed_ms: list[int]) -> float:
    """How loud the difference between two clips gets in any half second of the changed stretch,
    in dB next to the first clip there. Clips are (samples, channels)."""
    lo, hi = (int(ms * SR / 1000) for ms in changed_ms)
    n = SR // 2
    db = lambda z: 20.0 * float(np.log10(np.sqrt(np.mean(z**2)) + 1e-9))  # noqa: E731
    starts = range(lo, max(hi - n, lo) + 1, n // 2)
    return round(max(db(y[i : i + n] - x[i : i + n]) - db(x[i : i + n]) for i in starts), 1)


def _change_db(lab_root: Path, d: dict[str, Any]) -> float:
    import soundfile

    from rdj import reviewset

    clips = [
        soundfile.read(
            reviewset.clips_dir(lab_root) / x["clip"]["file"], dtype="float32", always_2d=True
        )[0]
        for x in d["arms"]
    ]
    return loudest_change(*clips, d["changed_ms"])


def options(
    studio: Any, a: str, b: str, need: list[tuple[str, str]], policy: hand.Policy = hand.DEFAULT
) -> tuple[dict[str, Any] | None, dict[str, int]]:
    """One proven pair of versions as a duel, or why these songs gave none."""
    from rdj import duel_sampler

    da, db = studio.decks(a, b)
    found, left_out = find(da, db, need, policy)
    out = Counter(left_out)
    for c in found[:TRIES]:
        proof = prove(c, da, db)
        if not proof["ok"]:
            out["the other deck or the clock changed too" if not proof["same_clock"]
                or proof["other_deck_null_db"] > hand.NULL_DB else "sounds the same"] += 1  # fmt: skip
            continue
        made = [mixsearch.measure_plan(p, da, db, studio.tracker) for p in (c.old, c.new)]
        if any(x.rejected for x in made):
            out["a technical defect"] += 1
            continue
        d = duel_sampler.matched(
            studio.lab_root, da, db, made, f"{c.half}:{c.situation}", [c.reference, "v4"]
        )
        if d["status"] != "ready" or d["same_sound"]:
            out["the clips couldn't be matched"] += 1
            continue
        both = proof["windows_s"]
        changed_ms = _in_clip(d, *proof["changed_s"])
        change = _change_db(studio.lab_root, d | {"changed_ms": changed_ms})
        if change < MIN_CHANGE_DB:
            out["the difference is too small to hear"] += 1
            continue
        names = sorted(set(both["old"]) | set(both["new"]))
        parts = {n: [w[n] for w in both.values() if n in w] for n in names}
        return d | {
            "half": c.half,
            "situation": c.situation,
            "direction": "hold",
            "repeat_of": None,
            "stratum": f"{c.half}:{c.situation}",
            "changed_ms": changed_ms,
            "change_db": change,
            "windows_ms": {
                n: _in_clip(d, min(x for x, _ in w), max(y for _, y in w)) for n, w in parts.items()
            },
            "proof": proof,
            "sampling": {"policy": POLICY},
        }, dict(out)
    return None, dict(out)


# --------------------------------------------------------------------------- one round


def cells(count: int) -> dict[tuple[str, str], int]:
    """How many pairs each half and situation gets. A round is balanced or it isn't built."""
    n = len(HALVES) * len(hand.SITUATIONS)
    if count % n:
        raise ValueError(f"a round needs a multiple of {n} pairs")
    return {(h, s): count // n for h in HALVES for s in hand.SITUATIONS}


def build(
    name: str,
    count: int,
    seed: int,
    starts: dict[str, str],
    followers: Callable[[str], list[str]],
    make: Callable[[str, str, list[tuple[str, str]]], tuple[dict[str, Any] | None, dict]],
    about: dict[str, Any] | None = None,
    say: Callable[[str], None] = lambda s: None,
    limit: int = 400,
    old: dict[str, Any] | None = None,
    drop: dict[str, str] | None = None,
) -> dict[str, Any]:
    """`starts` are the fresh songs with their families. Each family is drawn once, whether its
    pair was used or not. With `old`, a set nobody has heard, only its pairs in `drop` (why, by
    ID) are drawn again; everything that was looked at stays on record."""
    rng = np.random.default_rng(seed)
    want = cells(count)
    have: Counter[tuple[str, str]] = Counter()
    used: set[str] = set()
    made: list[dict[str, Any]] = []
    looked: list[dict[str, Any]] = []
    if old is not None:
        made = [d for d in old["duels"] if d["duel_id"] not in (drop or {})]
        looked = list(old["contexts"])
        have.update((d["half"], d["situation"]) for d in made)
        used |= {starts[t] for c in looked for t in (c.get("a"), c.get("b")) if t in starts}
        limit += len(looked)
        about = (about or {}) | {
            "replaces": {
                "created": old["created"], "seed": old["seed"],
                "dropped": drop or {},
            }
        }  # fmt: skip
    while len(made) < count and len(looked) < limit:
        free = sorted(t for t, f in starts.items() if f not in used)
        if len(free) < 2:
            break
        a = free[int(rng.integers(len(free)))]
        used.add(starts[a])
        after = [t for t in followers(a) if t in starts and starts[t] not in used][:FOLLOWERS]
        if not after:
            looked.append({"a": a, "left_out": {"no fresh song fits after it": 1}})
            continue
        b = after[int(rng.integers(len(after)))]
        used.add(starts[b])
        need = [c for c in want if have[c] < want[c]]
        need = [need[i] for i in rng.permutation(len(need))]
        need.sort(key=lambda c: have[c] / want[c])
        d, left_out = make(a, b, need)
        if d is None:
            looked.append({"a": a, "b": b, "left_out": left_out})
            continue
        have[d["half"], d["situation"]] += 1
        made.append(d)
        looked.append({"a": a, "b": b, "made": d["duel_id"], "left_out": left_out})
        say(f"{len(made)}/{count} {d['half']}, {d['situation']}: {d['a_label']} -> {d['b_label']}")
    short = {f"{h}:{s}": n - have[h, s] for (h, s), n in want.items() if have[h, s] < n}
    return {
        "set": name,
        "cohort": "discovery",
        "study": "v4",
        "round": 1,
        "created": lab.now(),
        "seed": seed,
        "asked_for": count,
        "policy": POLICY,
        "handover": {"name": hand.DEFAULT.name, "digest": hand.DEFAULT.digest},
        "model": None,
        "source": lab.source_state(),
        "versions": lab.dependency_versions(),
        **(about or {}),
        "unfilled": short,
        "contexts": looked,
        "support": {"duels": len(made), "why": "controlled pairs, balanced by design"},
        "duels": made,
    }


# --------------------------------------------------------------------------- checks


def verify(lab_root: Path, data: dict[str, Any], fmap: dict[str, Any]) -> list[str]:
    """Everything that must hold before anyone listens. An empty list means the set is sound."""
    import json

    import soundfile

    from rdj import reviewset

    bad: list[str] = []
    seen: Counter[str] = Counter()
    for d in data["duels"]:
        say = lambda why, d=d: bad.append(f"{d['duel_id']}: {why}")  # noqa: E731
        for t in songs_of(d):
            f = fmap["family"].get(t)
            seen[f or t] += 1
            if f is None or evidence.partition(f) != "development" or f in fmap["quarantined"]:
                say(f"{t} isn't a development song")
        clips = []
        for arm in d["arms"]:
            path = reviewset.clips_dir(lab_root) / arm["clip"]["file"]
            if not path.exists() or lab.sha256_file(path) != arm["clip"]["sha256"]:
                say(f"{arm['label']}'s clip is missing or changed")
                continue
            x, _ = soundfile.read(path, dtype="float32", always_2d=True)
            clips.append((x.shape[0], reviewset.lufs(x.T), float(np.abs(x).max())))
        if len(clips) == 2:
            if clips[0][0] != clips[1][0]:
                say("the clips differ in length")
            if abs(clips[0][1] - clips[1][1]) > reviewset.LU_TOLERANCE:
                say("the clips differ in loudness")
            if max(c[2] for c in clips) >= 1.0 or min(c[1] for c in clips) < -40:
                say("a clip is silent or clipped")
        if d["arms"][0]["clip"]["sha256"] == d["arms"][1]["clip"]["sha256"]:
            say("both versions are the same file")
        proof = d.get("proof")
        if proof is not None and (not proof["ok"] or proof["other_deck_null_db"] > hand.NULL_DB):
            say("the change isn't limited to one deck")
        if proof is not None and (any(x["deck"] != proof["deck"] for k in ("only_first", "only_second")
               for x in proof["diff"][k]) or proof["diff"]["plan"].keys() - {"stop_beat"}):  # fmt: skip
            say("the plans differ in more than the deck under test")
        if not 0 <= d["changed_ms"][0] < d["changed_ms"][1] <= d["duration_ms"]:
            say("the change isn't inside the clip")
        text = json.dumps(duels._payload(lab_root, "test-verify", data, d))
        if d.get("change_db") is not None and d["change_db"] < MIN_CHANGE_DB:
            say("the difference is too small to hear")
        secrets = [x["plan_id"] for x in d["arms"]] + [
            d["stratum"],
            *([d["situation"]] if d.get("situation") else []),
            '"rule-',
            '"v3',
            '"v4',
            *[f'"{x["label"]}' for x in d["arms"]],
        ]
        if any(s in text for s in secrets):
            say("the page would give a version away")
    bad += [f"family {f} is used {n} times" for f, n in seen.items() if n > 1]
    others = {s["set"]: s for s in duels.load_sets(lab_root) if s["set"] != data["set"]}
    before = {
        fmap["family"].get(t) for s in others.values() for d in s["duels"] for t in songs_of(d)
    }
    bad += [f"family {f} was used in an earlier set" for f in sorted(set(seen) & before)]
    if data.get("families") != fmap["digest"]:
        bad.append("the set was drawn with another family map")
    return bad


def fresh_starts(lab_root: Path, fmap: dict[str, Any]) -> dict[str, str]:
    return cohorts.fresh(lab_root, fmap, "development")


# --------------------------------------------------------------------------- what people said


def songs_of(d: dict[str, Any]) -> list[str]:
    """Every song a pair plays: A, and B or each version's own B."""
    own = [x["b"] for x in d.get("arms") or [] if x.get("b")]
    return list(dict.fromkeys([d["a"], *(own or [d["b"]])]))


def exposure(vote: dict[str, Any], d: dict[str, Any]) -> dict[str, float]:
    """The share of the changed stretch that was played on each side."""
    lo, hi = d["changed_ms"]
    return {s: covered(vote[s]["played"], lo, hi) for s in duels.SIDES}


def missed(vote: dict[str, Any], d: dict[str, Any]) -> list[str]:
    """The parts of the change that weren't played nearly whole on both sides. Parts outside the
    changed stretch are the same in both versions."""
    lo, hi = d["changed_ms"]
    return [
        name
        for name, (x, y) in sorted((d.get("windows_ms") or {}).items())
        if x < hi and y > lo
        and min(covered(vote[s]["played"], x, y) for s in duels.SIDES) < EXPOSED
    ]  # fmt: skip


def keeps(vote: dict[str, Any]) -> tuple[bool, bool] | None:
    """(Would play the left one, the right one), from the second question, or from an answer to
    the first that says so. None when nobody said."""
    said = vote.get("keep") or {"both_good": "both", "both_bad": "neither"}.get(vote["outcome"])
    return {
        "left": (True, False),
        "right": (False, True),
        "both": (True, True),
        "neither": (False, False),
    }.get(said)


def say_heard(lab_root: Path, name: str, who: list[str], said: str, by: str) -> None:
    """Keep a listener's word that they heard every pair of a set in full. Added, never rewritten."""
    if not said.strip() or not by.strip() or not who:
        raise ValueError("who said it, and what they said, are both needed")
    path = Path(lab_root) / "learn" / SAID_HEARD
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {"set": name, "listeners": sorted(who), "said": said, "by": by, "time": lab.now()}
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def said_heard(lab_root: Path, name: str) -> set[str]:
    """The listeners who said they heard every pair of this set in full."""
    path = Path(lab_root) / "learn" / SAID_HEARD
    if not path.exists():
        return set()
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    return {w for r in rows if r["set"] == name for w in r["listeners"]}


def analyze(
    data: dict[str, Any], votes: list[dict[str, Any]], said: Collection[str] = ()
) -> dict[str, Any]:
    """Per listener and half: which version sounded better, and the change in how many they would
    play. Counts, not proof: 12 pairs can only show large effects.

    An answer counts when the page's log shows the change was heard, or when its listener said
    they heard every pair in full (`said`). Both counts are given, so neither hides the other."""
    by_id = {d["duel_id"]: d for d in data["duels"]}
    mine = [v for v in votes if v["duel_id"] in by_id and not v["synthetic"]]
    people = sorted({v["who"] for v in mine})
    logged = {
        (v["who"], v["duel_id"])
        for v in mine
        if min(exposure(v, by_id[v["duel_id"]]).values()) >= EXPOSED
        and not missed(v, by_id[v["duel_id"]])
    }
    heard = logged | {(v["who"], v["duel_id"]) for v in mine if v["who"] in said}
    out: dict[str, Any] = {"set": data["set"], "pairs": len(by_id), "listeners": {}}
    for who in people:
        rows = {}
        for half in data.get("halves") or HALVES:
            got = [v for v in mine if v["who"] == who and by_id[v["duel_id"]]["half"] == half]
            ok = [v for v in got if (who, v["duel_id"]) in heard]
            count: Counter[str] = Counter()
            tags: dict[str, Counter[str]] = {"new": Counter(), "old": Counter()}
            for v in ok:
                new = next(s for s in duels.SIDES if v[s]["label"] == "v4")
                old = "right" if new == "left" else "left"
                name = {new: "new", old: "old"}.get(v["outcome"], v["outcome"])
                count[f"better_{name}" if name in ("new", "old") else name] += 1
                for side, version in ((new, "new"), (old, "old")):
                    tags[version].update(v[side].get("tags") or [])
                k = keeps(v)
                if k is None:
                    count["keep_unknown"] += 1
                    continue
                keep_new, keep_old = k[new == "right"], k[old == "right"]
                count["keep_both" if keep_new and keep_old else "keep_new_only" if keep_new
                      else "keep_old_only" if keep_old else "keep_neither"] += 1  # fmt: skip
            known = sum(count[f"keep_{x}"] for x in ("both", "new_only", "old_only", "neither"))
            delta = (count["keep_new_only"] - count["keep_old_only"]) / known if known else None
            rows[half] = {
                "answers": len(got),
                "heard": len(ok),
                "logged": sum((who, v["duel_id"]) in logged for v in got),
                **dict(sorted(count.items())),
                "resolved": known,
                "delta_keep": None if delta is None else round(delta, 3),
                **{f"tags_{k}": dict(sorted(t.items())) for k, t in tags.items()},
            }
        out["listeners"][who] = rows
    both = [d for d in by_id if len(people) >= 2 and all((w, d) in heard for w in people)]
    out["heard_by_all"] = len(both)
    out["heard_by_all_logged"] = sum(
        len(people) >= 2 and all((w, d) in logged for w in people) for d in by_id
    )
    out["on_their_word"] = sorted(set(said))
    said: dict[str, list[str]] = {}
    for v in mine:
        if (v["who"], v["duel_id"]) in heard:
            how = v["outcome"]
            said.setdefault(v["duel_id"], []).append(v[how]["label"] if how in duels.SIDES else how)
    shared = [x for x in said.values() if len(x) >= 2]
    out["agreement"] = {"pairs": len(shared), "same_answer": sum(len(set(x)) == 1 for x in shared)}
    out["enough"] = (
        len(people) >= 2
        and len(both) >= ENOUGH_CONTEXTS * len(by_id) / 24
        and all(
            r["resolved"] >= ENOUGH_KEEPS for p in out["listeners"].values() for r in p.values()
        )
    )
    out["next"] = (
        "compare the halves, then tune"
        if out["enough"]
        else "wait: too few answers to change anything"
    )
    return out


__all__ = [
    "Contrast",
    "analyze",
    "said_heard",
    "say_heard",
    "build",
    "cells",
    "contrast",
    "find",
    "options",
    "verify",
]
