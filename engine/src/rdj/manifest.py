"""Read `songs/manifest.csv` and group rows into unique tracks (D10 track identity).

One manifest row = one file in one playlist folder. The same song in several playlists has one
row (and one identical file copy) per playlist. Rows are grouped by Spotify track ID; the first
row in manifest order whose file can be found (see `SourceResolver`) is the primary source.
"""

from __future__ import annotations

import csv
import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

from rdj.config import DURATION_MISMATCH_S, MVP_PLAYLISTS

_SPOTIFY_TRACK_RE = re.compile(r"open\.spotify\.com/track/([A-Za-z0-9]{22})")


@dataclass
class ManifestTrack:
    track_id: str
    title: str
    artists: str
    album: str
    spotify_url: str | None
    youtube_url: str | None
    source_kind: str  # youtube-music | youtube | stand-in
    language: str | None
    explicit: bool
    duration_s: float | None
    spotify_length_s: float | None
    playlists: list[str] = field(default_factory=list)
    files: list[str] = field(default_factory=list)  # relative to songs root, manifest order

    @property
    def mvp(self) -> bool:
        return any(p in MVP_PLAYLISTS for p in self.playlists)

    @property
    def music_video(self) -> bool:
        return self.source_kind == "youtube"

    @property
    def duration_mismatch(self) -> bool:
        if self.duration_s is None or self.spotify_length_s is None:
            return False
        return abs(self.duration_s - self.spotify_length_s) > DURATION_MISMATCH_S


def spotify_track_id(url: str | None) -> str | None:
    if not url:
        return None
    m = _SPOTIFY_TRACK_RE.search(url)
    return m.group(1) if m else None


class SourceResolver:
    """Finds a manifest row's audio file on disk.

    The downloader sanitized some characters in file names (e.g. `Stayin' Alive` became
    `Stayin_ Alive.mp3`), so ~8% of manifest paths don't exist verbatim. Every MP3 carries its
    Spotify URL in the ID3 `WOAS` tag, so on a miss we index that folder by tag and match on the
    Spotify track ID. Folder indexes are built lazily, once per resolver.
    """

    AUDIO_EXTS = (".mp3",)

    def __init__(self, songs_root: Path):
        self.songs_root = songs_root
        self._folders: dict[str, dict[str, str]] = {}

    def _folder_index(self, folder: str) -> dict[str, str]:
        if folder not in self._folders:
            from mutagen.id3 import ID3, ID3NoHeaderError

            index: dict[str, str] = {}
            base = self.songs_root / folder
            if base.is_dir():
                for f in sorted(base.iterdir()):
                    if f.suffix.lower() not in self.AUDIO_EXTS or not f.is_file():
                        continue
                    try:
                        frames = ID3(f).getall("WOAS")
                    except (ID3NoHeaderError, OSError):
                        continue
                    for frame in frames:
                        tid = spotify_track_id(frame.url)
                        if tid:
                            index.setdefault(tid, f"{folder}/{f.name}" if folder else f.name)
            self._folders[folder] = index
        return self._folders[folder]

    def resolve(self, rel: str, track_id: str) -> str | None:
        if (self.songs_root / rel).is_file():
            return rel
        folder = rel.rsplit("/", 1)[0] if "/" in rel else ""
        return self._folder_index(folder).get(track_id)

    def primary(self, track: ManifestTrack) -> str | None:
        """First of the track's files (manifest order) that can be found on disk."""
        for rel in track.files:
            found = self.resolve(rel, track.track_id)
            if found:
                return found
        return None


def _num(value: str | None) -> float | None:
    try:
        return float(value) if value not in (None, "") else None
    except ValueError:
        return None


def _fallback_id(row: dict[str, str]) -> str:
    """Stable ID for rows without a Spotify link: hash of the normalized title + artists."""
    key = f"{row.get('title', '').strip().lower()}|{row.get('artists', '').strip().lower()}"
    return "h_" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:20]


def read_manifest(manifest_path: Path) -> list[ManifestTrack]:
    """Return unique tracks in first-appearance order."""
    tracks: dict[str, ManifestTrack] = {}
    with manifest_path.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            spotify_url = (row.get("spotify_url") or "").strip() or None
            track_id = spotify_track_id(spotify_url) or _fallback_id(row)
            t = tracks.get(track_id)
            if t is None:
                t = ManifestTrack(
                    track_id=track_id,
                    title=row.get("title", "").strip(),
                    artists=row.get("artists", "").strip(),
                    album=row.get("album", "").strip(),
                    spotify_url=spotify_url,
                    youtube_url=(row.get("youtube_url") or "").strip() or None,
                    source_kind=(row.get("source") or "").strip(),
                    language=(row.get("language") or "").strip() or None,
                    explicit=(row.get("explicit") or "").strip().lower() == "yes",
                    duration_s=_num(row.get("duration_s")),
                    spotify_length_s=_num(row.get("spotify_length_s")),
                )
                tracks[track_id] = t
            playlist = (row.get("playlist") or "").strip()
            if playlist and playlist not in t.playlists:
                t.playlists.append(playlist)
            rel = (row.get("file") or "").strip().replace("\\", "/")
            if rel and rel not in t.files:
                t.files.append(rel)
    return list(tracks.values())
