"""How the rule planner behaves across a selection (read-only, ENG-005 baseline record).

For N evenly spaced songs A, ranks every other song as B (`planner.next_tracks`) and summarizes
the top-k plans and the top plan per A: which move wins, tempo gap, Camelot distance, vocal lines
cut through, exit and entry positions, and how many pairs the route rules block. Writes
`<library>/_reports/planner-survey-<date>.json`. No audio is read.

    python scripts/planner_survey.py [--selection party] [--n 50] [--k 10]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rdj import planner  # noqa: E402
from rdj.config import resolve_paths  # noqa: E402
from rdj.ingest import select_tracks  # noqa: E402
from rdj.labels import load_labels  # noqa: E402
from rdj.runner import benchmark_sample  # noqa: E402
from rdj.store import Library  # noqa: E402


def _pct(xs: list[float], q: float) -> float | None:
    if not xs:
        return None
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(q * len(xs)))], 3)


def summarize(plans: list[planner.Plan]) -> dict[str, Any]:
    """Pure: summary numbers over a list of plans."""
    f = [p.features for p in plans]
    gaps = [abs(x["bpm_gap_pct"]) for x in f]
    return {
        "plans": len(plans),
        "moves": dict(Counter(p.move for p in plans)),
        "tempo_gap_pct_p50_p90": [_pct(gaps, 0.5), _pct(gaps, 0.9)],
        "tempo_within_3pct": round(sum(g <= 3 for g in gaps) / len(gaps), 3) if gaps else None,
        "tempo_folded": sum(x["tempo_fold"] != 1.0 for x in f),
        "camelot_distance": dict(sorted(Counter(x["camelot_distance"] for x in f).items())),
        # rule-1 names / rule-2 names
        "a_vocal_through": sum(x.get("a_vocal_through", x.get("a_line_through", False)) for x in f),
        "b_vocal_through": sum(x.get("b_vocal_through", x.get("b_mid_line", False)) for x in f),
        "exit_position_p10_p50_p90": [
            _pct([x["exit_position"] for x in f], q) for q in (0.1, 0.5, 0.9)
        ],
        "entry_bar0": sum(p.entry.bar == 0 for p in plans),
        "score_p10_p50_p90": [_pct([p.score for p in plans], q) for q in (0.1, 0.5, 0.9)],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--selection", default="party", choices=["mvp", "party", "all"])
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--library-root")
    args = ap.parse_args(argv)

    paths = resolve_paths(library_root=args.library_root)
    lib = Library(paths.library_root)
    labels = load_labels(lib)
    views = []
    for rec in select_tracks(lib, args.selection):
        try:
            views.append(planner.load_view(lib, rec["track_id"], labels))
        except planner.MissingAnalysis:
            continue
    by_id = {v.track_id: v for v in views}
    sample = [
        by_id[r["track_id"]]
        for r in benchmark_sample([{"track_id": v.track_id} for v in views], args.n)
    ]

    top_k, top_1, blocked, pairs = [], [], 0, 0
    started = time.perf_counter()
    for a in sample:
        blocked += sum(1 for b in views if b is not a and planner.block_reason(a.labels, b.labels))
        pairs += len(views) - 1
        ranked = planner.next_tracks(a, views, args.k)
        top_k.extend(ranked)
        top_1.extend(ranked[:1])
    seconds = time.perf_counter() - started

    report = {
        "planner_version": planner.PLANNER_VERSION,
        "selection": args.selection,
        "tracks_with_light_results": len(views),
        "songs_a": len(sample),
        "k": args.k,
        "pairs": pairs,
        "blocked_pairs": blocked,
        "seconds_per_song_a": round(seconds / max(1, len(sample)), 2),
        "top_k": summarize(top_k),
        "top_1": summarize(top_1),
    }
    out = paths.library_root / "_reports" / f"planner-survey-{datetime.now(UTC):%Y%m%d}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"report: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
