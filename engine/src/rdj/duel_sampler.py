"""Chooses which duels to ask next: a contextual dueling bandit over rendered options (ENG-028).

It only picks **questions**. Nothing here runs during playback or in a confirmation set. A batch
is made in this order, and every draw is logged with its probability before anyone has heard it:

1. The strata of the batch are fixed: what a duel is about (`SCHEDULE`).
2. A context (a pair of songs) is drawn from families in the cohort's partition that haven't been
   in a duel yet.
3. Options for that stratum are planned and rendered. Broken renders and identical sounds leave.
4. One pair of options is drawn from a mixture of three lanes: 50% strong contenders, 30% where
   the model's bootstraps disagree, 20% uniform. Without a model the first two lanes are empty
   and their share goes to the uniform one, so every pair of options can always be drawn.

The stated probability of a duel is its full mixture probability, over all lanes that could have
drawn it. That is what off-policy estimates need; options that were never possible stay unknown.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Callable
from itertools import combinations
from pathlib import Path
from typing import Any

import numpy as np

from rdj import evidence, lab, preference
from rdj.evidence import FEATURES

POLICY = "duel-mixture-1"
LANES = {"strong": 0.50, "disagree": 0.30, "uniform": 0.20}
SCHEDULE = {"cue": 8, "handover": 6, "technique": 4, "full_plan": 4, "repeat": 2}  # of 24
OPTIONS = 3  # versions rendered per context
TRIES = 10  # contexts looked at per duel before a stratum is given up

Options = Callable[[str, str, str], dict[str, Any]]


def schedule(count: int, rng: np.random.Generator) -> list[str]:
    """The strata of a batch in the proportions of `SCHEDULE`, shuffled."""
    total = sum(SCHEDULE.values())
    exact = {k: count * v / total for k, v in SCHEDULE.items()}
    n = {k: math.floor(v) for k, v in exact.items()}
    for k in sorted(exact, key=lambda k: (n[k] - exact[k], list(SCHEDULE).index(k))):
        if sum(n.values()) < count:
            n[k] += 1
    new = [k for k in SCHEDULE for _ in range(n[k]) if k != "repeat"]
    order = [new[i] for i in rng.permutation(len(new))]
    return order + ["repeat"] * (count - len(order))


def mixture(
    vectors: list[dict[str, float]], model: dict[str, Any] | None
) -> tuple[list[tuple[int, int]], dict[str, np.ndarray], dict[str, float], np.ndarray]:
    """All pairs of options, each lane's distribution over them, the lanes' shares after empty
    ones gave theirs away, and the resulting probability of each pair."""
    pairs = list(combinations(range(len(vectors)), 2))
    if not pairs:
        return [], {}, {}, np.zeros(0)
    weight = {k: np.zeros(len(pairs)) for k in LANES}
    weight["uniform"] += 1.0
    if model is not None:
        x = np.array([[v[k] for k in FEATURES] for v in vectors])
        u, boots = preference.utility(model, x)
        i, j = np.array(pairs).T
        top = u[i] + u[j]
        weight["strong"] = np.exp(np.clip(top - top.max(), -35, 0))
        weight["disagree"] = preference._sigmoid(boots[:, i] - boots[:, j]).std(axis=0)
    lanes, share = {}, {}
    for k, w in weight.items():
        if w.sum() > 1e-9:
            lanes[k], share[k] = w / w.sum(), LANES[k]
    share = {k: v / sum(share.values()) for k, v in share.items()}
    return pairs, lanes, share, sum(share[k] * lanes[k] for k in lanes)


def support(duels: list[dict[str, Any]]) -> dict[str, Any]:
    """How far a batch is from uniform questions: the weights that an off-policy estimate would
    need, and how many answers they are worth."""
    p = [d["sampling"] for d in duels if not d.get("repeat_of")]
    if not p:
        return {"duels": 0}
    w = np.array([1 / (x["eligible_pairs"] * x["p_pair"]) for x in p])
    return {
        "duels": len(p),
        "smallest_probability": round(min(x["p_pair"] for x in p), 4),
        "largest_weight": round(float(w.max()), 3),
        "effective_sample_size": round(float(w.sum() ** 2 / (w**2).sum()), 1),
    }


def build(
    name: str,
    cohort: str,
    count: int,
    seed: int,
    starts: dict[str, str],
    followers: Callable[[str], list[str]],
    options: Options,
    render: Callable[[str, str, list[Any], str], dict[str, Any]],
    model: dict[str, Any] | None = None,
    used: frozenset[str] = frozenset(),
    say: Callable[[str], None] = lambda s: None,
) -> dict[str, Any]:
    """A duel set. `starts` maps the songs that may be drawn to their families, `followers` gives
    the songs that can come after one, `options` plans and measures versions of a pair for a
    stratum (`{"arms": [(candidate, measured)], "left_out": {...}}`) and `render` writes two of
    them as matched clips."""
    rng = np.random.default_rng(seed)
    taken = set(used)
    made: list[dict[str, Any]] = []
    looked: list[dict[str, Any]] = []
    unfilled: dict[str, int] = {}

    def attempt(stratum: str) -> tuple[dict[str, Any], dict[str, Any] | None] | None:
        """One context: what happened, and the duel if it gave one. None when no song is left."""
        first = sorted(t for t, f in starts.items() if f not in taken)
        if not first:
            return None
        a = first[int(rng.integers(len(first)))]
        # One family is one context: whatever comes of it, it isn't drawn again in this batch
        taken.add(starts[a])
        after = sorted({t for t in followers(a) if t in starts and starts[t] not in taken})
        seen: dict[str, Any] = {"stratum": stratum, "a": a, "p_a": round(1 / len(first), 6)}
        if not after:
            return seen | {"left_out": "nothing fresh can follow it"}, None
        b = after[int(rng.integers(len(after)))]
        taken.add(starts[b])
        seen |= {"b": b, "p_b": round(1 / len(after), 6)}
        got = options(a, b, stratum)
        arms = got["arms"]
        seen |= {"options": len(arms), "not_eligible": got.get("left_out", {})}
        vectors = [evidence.features(m) for _, m in arms]
        if len(arms) < 2 or None in vectors:
            return seen | {"left_out": "fewer than two sound versions that differ"}, None
        pairs, lanes, share, p = mixture(vectors, model)
        k = int(rng.choice(len(pairs), p=p))
        i, j = pairs[k] if rng.random() < 0.5 else pairs[k][::-1]
        entry = render(a, b, [arms[i][0], arms[j][0]], stratum)
        if entry["status"] != "ready" or entry["same_sound"]:
            return seen | {"left_out": "the clips couldn't be matched"}, None
        eligible = [
            {
                "plan_ids": [arms[x][1]["plan"]["plan_id"] for x in q],
                "p": round(float(p[n]), 6),
                "lanes": {y: round(float(v[n]), 6) for y, v in lanes.items()},
            }
            for n, q in enumerate(pairs)
        ]
        entry["sampling"] = {
            "policy": POLICY,
            "model": model["model_id"] if model else None,
            "p_context": round(seen["p_a"] * seen["p_b"], 9),
            "eligible_pairs": len(pairs),
            "eligible": eligible,
            "lane_shares": {y: round(v, 6) for y, v in share.items()},
            "p_pair": float(p[k]),
            "not_eligible": got.get("left_out", {}),
        }
        return seen | {"made": entry["duel_id"]}, entry

    strata = schedule(count, rng)
    for stratum in [s for s in strata if s != "repeat"]:
        for _ in range(TRIES):
            got = attempt(stratum)
            if got is None:
                break
            looked.append(got[0])
            if got[1]:
                made.append(got[1] | {"stratum": stratum, "repeat_of": None})
                say(f"{len(made)}: {stratum}, {got[1]['a_label']} -> {got[1]['b_label']}")
                break
        if not looked or "made" not in looked[-1] or looked[-1]["stratum"] != stratum:
            unfilled[stratum] = unfilled.get(stratum, 0) + 1
    n = min(strata.count("repeat"), len(made))
    for i in rng.choice(len(made), size=n, replace=False) if n else []:
        d = made[int(i)]
        again = lab.digest({"repeat": d["duel_id"], "set": name})[:16]
        why = {"policy": "uniform repeat", "p": round(n / len(made), 6)}
        made.append(d | {"duel_id": again, "repeat_of": d["duel_id"], "sampling": why})
    return {
        "set": name,
        "cohort": cohort,
        "created": lab.now(),
        "seed": seed,
        "asked_for": count,
        "policy": POLICY,
        "model": model["model_id"] if model else None,
        "source": lab.source_state(),
        "unfilled": unfilled,
        "contexts": looked,
        "support": support(made),
        "duels": made,
    }


# --------------------------------------------------------------------------- the real engine


class Studio:
    """Plans, renders and measures options for real songs of the experiment root."""

    def __init__(
        self, lab_root: Path, songs_root: Path, device: str = "auto", version: str = "rule-3"
    ):
        from rdj.critic import BeatTracker
        from rdj.device import resolve_device
        from rdj.ingest import select_tracks
        from rdj.labels import load_labels
        from rdj.store import Library

        self.lab_root, self.songs_root = Path(lab_root), Path(songs_root)
        self.version = version  # the planner whose plans are options
        self.library = Library(self.lab_root / "library")
        self.labels = load_labels(self.library)
        self.records = {r["track_id"]: r for r in select_tracks(self.library, "party")}
        self.tracker = BeatTracker(device=resolve_device(device))
        self._views: dict[str, Any] | None = None
        self._decks: dict[str, Any] = {}

    @property
    def views(self) -> dict[str, Any]:
        from rdj import planner

        if self._views is None:
            self._views = {}
            for tid in sorted(self.records):
                try:
                    self._views[tid] = planner.load_view(self.library, tid, self.labels)
                except planner.MissingAnalysis:
                    continue
        return self._views

    def families(self) -> dict[str, str]:
        """The party songs' families, from the one map of the whole library (ENG-060)."""
        from rdj import cohorts

        family = cohorts.freeze(self.lab_root)["family"]
        return {t: family[t] for t in self.records}

    def songs(self) -> list[Any]:
        """Every party song as the next-song selector sees it (ENG-059)."""
        from rdj import focus, labels, next_song

        family, out = self.families(), []
        for tid, v in self.views.items():
            rec = self.records[tid]
            file = self.songs_root / rec["primary_source"]["path"]
            if not file.is_file():
                continue
            moods = (self.library.load_analysis(tid, "style") or {}).get("moods") or {}
            artist = labels.main_artist(rec.get("artists") or v.label)
            out.append(next_song.Song(v, family[tid], focus.year(file), moods, artist))
        return out

    def followers(self, a: str) -> list[str]:
        """What could really come next: the planner's own best next songs."""
        from rdj import planner

        pool = [v for t, v in self.views.items() if t != a]
        return [p.b for p in planner.next_tracks(self.views[a], pool, 20, "hold")]

    def decks(self, a: str, b: str) -> tuple[Any, Any]:
        da, db = self.load(a, b)
        return da, db

    def load(self, *ids: str) -> list[Any]:
        """These songs' decks; every other one is let go (about 300 MB each)."""
        from rdj import buses

        for t in [t for t in self._decks if t not in ids]:
            del self._decks[t]
        for t in ids:
            if t not in self._decks:
                lab.ensure_stems(self.lab_root, t)
                self._decks[t] = buses.load(self.library, self.songs_root, t, self.labels)
        return [self._decks[t] for t in ids]

    def options(self, a: str, b: str, stratum: str) -> dict[str, Any]:
        from rdj import mixsearch, planner, review_export

        left_out: dict[str, int] = {}

        def drop(why: str) -> None:
            left_out[why] = left_out.get(why, 0) + 1

        da, db = self.decks(a, b)
        try:
            usable = {"A": da.stem_check["usable"], "B": db.stem_check["usable"]}
            policy = mixsearch.POLICIES[self.version]
            plans = policy.plan(da.view, da.events, db.view, db.events, usable).plans
            older = planner.plan_pair(da.view, db.view, version="rule-2")
        except planner.RouteBlocked:
            return {"arms": [], "left_out": {"blocked": 1}}
        picked = pick(plans, older, stratum)
        arms, sounds = [], set()
        for p in picked:
            c = mixsearch.measure_plan(p, da, db, self.tracker)
            sound = hashlib.sha256(c.preview.tobytes()).hexdigest()
            if c.rejected:
                drop("defect")
            elif sound in sounds:
                drop("identical")
            else:
                sounds.add(sound)
                detail = {
                    "available": True,
                    "plan": p.to_dict(),
                    "diagnostics": c.diagnostics,
                    "critic": c.critic,
                    "render": c.render_info,
                }
                arms.append((c, review_export.compact(detail)))
        return {"arms": arms, "left_out": left_out}

    def render(self, a: str, b: str, candidates: list[Any], stratum: str) -> dict[str, Any]:
        return matched(self.lab_root, *self.decks(a, b), candidates, stratum)


