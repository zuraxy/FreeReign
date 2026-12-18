"""Reel benchmark (scripts/reel_metric.py): the trust rules and the cut-window distance."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "reel_metric.py"
_spec = importlib.util.spec_from_file_location("reel_metric", SCRIPT)
rm = importlib.util.module_from_spec(_spec)
sys.modules["reel_metric"] = rm
_spec.loader.exec_module(rm)


def seg(tid, reel_start, reel_end, track_start, track_end, speed=1.0, anchors=8, alternates=()):
    return {
        "track_id": tid,
        "reel_start": reel_start,
        "reel_end": reel_end,
        "track_start": track_start,
        "track_end": track_end,
        "speed": speed,
        "anchors": anchors,
        "score": 100.0,
        "alternates": list(alternates),
        "label": tid,
    }


def report(*segments):
    return {"reels": [{"reel": "r1", "status": "matched", "segments": list(segments)}]}


def test_a_clean_change_of_song_is_trusted_with_its_cut_windows():
    (t,) = rm.transitions(report(seg("A", 0, 20, 60, 80), seg("B", 24, 40, 30, 46)))
    assert t["trusted"] and t["distrust"] == []
    assert t["a_window"] == (80, 84) and t["b_window"] == (26, 30)


def test_weak_evidence_is_not_trusted_and_says_why():
    few = rm.transitions(report(seg("A", 0, 20, 60, 80, anchors=3), seg("B", 21, 40, 30, 49)))
    alt = rm.transitions(
        report(seg("A", 0, 20, 60, 80), seg("B", 21, 40, 30, 49, alternates=["C"]))
    )
    fast = rm.transitions(report(seg("A", 0, 20, 60, 80), seg("B", 21, 40, 30, 49, speed=1.5)))
    far = rm.transitions(report(seg("A", 0, 20, 60, 80), seg("B", 50, 60, 30, 40)))
    assert few[0]["distrust"] == ["few_anchors"]
    assert alt[0]["distrust"] == ["ambiguous"]
    assert fast[0]["distrust"] == ["speed_range"]
    assert far[0]["distrust"] == ["long_gap"]


def test_the_same_song_twice_is_no_transition():
    assert rm.transitions(report(seg("A", 0, 20, 60, 80), seg("A", 22, 40, 82, 100))) == []


def test_bars_off_is_zero_inside_the_window_and_counts_bars_outside():
    assert rm.bars_off(82.0, (80.0, 84.0), 2.0) == 0.0
    assert rm.bars_off(76.0, (80.0, 84.0), 2.0) == 2.0
    assert rm.bars_off(90.0, (80.0, 84.0), 2.0) == 3.0
