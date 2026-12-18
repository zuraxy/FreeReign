"""What people's answers say, as rows a model may learn from (ENG-015/047). Pure Python + numpy.

Three kinds of evidence, never mixed into one label:

- **preference**: blind two-version duels (D13 outcomes). Left or right is a direction, a tie is
  half. "Both bad" has no direction.
- **favorites**: hearts in complete blind three-way reviews. Exploratory. One or two hearts put
  each favorite over each other version; all pairs of one review weigh 1 together.
- **acceptance**: ✓ alone or ✗ alone on a version, and both versions of a "both bad" duel. ✓ and ✗
  together are mixed feedback, and no verdict is no verdict: neither becomes a label. Winning a
  duel isn't acceptance.

Features come from a version's stored measurements (what was rendered), never from its planner's
name, score, place on the screen or file. Songs that belong together (the same song in two
edits, or songs mixed into each other in a reel) form a **family**. A family belongs to one
partition for good, so nothing learned from a song is tested on it.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Any

from rdj import diagnostics, review_export

EXTRACTION = "pref-2"  # bump when a feature or a labeling rule changes: old models stop loading
OVERLAP_MOVES = frozenset({"blend", "filter_fade", "bridge"})
EFFECT_MOVES = frozenset({"echo_out", "wash_out", "brake", "reset"})
FAULTS = {
    "pulse_faults": ("double_beat", "beat_hole", "drift_ms"),
    "cut_lines": ("a_line_clipped_s", "b_line_clipped_s"),
    "voices_compete": ("voices_compete_s",),
    "low_faults": ("low_hole", "double_bass", "low_cancelled"),
    "harmony": ("harmony",),
    "sound_faults": ("clipping", "silence_s", "limited_share", "seam", "level_drop_db"),
}
FEATURES = (
    *FAULTS,
    "bass_gap",  # beats without a low end, planned or not
    "beat_push",  # how far the new beat lands from the old one's grid
    "unverified",  # groups that couldn't be checked
    "length",  # log2 of the changed stretch's seconds
    "length_x_voices",
    "overlap",
    "effect",
)
PARTITIONS = (("development", 0.70), ("validation", 0.15), ("confirmation", 0.15))


def features(measured: dict[str, Any] | None) -> dict[str, float] | None:
    """The features of one version, or None when it wasn't (fully) measured."""
    if not measured or not measured.get("available"):
        return None
    d, plan = measured["diagnostics"], measured["plan"]
    length = (measured.get("render") or {}).get("segment_s")
    if d.get("version") != diagnostics.VERSION or d.get("faults") is None or not length:
        return None
    price = diagnostics.PRICE
    cost = {k: min(price[k][0] * v, price[k][1]) / price[k][1] for k, v in d["faults"].items()}
    out = {name: sum(cost.get(k, 0.0) for k in keys) for name, keys in FAULTS.items()}
    long = math.log2(max(float(length), 0.25) + 1.0)
    compete = float((d.get("lead") or {}).get("compete_s") or 0.0)
    out["bass_gap"] = min(float((d.get("low") or {}).get("hole_beats") or 0.0), 16.0) / 4.0
    out["beat_push"] = min(abs(float((d.get("pulse") or {}).get("offset_ms") or 0.0)), 100) / 50
    out["unverified"] = float(len(d.get("unverified") or []))
    out["length"] = long
    out["length_x_voices"] = long * min(compete, 8.0) / 4.0
    out["overlap"] = float(plan.get("move") in OVERLAP_MOVES)
    out["effect"] = float(plan.get("move") in EFFECT_MOVES)
    return {k: round(float(out[k]), 6) for k in FEATURES}


# --------------------------------------------------------------------------- families


def _song(title: str, artists: str) -> str:
    """One name for the edits of a song: no brackets, no "- Remastered 2011", first artist."""
    t = re.sub(r"[(\[].*?[)\]]", " ", title.lower()).split(" - ")[0]
    first = re.split(r",|&| x | feat", artists.lower())[0]
    return re.sub(r"\W+", "", first) + "|" + re.sub(r"\W+", "", t)


def families(tracks: list[dict[str, Any]], links: list[tuple[str, str]] = ()) -> dict[str, str]:
    """Track ID → family. `links` join tracks, such as songs mixed into each other in a reel."""
    up: dict[str, str] = {t["track_id"]: t["track_id"] for t in tracks}

    def root(x: str) -> str:
        while up[x] != x:
            up[x] = up[up[x]]
            x = up[x]
        return x

    def join(x: str, y: str) -> None:
        if x in up and y in up:
            lo, hi = sorted((root(x), root(y)))
            up[hi] = lo

    by_song: dict[str, str] = {}
    for t in sorted(tracks, key=lambda t: t["track_id"]):
        tid = t["track_id"]
        join(by_song.setdefault(_song(t.get("title") or tid, t.get("artists") or ""), tid), tid)
    for a, b in links:
        join(a, b)
    return {t: root(t) for t in up}


