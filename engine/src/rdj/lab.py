"""The private experiment root (ENG-042): a validated snapshot of the analysis library, source and
dependency digests, and immutable runs.

Experiments never touch the shared library. `prepare` copies what they read from it (track
records, analyses, overrides, the language survey, the reel matches, the archived listening sets)
into `<lab>/library`, keeping paths, and records every file's sha256 in `<lab>/snapshot.json`.
A second `prepare` verifies that copy and keeps it: if the source has moved on since, it says
which files changed and changes nothing. Stems are large, so they are fetched per track, on
demand, from the source the snapshot names. The source is only ever read.

A `Run` is a folder keyed by a digest of its inputs. Files are written atomically, each with its
hash in `parts.json`, and `manifest.json` last, so an interrupted run resumes from verified files
and never looks complete.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as pkg_version
from pathlib import Path
from typing import Any

from rdj.config import REPO_ROOT
from rdj.store import atomic_write_json, read_json, sha256_file

SNAPSHOT = "snapshot.json"
STEM_NAMES = ("vocals.opus", "instrumental.opus")
# Read by planners, labels, benchmarks and replays, relative to the library root.
EXTRA_GLOBS = (
    "_reports/language-survey-*.csv",
    "_reels/_reports/reel-matches-*.json",
    "_listening/*/*",
)
DEPENDENCIES = (
    "numpy",
    "scipy",
    "soundfile",
    "soxr",
    "pedalboard",
    "pyloudnorm",
    "librosa",
    "beat-this",
    "torch",
)


class SnapshotError(RuntimeError):
    """The experiment root can't be trusted or would overlap the source library."""


def digest(obj: Any) -> str:
    """sha256 of an object's canonical JSON."""
    blob = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def source_state() -> dict[str, Any]:
    """What code is running: a digest over every engine source and script file (the tree may be
    dirty, so a commit alone doesn't identify it), and the commit."""
    root = REPO_ROOT / "engine"
    files = sorted([*(root / "src").rglob("*.py"), *(root / "scripts").glob("*.py")])
    hashes = {
        p.relative_to(root).as_posix(): hashlib.sha256(
            p.read_bytes().replace(b"\r\n", b"\n")
        ).hexdigest()
        for p in files
    }
    try:
        commit = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=10,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        commit = ""
    return {"digest": digest(hashes), "commit": commit or None, "files": len(files)}


def dependency_versions() -> dict[str, str | None]:
    out: dict[str, str | None] = {}
    for name in DEPENDENCIES:
        try:
            out[name] = pkg_version(name)
        except PackageNotFoundError:
            out[name] = None
    return out


# --------------------------------------------------------------------------- snapshot


def _wanted(source: Path) -> list[Path]:
    """The source files a snapshot holds, relative to the library root, in a stable order."""
    out = []
    for child in sorted(source.iterdir()):
        if child.is_dir() and not child.name.startswith(("_", ".")):
            out += [child / "track.json", child / "overrides.json"]
            out += sorted((child / "analysis").glob("*.json"))
    for pattern in EXTRA_GLOBS:
        out += sorted(source.glob(pattern))
    return [p.relative_to(source) for p in out if p.is_file()]


def _copy(src: Path, dest: Path) -> str:
    """Atomic copy; returns the sha256 of the bytes written."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(f".{dest.name}.tmp")
    shutil.copyfile(src, tmp)
    sha = sha256_file(tmp)
    os.replace(tmp, dest)
    return sha


def prepare(source_library: Path, lab_root: Path, stems_for: list[str] | None = None) -> dict:
    """Create the snapshot, or verify the one that is there. Returns its record, with
    `source_changes`: files that differ in the source today (the snapshot keeps its version)."""
    source, lab_root = Path(source_library).resolve(), Path(lab_root).resolve()
    if source == lab_root or source in lab_root.parents or lab_root in source.parents:
        raise SnapshotError("the experiment root and the source library must be separate folders")
    if not source.is_dir():
        raise SnapshotError(f"no source library at {source}")
    dest = lab_root / "library"
    snap = read_json(lab_root / SNAPSHOT)
    wanted = [p.as_posix() for p in _wanted(source)]
    changes: list[str] = []
    if snap is None:
        files = {}
        for rel in wanted:
            files[rel] = {"sha256": _copy(source / rel, dest / rel)}
            files[rel]["size"] = (dest / rel).stat().st_size
        snap = {
            "schema": 1,
            "created": now(),
            "source_library": str(source),
            "digest": digest({k: v["sha256"] for k, v in files.items()}),
            "files": files,
        }
        atomic_write_json(lab_root / SNAPSHOT, snap)
    else:
        for rel, rec in snap["files"].items():
            path = dest / rel
            if not path.is_file() or sha256_file(path) != rec["sha256"]:
                raise SnapshotError(
                    f"{rel} in the snapshot is missing or was changed; move {lab_root} aside "
                    "and prepare a new one"
                )
        if str(source) == snap["source_library"]:
            for rel in sorted(set(wanted) | set(snap["files"])):
                rec, src = snap["files"].get(rel), source / rel
                if rec is None or not src.is_file() or sha256_file(src) != rec["sha256"]:
                    changes.append(rel)
    missing = [t for t in stems_for or [] if not ensure_stems(lab_root, t)]
    return {**snap, "source_changes": changes, "missing_stems": missing}


def ensure_stems(lab_root: Path, track_id: str) -> list[Path]:
    """The track's two stems in the snapshot, copied from the source the first time. Empty when
    the source has none."""
    lab_root = Path(lab_root)
    snap = read_json(lab_root / SNAPSHOT)
    if snap is None or "/" in track_id or track_id.startswith("."):
        return []
    dest = lab_root / "library" / track_id / "stems"
    src = Path(snap["source_library"]) / track_id / "stems"
    out = []
    for name in STEM_NAMES:
        if not (dest / name).is_file():
            if not (src / name).is_file():
                return []
            _copy(src / name, dest / name)
        out.append(dest / name)
    return out


# --------------------------------------------------------------------------- runs


class Run:
    """An immutable result folder, `<root>/runs/<kind>/<digest of inputs>/`."""

    def __init__(self, root: Path, kind: str, inputs: dict[str, Any]):
        self.inputs = inputs
        self.run_id = digest(inputs)[:16]
        self.dir = Path(root) / "runs" / kind / self.run_id
        self._parts = self.dir / "parts.json"

    def parts(self) -> dict[str, str]:
        return read_json(self._parts) or {}

    def has(self, name: str) -> bool:
        """Is this file there with the bytes that were recorded?"""
        sha, path = self.parts().get(name), self.dir / name
        return sha is not None and path.is_file() and sha256_file(path) == sha

    def record(self, name: str) -> Path:
        """Register a file already written (atomically) in the run folder."""
        path = self.dir / name
        atomic_write_json(self._parts, {**self.parts(), name: sha256_file(path)})
        return path

    def put_json(self, name: str, obj: Any) -> Path:
        atomic_write_json(self.dir / name, obj)
        return self.record(name)

    def finish(self, summary: dict[str, Any]) -> Path:
        path = self.dir / "manifest.json"
        atomic_write_json(
            path,
            {
                "schema": 1,
                "run_id": self.run_id,
                "created": now(),
                "inputs": self.inputs,
                "artifacts": self.parts(),
                "summary": summary,
            },
        )
        return path

    def manifest(self) -> dict[str, Any] | None:
        return read_json(self.dir / "manifest.json")

    def complete(self) -> bool:
        m = self.manifest()
        return m is not None and all(self.has(name) for name in m["artifacts"])
