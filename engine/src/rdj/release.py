"""The release report: may a new planner replace the old one? (ENG-043/044, D4, D13). Fails closed.

It reads only `confirmation` duels: one frozen best transition per planner for each pair of
songs, drawn from a partition that no tuning or learning ever touched, under a protocol written
down before the first vote. Discovery votes, three-way reviews and critic scores can't get in.

Every check must hold, and while the owner's questions in `OPEN` aren't answered the status
stays `hold` whatever the numbers say: the calculations here are proposals. Nothing in this file
changes which planner plays.

D4/D13's win share counts a tie and "both bad" as half. Next to their normal approximation, the
report resamples whole groups of songs with every listener's answers, because one listener's
opinion of one pair, or ten answers about one song, are not independent evidence.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from rdj import evidence, lab

OPEN = ("Q17", "Q18")
OUTCOME = {"tie": 0.5, "both_bad": 0.5, "both_good": 0.5}
LISTENERS = 2
GROUPS = 20  # independent groups of songs: proposed, see `power`
CRITICAL = ("silence_s", "clipping", "seam")
ENDPOINTS = ("hit10", "exit", "entry", "joint")  # reel evidence (Q10): none may drop
Z = 1.96


def protocol(incumbent: str, challenger: str, panel: list[str], pairs: int) -> dict[str, Any]:
    """Written into the set before anybody votes."""
    return {
        "incumbent": incumbent,
        "challenger": challenger,
        "panel": sorted(panel),
        "pairs": pairs,
        "stop": "when every panel member has answered every pair; no look at the result before",
        "exposure": "both versions heard through the whole handover",
        "win_share": "ties and both bad count half",
        "interval": "95%, songs resampled in groups with all listeners, and D4's normal one",
        "reel_endpoints": list(ENDPOINTS),
        "declared": lab.now(),
    }


def _share(v: dict[str, Any], challenger: str) -> float:
    if v["outcome"] in OUTCOME:
        return 0.5
    return float(v[v["outcome"]]["label"] == challenger)


def _interval(per_group: list[float], seed: int, n: int = 4000) -> tuple[float, float]:
    g = np.array(per_group)
    rng = np.random.default_rng(seed)
    boot = g[rng.integers(0, len(g), (n, len(g)))].mean(axis=1)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return float(lo), float(hi)


def report(
    data: dict[str, Any] | None,
    votes: list[dict[str, Any]],
    family: dict[str, str],
    reel: dict[str, Any] | None,
    benchmark: str | None,
    approved_by: str | None = None,
    seed: int = 0,
) -> dict[str, Any]:
    """`reel` is `{"benchmark": digest, "planners": {version: {endpoint: share}}}` and
    `benchmark` the digest that it must have been measured on."""
    checks: dict[str, dict[str, Any]] = {}

    def check(name: str, ok: bool, why: str) -> None:
        checks[name] = {"ok": bool(ok), "why": why}

    p = (data or {}).get("protocol")
    ds = [d for d in (data or {}).get("duels", []) if not d.get("repeat_of")]
    ok = bool(p) and data["cohort"] == "confirmation" and data["created"] >= p["declared"]
    check("protocol", ok, "declared before the set" if ok else "no confirmation set with a plan")
    if not p:
        return _out(checks, None)
    new, old = p["challenger"], p["incumbent"]

    def complete(d: dict[str, Any]) -> bool:
        return {a["label"] for a in d["arms"] if a.get("clip")} == {new, old}

    good = [d for d in ds if complete(d)]
    n_same = sum(bool(d.get("same_sound")) for d in good)
    check(
        "both_versions",
        len(good) == len(ds) == p["pairs"],
        f"{len(good)} of {p['pairs']} planned pairs have both versions",
    )
    check("different", n_same == 0 and bool(good), f"{n_same} pairs sound identical")
    bad = [
        d["duel_id"]
        for d in good
        for a in d["arms"]
        if a["label"] == new
        and set(CRITICAL) & set((a["measured"].get("diagnostics") or {}).get("faults") or {})
    ]
    check("no_broken_audio", bool(good) and not bad, f"{len(bad)} broken new versions")

    by_id = {d["duel_id"]: d for d in good}
    usable: dict[tuple[str, str], dict[str, Any]] = {}
    left_out: dict[str, int] = {}
    for v in sorted(votes, key=lambda v: (v["time"], v["vote_id"])):
        why = evidence.duel_problems(v)
        if not v.get("heard"):
            why.append("partial")  # stricter than for learning: see `exposure` in the plan
        if v.get("cohort") != "confirmation" or v["duel_id"] not in by_id:
            why.append("not_confirmation")
        elif v["time"] < p["declared"]:
            why.append("before_the_plan")
        elif v["who"] not in p["panel"]:
            why.append("not_on_the_panel")
        elif (v["who"], v["duel_id"]) in usable:
            why.append("duplicate")
        for w in why:
            left_out[w] = left_out.get(w, 0) + 1
        if not why:
            usable[(v["who"], v["duel_id"])] = v
    want = len(p["panel"]) * p["pairs"]
    check("every_answer", want and len(usable) == want, f"{len(usable)} of {want} answers in")

    per_listener, shares = {}, []
    for who in p["panel"]:
        mine = [_share(v, new) for (w, _), v in usable.items() if w == who]
        share = round(float(np.mean(mine)), 4) if mine else None
        per_listener[who] = {"answers": len(mine), "win_share": share}
        shares += mine
    group = evidence.components(
        [tuple(family.get(t, t) for t in (d["a"], d["b"])) for d in by_id.values()]
    )
    per_group: dict[str, list[float]] = {}
    for (_, did), v in usable.items():
        first = by_id[did]["a"]
        per_group.setdefault(group[family.get(first, first)], []).append(_share(v, new))
    heard = [x for x in per_listener.values() if x["answers"]]
    enough = len(per_group) >= GROUPS and len(heard) >= LISTENERS
    check(
        "enough",
        enough,
        f"{len(per_group)} of {GROUPS} song groups, {len(heard)} of {LISTENERS} listeners",
    )
    stats: dict[str, Any] = {"answers": len(usable), "left_out": left_out, "win_share": None}
    ok, why = False, "nothing to calculate"
    if shares:
        rate, n = float(np.mean(shares)), len(shares)
        half = Z * math.sqrt(rate * (1 - rate) / n)
        lo, hi = _interval([float(np.mean(g)) for g in per_group.values()], seed)
        stats |= {
            "win_share": round(rate, 4),
            "grouped_interval": [round(lo, 4), round(hi, 4)],
            "normal_interval": [round(rate - half, 4), round(rate + half, 4)],
            "decisive": sum(s != 0.5 for s in shares),
            "both_bad": sum(v["outcome"] == "both_bad" for v in usable.values()),
        }
        flat = hi - lo < 1e-9 or half < 1e-9
        ok = enough and not flat and min(lo, rate - half) > 0.5
        why = "the interval has no width, so it says nothing" if flat else f"from {lo:.1%}"
    check("win_share_above_half", ok, why)

    check_reel(check, reel, benchmark, new, old)
    check("approved", bool(approved_by), f"by {approved_by}" if approved_by else "nobody yet")
    return _out(checks, stats | {"per_listener": per_listener}) | {"protocol": p}


def reel_report(rows: list[dict[str, Any]], benchmark: str) -> dict[str, Any]:
    """The reel endpoints as `check_reel` takes them. Each row is one planner's one best plan for
    one real transition: B's `rank` among the next songs, and how many bars its exit and entry are
    off. Nothing found counts as a miss, and `joint` needs both within a bar in that same plan."""
    by: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        by.setdefault(r["planner"], []).append(r)
    met = {k: sorted((r["a"], r["b"], str(r.get("reel"))) for r in rs) for k, rs in by.items()}
    if len({tuple(m) for m in met.values()}) > 1:
        raise ValueError("the planners must have met the same transitions")
    near = lambda x: x is not None and x <= 1.0  # noqa: E731
    out = {}
    for who, rs in by.items():
        hits = {
            "hit10": (r["rank"] is not None and r["rank"] <= 10 for r in rs),
            "exit": (near(r["exit_bars"]) for r in rs),
            "entry": (near(r["entry_bars"]) for r in rs),
            "joint": (near(r["exit_bars"]) and near(r["entry_bars"]) for r in rs),
        }
        out[who] = {"pairs": len(rs)} | {k: round(sum(x) / len(rs), 4) for k, x in hits.items()}
    return {"benchmark": benchmark, "planners": out}


def check_reel(check, reel: dict[str, Any] | None, benchmark: str | None, new: str, old: str):
    if not reel or not benchmark or reel.get("benchmark") != benchmark:
        return check("no_reel_loss", False, "not measured on the current benchmark")
    a, b = (reel["planners"].get(x) or {} for x in (new, old))
    missing = [e for e in ENDPOINTS if a.get(e) is None or b.get(e) is None]
    worse = [e for e in ENDPOINTS if e not in missing and a[e] < b[e]]
    why = f"missing {', '.join(missing)}" if missing else f"worse: {', '.join(worse) or 'none'}"
    return check("no_reel_loss", not missing and not worse, why)


def _out(checks: dict[str, Any], stats: dict[str, Any] | None) -> dict[str, Any]:
    return {
        "status": "hold",
        "would_pass_as_proposed": len(checks) > 1 and all(c["ok"] for c in checks.values()),
        "open_questions": list(OPEN),
        "checks": checks,
        "result": stats,
        "playing": "the incumbent stays; nothing is switched by this report",
    }


def power(
    share: float,
    ties: float = 0.3,
    listeners: int = 2,
    agreement: float = 0.5,
    sizes: tuple[int, ...] = (20, 40, 60, 80, 120, 160, 240),
    runs: int = 2000,
    seed: int = 0,
) -> dict[int, float]:
    """Chance that the grouped interval excludes 50% for a true win share, per number of pairs.
    `agreement` is how often the second listener just shares the first one's taste."""
    rng = np.random.default_rng(seed)
    win = (share - ties / 2) / (1 - ties)  # among decided answers
    if not 0 <= win <= 1:
        raise ValueError("that win share isn't possible with so many ties")
    out = {}
    for n in sizes:
        own = rng.random((runs, n, listeners)) < win
        follow = rng.random((runs, n, listeners)) < agreement
        own = np.where(follow, own[..., :1], own).astype(float)
        own[rng.random((runs, n, listeners)) < ties] = 0.5
        g = own.mean(axis=2)
        lo = g.mean(axis=1) - Z * g.std(axis=1, ddof=1) / math.sqrt(n)
        out[n] = round(float((lo > 0.5).mean()), 3)
    return out


__all__ = ["ENDPOINTS", "OPEN", "power", "protocol", "report"]
