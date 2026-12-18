"""Rule-planner survey (scripts/planner_survey.py). JSON only, no audio."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

from test_planner import _store

from rdj.store import Library

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "planner_survey.py"
_spec = importlib.util.spec_from_file_location("planner_survey", SCRIPT)
ps = importlib.util.module_from_spec(_spec)
sys.modules["planner_survey"] = ps
_spec.loader.exec_module(ps)


def test_survey_writes_a_report(tmp_path, capsys):
    lib = Library(tmp_path)
    for tid in ("A1", "B2", "C3"):
        _store(lib, tid)
    _store(lib, "D4", overrides={"scene": "opm"})
    assert (
        ps.main(["--selection", "all", "--n", "2", "--k", "2", "--library-root", str(tmp_path)])
        == 0
    )
    report = json.loads(next((tmp_path / "_reports").glob("planner-survey-*.json")).read_text())
    assert report["songs_a"] == 2 and report["pairs"] == 6
    assert report["blocked_pairs"] >= 1  # D4 is OPM, the rest aren't
    assert report["top_1"]["plans"] == 2 and report["top_k"]["plans"] == 4
    assert sum(report["top_k"]["moves"].values()) == 4
    assert "report:" in capsys.readouterr().out
