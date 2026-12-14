"""Identify library songs in the reference reels by their lyrics (ENG-008, step 1).

    python scripts/reel_identify.py prepare --reels-dir ~/freereign/reels/MP3
    python scripts/reel_identify.py analyze --reels-dir ~/freereign/reels/MP3 --device cuda
    python scripts/reel_identify.py match

`prepare` registers each reel file as a track in its own store, `<library>/_reels/` (the main
library skips `_` folders, so reels never mix with songs). `analyze` runs the normal stems and
lyrics passes on them: same models, stamps and resumability as the library. `match` indexes the
library's timed lyrics and finds each reel's songs with `rdj.reel_match`, writing
`<library>/_reels/_reports/reel-matches-<date>.json/.csv`.

Reports hold song names, times and speeds only, never lyric text (copyrighted; see Data.md).
"""

from __future__ import annotations

import argparse
import csv
import io
import json
from datetime import date
from pathlib import Path
from typing import Any

from rdj.config import resolve_paths
from rdj.reel_match import LyricsIndex, find_segments, tokens
from rdj.store import Library, atomic_write_bytes, atomic_write_json, sha256_file

REELS_STORE = "_reels"
AUDIO_EXT = {".mp3", ".m4a", ".wav", ".flac", ".ogg"}


def prepare(reels_dir: Path, reel_lib: Library) -> tuple[int, int]:
    """Register every reel audio file as a track. Returns (new or changed, unchanged)."""
    new = same = 0
    for path in sorted(reels_dir.iterdir()):
        if not path.is_file() or path.suffix.lower() not in AUDIO_EXT:
            continue
        code = path.stem
        source = {"path": path.name, "sha256": sha256_file(path), "size": path.stat().st_size}
        existing = reel_lib.load_track(code)
        if existing and existing.get("primary_source", {}).get("sha256") == source["sha256"]:
            same += 1
            continue
        reel_lib.save_track(
            {"track_id": code, "title": code, "artists": "reel", "primary_source": source}
        )
        new += 1
    return new, same


def _words(lyrics: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not lyrics:
        return []
    return [w for seg in lyrics.get("segments", []) for w in seg.get("words", [])]


def library_index(main_lib: Library) -> tuple[LyricsIndex, dict[str, str]]:
    """Timed words of every library track with lyrics, plus 'Artist - Title' labels."""
    tracks, labels = {}, {}
    for rec in main_lib.iter_tracks():
        tid = rec["track_id"]
        toks = tokens(_words(main_lib.load_analysis(tid, "lyrics")))
        if toks:
            tracks[tid] = toks
            labels[tid] = f"{rec.get('artists', '?')} - {rec.get('title', '?')}"
    return LyricsIndex.build(tracks), labels


def match_reels(
    reel_lib: Library, index: LyricsIndex, labels: dict[str, str]
) -> list[dict[str, Any]]:
    rows = []
    for rec in reel_lib.iter_tracks():
        code = rec["track_id"]
        lyrics = reel_lib.load_analysis(code, "lyrics")
        row: dict[str, Any] = {"reel": code, "segments": []}
        if lyrics is None:
            row["status"] = "no lyrics result"
            rows.append(row)
            continue
        reel_words = tokens(_words(lyrics))
        row["language"] = lyrics.get("language")
        row["reel_words"] = len(reel_words)
        for seg in find_segments(reel_words, index):
            d = seg.to_dict()
            d["label"] = labels.get(seg.track_id, "?")
            d["alternate_labels"] = [labels.get(t, "?") for t in seg.alternates]
            row["segments"].append(d)
        row["status"] = "matched" if row["segments"] else "no match"
        rows.append(row)
    return rows


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    with_song = [r for r in rows if r["segments"]]
    return {
        "reels": len(rows),
        "with_lyrics_result": sum(1 for r in rows if r["status"] != "no lyrics result"),
        "with_song": len(with_song),
        "with_transition": sum(1 for r in with_song if len(r["segments"]) >= 2),
        "segments": sum(len(r["segments"]) for r in rows),
        "distinct_songs": len({s["track_id"] for r in rows for s in r["segments"]}),
        "no_words": sum(1 for r in rows if r.get("reel_words") == 0),
    }


CSV_FIELDS = [
    "reel",
    "status",
    "language",
    "reel_words",
    "order",
    "track_id",
    "label",
    "reel_start",
    "reel_end",
    "track_start",
    "track_end",
    "speed",
    "anchors",
    "score",
    "alternate_labels",
]


def write_report(
    rows: list[dict[str, Any]], summary: dict[str, Any], reports_dir: Path, day: str
) -> dict[str, Path]:
    reports_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "json": reports_dir / f"reel-matches-{day}.json",
        "csv": reports_dir / f"reel-matches-{day}.csv",
    }
    atomic_write_json(paths["json"], {"summary": summary, "reels": rows})
    lines = []
    for r in rows:
        base = {k: r.get(k) for k in ("reel", "status", "language", "reel_words")}
        for k, s in enumerate(r["segments"] or [{}], 1):
            line = {**base, **{f: s[f] for f in CSV_FIELDS if f in s}}
            line["order"] = k if s else None
            line["alternate_labels"] = " | ".join(s.get("alternate_labels", []))
            lines.append(line)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=CSV_FIELDS, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(lines)
    atomic_write_bytes(paths["csv"], buf.getvalue().encode("utf-8"))
    return paths


def _analyze(reels_dir: Path, reel_lib: Library, device: str) -> int:
    from rdj.analyzers import build
    from rdj.device import resolve_device
    from rdj.runner import RunLog, run_pass

    device = resolve_device(device)
    records = list(reel_lib.iter_tracks())
    log = RunLog(reel_lib.root / "_runs", "reels")
    failed = 0
    for name in ("stems", "lyrics"):
        stats = run_pass(build(name), records, reel_lib, reels_dir, device, log)
        failed += stats.failed
        print(f"{name}: done {stats.done}, failed {stats.failed}, already {stats.fresh}")
    print(f"run log: {log.path}")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["prepare", "analyze", "match"])
    ap.add_argument("--reels-dir", type=Path, help="folder of reel audio files (prepare, analyze)")
    ap.add_argument("--library-root", help="default: RDJ_LIBRARY_ROOT or <repo>/library")
    ap.add_argument("--device", default="auto")
    args = ap.parse_args(argv)

    main_lib = Library(resolve_paths(library_root=args.library_root).library_root)
    reel_lib = Library(main_lib.root / REELS_STORE)
    if args.command in ("prepare", "analyze") and not args.reels_dir:
        ap.error("--reels-dir is required for prepare and analyze")
    if args.command == "prepare":
        new, same = prepare(args.reels_dir.expanduser(), reel_lib)
        print(f"reels registered: {new} new or changed, {same} unchanged -> {reel_lib.root}")
        return 0
    if args.command == "analyze":
        return _analyze(args.reels_dir.expanduser(), reel_lib, args.device)

    index, labels = library_index(main_lib)
    print(f"library lyrics indexed: {len(index.tracks)} tracks, {len(index.grams)} phrases")
    rows = match_reels(reel_lib, index, labels)
    summary = summarize(rows)
    day = date.today().strftime("%Y%m%d")
    paths = write_report(rows, summary, reel_lib.root / "_reports", day)
    print(json.dumps(summary, indent=2))
    print(f"report: {paths['json']} / .csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
