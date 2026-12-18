"""Reel identification script (scripts/reel_identify.py, ENG-008): registering reels as tracks
in their own store, and matching their lyrics results against the library. No audio or GPU: the
lyrics results are written as JSON directly. All text is invented."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

from rdj.store import Library, atomic_write_json

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "reel_identify.py"
_spec = importlib.util.spec_from_file_location("reel_identify", SCRIPT)
ri = importlib.util.module_from_spec(_spec)
sys.modules["reel_identify"] = ri
_spec.loader.exec_module(ri)


def _words(prefix: str, first: int, count: int, at: float = 0.0):
    return [
        {
            "word": f"{prefix}{i}",
            "start": at + (i - first) * 0.5,
            "end": at + (i - first) * 0.5 + 0.3,
        }
        for i in range(first, first + count)
    ]


def _lyrics(lib: Library, tid: str, words, language="en"):
    atomic_write_json(
        lib.analysis_json(tid, "lyrics"),
        {"language": language, "segments": [{"text": "", "words": words}]},
    )


def test_prepare_registers_each_reel_once(tmp_path):
    reels = tmp_path / "MP3"
    reels.mkdir()
    (reels / "DaAAAA.mp3").write_bytes(b"one")
    (reels / "DbBBBB.mp3").write_bytes(b"two")
    (reels / "notes.txt").write_text("x")
    lib = Library(tmp_path / "_reels")
    assert ri.prepare(reels, lib) == (2, 0)
    rec = lib.load_track("DaAAAA")
    assert rec["primary_source"]["path"] == "DaAAAA.mp3"
    assert len(rec["primary_source"]["sha256"]) == 64
    assert ri.prepare(reels, lib) == (0, 2)


def test_match_reports_songs_without_any_lyric_text(tmp_path):
    main = Library(tmp_path / "library")
    for tid, title, prefix in (
        ("T1", "Song One", "a"),
        ("T2", "Song Two", "b"),
        ("T3", "Other", "c"),
    ):
        main.save_track({"track_id": tid, "title": title, "artists": "Artist"})
        _lyrics(main, tid, _words(prefix, 0, 100))
    reels = Library(tmp_path / "library" / "_reels")
    reels.save_track({"track_id": "DaAAAA", "title": "DaAAAA"})
    _lyrics(reels, "DaAAAA", _words("a", 20, 12) + _words("b", 40, 12, at=7.0))
    reels.save_track({"track_id": "DbBBBB", "title": "DbBBBB"})  # no lyrics result yet

    index, labels = ri.library_index(main)
    rows = ri.match_reels(reels, index, labels)
    by_reel = {r["reel"]: r for r in rows}
    segs = by_reel["DaAAAA"]["segments"]
    assert [s["track_id"] for s in segs] == ["T1", "T2"]
    assert segs[0]["label"] == "Artist - Song One"
    assert by_reel["DbBBBB"]["status"] == "no lyrics result"

    summary = ri.summarize(rows)
    assert summary["reels"] == 2 and summary["with_song"] == 1 and summary["with_transition"] == 1

    out = ri.write_report(rows, summary, tmp_path / "reports", "20261214")
    text = out["json"].read_text(encoding="utf-8") + out["csv"].read_text(encoding="utf-8")
    assert "Song One" in text
    for word in ("a20", "b45"):
        assert word not in text
    assert json.loads(out["json"].read_text(encoding="utf-8"))["summary"]["with_song"] == 1
