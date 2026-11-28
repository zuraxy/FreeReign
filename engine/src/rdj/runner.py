"""Resumable batch runner: one analyzer pass at a time over the selected tracks.

- Skips tracks whose stored result is fresh (same stamp, artifacts present) unless `force`.
- A failing track is logged and skipped; the batch continues.
- Ctrl+C stops cleanly; rerunning the same command resumes where it left off.
- Every track outcome is appended to `<library>/_runs/<timestamp>-analyze.jsonl`.
"""

from __future__ import annotations

import json
import time
import traceback
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from rdj import device as dev
from rdj.analyzers.base import Analyzer, TrackContext
from rdj.store import Library


@dataclass
class PassStats:
    analyzer: str
    selected: int = 0
    fresh: int = 0
    blocked: int = 0
    done: int = 0
    failed: int = 0
    seconds: list[float] = field(default_factory=list)
    peak_vram_mb: float = 0.0
    peak_gpu_used_mb: float = 0.0
    failures: list[str] = field(default_factory=list)

    @property
    def mean_seconds(self) -> float | None:
        return sum(self.seconds) / len(self.seconds) if self.seconds else None


def _fmt_duration(seconds: float) -> str:
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}h{m:02d}m" if h else f"{m}m{s:02d}s"


class RunLog:
    def __init__(self, runs_dir: Path, label: str):
        runs_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        self.path = runs_dir / f"{stamp}-{label}.jsonl"

    def write(self, **entry: Any) -> None:
        entry.setdefault("at", datetime.now(UTC).isoformat(timespec="seconds"))
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def run_pass(
    analyzer: Analyzer,
    tracks: list[dict[str, Any]],
    library: Library,
    songs_root: Path,
    device: str,
    log: RunLog,
    force: bool = False,
    echo: Callable[[str], None] = print,
) -> PassStats:
    stats = PassStats(analyzer=analyzer.name, selected=len(tracks))
    todo: list[TrackContext] = []
    for rec in tracks:
        ctx = TrackContext(rec, library, songs_root)
        if not ctx.source_path.is_file():
            stats.blocked += 1
            log.write(
                analyzer=analyzer.name,
                track_id=ctx.track_id,
                status="missing_audio",
                path=str(ctx.source_path),
            )
            continue
        reason = analyzer.blocked_reason(ctx)
        if reason:
            stats.blocked += 1
            log.write(
                analyzer=analyzer.name, track_id=ctx.track_id, status="blocked", reason=reason
            )
            continue
        stamp = analyzer.stamp(ctx)
        if not force and stamp is not None and library.is_fresh(ctx.track_id, stamp):
            stats.fresh += 1
            continue
        todo.append(ctx)

    echo(
        f"[{analyzer.name}] {stats.selected} selected | {stats.fresh} already done | "
        f"{stats.blocked} blocked | {len(todo)} to process"
    )
    if not todo:
        return stats

    t_setup = time.perf_counter()
    analyzer.setup(device)
    echo(f"[{analyzer.name}] model loaded on {device} in {time.perf_counter() - t_setup:.1f}s")
    try:
        for i, ctx in enumerate(todo, 1):
            dev.reset_peak_vram()
            t0 = time.perf_counter()
            try:
                stamp = analyzer.stamp(ctx)
                result = analyzer.run(ctx)
                library.save_analysis(ctx.track_id, analyzer.name, stamp, result)
            except Exception as exc:  # noqa: BLE001 - keep the batch alive
                stats.failed += 1
                stats.failures.append(f"{ctx.track_id} ({ctx.label}): {exc}")
                log.write(
                    analyzer=analyzer.name,
                    track_id=ctx.track_id,
                    status="failed",
                    error=repr(exc),
                    traceback=traceback.format_exc(limit=8),
                )
                echo(f"[{analyzer.name} {i}/{len(todo)}] FAILED {ctx.label}: {exc}")
                continue
            secs = time.perf_counter() - t0
            stats.done += 1
            stats.seconds.append(secs)
            vram = dev.peak_vram_mb() or 0.0
            used = dev.gpu_used_mb() or 0.0
            stats.peak_vram_mb = max(stats.peak_vram_mb, vram)
            stats.peak_gpu_used_mb = max(stats.peak_gpu_used_mb, used)
            log.write(
                analyzer=analyzer.name,
                track_id=ctx.track_id,
                status="ok",
                seconds=round(secs, 2),
                peak_vram_mb=vram or None,
                gpu_used_mb=used or None,
            )
            eta = (len(todo) - i) * (sum(stats.seconds) / len(stats.seconds))
            echo(
                f"[{analyzer.name} {i}/{len(todo)}] {secs:6.1f}s  ETA {_fmt_duration(eta)}  {ctx.label}"
            )
    finally:
        analyzer.teardown()
    return stats


def benchmark_sample(tracks: list[dict[str, Any]], n: int) -> list[dict[str, Any]]:
    """Evenly spaced sample so the benchmark is not biased toward one playlist."""
    if len(tracks) <= n:
        return list(tracks)
    step = len(tracks) / n
    return [tracks[int(i * step)] for i in range(n)]
