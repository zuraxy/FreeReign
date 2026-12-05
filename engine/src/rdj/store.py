"""On-disk analysis store (D10).

Layout under the library root (gitignored, relocatable):

    <track_id>/track.json              identity + primary audio source (+ its sha256)
    <track_id>/analysis/<name>.json    one file per analyzer, stamped (see `Stamp`)
    <track_id>/stems/*.opus            heavy-tier artifacts referenced by analysis JSON
    <track_id>/overrides.json          manual corrections; never written by the engine
    _runs/*.jsonl                      batch-run logs

Every write is atomic (temp file + rename), and an analyzer's JSON is written only after all
its artifacts exist. So an interrupted run never leaves a result that looks complete.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from collections.abc import Iterator
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

TRACK_SCHEMA = 1
REFERENCE_LYRICS_DIR = "_lyrics_ref/lrclib"  # under the library root (Q7)


# --------------------------------------------------------------------------- files


def atomic_write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, 0o644)  # mkstemp creates 0600; results get copied between machines
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def atomic_write_json(path: Path, data: Any) -> None:
    atomic_write_bytes(
        path, (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    )


def read_json(path: Path) -> Any | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while block := fh.read(chunk):
            h.update(block)
    return h.hexdigest()


# --------------------------------------------------------------------------- stamps


@dataclass(frozen=True)
class Stamp:
    """Identifies exactly what produced an analysis result.

    A stored result is fresh only if every field matches what the current code would produce.
    `model` is a fingerprint such as "demucs==4.1.0:htdemucs_ft".
    """

    analyzer: str
    version: str
    model: str
    source_hash: str
    params: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def matches(self, stored: dict[str, Any] | None) -> bool:
        if not stored:
            return False
        return (
            stored.get("analyzer") == self.analyzer
            and stored.get("version") == self.version
            and stored.get("model") == self.model
            and stored.get("source_hash") == self.source_hash
            and stored.get("params", {}) == self.params
        )


# --------------------------------------------------------------------------- library


class Library:
    def __init__(self, root: Path):
        self.root = root

    def track_dir(self, track_id: str) -> Path:
        return self.root / track_id

    def track_json(self, track_id: str) -> Path:
        return self.track_dir(track_id) / "track.json"

    def analysis_json(self, track_id: str, analyzer: str) -> Path:
        return self.track_dir(track_id) / "analysis" / f"{analyzer}.json"

    def load_track(self, track_id: str) -> dict[str, Any] | None:
        return read_json(self.track_json(track_id))

    def save_track(self, record: dict[str, Any]) -> None:
        atomic_write_json(self.track_json(record["track_id"]), record)

    def iter_tracks(self) -> Iterator[dict[str, Any]]:
        if not self.root.is_dir():
            return
        for child in sorted(self.root.iterdir()):
            if child.is_dir() and not child.name.startswith(("_", ".")):
                record = read_json(child / "track.json")
                if record:
                    yield record

    def load_analysis(self, track_id: str, analyzer: str) -> dict[str, Any] | None:
        return read_json(self.analysis_json(track_id, analyzer))

    def save_analysis(
        self, track_id: str, analyzer: str, stamp: Stamp, result: dict[str, Any]
    ) -> None:
        atomic_write_json(
            self.analysis_json(track_id, analyzer), {"stamp": stamp.to_dict(), **result}
        )

    def is_fresh(self, track_id: str, stamp: Stamp) -> bool:
        stored = self.load_analysis(track_id, stamp.analyzer)
        if not stored or not stamp.matches(stored.get("stamp")):
            return False
        # Every referenced artifact must still exist.
        tdir = self.track_dir(track_id)
        return all((tdir / rel).is_file() for rel in stored.get("artifacts", {}).values())

    def load_overrides(self, track_id: str) -> dict[str, Any]:
        return read_json(self.track_dir(track_id) / "overrides.json") or {}

    def reference_lyrics_path(self, track_id: str) -> Path:
        """Cached LRCLIB reply for a track (Q7), written by `scripts/lyrics_reference.py`.
        Copyrighted text: lives only in the gitignored library."""
        return self.root / REFERENCE_LYRICS_DIR / f"{track_id}.json"

    def load_reference_lyrics(self, track_id: str) -> dict[str, Any] | None:
        """The reference if one was found and has lyrics; None for no file or a cached miss."""
        ref = read_json(self.reference_lyrics_path(track_id))
        if not ref or not ref.get("found") or not ref.get("plainLyrics"):
            return None
        return ref
