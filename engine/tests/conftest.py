from __future__ import annotations

import csv
from pathlib import Path

import pytest

from rdj.config import Paths

FIELDS = [
    "playlist",
    "order",
    "file",
    "title",
    "artists",
    "album",
    "duration_s",
    "spotify_length_s",
    "explicit",
    "language",
    "score",
    "source",
    "youtube_url",
    "spotify_url",
]

SPOTIFY_A = "https://open.spotify.com/track/2ENexcMEMsYk0rVJigVD3i"
SPOTIFY_B = "https://open.spotify.com/track/0O45fw2L5vsWpdsOdXwNAR"
SPOTIFY_C = "https://open.spotify.com/track/7CyPwkp0oE8Ro9Dd5CUDjW"


def _row(
    playlist, order, file, title, artists, spotify_url, source="youtube-music", dur="240", sp="235"
):
    return {
        "playlist": playlist,
        "order": order,
        "file": file,
        "title": title,
        "artists": artists,
        "album": "Album",
        "duration_s": dur,
        "spotify_length_s": sp,
        "explicit": "",
        "language": "",
        "score": "1",
        "source": source,
        "youtube_url": "",
        "spotify_url": spotify_url,
    }


@pytest.fixture
def songs(tmp_path: Path) -> Paths:
    """A tiny songs root: track A is in two playlists (one MVP), B is MVP-only, C is non-MVP."""
    root = tmp_path / "songs"
    rows = [
        _row(
            "Bar_Club_Party_Candidates",
            1,
            "Bar_Club_Party_Candidates/A.mp3",
            "Song A",
            "Artist A",
            SPOTIFY_A,
        ),
        _row(
            "Roadtrip_Candidates", 1, "Roadtrip_Candidates/A.mp3", "Song A", "Artist A", SPOTIFY_A
        ),
        _row(
            "Night_Drive_Candidates",
            1,
            "Night_Drive_Candidates/B.mp3",
            "Song B",
            "Artist B",
            SPOTIFY_B,
            source="youtube",
            dur="250",
            sp="200",
        ),
        _row(
            "Roadtrip_Candidates", 2, "Roadtrip_Candidates/C.mp3", "Song C", "Artist C", SPOTIFY_C
        ),
    ]
    for r in rows:
        f = root / r["file"]
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(f"audio-{r['title']}".encode())
    with (root / "manifest.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    return Paths(songs_root=root, library_root=tmp_path / "library")
