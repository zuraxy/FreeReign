"""Analyzer contract.

An analyzer turns one track's audio (and possibly other analyzers' fresh results) into a stamped
JSON result plus optional artifact files. The batch runner runs one analyzer over all tracks
before starting the next one, so only one model occupies GPU memory at a time.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from rdj.store import Library, Stamp


@dataclass
class TrackContext:
    record: dict[str, Any]
    library: Library
    songs_root: Path

    @property
    def track_id(self) -> str:
        return self.record["track_id"]

    @property
    def source_path(self) -> Path:
        return self.songs_root / self.record["primary_source"]["path"]

    @property
    def source_hash(self) -> str:
        return self.record["primary_source"]["sha256"]

    @property
    def track_dir(self) -> Path:
        return self.library.track_dir(self.track_id)

    @property
    def label(self) -> str:
        return f"{self.record.get('artists', '?')} - {self.record.get('title', '?')}"


class Analyzer(ABC):
    name: str
    version: str

    @abstractmethod
    def stamp(self, ctx: TrackContext) -> Stamp | None:
        """The stamp a fresh result would carry, or None if prerequisites are missing."""

    def blocked_reason(self, ctx: TrackContext) -> str | None:
        """Why this track cannot be processed yet (e.g. a prerequisite analyzer has not run)."""
        return None

    def setup(self, device: str) -> None:
        """Load models. Called once per pass, only if at least one track needs work."""

    def teardown(self) -> None:
        """Release models and GPU memory."""

    @abstractmethod
    def run(self, ctx: TrackContext) -> dict[str, Any]:
        """Process one track. Must write artifacts itself and return the JSON result.

        The result may contain `artifacts`: {name: path relative to the track dir}.
        """
