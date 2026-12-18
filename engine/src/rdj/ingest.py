"""Ingest: manifest -> one `track.json` per unique track (ENG-002)."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from rdj.config import PARTY_PLAYLISTS, Paths
from rdj.manifest import ManifestTrack, SourceResolver, read_manifest
from rdj.store import TRACK_SCHEMA, Library, sha256_file


@dataclass
class IngestReport:
    tracks: int = 0
    available: int = 0
    mvp: int = 0
    mvp_available: int = 0
    hashed: int = 0
    reused_hash: int = 0


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _primary_source(
    t: ManifestTrack,
    resolver: SourceResolver,
    previous: dict[str, Any] | None,
    report: IngestReport,
) -> dict[str, Any] | None:
    songs_root = resolver.songs_root
    rel = resolver.primary(t)
    if rel is None:
        return None
    st = (songs_root / rel).stat()
    prev = (previous or {}).get("primary_source") or {}
    if (
        prev.get("path") == rel
        and prev.get("size") == st.st_size
        and prev.get("mtime_ns") == st.st_mtime_ns
    ):
        report.reused_hash += 1
        sha = prev["sha256"]
    else:
        report.hashed += 1
        sha = sha256_file(songs_root / rel)
    return {"path": rel, "sha256": sha, "size": st.st_size, "mtime_ns": st.st_mtime_ns}


def build_record(t: ManifestTrack, primary: dict[str, Any] | None) -> dict[str, Any]:
    return {
        "schema": TRACK_SCHEMA,
        "track_id": t.track_id,
        "title": t.title,
        "artists": t.artists,
        "album": t.album,
        "spotify_url": t.spotify_url,
        "youtube_url": t.youtube_url,
        "source_kind": t.source_kind,
        "language": t.language,
        "explicit": t.explicit,
        "duration_s": t.duration_s,
        "spotify_length_s": t.spotify_length_s,
        "playlists": t.playlists,
        "mvp": t.mvp,
        "flags": {"music_video": t.music_video, "duration_mismatch": t.duration_mismatch},
        "files": t.files,
        "primary_source": primary,
        "available": primary is not None,
    }


def ingest(paths: Paths, progress: Callable[[int, int], None] | None = None) -> IngestReport:
    if not paths.manifest.is_file():
        raise FileNotFoundError(f"manifest not found: {paths.manifest}")
    lib = Library(paths.library_root)
    tracks = read_manifest(paths.manifest)
    report = IngestReport(tracks=len(tracks))
    resolver = SourceResolver(paths.songs_root)
    for i, t in enumerate(tracks, 1):
        previous = lib.load_track(t.track_id)
        primary = _primary_source(t, resolver, previous, report)
        record = build_record(t, primary)
        # Rewrite only when something changed, so re-running ingest is cheap and idempotent.
        comparable_prev = {k: v for k, v in (previous or {}).items() if k != "ingested_at"}
        if comparable_prev != record:
            record["ingested_at"] = _now()
            lib.save_track(record)
        report.available += record["available"]
        report.mvp += record["mvp"]
        report.mvp_available += record["mvp"] and record["available"]
        if progress:
            progress(i, len(tracks))
    return report


def select_tracks(
    lib: Library, selection: str, ids: Iterable[str] | None = None
) -> list[dict[str, Any]]:
    """`mvp` | `party` | `all` | explicit IDs. Only tracks with an available audio source are
    returned. `party` = on a Bar/Club Party playlist (Q4, `config.PARTY_PLAYLISTS`)."""
    wanted = set(ids or [])
    out = []
    for rec in lib.iter_tracks():
        if not rec.get("available"):
            continue
        if wanted:
            if rec["track_id"] in wanted:
                out.append(rec)
        elif (
            selection == "all"
            or (selection == "mvp" and rec.get("mvp"))
            or (selection == "party" and PARTY_PLAYLISTS.intersection(rec.get("playlists") or []))
        ):
            out.append(rec)
    return out
