#!/usr/bin/env python3
"""Watchdog for the long heavy-tier run (ENG-018). Standard library only.

Runs `uv run rdj analyze --device cuda` and watches the run log
(`<library>/_runs/*.jsonl`, one line per finished track). It kills the run and starts it
again (the runner resumes, so finished tracks are kept) when:

- no track finishes for `--stall-minutes` (default 10). On 29 Nov a Windows NVIDIA driver
  reset left the run spinning in a CUDA copy forever, with no error;
- `--fail-streak` tracks fail in a row (default 5), the signature of a lost GPU;
- the run exits without its closing summary (a crash).

A finished run, a finished run where some tracks failed (exit 1 with the summary), and your
own Ctrl+C all stop the watchdog. `--device cuda` is pinned so a broken GPU fails loudly
instead of quietly falling back to the CPU.

If two attempts in a row make no progress, the GPU connection itself is gone; only
`wsl --shutdown` from Windows fixes that, so the watchdog exits with code 75. To have that
handled too, launch from Windows PowerShell:

    for ($i = 0; $i -lt 3; $i++) { wsl -d Ubuntu -- bash -lc "python3 ~/freereign/engine/scripts/heavy_watchdog.py"; if ($LASTEXITCODE -ne 75) { break }; wsl --shutdown; Start-Sleep 20 }

Inside Ubuntu: `python3 ~/freereign/engine/scripts/heavy_watchdog.py`. Arguments after `--`
go to `rdj analyze`, e.g. `-- --demucs-model htdemucs`.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

EXIT_NEEDS_RESET = 75  # EX_TEMPFAIL: the caller should reset WSL and start again
SUMMARY_MARKER = "run log:"  # the last line `rdj analyze` prints after a complete run


@dataclass
class Config:
    cmd: list[str]
    runs_dir: Path
    cwd: Path | None = None
    stall_s: float = 600.0
    fail_streak: int = 5
    max_restarts: int = 20
    poll_s: float = 10.0
    restart_delay_s: float = 15.0
    kill_grace_s: float = 15.0


def _say(message: str) -> None:
    print(message, flush=True)


class _Attempt:
    """One launch of the run: the process, its forwarded stdout, and its run log."""

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self._known = set(cfg.runs_dir.glob("*.jsonl")) if cfg.runs_dir.is_dir() else set()
        self._log: Path | None = None
        self._offset = 0
        self.ok = 0
        self.streak = 0
        self.summary = False
        self.last_activity = time.monotonic()
        self.proc = subprocess.Popen(
            cfg.cmd,
            cwd=cfg.cwd,
            stdout=subprocess.PIPE,
            text=True,
            errors="replace",
            bufsize=1,
            start_new_session=True,  # own process group: we can kill uv and Python together
            env=dict(os.environ, PYTHONUNBUFFERED="1"),
        )
        self._reader = threading.Thread(target=self._forward, daemon=True)
        self._reader.start()

    def _forward(self) -> None:
        assert self.proc.stdout is not None
        for line in self.proc.stdout:
            self.last_activity = time.monotonic()
            if line.startswith(SUMMARY_MARKER):
                self.summary = True
            sys.stdout.write(line)
            sys.stdout.flush()

    def poll_log(self) -> None:
        if self._log is None:
            if not self.cfg.runs_dir.is_dir():
                return
            new = [p for p in self.cfg.runs_dir.glob("*.jsonl") if p not in self._known]
            if not new:
                return
            self._log = max(new, key=lambda p: p.stat().st_mtime)
        try:
            with self._log.open("rb") as fh:
                fh.seek(self._offset)
                chunk = fh.read()
        except OSError:
            return
        end = chunk.rfind(b"\n")
        if end < 0:
            return
        self._offset += end + 1
        for raw in chunk[: end + 1].splitlines():
            try:
                status = json.loads(raw).get("status")
            except (ValueError, AttributeError):
                continue
            self.last_activity = time.monotonic()
            if status == "ok":
                self.ok += 1
                self.streak = 0
            elif status == "failed":
                self.streak += 1

    def finish_reading(self) -> None:
        self._reader.join(timeout=5)
        self.poll_log()

    def stop(self, sig: int = signal.SIGTERM) -> None:
        if self.proc.poll() is None:
            self._signal(sig)
            try:
                self.proc.wait(self.cfg.kill_grace_s)
            except subprocess.TimeoutExpired:
                self._signal(signal.SIGKILL)  # a process stuck inside the driver may need this
                self.proc.wait()
        self._signal(signal.SIGKILL)  # anything left in the group, e.g. the Python under uv
        self._reader.join(timeout=5)

    def _signal(self, sig: int) -> None:
        try:
            os.killpg(self.proc.pid, sig)
        except (ProcessLookupError, PermissionError):
            pass


def _fmt_idle(seconds: float) -> str:
    return f"{seconds:.0f}s" if seconds < 120 else f"{seconds / 60:.0f} min"


def _watch(attempt: _Attempt, cfg: Config) -> str | None:
    """Wait until the run exits (returns None) or misbehaves (returns why)."""
    while True:
        attempt.poll_log()
        if attempt.proc.poll() is not None:
            attempt.finish_reading()
            return None
        if attempt.streak >= cfg.fail_streak:
            return f"{attempt.streak} tracks failed in a row"
        idle = time.monotonic() - attempt.last_activity
        if idle > cfg.stall_s:
            return f"no track finished for {_fmt_idle(idle)}"
        time.sleep(cfg.poll_s)


def supervise(cfg: Config, echo: Callable[[str], None] = _say) -> int:
    restarts = 0
    idle_faults = 0  # consecutive attempts that faulted without finishing a single track
    attempt: _Attempt | None = None
    try:
        while True:
            attempt = _Attempt(cfg)
            fault = _watch(attempt, cfg)
            if fault is None:
                code = attempt.proc.returncode
                if code == 0:
                    echo("watchdog: run finished.")
                    return 0
                if code in (130, -signal.SIGINT):
                    return 130
                if attempt.summary:
                    echo(
                        "watchdog: run finished, but some tracks failed (see the summary above). "
                        "Rerun to retry them."
                    )
                    return code
                fault = f"the run exited with code {code} before finishing"
            attempt.stop()
            idle_faults = 0 if attempt.ok else idle_faults + 1
            echo(f"watchdog: {fault}; stopped it ({attempt.ok} tracks done in this attempt).")
            if idle_faults >= 2:
                echo(
                    "watchdog: two attempts in a row made no progress, so the GPU connection is "
                    "probably lost. In Windows PowerShell run `wsl --shutdown`, reopen Ubuntu "
                    "and start the watchdog again."
                )
                return EXIT_NEEDS_RESET
            if restarts >= cfg.max_restarts:
                echo(f"watchdog: restart limit ({cfg.max_restarts}) reached; giving up.")
                return 1
            restarts += 1
            echo(
                f"watchdog: restart {restarts}/{cfg.max_restarts} in "
                f"{cfg.restart_delay_s:.0f}s (finished tracks are kept)."
            )
            time.sleep(cfg.restart_delay_s)
    except KeyboardInterrupt:
        echo("\nwatchdog: Ctrl+C, stopping the run.")
        if attempt is not None:
            attempt.stop(signal.SIGINT)
        return 130


def analyze_command(uv: str, extra: list[str]) -> list[str]:
    return [uv, "run", "rdj", "analyze", "--device", "cuda", *extra]


def _find_uv() -> str:
    found = shutil.which("uv")
    if found:
        return found
    local = Path.home() / ".local" / "bin" / "uv"
    if local.is_file():
        return str(local)
    raise SystemExit("watchdog: can't find `uv`. Run `source ~/.local/bin/env` and try again.")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Run `rdj analyze` and restart it when it hangs or loses the GPU.",
        epilog="Arguments after -- are passed to `rdj analyze`.",
    )
    p.add_argument(
        "--engine-dir",
        default=str(Path(__file__).resolve().parents[1]),
        help="the engine folder to run in (default: the one holding this script)",
    )
    p.add_argument(
        "--runs-dir",
        help="run-log folder (default: $RDJ_LIBRARY_ROOT/_runs, else <repo>/library/_runs)",
    )
    p.add_argument("--stall-minutes", type=float, default=10.0)
    p.add_argument("--fail-streak", type=int, default=5)
    p.add_argument("--max-restarts", type=int, default=20)
    p.add_argument("extra", nargs=argparse.REMAINDER)
    args = p.parse_args(argv)

    engine_dir = Path(args.engine_dir).expanduser().resolve()
    if not (engine_dir / "pyproject.toml").is_file():
        raise SystemExit(f"watchdog: {engine_dir} is not the engine folder (no pyproject.toml).")
    if args.runs_dir:
        runs_dir = Path(args.runs_dir).expanduser()
    elif os.environ.get("RDJ_LIBRARY_ROOT"):
        runs_dir = Path(os.environ["RDJ_LIBRARY_ROOT"]).expanduser() / "_runs"
    else:
        runs_dir = engine_dir.parent / "library" / "_runs"
    extra = args.extra[1:] if args.extra[:1] == ["--"] else args.extra

    cfg = Config(
        cmd=analyze_command(_find_uv(), extra),
        runs_dir=runs_dir,
        cwd=engine_dir,
        stall_s=args.stall_minutes * 60,
        fail_streak=args.fail_streak,
        max_restarts=args.max_restarts,
    )
    _say(
        f"watchdog: running `{' '.join(cfg.cmd[1:])}` in {engine_dir}; restarts after "
        f"{args.stall_minutes:g} min without a finished track or {args.fail_streak} failures in a row."
    )
    return supervise(cfg)


if __name__ == "__main__":
    raise SystemExit(main())
