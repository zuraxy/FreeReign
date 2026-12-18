"""`rdj` command line."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from rdj.config import resolve_paths


def _paths(args):
    return resolve_paths(args.songs_root, args.library_root)


def cmd_doctor(args) -> int:
    from rdj.doctor import run_doctor

    return 1 if run_doctor(_paths(args), heavy=not args.light) else 0


def cmd_ingest(args) -> int:
    from rdj.ingest import ingest

    paths = _paths(args)
    print(f"songs:   {paths.songs_root}\nlibrary: {paths.library_root}")

    def progress(i: int, n: int) -> None:
        if i % 200 == 0 or i == n:
            print(f"  {i}/{n}")

    r = ingest(paths, progress)
    print(
        f"{r.tracks} unique tracks ({r.available} with audio here) | "
        f"MVP: {r.mvp} ({r.mvp_available} with audio here) | hashed {r.hashed}, reused {r.reused_hash}"
    )
    return 0


def cmd_status(args) -> int:
    from rdj.analyzers import REQUIRES, TIERS, build
    from rdj.analyzers.base import TrackContext
    from rdj.ingest import select_tracks
    from rdj.store import Library

    paths = _paths(args)
    lib = Library(paths.library_root)
    tracks = select_tracks(lib, args.selection)
    print(f"{len(tracks)} tracks with audio in selection '{args.selection}'")
    from importlib.util import find_spec

    for name in [n for tier in ("heavy", "light", "style") for n in TIERS[tier]]:
        if find_spec(REQUIRES[name]) is None:
            print(f"  {name}: ({REQUIRES[name]} not installed; cannot check freshness)")
            continue
        analyzer = build(name)
        fresh = 0
        for rec in tracks:
            ctx = TrackContext(rec, lib, paths.songs_root)
            stamp = analyzer.stamp(ctx)
            fresh += bool(stamp and lib.is_fresh(ctx.track_id, stamp))
        print(f"  {name}: {fresh}/{len(tracks)} done (with default settings)")
    return 0


def cmd_handover(args) -> int:
    from rdj.handover import export_handover

    paths = _paths(args)
    dest = Path(args.dest).expanduser().resolve()
    r = export_handover(paths, dest, args.selection, dry_run=args.dry_run)
    verb = "would copy" if args.dry_run else "copied"
    print(
        f"{r.tracks} tracks | {verb} {r.copied}, already there {r.skipped_existing} | "
        f"{r.bytes_total / 1024**3:.2f} GB total -> {dest}"
    )
    for m in r.missing:
        print(f"  missing audio: {m}")
    return 0


def cmd_merge(args) -> int:
    from rdj.handover import merge_library
    from rdj.store import Library

    paths = _paths(args)
    r = merge_library(
        Path(args.source).expanduser().resolve(), Library(paths.library_root), args.dry_run
    )
    print(
        f"imported {r.imported} | already current {r.already_current} | "
        f"unknown tracks {r.unknown_track} | audio mismatch {r.hash_mismatch}"
    )
    print(
        f"overrides.json: copied {r.overrides_copied} | same {r.overrides_same} | "
        f"yours differ, kept yours {r.overrides_kept_yours} | "
        f"different audio, skipped {r.overrides_other_audio}"
    )
    print(
        f"reference lyrics: copied {r.references_copied} | same {r.references_same} | "
        f"yours differ, kept yours {r.references_kept_yours}"
    )
    for d in r.details[:20]:
        print(f"  {d}")
    return 0


def cmd_analyze(args) -> int:
    from rdj.analyzers import TIERS, build
    from rdj.device import gpu_info, resolve_device
    from rdj.ingest import select_tracks
    from rdj.runner import RunLog, _fmt_duration, benchmark_sample, run_pass
    from rdj.store import Library

    paths = _paths(args)
    lib = Library(paths.library_root)
    names = args.only.split(",") if args.only else TIERS[args.tier]
    options = {
        "stems": {"model": args.demucs_model, "stems": args.stems},
        "lyrics": {
            "model": args.whisper_model,
            "batch_size": args.batch_size,
            "language": args.language,
        },
    }
    analyzers = [build(n, **options.get(n, {})) for n in names]

    selected = select_tracks(lib, args.selection, args.track)
    if not selected:
        print("No tracks selected. Run `rdj ingest` first and check --songs-root.", file=sys.stderr)
        return 1
    total_selected = len(selected)
    if args.benchmark:
        selected = benchmark_sample(selected, args.benchmark)
    elif args.limit:
        selected = selected[: args.limit]

    device = resolve_device(args.device)
    gpu = gpu_info()
    print(
        f"device: {device}"
        + (f" ({gpu['name']}, {gpu['vram_gb']} GB)" if gpu and device == "cuda" else "")
    )
    print(
        f"tracks: {len(selected)} of {total_selected} in '{args.selection}'"
        + (" [benchmark]" if args.benchmark else "")
    )
    if device == "cpu":
        print("warning: running on CPU; expect minutes per track.")

    log = RunLog(paths.runs_dir, "benchmark" if args.benchmark else "analyze")
    all_stats = []
    try:
        for analyzer in analyzers:
            all_stats.append(
                run_pass(analyzer, selected, lib, paths.songs_root, device, log, force=args.force)
            )
    except KeyboardInterrupt:
        print("\nStopped. Finished tracks are saved; rerun the same command to resume.")
        return 130

    print("\nsummary")
    for s in all_stats:
        line = f"  {s.analyzer}: done {s.done}, failed {s.failed}, already done {s.fresh}, blocked {s.blocked}"
        if s.mean_seconds is not None:
            line += f" | {s.mean_seconds:.1f}s/track"
            if s.peak_vram_mb:
                line += f" | torch peak {s.peak_vram_mb:.0f} MB"
            if s.peak_gpu_used_mb:
                line += f" | GPU in use up to {s.peak_gpu_used_mb:.0f} MB"
            if args.benchmark:
                line += f" | projected for all {total_selected}: ~{_fmt_duration(s.mean_seconds * total_selected)}"
        print(line)
        for f in s.failures[:10]:
            print(f"    failed: {f}")
    print(f"run log: {log.path}")
    return 1 if any(s.failed for s in all_stats) else 0


def _find_track(records, query: str):
    """A track by exact ID, else by case-insensitive text in "artists - title"."""
    for r in records:
        if r["track_id"] == query:
            return r
    q = query.lower()
    hits = [r for r in records if q in f"{r.get('artists', '')} - {r.get('title', '')}".lower()]
    if len(hits) == 1:
        return hits[0]
    names = "; ".join(f"{r['track_id']} {r.get('artists')} - {r.get('title')}" for r in hits[:8])
    raise SystemExit(f"'{query}' matches {len(hits)} tracks" + (f": {names}" if hits else ""))


def cmd_labels(args) -> int:
    import csv
    from collections import Counter
    from datetime import UTC, datetime

    from rdj.ingest import select_tracks
    from rdj.labels import load_labels
    from rdj.store import Library

    paths = _paths(args)
    lib = Library(paths.library_root)
    labels = load_labels(lib)
    tracks = select_tracks(lib, args.selection)
    rows = [(r, labels[r["track_id"]]) for r in tracks]
    print(f"{len(rows)} tracks in '{args.selection}'")
    print("  scene:", dict(Counter(f"{lab.scene} ({lab.scene_source})" for _, lab in rows)))
    print(
        "  mixed language:",
        dict(Counter(f"{lab.mixed_language} ({lab.mixed_source})" for _, lab in rows)),
    )
    out = (
        paths.library_root / "_reports" / f"labels-{args.selection}-{datetime.now(UTC):%Y%m%d}.csv"
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(
            [
                "track_id",
                "artists",
                "title",
                "scene",
                "scene_source",
                "mixed_language",
                "mixed_source",
            ]
        )
        for r, lab in rows:
            w.writerow(
                [
                    r["track_id"],
                    r.get("artists"),
                    r.get("title"),
                    lab.scene,
                    lab.scene_source,
                    lab.mixed_language,
                    lab.mixed_source,
                ]
            )
    for r, lab in rows:
        if lab.scene == "opm" or lab.mixed_language:
            print(
                f"  {lab.scene:13} mixed={str(lab.mixed_language):5}  {r.get('artists')} - {r.get('title')}"
            )
    print(f"report: {out}")
    return 0


def cmd_plan(args) -> int:
    import json

    from rdj import planner
    from rdj.ingest import select_tracks
    from rdj.labels import load_labels
    from rdj.store import Library

    paths = _paths(args)
    lib = Library(paths.library_root)
    records = list(lib.iter_tracks())  # any analyzed track, audio on disk or not
    labels = load_labels(lib)
    a_rec = _find_track(records, args.a)
    try:
        a = planner.load_view(lib, a_rec["track_id"], labels)
        if args.b:
            b = planner.load_view(lib, _find_track(records, args.b)["track_id"], labels)
            plans = planner.plan_pair(a, b, args.direction, version=args.planner)[: args.top]
            title = f"A: {a.label}\nB: {b.label}"
        else:
            pool = []
            for r in select_tracks(lib, args.selection):
                try:
                    pool.append(planner.load_view(lib, r["track_id"], labels))
                except planner.MissingAnalysis:
                    continue
            plans = planner.next_tracks(a, pool, args.top, args.direction, version=args.planner)
            title = f"A: {a.label}\nbest next songs among {len(pool)} in '{args.selection}'"
    except (planner.RouteBlocked, planner.MissingAnalysis) as exc:
        print(f"no plans: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps([p.to_dict() for p in plans], indent=2, ensure_ascii=False))
        return 0
    print(title)
    names = {r["track_id"]: f"{r.get('artists')} - {r.get('title')}" for r in records}
    for i, p in enumerate(plans, 1):
        head = f"{i:2}. {p.score:.3f} {p.move:8} {p.plan_id}"
        if not args.b:
            head += f"  -> {names.get(p.b, p.b)}"
        print(head)
        print(f"    {p.why}")
    return 0


def cmd_mix(args) -> int:
    from rdj import planner, render
    from rdj.labels import load_labels
    from rdj.store import Library

    paths = _paths(args)
    lib = Library(paths.library_root)
    records = list(lib.iter_tracks())
    labels = load_labels(lib)
    a_rec, b_rec = _find_track(records, args.a), _find_track(records, args.b)
    try:
        a = planner.load_view(lib, a_rec["track_id"], labels)
        b = planner.load_view(lib, b_rec["track_id"], labels)
        plans = planner.plan_pair(a, b, args.direction, version=args.planner)
    except (planner.RouteBlocked, planner.MissingAnalysis) as exc:
        print(f"no plans: {exc}", file=sys.stderr)
        return 1
    if args.move:
        plans = [p for p in plans if p.move == args.move]
    if args.plan:
        plans = [p for p in plans if p.plan_id.startswith(args.plan)]
    if len(plans) < args.rank:
        print("no plan matches", file=sys.stderr)
        return 1
    plan = plans[args.rank - 1]
    try:
        da = render.load_deck(paths.songs_root, a_rec, a.bpm, a.lufs, a.stamps)
        db = render.load_deck(paths.songs_root, b_rec, b.bpm, b.lufs, b.stamps)
    except (render.StaleAnalysis, FileNotFoundError) as exc:
        print(f"can't render: {exc}", file=sys.stderr)
        return 1
    r = render.render(plan, da, db)
    if args.segment:
        out = render.mix_path(paths.library_root, plan, "segment")
        render.write_wav(out, plan, r, r.segment, {"kind": "segment"})
    else:
        out = render.mix_path(paths.library_root, plan, "preview")
        audio = r.preview(da, db, args.context)
        render.write_wav(out, plan, r, audio, {"kind": "preview", "context_s": args.context})
    print(f"A: {a.label}\nB: {b.label}")
    print(f"{plan.move} {plan.plan_id} (score {plan.score:.3f}): {plan.why}")
    gain = f", B {r.b_gain_db:+.1f} dB" if r.b_gain_db else ""
    print(
        f"segment {r.segment.shape[1] / render.SR:.1f} s{gain}" + (", limited" if r.limited else "")
    )
    print(out)
    return 0


def cmd_serve(args) -> int:
    import uvicorn

    from rdj.api import DEFAULT_ORIGINS, create_app

    paths = _paths(args)
    origins = tuple(args.origin) if args.origin else DEFAULT_ORIGINS
    from rdj.review_cli import lab_root

    lab = lab_root(args)
    room = (lab / "library").is_dir() and args.host in ("127.0.0.1", "localhost", "::1")
    app = create_app(
        paths.library_root,
        paths.songs_root,
        args.selection,
        origins,
        lab_root=lab if room else None,
        device=args.device,
    )
    web = origins[-1] + "/review"
    print(f"Listening room: {web}" if room else f"No listening room (no experiment root at {lab})")
    print(f"Route DJ engine API on http://{args.host}:{args.port} (origins: {', '.join(origins)})")
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")
    return 0


def cmd_arena(args) -> int:
    from rdj import arena
    from rdj import leaderboard as lb

    paths = _paths(args)
    if args.arena_cmd == "build":
        path = arena.build_set(
            paths.library_root,
            paths.songs_root,
            args.selection,
            n=args.battles,
            seed=args.seed,
            set_id=args.set_id,
            log=print,
        )
        print(f"battle list: {path}")
        return 0
    if args.arena_cmd == "merge":
        added, skipped = arena.merge_votes(paths.library_root, Path(args.file))
        print(f"{added} votes added, {skipped} skipped (already in, or not matching a battle)")
        return 0
    votes = arena.load_votes(paths.library_root)
    if args.heard_both:
        votes = [v for v in votes if v.get("heard_both")]
    if args.arena_cmd == "gate":
        g = lb.gate(votes, args.new, args.baseline, by=args.by)
        verdict = "PASSES" if g.passes else "does not pass"
        print(
            f"{g.new} vs {g.baseline}: {g.wins} won, {g.losses} lost, {g.ties} tied of {g.n}; "
            f"win rate {g.rate:.1%} (95% {g.lo:.1%} to {g.hi:.1%}): the arena half {verdict}"
        )
        return 0 if g.passes else 1
    where = {}
    if args.scene:
        where["scene"] = args.scene
    if args.tempo:
        where["tempo"] = args.tempo
    rows = lb.board(
        votes, args.by, exclude_ties=args.exclude_ties, where=where, min_battles=args.min_battles
    )
    first_left = sum(
        (v["outcome"] == "left") != v.get("swapped", False)
        for v in votes
        if v["outcome"] in ("left", "right")
    )
    decided = sum(v["outcome"] in ("left", "right") for v in votes)
    print(f"{len(votes)} votes; first-drawn plan won {first_left}/{decided} decided battles")
    print(f"{'rank':>4}  {'item':<20} {'score':>7}  {'95% interval':>17}  {'battles':>7}  wins")
    for r in rows:
        print(
            f"{r.rank_ub:>4}  {r.item:<20} {r.score:>7.0f}  "
            f"{r.lo:>7.0f} to {r.hi:<7.0f}  {r.battles:>7}  {r.wins:g}"
        )
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="rdj", description="Route DJ engine")
    p.add_argument(
        "--songs-root",
        help="folder containing manifest.csv (env RDJ_SONGS_ROOT; default <repo>/songs)",
    )
    p.add_argument(
        "--library-root", help="analysis store (env RDJ_LIBRARY_ROOT; default <repo>/library)"
    )
    sub = p.add_subparsers(dest="command", required=True)

    d = sub.add_parser("doctor", help="check this machine's setup")
    d.add_argument("--light", action="store_true", help="skip GPU/heavy-tier checks")
    d.set_defaults(func=cmd_doctor)

    sub.add_parser("ingest", help="read manifest.csv and register tracks").set_defaults(
        func=cmd_ingest
    )

    st = sub.add_parser("status", help="show analysis progress")
    st.add_argument("--selection", choices=["mvp", "party", "all"], default="mvp")
    st.set_defaults(func=cmd_status)

    h = sub.add_parser(
        "handover", help="copy manifest + selected audio to a folder for another machine"
    )
    h.add_argument("--dest", required=True)
    h.add_argument("--selection", choices=["mvp", "all"], default="mvp")
    h.add_argument("--dry-run", action="store_true")
    h.set_defaults(func=cmd_handover)

    m = sub.add_parser(
        "merge", help="import analysis results from another machine's library folder"
    )
    m.add_argument("--from", dest="source", required=True)
    m.add_argument("--dry-run", action="store_true")
    m.set_defaults(func=cmd_merge)

    a = sub.add_parser("analyze", help="run analyzers (resumable)")
    a.add_argument(
        "--tier",
        choices=["heavy", "light", "style"],
        default="heavy",
        help="heavy = stems, lyrics; light = beats, key, energy, structure; style = style, mood",
    )
    a.add_argument("--only", help="comma-separated analyzers, e.g. stems or lyrics")
    a.add_argument(
        "--selection",
        choices=["mvp", "party", "all"],
        default="mvp",
        help="party = both Bar/Club Party lists (Q4)",
    )
    a.add_argument("--track", action="append", help="process only this track ID (repeatable)")
    a.add_argument("--limit", type=int, help="process only the first N selected tracks")
    a.add_argument(
        "--benchmark",
        type=int,
        nargs="?",
        const=10,
        help="time an evenly spaced sample (default 10)",
    )
    a.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    a.add_argument("--force", action="store_true", help="recompute even if results are fresh")
    a.add_argument(
        "--demucs-model", default="htdemucs_ft", help="htdemucs_ft (best) or htdemucs (~4x faster)"
    )
    a.add_argument(
        "--stems", type=int, default=2, choices=[2, 4], help="2 = vocals+instrumental, 4 = all"
    )
    a.add_argument("--whisper-model", default="large-v3")
    a.add_argument(
        "--batch-size", type=int, default=8, help="lower this if the GPU runs out of memory"
    )
    a.add_argument(
        "--language", help="force a lyrics language code (default: auto-detect per track)"
    )
    a.set_defaults(func=cmd_analyze)

    lb = sub.add_parser("labels", help="OPM / mixed-language route labels (ENG-025) and a report")
    lb.add_argument("--selection", choices=["mvp", "party", "all"], default="party")
    lb.set_defaults(func=cmd_labels)

    pl = sub.add_parser("plan", help="transition plans from song A to song B (rule planner)")
    pl.add_argument("a", help="song A: Spotify track ID or text from 'artists - title'")
    pl.add_argument("b", nargs="?", help="song B; omit to rank the best next songs")
    pl.add_argument("--top", type=int, default=5)
    pl.add_argument("--direction", choices=["hold", "up", "down"], default="hold")
    pl.add_argument("--planner", choices=["rule-1", "rule-2"], default=None, help="default: rule-2")
    pl.add_argument(
        "--selection",
        choices=["mvp", "party", "all"],
        default="party",
        help="where to look for next songs when B is omitted",
    )
    pl.add_argument("--json", action="store_true", help="print the full plans as JSON")
    pl.set_defaults(func=cmd_plan)

    mx = sub.add_parser("mix", help="render a transition from song A to song B (needs `render`)")
    mx.add_argument("a", help="song A: Spotify track ID or text from 'artists - title'")
    mx.add_argument("b", help="song B")
    mx.add_argument("--move", choices=["cut", "echo_out"], help="only plans with this move")
    mx.add_argument("--plan", help="a plan ID (or its start) from `rdj plan`")
    mx.add_argument("--rank", type=int, default=1, help="which plan, best first (default 1)")
    mx.add_argument("--direction", choices=["hold", "up", "down"], default="hold")
    mx.add_argument("--planner", choices=["rule-1", "rule-2"], default=None, help="default: rule-2")
    mx.add_argument("--context", type=float, default=15.0, help="seconds of A before and B after")
    mx.add_argument("--segment", action="store_true", help="write only the rendered segment")
    mx.set_defaults(func=cmd_mix)

    sv = sub.add_parser("serve", help="the engine API for the web app (needs `api`, `render`)")
    sv.add_argument("--host", default="127.0.0.1", help="keep it local: it serves your audio")
    sv.add_argument("--port", type=int, default=8765)
    sv.add_argument("--selection", choices=["mvp", "party", "all"], default="party")
    sv.add_argument("--origin", action="append", help="allowed web origin (repeatable)")
    sv.add_argument("--lab", help="experiment root of the listening room (env RDJ_LAB_ROOT)")
    sv.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    sv.set_defaults(func=cmd_serve)

    ar = sub.add_parser("arena", help="blind battles of rendered transitions (ENG-026, ENG-027)")
    asub = ar.add_subparsers(dest="arena_cmd", required=True)
    ab = asub.add_parser("build", help="render a set of battle clips (needs `render`)")
    ab.add_argument("--battles", type=int, default=20)
    ab.add_argument("--seed", type=int, default=0)
    ab.add_argument("--set-id", help="default: <date>-s<seed>")
    ab.add_argument("--selection", choices=["mvp", "party", "all"], default="party")
    am = asub.add_parser("merge", help="add votes returned in a .jsonl file")
    am.add_argument("file")
    for name, helptext in (("board", "the leaderboard"), ("gate", "a new planner vs the baseline")):
        x = asub.add_parser(name, help=helptext)
        x.add_argument(
            "--by",
            choices=["move", "planner", "plan"],
            default="planner" if name == "gate" else "move",
        )
        x.add_argument("--heard-both", action="store_true", help="only votes after both clips")
        if name == "gate":
            x.add_argument("new")
            x.add_argument("baseline")
        else:
            x.add_argument("--scene", choices=["opm", "international"])
            x.add_argument("--tempo", choices=["< 3%", "3-8%", "> 8%"])
            x.add_argument("--exclude-ties", action="store_true")
            x.add_argument("--min-battles", type=int, default=0)
    ar.set_defaults(func=cmd_arena)

    from rdj.learn_cli import add_parsers as add_learn_parsers
    from rdj.review_cli import add_parsers

    add_parsers(sub)
    add_learn_parsers(sub)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
