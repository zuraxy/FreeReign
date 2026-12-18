"""Closed-beta listening set: full previews of the engine's own picks, for people to judge.

The owner and the collaborator listen as a closed beta (owner, 15 Dec) and veto when the engine
is ready for the arena. This renders what the engine would play: for sampled songs A (seeded
differently from `transition_eval.py`, so the set is not the one it was tuned on), the planner's
best next song and transition, kept only if the critic finds nothing (ENG-033); then, for the
moves not yet heard, the best plan of that move on one of the pairs. Every file is a full
preview (15 s of A, the transition, 15 s of B), never a bare segment (E19).

Writes `library/_listening/<date>/NN-<move>.wav` (+ the plan JSON) and `list.csv`: the order to
listen in, the songs, the move, the "why", the critic's score. Personal use only (D11).
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import random
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rdj import critic, planner, render, rule2  # noqa: E402
from rdj.config import resolve_paths  # noqa: E402
from rdj.store import Library  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "transition_eval", Path(__file__).resolve().parent / "transition_eval.py"
)
te = importlib.util.module_from_spec(_spec)
sys.modules["transition_eval"] = te
_spec.loader.exec_module(te)

SEED = 20261215


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--n", type=int, default=12, help="engine picks to keep")
    ap.add_argument("--selection", default="party", choices=["mvp", "party", "all"])
    ap.add_argument("--planner", default=None, choices=list(planner.VERSIONS))
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--library-root")
    ap.add_argument("--songs-root")
    args = ap.parse_args(argv)

    paths = resolve_paths(library_root=args.library_root, songs_root=args.songs_root)
    lib = Library(paths.library_root)
    records = {r["track_id"]: r for r in lib.iter_tracks()}
    views = te.load_views(lib, args.selection)
    by_id = {v.track_id: v for v in views}
    order = list(views)
    random.Random(SEED).shuffle(order)
    tracker = critic.BeatTracker(device=args.device)
    out_dir = lib.root / "_listening" / datetime.now(UTC).strftime("%Y%m%d")
    out_dir.mkdir(parents=True, exist_ok=True)

    def attempt(plan) -> tuple[critic.Critique, render.Render, object] | None:
        a, b = by_id[plan.a], by_id[plan.b]
        try:
            da = render.load_deck(paths.songs_root, records[a.track_id], a.bpm, a.lufs, a.stamps)
            db = render.load_deck(paths.songs_root, records[b.track_id], b.bpm, b.lufs, b.stamps)
        except (render.StaleAnalysis, OSError) as exc:
            print(f"  skip {a.label} → {b.label}: {exc}", file=sys.stderr)
            return None
        r = render.render(plan, da, db)
        preview = r.preview(da, db, te.CONTEXT_S)
        return te.judge(plan, r, preview, tracker, da, db), r, preview

    kept: list[tuple[object, critic.Critique, render.Render, object]] = []
    pairs = []
    tried = 0
    for a in order:
        if len(kept) >= args.n:
            break
        ranked = planner.next_tracks(a, views, 1, version=args.planner)
        if not ranked:
            continue
        tried += 1
        got = attempt(ranked[0])
        if got is None:
            continue
        c, r, preview = got
        b_label = by_id[ranked[0].b].label
        print(f"[{tried}] {ranked[0].move:11} critic {c.score} {c.faults}  {a.label} → {b_label}")
        pairs.append((a, by_id[ranked[0].b]))
        if not c.faults:
            kept.append((ranked[0], c, r, preview))

    picks = len(kept)
    heard = {p.move for p, *_ in kept}
    for move in rule2.MOVES:
        if move in heard:
            continue
        for a, b in pairs:
            plans = planner.plan_pair(a, b, version=args.planner)
            best = next((p for p in plans if p.move == move), None)
            got = attempt(best) if best else None
            if got and not got[0].faults:
                kept.append((best, *got))
                heard.add(move)
                print(f"[showcase] {move}: {a.label} → {b.label}")
                break

    rows = []
    for i, (plan, c, r, preview) in enumerate(kept, 1):
        path = out_dir / f"{i:02d}-{plan.move}.wav"
        extra = {"kind": "preview", "context_s": te.CONTEXT_S, "critic": c.to_dict()}
        render.write_wav(path, plan, r, preview, extra)
        rows.append(
            {
                "n": i,
                "file": path.name,
                "a": by_id[plan.a].label,
                "b": by_id[plan.b].label,
                "move": plan.move,
                "kind": "engine pick" if i <= picks else "move showcase",
                "transition_starts_s": round(te.CONTEXT_S, 1),
                "plan_score": plan.score,
                "critic_score": c.score,
                "why": plan.why,
            }
        )
    with (out_dir / "list.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["n"])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} files, {tried} songs tried, in {out_dir}")
    for row in rows:
        print(f"{row['n']:02d} {row['move']:11} {row['a']}  →  {row['b']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
