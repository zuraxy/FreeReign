"""Listening sheet for the ENG-004 spot check (scripts/light_spotcheck.py). JSON only, no audio."""

from __future__ import annotations

import csv
import importlib.util
import sys
from pathlib import Path

from rdj.store import Library, Stamp

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "light_spotcheck.py"
_spec = importlib.util.spec_from_file_location("light_spotcheck", SCRIPT)
ls = importlib.util.module_from_spec(_spec)
sys.modules["light_spotcheck"] = ls
_spec.loader.exec_module(ls)

RESULTS = {
    "beats": {"bpm": 124.0, "beats_per_bar": 4, "first_downbeat_s": 0.48},
    "key": {"key": "A minor", "camelot": "8A", "confidence": 0.12},
    "energy": {"lufs": -8.1},
    "structure": {
        "sections": [{"start_s": 0.48}, {"start_s": 62.5}],
        "phrase_starts_s": [0.48, 15.96, 31.44],
    },
}


def test_mmss():
    assert ls.mmss(62.54) == "1:02.5"
    assert ls.mmss(0.48) == "0:00.5"
    assert ls.mmss(None) == ""


def test_sheet_lists_only_tracks_with_all_four_results(tmp_path):
    lib = Library(tmp_path / "library")
    for tid in ("A", "B"):
        lib.save_track(
            {
                "track_id": tid,
                "title": f"Song {tid}",
                "artists": "X",
                "available": True,
                "playlists": ["Bar_Club_Party_Candidates"],
                "primary_source": {"path": f"{tid}.mp3", "sha256": "s"},
            }
        )
    for name, res in RESULTS.items():
        lib.save_analysis("A", name, Stamp(name, "1", "m", "s"), res)
    lib.save_analysis("B", "beats", Stamp("beats", "1", "m", "s"), RESULTS["beats"])

    assert ls.main(["--library-root", str(lib.root), "--songs-root", str(tmp_path)]) == 0
    [out] = (lib.root / "_reports").glob("light-spotcheck-*.csv")
    rows = list(csv.DictReader(out.open(encoding="utf-8")))
    assert [r["track_id"] for r in rows] == ["A"]
    assert rows[0]["section_starts"] == "0:00.5 1:02.5"
    assert rows[0]["phrase_starts"] == "0:00.5 0:16.0 0:31.4"
    assert rows[0]["camelot"] == "8A" and rows[0]["ok_key"] == ""