def matched(
    lab_root: Path,
    da,
    db,
    candidates: list[Any],
    stratum: str,
    labels: list[str] | None = None,
    bs: list[Any] | None = None,
) -> dict[str, Any]:
    """Two versions as clips of the same length and loudness, lined up on the handover. With
    `bs`, each version goes to its own next song."""
    from rdj import review_export, reviewset

    labels = labels or [f"option-{i + 1}" for i in range(len(candidates))]
    ends = bs or [None] * len(candidates)
    arms = [reviewset.Arm(x, c, b=b) for x, c, b in zip(labels, candidates, ends, strict=True)]
    e = reviewset.compare(
        da, db, arms, reviewset.clips_dir(lab_root), "duel", "reveal", name=stratum
    )
    keep = ("a", "b", "a_label", "b_label", "status", "event_ms", "duration_ms", "required_ms")
    return {
        "duel_id": e["comparison_id"],
        **{k: e[k] for k in keep},
        "checks": e["checks"],
        "same_sound": any(x.get("same_as") for x in e["arms"]),
        "arms": [
            {
                "label": x["label"],
                "plan_id": x.get("plan_id"),
                "plan": x.get("plan"),
                "clip": x.get("clip"),
                "measured": review_export.compact(x),
                **({"b": x["b"], "b_label": x["b_label"]} if x.get("b") else {}),
            }
            for x in e["arms"]
        ],
    }