def partition(family: str) -> str:
    """Fixed for good by the family's ID, so it can't drift towards the results."""
    u = int(hashlib.sha256(f"rdj-partition-1:{family}".encode()).hexdigest()[:12], 16) / 16**12
    for name, share in PARTITIONS:
        if u < share:
            return name
        u -= share
    return PARTITIONS[-1][0]


def components(pairs: list[tuple[str, str]]) -> dict[str, str]:
    """Family → group, where families that were ever heard together share a group."""
    up: dict[str, str] = {}

    def root(x: str) -> str:
        up.setdefault(x, x)
        while up[x] != x:
            x = up[x]
        return x

    for a, b in pairs:
        lo, hi = sorted((root(a), root(b)))
        up[hi] = lo
    return {x: root(x) for x in sorted(up)}


# --------------------------------------------------------------------------- rows


@dataclass(frozen=True)
class Row:
    """One answer. For a pair `x` is left minus right; for acceptance it is the version's own."""

    id: str
    x: tuple[float, ...]
    y: float
    group: str
    listener: str
    weight: float = 1.0
    first: float = 0.0  # +1 the left one was played first, -1 the right one, 0 unknown
    rule: float | None = None  # rule score difference, when one planner made both
    move: tuple[str, str] = ("", "")


@dataclass(frozen=True)
class Dataset:
    target: str
    rows: list[Row]
    excluded: dict[str, int]
    seen: int
    both_bad: int = 0

    @property
    def digest(self) -> str:
        blob = json.dumps(
            [
                EXTRACTION,
                self.target,
                sorted((r.id, r.x, r.y, r.weight, r.group) for r in self.rows),
            ]
        )
        return hashlib.sha256(blob.encode()).hexdigest()


def _vector(f: dict[str, float]) -> tuple[float, ...]:
    return tuple(f[k] for k in FEATURES)


def _minus(a: dict[str, float], b: dict[str, float]) -> tuple[float, ...]:
    return tuple(round(a[k] - b[k], 6) for k in FEATURES)


def _rule(left: dict[str, Any], right: dict[str, Any]) -> float | None:
    p, q = left["plan"], right["plan"]
    if p.get("planner_version") != q.get("planner_version") or None in (
        p.get("score"),
        q.get("score"),
    ):
        return None  # planners score on different scales
    return round(float(p["score"]) - float(q["score"]), 6)


def _grouped(rows: list[tuple[dict[str, Any], tuple[str, str]]]) -> list[Row]:
    group = components([pair for _, pair in rows])
    return [Row(**kw, group=group[pair[0]]) for kw, pair in rows]


KEPT = {"left": ("left",), "right": ("right",), "both": ("left", "right"), "neither": ()}
KEEP_OF = {"both_good": "both", "both_bad": "neither"}


def tried(v: dict[str, Any]) -> bool:
    """Some of the part that changes was played in both versions. How much is the listener's call;
    `coverage` keeps the number, and a release check still asks for all of it."""
    return bool(v.get("heard")) or all(v[s].get("coverage", 0) > 0 for s in ("left", "right"))


def duel_problems(v: dict[str, Any]) -> list[str]:
    """Why a vote can't be used for learning or for a release decision."""
    why = []
    if v.get("synthetic"):
        why.append("synthetic")
    if not tried(v):
        why.append("unheard")
    if v.get("repeat_of"):
        why.append("repeat")
    if v.get("same_sound"):
        why.append("identical")
    return why


