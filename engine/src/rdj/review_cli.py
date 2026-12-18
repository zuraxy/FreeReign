"""`rdj replay` and `rdj review …`: the local listening experiments (`learn_cli.py` has the rest).

All of them work in an experiment root of their own (`--lab`, env RDJ_LAB_ROOT, default
`~/freereign-local-review`): a snapshot of the library, the event inventories, the comparison
sets, the feedback database and the models. The shared library is only read, by `prepare`.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

PLANNERS = ("rule-1", "rule-2", "rule-3", "rule-4")


def lab_root(args) -> Path:
    given = args.lab or os.environ.get("RDJ_LAB_ROOT") or "~/freereign-local-review"
    return Path(given).expanduser().resolve()


def _songs(args) -> Path:
    from rdj.config import resolve_paths

    return resolve_paths(args.songs_root, args.library_root).songs_root


def _numbers(text: str | None) -> list[str]:
    return [x.strip().zfill(2) for x in (text or "").split(",") if x.strip()]


def _need_lab(root: Path) -> None:
    if not (root / "library").is_dir():
        raise SystemExit(f"no experiment root at {root}: run `rdj review prepare` first")


def _tracker(device: str):
    if device == "none":
        return None
    from rdj.critic import BeatTracker

    return BeatTracker(device=device)


def cmd_replay(args) -> int:
    """Baseline check: do today's code and the snapshot still give the archived listening set?"""
    from rdj import lab, replay
    from rdj.store import Library

    root = lab_root(args)
    _need_lab(root)
    snap = json.loads((root / lab.SNAPSHOT).read_text(encoding="utf-8"))
    inputs = {"date": args.date, "library": snap["digest"], "source": lab.source_state()}
    run = lab.Run(root, "replay", inputs | {"audio": _numbers(args.audio)})
    got = replay.listening(
        Library(root / "library"), _songs(args), args.date, run.dir / "audio", _numbers(args.audio)
    )
    run.put_json("rows.json", got["rows"])
    run.finish(got["summary"])
    s = got["summary"]
    print(json.dumps(s, indent=2))
    print(run.dir)
    return (
        0 if s["ids_replanned"] == s["sidecars"] and s["pcm_identical"] == s["pcm_checked"] else 1
    )


def cmd_prepare(args) -> int:
    from rdj import lab, reviewset

    root = lab_root(args)
    snap = lab.prepare(Path(args.source_library).expanduser(), root)
    print(f"snapshot {snap['digest'][:12]} with {len(snap['files'])} files in {root}")
    for rel in snap["source_changes"][:10]:
        print(f"  changed in the source since: {rel}")
    if args.from_listening:
        plans = reviewset.archived_plans(root, args.from_listening)
        for n in _numbers(args.pairs) or sorted(plans):
            if n not in plans:
                raise SystemExit(f"{args.from_listening} has no file {n}")
            missing = [t for t in (plans[n].a, plans[n].b) if not lab.ensure_stems(root, t)]
            print(f"  {n}: {'stems ready' if not missing else 'no stems, full mix only'}")
    return 0


def _load_pair(root: Path, songs: Path, a: str, b: str, labels, cache: dict[str, Any]):
    from rdj import buses
    from rdj.store import Library

    lib = Library(root / "library")
    for tid in [t for t in cache if t not in (a, b)]:
        del cache[tid]  # two decks at a time: a track is ~300 MB decoded
    for tid in (a, b):
        if tid not in cache:
            cache[tid] = buses.load(lib, songs, tid, labels)
    return cache[a], cache[b]


def cmd_build(args) -> int:
    from rdj import reviewset
    from rdj.labels import load_labels
    from rdj.store import Library

    root, songs = lab_root(args), _songs(args)
    _need_lab(root)
    labels = load_labels(Library(root / "library"))
    tracker = _tracker(args.device)
    have = {
        (c["mode"], c["name"], c["a"], c["b"])
        for c in (reviewset.load_set(root, args.set) or {"comparisons": []})["comparisons"]
    }
    jobs: list[dict[str, Any]] = []
    if args.mode == "versions":
        planners = [x.strip() for x in args.planners.split(",")]
        if len(planners) != 3 or not set(planners) <= set(PLANNERS):
            raise SystemExit(f"--planners takes three of {', '.join(PLANNERS)}")
        plans = reviewset.archived_plans(root, args.from_listening)
        for n in _numbers(args.pairs):
            jobs.append({"name": f"pair-{n}", "a": plans[n].a, "b": plans[n].b})
        for text in args.pair or []:
            a, b = text.split(":")
            jobs.append({"name": f"{a[:6]}-{b[:6]}", "a": a, "b": b})
    else:
        spec = json.loads(Path(args.recipes).read_text(encoding="utf-8"))
        plans = reviewset.archived_plans(root, spec["from_listening"])
        only = set(_numbers(args.pairs))
        for c in spec["comparisons"]:
            p = plans[c["from"]]
            if not only or c["from"] in only:
                jobs.append(
                    {**c, "name": f"{c['from']}-{c['name']}", "a": p.a, "b": p.b, "plan": p}
                )
    cache: dict[str, Any] = {}
    bad = 0
    for j in jobs:
        if (args.mode, j["name"], j["a"], j["b"]) in have and not args.again:
            print(f"{j['name']}: already in the set")
            continue
        a, b = _load_pair(root, songs, j["a"], j["b"], labels, cache)
        if args.mode == "versions":
            arms = [reviewset.version_arm(v, a, b, tracker) for v in planners]
            event, question = "low", "Which version would you keep in a set?"
        else:
            arms = [reviewset.contrast_arm(r, a, b, j["plan"], tracker) for r in j["arms"]]
            event, question = "reveal", j["question"]
        entry = reviewset.compare(
            a, b, arms, reviewset.clips_dir(root), args.mode, event,
            name=j["name"], question=question,
        )  # fmt: skip
        reviewset.add(root, args.set, [entry], cohort="development")
        bad += entry["status"] == "unavailable"
        print(
            f"{j['name']}: {entry['status']}, {entry['duration_ms'] / 1000:.1f} s, "
            f"{a.view.label} -> {b.view.label}"
        )
        for x in entry["arms"]:
            faults = x["diagnostics"]["faults"] if x["available"] else x["reason"]
            print(f"    {x['label']}: {faults or 'no measured fault'}")
    return 1 if bad and bad == len(jobs) else 0


