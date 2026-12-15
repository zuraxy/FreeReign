"""Self-check of the planners on real songs (ENG-033): render each planner's top transition for N
songs A and let the automatic critic judge the audio.

For N evenly spaced songs A in the selection, each planner picks its best next song B and its
best plan (`planner.next_tracks`, k=1); the plan is rendered as a preview (15 s of A, the segment,
15 s of B) and `rdj.critic` measures it, with beats from beat_this on the rendered audio. Writes
`<library>/_reports/transition-eval-<date>.json` (summary per planner) and `.csv` (one row per
transition: song names, move, the plan's faults, the critic's faults and numbers). Song names
and numbers only: no lyrics, no audio in the report. `--keep` also writes the previews to
`library/_mixes/` for listening.

    python scripts/transition_eval.py [--n 40] [--planner rule-1 --planner rule-2] [--device cuda]
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections import Counter
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rdj import critic, planner, render  # noqa: E402
from rdj.config import resolve_paths  # noqa: E402
from rdj.ingest import select_tracks  # noqa: E402
from rdj.labels import load_labels  # noqa: E402
from rdj.runner import benchmark_sample  # noqa: E402
from rdj.store import Library  # noqa: E402

CONTEXT_S = 15.0
CSV_COLUMNS = [
    "planner",
    "a",
    "b",
    "move",
    "plan_score",
    "critic_score",
    "plan_faults",
    "critic_faults",
    "exit_bar",
    "entry_bar",
    "bpm_gap_pct",
    "plan_id",
    "why",
]


def judge(plan, r: render.Render, preview, tracker, da=None, db=None) -> critic.Critique:
    """The critic on one preview: the segment starts CONTEXT_S in; A is gone at beat 0. For an
    overlap with the decks given, the segment is also rendered with only A and only B, and their
    beats tracked apart (the critic's trainwreck check)."""
    seg_start = CONTEXT_S
    seg_end = CONTEXT_S + r.segment.shape[1] / render.SR
    swap = CONTEXT_S - r.start_s
    beats = tracker(preview, render.SR) if tracker else None
    overlap = any(p.deck == "B" and p.kind == "start" and p.start_beat < 0 for p in plan.primitives)
    a_beats = b_beats = None
    if overlap and tracker and da is not None and db is not None:
        only_a = render.render(plan, da, replace(db, audio=np.zeros_like(db.audio))).segment
        only_b = render.render(plan, replace(da, audio=np.zeros_like(da.audio)), db).segment
        a_beats = [t + CONTEXT_S for t in tracker(only_a, render.SR)]
        b_beats = [t + CONTEXT_S for t in tracker(only_b, render.SR)]
    return critic.critique(
        preview, render.SR, seg_start, seg_end, swap, beats, overlap, a_beats, b_beats
    )


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(rows) or 1
    critic_faults = Counter(f for r in rows for f in r["critic_faults"])
    plan_faults = Counter(f for r in rows for f in r["plan_faults"])
    return {
        "transitions": len(rows),
        "critic_score_mean": round(sum(r["critic_score"] for r in rows) / n, 3),
        "clean_share": round(sum(not r["critic_faults"] for r in rows) / n, 3),
        "critic_faults": dict(critic_faults.most_common()),
        "plan_faults": dict(plan_faults.most_common()),
        "moves": dict(Counter(r["move"] for r in rows).most_common()),
        "entry_bar0_share": round(sum(r["entry_bar"] == 0 for r in rows) / n, 3),
        "abs_tempo_gap_mean": round(sum(abs(r["bpm_gap_pct"]) for r in rows) / n, 2),
        "half_time_pairs": sum(r["tempo_fold"] != 1.0 for r in rows),
        "seconds_per_song_a": round(sum(r["seconds"] for r in rows) / n, 1),
    }


def load_views(lib: Library, selection: str) -> list[planner.TrackView]:
    labels = load_labels(lib)
    views = []
    for rec in select_tracks(lib, selection):
        try:
            views.append(planner.load_view(lib, rec["track_id"], labels))
        except planner.MissingAnalysis:
            continue
    return views


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--selection", default="party", choices=["mvp", "party", "all"])
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--planner", action="append", choices=list(planner.VERSIONS))
    ap.add_argument("--device", default="cpu", help="for beat_this on the previews")
    ap.add_argument("--no-beats", action="store_true", help="judge levels only (no beat_this)")
    ap.add_argument("--keep", action="store_true", help="write the previews to library/_mixes/")
    ap.add_argument("--library-root")
    ap.add_argument("--songs-root")
    args = ap.parse_args(argv)
    versions = args.planner or list(planner.VERSIONS)

    paths = resolve_paths(library_root=args.library_root, songs_root=args.songs_root)
    lib = Library(paths.library_root)
    records = {r["track_id"]: r for r in lib.iter_tracks()}
    views = load_views(lib, args.selection)
    by_id = {v.track_id: v for v in views}
    picked = benchmark_sample([{"track_id": i} for i in by_id], args.n)
    sample = [by_id[r["track_id"]] for r in picked]
    tracker = None if args.no_beats else critic.BeatTracker(device=args.device)

    rows: list[dict[str, Any]] = []
    for version in versions:
        for i, a in enumerate(sample, 1):
            t0 = time.perf_counter()
            ranked = planner.next_tracks(a, views, 1, version=version)
            if not ranked:
                continue
            plan = ranked[0]
            b = by_id[plan.b]
            try:
                da = render.load_deck(
                    paths.songs_root, records[a.track_id], a.bpm, a.lufs, a.stamps
                )
                db = render.load_deck(
                    paths.songs_root, records[b.track_id], b.bpm, b.lufs, b.stamps
                )
            except (render.StaleAnalysis, OSError) as exc:
                print(f"  skip {a.label} → {b.label}: {exc}", file=sys.stderr)
                continue
            r = render.render(plan, da, db)
            preview = r.preview(da, db, CONTEXT_S)
            c = judge(plan, r, preview, tracker, da, db)
            if args.keep:
                out = render.mix_path(paths.library_root, plan, "preview")
                extra = {"kind": "preview", "context_s": CONTEXT_S, "critic": c.to_dict()}
                render.write_wav(out, plan, r, preview, extra)
            f = plan.features
            rows.append(
                {
                    "planner": version,
                    "a": a.label,
                    "b": b.label,
                    "move": plan.move,
                    "plan_id": plan.plan_id,
                    "plan_score": plan.score,
                    "exit_bar": plan.exit.bar,
                    "entry_bar": plan.entry.bar,
                    "bpm_gap_pct": f["bpm_gap_pct"],
                    "tempo_fold": f["tempo_fold"],
                    "plan_faults": list(f.get("faults", [])),
                    "critic_score": c.score,
                    "critic_faults": c.faults,
                    "critic": c.measures,
                    "why": plan.why,
                    "seconds": round(time.perf_counter() - t0, 1),
                }
            )
            print(
                f"[{version} {i}/{len(sample)}] {plan.move:11} critic {c.score:.2f} "
                f"{','.join(c.faults) or '-'}",
                flush=True,
            )

    report = {
        "created": datetime.now(UTC).isoformat(timespec="seconds"),
        "selection": args.selection,
        "songs_a": len(sample),
        "critic_version": critic.VERSION,
        "beats": not args.no_beats,
        "by_planner": {v: summarize([r for r in rows if r["planner"] == v]) for v in versions},
    }
    stem = paths.library_root / "_reports" / f"transition-eval-{datetime.now(UTC):%Y%m%d}"
    stem.parent.mkdir(parents=True, exist_ok=True)
    stem.with_suffix(".json").write_text(json.dumps({**report, "rows": rows}, indent=2), "utf-8")
    with stem.with_suffix(".csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            faults = {k: ";".join(r[k]) for k in ("plan_faults", "critic_faults")}
            w.writerow({**r, **faults})
    print(json.dumps(report, indent=2))
    print(f"report: {stem}.json / .csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
