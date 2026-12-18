"""Rule-3 against rule-2 on song pairs nobody tuned on (ENG-040/047): rendered and measured.

Pairs come from the `validation` partition (`evidence.partition`): a seeded random first song, and
a random one of the planner's own twenty best next songs. Every family is used once, so pairs are
independent. Both planners' best transitions are rendered at unity and measured the same way.

Read the result with care. Rule-3 picks its finalist **with** these diagnostics, so being better
on them shows that the search works, not that it sounds better. The followers are ranked by
rule-2, which favors rule-2. Only listeners can say which is better.

    python scripts/planner_eval.py --lab ~/freereign-local-review --pairs 40 --seed 20261216
"""

from __future__ import annotations

import argparse
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np  # noqa: E402

from rdj import evidence, lab, reviewset  # noqa: E402
from rdj.duel_sampler import Studio  # noqa: E402
from rdj.learn_cli import touched  # noqa: E402

PLANNERS = ("rule-2", "rule-3")  # (older, newer); --planners picks others


def row(arm, seconds: float) -> dict:
    if arm.candidate is None:
        return {"made": False, "why": arm.reason, "seconds": round(seconds, 2)}
    c = arm.candidate
    plan = c.plan.to_dict()
    return {
        "made": True,
        "rejected": bool(c.rejected),
        "plan_id": c.plan.plan_id,
        "move": plan.get("move"),
        "steps": plan.get("steps"),
        "segment_s": c.render_info.get("segment_s"),
        "critic_faults": sorted(c.critic["faults"]),
        "critic_score": c.critic.get("score"),
        "faults": c.diagnostics["faults"],
        "penalty": c.diagnostics["penalty"],
        "unverified": sorted(c.diagnostics["unverified"]),
        "compete_s": (c.diagnostics.get("lead") or {}).get("compete_s"),
        "seconds": round(seconds, 2),
    }


def interval(d: np.ndarray, seed: int) -> list[float]:
    rng = np.random.default_rng(seed)
    boot = d[rng.integers(0, len(d), (4000, len(d)))].mean(axis=1)
    return [round(float(x), 3) for x in np.percentile(boot, [2.5, 97.5])]


def summary(rows: list[dict], seed: int, planners: tuple[str, str] = PLANNERS) -> dict:
    old, new = planners
    name = f"{new.replace('-', '')}_minus_{old.replace('-', '')}"
    out: dict = {"pairs": len(rows)}
    for p in planners:
        got = [r[p] for r in rows if r[p]["made"]]
        sec = [r[p]["seconds"] for r in rows]
        out[p] = {
            "made": len(got),
            "broken": sum(x["rejected"] for x in got),
            "moves": dict(Counter(x["move"] for x in got).most_common()),
            "critic_clean": sum(not x["critic_faults"] for x in got),
            "critic_faults": dict(Counter(f for x in got for f in x["critic_faults"])),
            "diagnostic_clean": sum(not x["faults"] for x in got),
            "diagnostic_faults": dict(Counter(f for x in got for f in x["faults"])),
            "unverified": dict(Counter(f for x in got for f in x["unverified"])),
            "segment_s_median": round(float(np.median([x["segment_s"] for x in got])), 2),
            "seconds_p50_p95": [round(float(x), 1) for x in np.percentile(sec, [50, 95])],
        }
    both = [r for r in rows if all(r[p]["made"] for p in planners)]
    diffs = {
        "penalty": lambda x: x["penalty"],
        "any_critic_fault": lambda x: float(bool(x["critic_faults"])),
        "any_diagnostic_fault": lambda x: float(bool(x["faults"])),
    }
    out[name] = {"pairs": len(both)}
    for k, f in diffs.items():
        d = np.array([f(r[new]) - f(r[old]) for r in both], float)
        out[name][k] = {"mean": round(float(d.mean()), 3), "ci": interval(d, seed)}
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--lab", required=True)
    ap.add_argument("--songs-root", required=True)
    ap.add_argument("--pairs", type=int, default=40)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--device", default="auto")
    ap.add_argument("--planners", default=",".join(PLANNERS), help="older,newer")
    args = ap.parse_args()
    planners = tuple(args.planners.split(","))
    root = Path(args.lab).expanduser()
    studio = Studio(root, Path(args.songs_root).expanduser(), args.device)
    family = studio.families()
    used = touched(root, family)
    starts = {t: f for t, f in family.items() if t in studio.views}
    starts = {t: f for t, f in starts.items() if evidence.partition(f) == "validation"}
    rng = np.random.default_rng(args.seed)
    rows: list[dict] = []
    while len(rows) < args.pairs:
        first = sorted(t for t, f in starts.items() if f not in used)
        if not first:
            break
        a = first[int(rng.integers(len(first)))]
        used.add(starts[a])
        after = sorted(t for t in studio.followers(a) if t in starts and starts[t] not in used)
        if not after:
            continue
        b = after[int(rng.integers(len(after)))]
        used.add(starts[b])
        decks = studio.decks(a, b)
        got = {"a": a, "b": b}
        for p in planners:
            t0 = time.perf_counter()
            got[p] = row(reviewset.version_arm(p, *decks, studio.tracker), time.perf_counter() - t0)
        rows.append(got)
        print(len(rows), *(f"{p}: {got[p].get('move')} {got[p].get('penalty')}" for p in planners))
        sys.stdout.flush()
    inputs = {
        "seed": args.seed,
        "pairs": args.pairs,
        "planners": planners,
        "source": lab.source_state(),
    }
    run = lab.Run(root, "planner-eval", inputs)
    report = summary(rows, args.seed, planners)
    run.put_json("report.json", report)
    run.put_json("rows.json", rows)
    run.finish({"pairs": len(rows)})
    for k, v in report.items():
        print(k, v)
    print(run.dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