def cmd_verify(args) -> int:
    from rdj import reviewset

    root = lab_root(args)
    names = [args.set] if args.set else reviewset.list_sets(root)
    problems = [p for n in names for p in reviewset.verify(root, n)]
    for p in problems:
        print(p)
    print(f"{len(names)} set(s), {len(problems)} problem(s)")
    return 1 if problems else 0


def cmd_export(args) -> int:
    from rdj import review_export
    from rdj.reviewdb import DB_NAME, Store

    root = lab_root(args)
    if not (root / DB_NAME).is_file():
        raise SystemExit(f"no reviews yet: {root / DB_NAME} doesn't exist")
    try:
        out = review_export.export(
            Store(root), Path(args.out).expanduser(), args.set, args.include_notes
        )
    except FileExistsError as e:
        raise SystemExit(f"{e}; give a new --out folder") from e
    rows = review_export.load(out)
    print(f"{len(rows)} reviews, {sum(r['eligible'] for r in rows)} count -> {out}")
    return 0


def cmd_analyze(args) -> int:
    from rdj import review_export

    try:
        got = review_export.analyze(review_export.load(Path(args.input).expanduser()))
    except review_export.BadExport as e:
        raise SystemExit(str(e)) from e
    print(json.dumps(got, indent=2) if args.json else review_export.markdown(got))
    return 0


def add_parsers(sub) -> None:
    def common(p) -> None:
        p.add_argument("--lab", help="experiment root (env RDJ_LAB_ROOT)")

    rp = sub.add_parser("replay", help="re-plan and re-render an archived listening set (E25)")
    common(rp)
    rp.add_argument("--date", default="20261215")
    rp.add_argument("--audio", help="file numbers to re-render and compare, e.g. 07,13")
    rp.set_defaults(func=cmd_replay)

    rv = sub.add_parser("review", help="three-way listening comparisons, private to this machine")
    rsub = rv.add_subparsers(dest="review_cmd", required=True)

    pr = rsub.add_parser("prepare", help="make or check the experiment root")
    common(pr)
    pr.add_argument("--source-library", required=True, help="read-only source")
    pr.add_argument("--from-listening", help="date of a listening set, for its songs' stems")
    pr.add_argument("--pairs", help="file numbers of that set (default: all)")
    pr.set_defaults(func=cmd_prepare)

    bd = rsub.add_parser("build", help="render comparisons into a set")
    common(bd)
    bd.add_argument("--set", required=True)
    bd.add_argument("--mode", choices=["versions", "contrasts"], default="versions")
    bd.add_argument("--planners", default=",".join(PLANNERS[:3]))
    bd.add_argument("--from-listening", default="20261215")
    bd.add_argument("--pairs", help="file numbers of the listening set")
    bd.add_argument("--pair", action="append", help="A:B track IDs (repeatable; versions only)")
    bd.add_argument(
        "--recipes", default=str(Path(__file__).resolve().parents[2] / "review_sets/pilot01.json")
    )
    bd.add_argument("--device", choices=["none", "cpu", "cuda"], default="cuda")
    bd.add_argument("--again", action="store_true", help="render pairs that are already there")
    bd.set_defaults(func=cmd_build)

    vf = rsub.add_parser("verify", help="check stored clips, levels and lengths")
    common(vf)
    vf.add_argument("--set")
    vf.set_defaults(func=cmd_verify)

    ex = rsub.add_parser("export", help="write the reviews to a private folder")
    common(ex)
    ex.add_argument("--set", help="only this set (default: all)")
    ex.add_argument("--out", required=True, help="a folder that doesn't exist yet")
    ex.add_argument("--include-notes", action="store_true", help="also your written notes")
    ex.set_defaults(func=cmd_export)

    an = rsub.add_parser("analyze", help="counts and disagreements from an export")
    an.add_argument("--input", required=True, help="an export folder")
    an.add_argument("--json", action="store_true")
    an.set_defaults(func=cmd_analyze)
