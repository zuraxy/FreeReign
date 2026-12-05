"""Heavy-run watchdog (scripts/heavy_watchdog.py), driven by fake `rdj analyze` processes.

Each fake run follows one step list per attempt: `ok` / `failed` append a run-log line like the
real runner, `summary` prints the CLI's closing `run log:` line, `hang` sleeps forever, and
`exit:N` exits with code N.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform == "win32", reason="the watchdog runs in WSL/Linux (process groups, signals)"
)

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "heavy_watchdog.py"
_spec = importlib.util.spec_from_file_location("heavy_watchdog", SCRIPT)
wd = importlib.util.module_from_spec(_spec)
sys.modules["heavy_watchdog"] = wd  # dataclasses resolve annotations through sys.modules
_spec.loader.exec_module(wd)

FAKE_RUN = """
import json, pathlib, sys, time
runs, counter, plan = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), json.loads(sys.argv[3])
n = int(counter.read_text()) if counter.exists() else 0
counter.write_text(str(n + 1))
log = runs / f"attempt{n}-analyze.jsonl"
for step in plan[min(n, len(plan) - 1)]:
    if step in ("ok", "failed"):
        with log.open("a") as fh:
            fh.write(json.dumps({"analyzer": "stems", "status": step}) + "\\n")
    elif step == "summary":
        print(f"run log: {log}", flush=True)
    elif step == "hang":
        time.sleep(120)
    elif step.startswith("exit:"):
        sys.exit(int(step[5:]))
"""


def _config(tmp_path: Path, plan: list[list[str]], **overrides) -> tuple[object, Path]:
    runs = tmp_path / "_runs"
    runs.mkdir()
    script = tmp_path / "fake_run.py"
    script.write_text(FAKE_RUN)
    counter = tmp_path / "attempts"
    cfg = wd.Config(
        cmd=[sys.executable, str(script), str(runs), str(counter), json.dumps(plan)],
        runs_dir=runs,
        stall_s=1.0,
        fail_streak=3,
        max_restarts=5,
        poll_s=0.05,
        restart_delay_s=0.0,
        kill_grace_s=2.0,
    )
    for key, value in overrides.items():
        setattr(cfg, key, value)
    return cfg, counter


def _attempts(counter: Path) -> int:
    return int(counter.read_text()) if counter.exists() else 0


def _run(cfg) -> tuple[int, list[str]]:
    lines: list[str] = []
    return wd.supervise(cfg, echo=lines.append), lines


def test_clean_finish_runs_once(tmp_path):
    cfg, counter = _config(tmp_path, [["ok", "ok", "summary", "exit:0"]])
    code, _ = _run(cfg)
    assert code == 0
    assert _attempts(counter) == 1


def test_stall_kills_and_restarts(tmp_path):
    cfg, counter = _config(tmp_path, [["ok", "hang"], ["ok", "summary", "exit:0"]])
    code, lines = _run(cfg)
    assert code == 0
    assert _attempts(counter) == 2
    assert any("no track finished" in line for line in lines)


def test_failure_streak_kills_and_restarts(tmp_path):
    cfg, counter = _config(
        tmp_path, [["ok", "failed", "failed", "failed", "hang"], ["ok", "summary", "exit:0"]]
    )
    code, lines = _run(cfg)
    assert code == 0
    assert _attempts(counter) == 2
    assert any("failed in a row" in line for line in lines)


def test_isolated_failures_do_not_trigger_a_restart(tmp_path):
    cfg, counter = _config(
        tmp_path, [["failed", "failed", "ok", "failed", "failed", "ok", "summary", "exit:1"]]
    )
    code, lines = _run(cfg)
    assert code == 1  # the CLI's "finished, some tracks failed" exit, passed through
    assert _attempts(counter) == 1
    assert any("some tracks failed" in line for line in lines)


def test_crash_without_summary_restarts(tmp_path):
    cfg, counter = _config(tmp_path, [["ok", "exit:1"], ["ok", "summary", "exit:0"]])
    code, _ = _run(cfg)
    assert code == 0
    assert _attempts(counter) == 2


def test_two_attempts_without_progress_ask_for_a_wsl_reset(tmp_path):
    cfg, counter = _config(tmp_path, [["ok", "hang"], ["hang"], ["hang"], ["ok", "exit:0"]])
    code, lines = _run(cfg)
    assert code == wd.EXIT_NEEDS_RESET
    assert _attempts(counter) == 3  # progress, then two attempts with none
    assert any("wsl --shutdown" in line for line in lines)


def test_restart_limit_stops_the_loop(tmp_path):
    cfg, counter = _config(tmp_path, [["ok", "hang"]], max_restarts=2)
    code, lines = _run(cfg)
    assert code == 1
    assert _attempts(counter) == 3  # the first run + 2 restarts
    assert any("restart limit" in line for line in lines)


def test_default_command_pins_cuda_and_passes_extra_args(tmp_path):
    cmd = wd.analyze_command("/usr/bin/uv", ["--demucs-model", "htdemucs"])
    assert cmd[:4] == ["/usr/bin/uv", "run", "rdj", "analyze"]
    assert cmd[4:6] == ["--device", "cuda"]
    assert cmd[-2:] == ["--demucs-model", "htdemucs"]
