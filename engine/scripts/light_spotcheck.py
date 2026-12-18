"""Listening sheet for the ENG-004 acceptance spot check (read-only).

Picks N evenly spaced tracks from a selection that have all four light-tier results and writes
`<library>/_reports/light-spotcheck-<date>.csv`: the audio file, BPM, beats per bar, first
downbeat, key (Camelot, confidence), LUFS, section starts and phrase starts as m:ss. A person
plays each file and marks the `ok_*` columns. No audio is read here.

    python scripts/light_spotcheck.py [--selection party] [--n 20]
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rdj.config import resolve_paths  # noqa: E402
from rdj.ingest import select_tracks  # noqa: E402
from rdj.runner import benchmark_sample  # noqa: E402
from rdj.store import Library  # noqa: E402

ANALYZERS = ("beats", "key", "energy", "structure")
COLUMNS = [
    "track_id",
    "artists",
    "title",
    "file",
    "bpm",
    "beats_per_bar",
    "first_downbeat",
    "key",
    "camelot",
    "key_confidence",
    "lufs",
    "section_starts",
    "phrase_starts",
    "ok_beats",
    "ok_key",
    "ok_sections",
    "ok_phrases",
    "notes",
]


def mmss(seconds: float | None) -> str:
    if seconds is None:
        return ""
    m, s = divmod(round(float(seconds), 1), 60)
    return f"{int(m)}:{s:04.1f}"


def sheet_row(record: dict[str, Any], results: dict[str, dict[str, Any]]) -> dict[str, Any]:
    b, k, e, s = (results[n] for n in ANALYZERS)
    return {
        "track_id": record["track_id"],
        "artists": record.get("artists", ""),
        "title": record.get("title", ""),
        "file": (record.get("primary_source") or {}).get("path", ""),
        "bpm": b.get("bpm"),
        "beats_per_bar": b.get("beats_per_bar"),
        "first_downbeat": mmss(b.get("first_downbeat_s")),
        "key": k.get("key"),
        "camelot": k.get("camelot"),
        "key_confidence": k.get("confidence"),
        "lufs": e.get("lufs"),
        "section_starts": " ".join(mmss(x["start_s"]) for x in s.get("sections", [])),
        "phrase_starts": " ".join(mmss(t) for t in s.get("phrase_starts_s", [])),
        **{c: "" for c in COLUMNS if c.startswith("ok_") or c == "notes"},
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--songs-root")
    ap.add_argument("--library-root")
    ap.add_argument("--selection", default="party", choices=["mvp", "party", "all"])
    ap.add_argument("--n", type=int, default=20)
    args = ap.parse_args(argv)

    paths = resolve_paths(args.songs_root, args.library_root)
    lib = Library(paths.library_root)
    ready = []
    for rec in select_tracks(lib, args.selection):
        results = {n: lib.load_analysis(rec["track_id"], n) for n in ANALYZERS}
        if all(results.values()):
            ready.append((rec, results))
    if not ready:
        print("No tracks with all four light-tier results.", file=sys.stderr)
        return 1
    picked = benchmark_sample(ready, args.n)
    out = paths.library_root / "_reports" / f"light-spotcheck-{datetime.now(UTC):%Y%m%d}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(sheet_row(rec, res) for rec, res in picked)
    print(f"{len(picked)} of {len(ready)} ready tracks -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
