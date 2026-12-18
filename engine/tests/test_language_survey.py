"""Language survey (scripts/language_survey.py): window picking and per-track summaries.

The survey checks each track's language at several sung windows instead of the first 30 s, to
size the mixed-language problem for Decisions Q6. Only these pure parts are tested; the model call
runs on the GPU machine.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "language_survey.py"
_spec = importlib.util.spec_from_file_location("language_survey", SCRIPT)
ls = importlib.util.module_from_spec(_spec)
sys.modules["language_survey"] = ls
_spec.loader.exec_module(ls)

ALLOWED = {"en", "tl", "es", "ko", "ja", "pt", "fr"}


def test_windows_come_one_per_part_at_the_loudest_vocals():
    # 150 s: quiet intro, then vocals peak around 40 s and 100 s.
    db = [-60.0] * 150
    for s in range(35, 65):
        db[s] = -15.0
    for s in range(95, 125):
        db[s] = -12.0
    starts = ls.pick_windows(db, n=2, win=30)
    assert starts == [35, 95]


def test_silent_parts_get_no_window():
    db = [-60.0] * 120
    for s in range(70, 110):
        db[s] = -18.0
    assert ls.pick_windows(db, n=2, win=30) == [70]  # first half has no singing


def test_short_track_gets_one_window_if_sung():
    assert ls.pick_windows([-20.0] * 25, n=5, win=30) == [0]
    assert ls.pick_windows([-70.0] * 25, n=5, win=30) == []


def test_allowed_set_overrules_implausible_languages():
    # Whisper's top guess is Norwegian, but English is the best allowed language.
    windows = [{"nn": 0.55, "en": 0.40, "da": 0.05}, {"en": 0.9, "nn": 0.1}]
    s = ls.summarize(windows, ALLOWED)
    assert s["window_any"] == ["nn", "en"]
    assert s["window_allowed"] == ["en", "en"]
    assert s["track_allowed"] == "en"
    assert s["mixed"] is False


def test_confident_second_language_marks_a_track_mixed():
    windows = [{"en": 0.95}, {"es": 0.92, "en": 0.05}, {"en": 0.9}, {"en": 0.85}]
    s = ls.summarize(windows, ALLOWED)
    assert s["track_allowed"] == "en"
    assert s["mixed"] is True
    assert s["languages"] == ["en", "es"]
    assert s["agreement"] == 0.75


def test_unsure_window_does_not_mark_a_track_mixed():
    windows = [{"en": 0.95}, {"tl": 0.45, "en": 0.40}, {"en": 0.9}]
    s = ls.summarize(windows, ALLOWED)
    assert s["mixed"] is False


def test_no_sung_windows_means_no_language():
    s = ls.summarize([], ALLOWED)
    assert s["track_allowed"] is None
    assert s["mixed"] is False
    assert s["agreement"] is None
