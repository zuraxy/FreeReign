"""Where rule-3 or rule-4 loses the reels' moments (ENG-040, ENG-058): joint cue recall at each stage and budget.

For every trusted reel transition, is a window within one bar of the reel's cut on *both* sides
still there after cue generation, after the shortlist (budgets 8 / 24 / 48 / all), and after
planning; and at what rank? Next to it, rule-2's own numbers on the same rows. The reels are a
development check that moments a DJ used can be reached. They are not a target to tune to, and
they don't show that a transition sounds good.

Run it on an experiment root (`rdj review prepare`), never on the shared library: it measures the
event inventory of each reel song there. Writes an immutable run in `<lab>/runs/window-recall/`.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
from reel_metric import transitions  # noqa: E402

from rdj import buses, cues, lab, mixsearch, planner, replay, rule4  # noqa: E402
from rdj.labels import load_labels  # noqa: E402
from rdj.store import Library  # noqa: E402

BUDGETS = (8, 24, 48, None)


def rank_of(pairs: list[tuple[float, float]], tr: dict, bar_a: float, bar_b: float) -> int | None:
    for i, (x, y) in enumerate(pairs, 1):
        if (
            replay.bars_off(x, tr["a_window"], bar_a) <= 1
            and replay.bars_off(y, tr["b_window"], bar_b) <= 1
        ):
            return i
    return None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--lab", type=Path, required=True)
    ap.add_argument("--songs-root", type=Path, required=True)
    ap.add_argument("--planner", choices=sorted(mixsearch.POLICIES), default="rule-3")
    args = ap.parse_args()
    policy = mixsearch.POLICIES[args.planner]
    lib = Library(args.lab / "library")
    labels = load_labels(lib)
    report = sorted((lib.root / "_reels" / "_reports").glob("reel-matches-*.json"))[-1]
    trs = [t for t in transitions(json.loads(report.read_text(encoding="utf-8"))) if t["trusted"]]
    views, evs, stems = {}, {}, {}
    for tid in sorted({t[k] for t in trs for k in "ab"}):
        try:
            b = buses.load(lib, args.songs_root, tid, labels)
        except (planner.MissingAnalysis, FileNotFoundError) as e:
            print(f"skip {tid}: {type(e).__name__}", file=sys.stderr)
            continue
        views[tid], evs[tid], stems[tid] = b.view, b.events, b.stem_check["usable"]
    rows, secs = [], {str(b): [] for b in BUDGETS}
    for t in trs:
        if t["a"] not in views or t["b"] not in views:
            continue
        va, vb = views[t["a"]], views[t["b"]]
        row = {"a": t["a"], "b": t["b"]}
        rows.append(row)
        if planner.block_reason(va.labels, vb.labels):
            row["blocked"] = True
            continue
        sa, sb = cues.Side(va, evs[t["a"]]), cues.Side(vb, evs[t["b"]])
        bar = 240 / va.bpm, 240 / vb.bpm
        old = [(p.exit.time_s, p.entry.time_s) for p in planner.plan_pair(va, vb)]
        row["rule2_plans"] = rank_of(old, t, *bar)
        row["rule2_windows"] = rank_of(list(dict.fromkeys(old)), t, *bar)
        for n in BUDGETS:
            keep = rule4.Shortlist() if args.planner == "rule-4" else None
            got = cues.find(sa, sb, budget=n, shortlist=keep)
            at = [(w.exit.anchor.time_s, w.entry.anchor.time_s) for w in got.windows]
            row[f"windows_{n}"] = rank_of(at, t, *bar)
            row[f"log_{n}"] = got.log
        for n in BUDGETS[:3]:
            t0 = time.perf_counter()
            found = policy.plan(
                va,
                evs[t["a"]],
                vb,
                evs[t["b"]],
                stems={"A": stems[t["a"]], "B": stems[t["b"]]},
                budget=n,
            )
            secs[str(n)].append(time.perf_counter() - t0)
            at = [(p.reveal_a.time_s, p.reveal_b.time_s) for p in found.plans]
            row[f"planned_{n}"] = rank_of(list(dict.fromkeys(at)), t, *bar)
            last = [
                (p.reveal_a.time_s, p.reveal_b.time_s) for p in policy.finalists(found.plans, 4)
            ]
            row[f"rendered_{n}"] = rank_of(last, t, *bar)
            if n == cues.WINDOW_BUDGET and at:  # the planner's own first plan, before rendering
                row["first_plan"] = {
                    "exit_bars": replay.bars_off(at[0][0], t["a_window"], bar[0]),
                    "entry_bars": replay.bars_off(at[0][1], t["b_window"], bar[1]),
                }
    keys = ["rule2_windows", *(f"windows_{n}" for n in BUDGETS)]
    keys += [f"{what}_{n}" for what in ("planned", "rendered") for n in BUDGETS[:3]]
    summary = {"usable": len(rows), "blocked": sum("blocked" in r for r in rows)}
    for k in keys:
        ranks = [r[k] for r in rows if r.get(k)]
        summary[k] = {
            "top1": sum(x <= 1 for x in ranks),
            "top5": sum(x <= 5 for x in ranks),
            "top20": sum(x <= 20 for x in ranks),
            "any": len(ranks),
            "median_rank": median(ranks) if ranks else None,
        }
    summary["plan_s"] = {
        k: {
            "p50": round(float(np.percentile(v, 50)), 3),
            "p95": round(float(np.percentile(v, 95)), 3),
        }
        for k, v in secs.items()
        if v
    }
    inputs = {
        "planner": policy.VERSION,
        "report": report.name,
        "budgets": [str(b) for b in BUDGETS],
        "source": lab.source_state(),
    }
    run = lab.Run(args.lab, "window-recall", inputs)
    run.put_json("rows.json", rows)
    run.finish(summary)
    print(json.dumps(summary, indent=1))
    print(run.dir)


if __name__ == "__main__":
    main()
