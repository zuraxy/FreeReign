"""Reel benchmark (ENG-035 + ENG-009): which reel transitions to trust, and how close a planner
comes to them.

1. **Trust (ENG-035).** The reel matcher (`reel_match.py`, E18) gives, per reel, the library songs
   it heard and where. Adjacent segments of two different songs are one transition A → B. It is
   trusted only on its own evidence, with no listener: both segments rest on at least
   `MIN_ANCHORS` anchors (each anchor = a rare 3-word phrase heard at the right time), neither has
   an alternate (a second song scoring within 10%), both play at a plausible speed, and the gap
   between them is short. The two speeds need not agree: a DJ pitches each song on its own.
2. **Metric (ENG-009).** Per trusted transition, per planner: **hit@10**, B among the planner's top
   10 next songs for A out of the pool (the party set plus the reels' songs), and B's rank;
   **cut**: does the planner's best A → B plan leave A, and enter B, near where the reel did? The
   matcher sees lyrics, so a segment ends at its last sung anchor and the cut lies somewhere in the
   gap after it; the reel's cut is the window [A's last anchor, + the gap] in A (and the mirror
   window in B), and the error is the distance in bars to that window (0 = inside it).

Reads `library/_reels/_reports/reel-matches-<date>.json` (the newest) and the light tier. Writes
`library/_reports/reel-metric-<date>.json` and `.csv`: labels and numbers only, never lyrics.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from statistics import median
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rdj import planner  # noqa: E402
from rdj.config import resolve_paths  # noqa: E402
from rdj.ingest import select_tracks  # noqa: E402
from rdj.labels import load_labels  # noqa: E402
from rdj.store import Library  # noqa: E402

MIN_ANCHORS = 5
SPEED_RANGE = (0.8, 1.3)
MAX_GAP_S = 20.0  # reel seconds between A's last anchor and B's first
NEAR_BARS = (1, 4, 8)  # cut errors reported as "within N bars"
TOP_K = 10


def transitions(report: dict[str, Any]) -> list[dict[str, Any]]:
    """Adjacent segments of two different songs, with the trust verdict and its reasons."""
    out = []
    for reel in report["reels"]:
        segs = sorted(reel.get("segments", []), key=lambda s: s["reel_start"])
        for sa, sb in zip(segs, segs[1:], strict=False):
            if sa["track_id"] == sb["track_id"]:
                continue
            gap = sb["reel_start"] - sa["reel_end"]
            why = []
            if min(sa["anchors"], sb["anchors"]) < MIN_ANCHORS:
                why.append("few_anchors")
            if sa.get("alternates") or sb.get("alternates"):
                why.append("ambiguous")
            if not all(SPEED_RANGE[0] <= s["speed"] <= SPEED_RANGE[1] for s in (sa, sb)):
                why.append("speed_range")
            if gap > MAX_GAP_S:
                why.append("long_gap")
            if gap < -2.0:
                why.append("overlapping_matches")
            out.append(
                {
                    "reel": reel.get("reel"),
                    "a": sa["track_id"],
                    "b": sb["track_id"],
                    "a_label": sa.get("label", ""),
                    "b_label": sb.get("label", ""),
                    # the cut window in each song's own seconds
                    "a_window": (sa["track_end"], sa["track_end"] + max(gap, 0.0) * sa["speed"]),
                    "b_window": (
                        sb["track_start"] - max(gap, 0.0) * sb["speed"],
                        sb["track_start"],
                    ),
                    "gap_s": round(gap, 2),
                    "speeds": (sa["speed"], sb["speed"]),
                    "trusted": not why,
                    "distrust": why,
                }
            )
    return out


def bars_off(t: float, window: tuple[float, float], bar_s: float) -> float:
    lo, hi = window
    d = lo - t if t < lo else t - hi if t > hi else 0.0
    return round(d / bar_s, 2)


def score_one(
    tr: dict[str, Any],
    a: planner.TrackView,
    b: planner.TrackView,
    pool: list[planner.TrackView],
    version: str,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    ranked = planner.next_tracks(a, pool, k=len(pool), version=version)
    order = [p.b for p in ranked]
    rank = order.index(b.track_id) + 1 if b.track_id in order else None
    plans = planner.plan_pair(a, b, version=version)
    row: dict[str, Any] = {
        "planner": version,
        "reel": tr["reel"],
        "a": a.label,
        "b": b.label,
        "candidates": len(order),
        "b_rank": rank,
        f"hit_at_{TOP_K}": rank is not None and rank <= TOP_K,
    }
    # the tempo each song played at in the reel: a beat-matched change has these equal (or 2×)
    ta, tb = a.bpm * tr["speeds"][0], b.bpm * tr["speeds"][1]
    row["reel_tempo_gap_pct"] = planner.tempo_gap(ta, tb)[0]
    if plans:
        best = plans[0]
        a_bar, b_bar = 4 * 60.0 / a.bpm, 4 * 60.0 / b.bpm
        row |= {
            "move": best.move,
            "exit_bars_off": bars_off(best.exit.time_s, tr["a_window"], a_bar),
            "entry_bars_off": bars_off(best.entry.time_s, tr["b_window"], b_bar),
            # the best any of its plans for this pair gets (is the reel's cut on its menu?)
            "exit_bars_off_any": min(bars_off(p.exit.time_s, tr["a_window"], a_bar) for p in plans),
            "entry_bars_off_any": min(
                bars_off(p.entry.time_s, tr["b_window"], b_bar) for p in plans
            ),
        }
    row["seconds"] = round(time.perf_counter() - t0, 1)
    return row


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(rows)
    if not n:
        return {"transitions": 0}
    ranks = [r["b_rank"] for r in rows if r["b_rank"]]
    s: dict[str, Any] = {
        "transitions": n,
        f"hit_at_{TOP_K}": round(sum(r[f"hit_at_{TOP_K}"] for r in rows) / n, 3),
        "b_rank_median": median(ranks) if ranks else None,
        "candidates_median": median(r["candidates"] for r in rows),
    }
    for side in ("exit", "entry"):
        for key in (f"{side}_bars_off", f"{side}_bars_off_any"):
            vals = [r[key] for r in rows if key in r]
            for k in NEAR_BARS:
                s[f"{key}_within_{k}"] = round(sum(v <= k for v in vals) / len(vals), 3)
    return s


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--planner", action="append", choices=list(planner.VERSIONS))
    ap.add_argument("--report", help="a reel-matches JSON (default: the newest)")
    ap.add_argument("--all", action="store_true", help="score untrusted transitions too")
    ap.add_argument("--library-root")
    ap.add_argument("--songs-root")
    args = ap.parse_args(argv)
    versions = args.planner or list(planner.VERSIONS)

    paths = resolve_paths(library_root=args.library_root, songs_root=args.songs_root)
    lib = Library(paths.library_root)
    src = (
        Path(args.report)
        if args.report
        else max((lib.root / "_reels" / "_reports").glob("reel-matches-*.json"))
    )
    trs = transitions(json.loads(src.read_text("utf-8")))
    labels = load_labels(lib)
    ids = {r["track_id"] for r in select_tracks(lib, "party")}
    ids |= {t[k] for t in trs for k in ("a", "b")}
    views = {}
    for tid in sorted(ids):
        try:
            views[tid] = planner.load_view(lib, tid, labels)
        except (planner.MissingAnalysis, ValueError):
            continue
    pool = list(views.values())

    distrust: dict[str, int] = {}
    for t in trs:
        for w in t["distrust"]:
            distrust[w] = distrust.get(w, 0) + 1
    usable = [t for t in trs if (t["trusted"] or args.all) and t["a"] in views and t["b"] in views]
    print(
        f"{len(trs)} reel transitions, {sum(t['trusted'] for t in trs)} trusted, "
        f"{len(usable)} scored; pool {len(pool)} songs; distrust {distrust}",
        flush=True,
    )

    rows = []
    for version in versions:
        for i, t in enumerate(usable, 1):
            row = score_one(t, views[t["a"]], views[t["b"]], pool, version)
            row["trusted"] = t["trusted"]
            rows.append(row)
            print(
                f"[{version} {i}/{len(usable)}] rank {row['b_rank']} "
                f"exit {row.get('exit_bars_off')} entry {row.get('entry_bars_off')} "
                f"({row['seconds']} s)",
                flush=True,
            )

    summary = {
        "created": datetime.now(UTC).isoformat(timespec="seconds"),
        "reel_matches": src.name,
        "trust": {
            "transitions": len(trs),
            "trusted": sum(t["trusted"] for t in trs),
            "distrust_reasons": distrust,
            "rules": {
                "min_anchors": MIN_ANCHORS,
                "speed_range": SPEED_RANGE,
                "max_gap_s": MAX_GAP_S,
            },
        },
        "pool": len(pool),
        "by_planner": {v: summarize([r for r in rows if r["planner"] == v]) for v in versions},
    }
    stamp = datetime.now(UTC).strftime("%Y%m%d")
    out = lib.root / "_reports" / f"reel-metric-{stamp}"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(
        json.dumps(summary | {"rows": rows}, indent=2, ensure_ascii=False), "utf-8"
    )
    keys = sorted({k for r in rows for k in r})
    with out.with_suffix(".csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    print(json.dumps(summary, indent=2))
    print(f"report: {out}.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
