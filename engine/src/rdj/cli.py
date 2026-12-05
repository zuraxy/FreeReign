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
    from rdj.analyzers import TIERS, build
    from rdj.analyzers.base import TrackContext
    from rdj.ingest import select_tracks
    from rdj.store import Library

    paths = _paths(args)
    lib = Library(paths.library_root)
    tracks = select_tracks(lib, args.selection)
    print(f"{len(tracks)} tracks with audio in selection '{args.selection}'")
    from importlib.util import find_spec

    for name in TIERS["heavy"]:
        if find_spec({"stems": "demucs", "lyrics": "whisperx"}[name]) is None:
            print(f"  {name}: (heavy extra not installed; cannot check freshness)")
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
    st.add_argument("--selection", choices=["mvp", "all"], default="mvp")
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
    a.add_argument("--tier", choices=["heavy"], default="heavy")
    a.add_argument("--only", help="comma-separated analyzers, e.g. stems or lyrics")
    a.add_argument("--selection", choices=["mvp", "all"], default="mvp")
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
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