def from_duels(votes: list[dict[str, Any]], family: dict[str, str]) -> tuple[Dataset, list]:
    """Preference rows of blind duels, and the acceptance rows that "both bad" and "both good"
    imply. A win implies none: the better one of two can still be bad. Where the listener also
    said which ones they would play, that is the acceptance."""
    out, verdicts, left_out = [], [], Counter()
    both_bad = 0
    done: set[tuple[str, str]] = set()
    for v in sorted(votes, key=lambda v: (v["time"], v["vote_id"])):
        why = duel_problems(v)
        if (v["listener"], v["duel_id"]) in done:
            why.append("duplicate")
        if not v.get("blind"):
            why.append("not_blind")
        left, right = v["left"]["measured"], v["right"]["measured"]
        fl, fr = features(left), features(right)
        if fl is None or fr is None:
            why.append("unmeasured")
        if why:
            left_out.update(why)
            continue
        done.add((v["listener"], v["duel_id"]))
        pair = tuple(family.get(t, t) for t in (v["a"], v["b"]))
        said = v.get("keep") if v.get("keep") in KEPT else KEEP_OF.get(v["outcome"])
        if said:
            for side, f in (("left", fl), ("right", fr)):
                good = float(side in KEPT[said])
                kw = {"id": f"{v['vote_id']}:{side}", "x": _vector(f), "y": good}
                verdicts.append((kw | {"listener": v["listener"]}, pair))
        if v["outcome"] == "both_bad":
            both_bad += 1
            continue
        kw = {
            "id": v["vote_id"],
            "x": _minus(fl, fr),
            "y": {"left": 1.0, "right": 0.0, "tie": 0.5, "both_good": 0.5}[v["outcome"]],
            "listener": v["listener"],
            "first": {"left": 1.0, "right": -1.0}.get(v.get("first_play"), 0.0),
            "rule": _rule(left, right),
            "move": (left["plan"].get("move") or "", right["plan"].get("move") or ""),
        }
        out.append((kw, pair))
    data = Dataset(
        "preference", _grouped(out), dict(sorted(left_out.items())), len(votes), both_bad
    )
    return data, verdicts


def _pair(review: dict[str, Any], family: dict[str, str]) -> tuple[str, str]:
    """An export names songs by key; `family` may be keyed the same way."""
    return tuple(family.get(t, t) for t in review["tracks"])


def favorites(reviews: list[dict[str, Any]], family: dict[str, str]) -> Dataset:
    out, left_out = [], Counter()
    for r in reviews:
        if not r["eligible"]:
            left_out.update(r["excluded"])
            continue
        arms = {a["name"]: a for a in r["arms"]}
        edges = review_export.edges(r)
        if not edges:
            left_out["no_direction"] += 1
            continue
        for e in edges:
            w, x = arms[e["winner_name"]], arms[e["loser_name"]]
            fw, fx = features(w["measured"]), features(x["measured"])
            if fw is None or fx is None:
                left_out["unmeasured"] += 1
                continue
            # A fixed winner-first order would hide any lean to one place, so order by place
            flip = e["winner_name"] > e["loser_name"]
            one, two = (x, w) if flip else (w, x)
            first = {one["name"]: 1.0, two["name"]: -1.0}.get(r["first_play"], 0.0)
            kw = {
                "id": f"{r['review_id']}:{one['name']}{two['name']}",
                "x": _minus(fx, fw) if flip else _minus(fw, fx),
                "y": 0.0 if flip else 1.0,
                "weight": e["weight"],
                "listener": r["reviewer"],
                "first": first,
                "rule": _rule(one["measured"], two["measured"]),
                "move": tuple(a["measured"]["plan"].get("move") or "" for a in (one, two)),
            }
            out.append((kw, _pair(r, family)))
    return Dataset("favorites", _grouped(out), dict(sorted(left_out.items())), len(reviews))


def acceptance(
    reviews: list[dict[str, Any]], family: dict[str, str], verdicts: list = ()
) -> Dataset:
    out, left_out = list(verdicts), Counter()
    for r in reviews:
        if not r["eligible"]:
            left_out.update(r["excluded"])
            continue
        for a in r["arms"]:
            good, bad = a["marks"]["good"], a["marks"]["bad"]
            f = features(a["measured"])
            if good == bad:
                left_out["mixed" if good else "no_verdict"] += 1
            elif f is None:
                left_out["unmeasured"] += 1
            else:
                kw = {"id": f"{r['review_id']}:{a['name']}", "x": _vector(f), "y": float(good)}
                out.append((kw | {"listener": r["reviewer"]}, _pair(r, family)))
    return Dataset("acceptance", _grouped(out), dict(sorted(left_out.items())), len(reviews))


def folds(rows: list[Row], k: int) -> list[list[int]]:
    """Row indices in up to `k` folds, whole groups only, largest groups first."""
    sizes = Counter(r.group for r in rows)
    k = min(k, len(sizes))
    put: dict[str, int] = {}
    load = [0] * k
    for g, n in sorted(sizes.items(), key=lambda x: (-x[1], x[0])):
        i = load.index(min(load))
        put[g] = i
        load[i] += n
    return [[i for i, r in enumerate(rows) if put[r.group] == f] for f in range(k)]
