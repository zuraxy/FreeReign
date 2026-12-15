"""Paths and project-wide constants.

Roots resolve in this order: explicit CLI flag > environment variable > repository default.
Repository defaults are `<repo>/songs` and `<repo>/library` (both gitignored).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# engine/src/rdj/config.py -> repo root is three levels above `src`.
REPO_ROOT = Path(__file__).resolve().parents[3]

MANIFEST_NAME = "manifest.csv"

# D8: MVP scope = Bar/Club Party (both lists) + Night Drive (+ reel-referenced songs, added later).
MVP_PLAYLISTS = frozenset(
    {
        "Bar_Club_Party_Candidates",
        "Bar_Club_Party_Songs_Filtered",
        "Night_Drive_Candidates",
    }
)

# Q4 / D8 amendment (owner, 14 Dec 2026): the MVP route is party music, both Bar/Club Party
# lists (+ reel-referenced songs, once ENG-008 names them). `mvp` above stays the heavy-tier set,
# so Night Drive's stems and lyrics keep counting there. Selected with `--selection party`.
PARTY_PLAYLISTS = frozenset({"Bar_Club_Party_Candidates", "Bar_Club_Party_Songs_Filtered"})

# Music-video rips whose duration differs from Spotify's by more than this are flagged.
DURATION_MISMATCH_S = 5.0


@dataclass(frozen=True)
class Paths:
    songs_root: Path
    library_root: Path

    @property
    def manifest(self) -> Path:
        return self.songs_root / MANIFEST_NAME

    @property
    def runs_dir(self) -> Path:
        return self.library_root / "_runs"


def resolve_paths(songs_root: str | None = None, library_root: str | None = None) -> Paths:
    songs = songs_root or os.environ.get("RDJ_SONGS_ROOT") or str(REPO_ROOT / "songs")
    library = library_root or os.environ.get("RDJ_LIBRARY_ROOT") or str(REPO_ROOT / "library")
    return Paths(
        songs_root=Path(songs).expanduser().resolve(),
        library_root=Path(library).expanduser().resolve(),
    )