def pick(plans: list[Any], older: list[Any], stratum: str) -> list[Any]:
    """Up to `OPTIONS` versions that differ in what the stratum asks about, and as little else as
    the planner can manage. Plans come best first."""
    moment = lambda p: (p.reveal_a.bar, p.reveal_b.bar)  # noqa: E731
    if stratum == "full_plan":
        return [*plans[:1], *older[:1]]
    if not plans:
        return []
    best: list[Any] = []
    for lead in _leads(plans, stratum, moment):
        out = [lead]
        for p in plans:
            if len(out) == OPTIONS:
                break
            if all(_asks(stratum, p, q, moment) for q in out):
                out.append(p)
        if len(out) >= 2:
            return out
        best = best or out
    return best


def _leads(plans: list[Any], stratum: str, moment) -> list[Any]:
    """The best plan of each moment, good ones first; only bridges have a handover to time."""
    seen: dict[Any, Any] = {}
    for p in plans:
        if stratum != "handover" or p.technique == "bridge":
            seen.setdefault(moment(p), p)
    return list(seen.values())[:12]


def _asks(stratum: str, p: Any, q: Any, moment) -> bool:
    same_moment = moment(p) == moment(q)
    if stratum == "technique":
        return same_moment and p.technique != q.technique
    if p.technique != q.technique or p.matched != q.matched:
        return False
    if stratum == "handover":
        same_start = p.launch_beat == q.launch_beat
        return same_moment and same_start and (p.low != q.low or p.lead != q.lead)
    far = max(abs(x - y) for x, y in zip(moment(p), moment(q), strict=True)) >= 2
    return far and p.steps == q.steps  # cue
