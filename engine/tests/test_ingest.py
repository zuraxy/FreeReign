from __future__ import annotations

from rdj.ingest import ingest, select_tracks
from rdj.manifest import read_manifest, spotify_track_id
from rdj.store import Library, sha256_file


def test_spotify_id_parsing():
    assert (
        spotify_track_id("https://open.spotify.com/track/2ENexcMEMsYk0rVJigVD3i?si=x")
        == "2ENexcMEMsYk0rVJigVD3i"
    )
    assert spotify_track_id("") is None
    assert spotify_track_id("https://example.com") is None


def test_manifest_groups_duplicates_across_playlists(songs):
    tracks = read_manifest(songs.manifest)
    assert [t.track_id for t in tracks] == [
        "2ENexcMEMsYk0rVJigVD3i",
        "0O45fw2L5vsWpdsOdXwNAR",
        "7CyPwkp0oE8Ro9Dd5CUDjW",
    ]
    a, b, c = tracks
    assert a.playlists == ["Bar_Club_Party_Candidates", "Roadtrip_Candidates"]
    assert a.mvp and b.mvp and not c.mvp
    assert b.music_video and b.duration_mismatch
    assert not a.music_video and not a.duration_mismatch


def test_ingest_writes_records_and_is_idempotent(songs):
    report = ingest(songs)
    assert (report.tracks, report.available, report.mvp, report.hashed) == (3, 3, 2, 3)
    lib = Library(songs.library_root)
    rec = lib.load_track("2ENexcMEMsYk0rVJigVD3i")
    assert rec["primary_source"]["path"] == "Bar_Club_Party_Candidates/A.mp3"
    assert rec["primary_source"]["sha256"] == sha256_file(
        songs.songs_root / "Bar_Club_Party_Candidates/A.mp3"
    )
    first_written = rec["ingested_at"]

    again = ingest(songs)
    assert again.hashed == 0 and again.reused_hash == 3
    assert lib.load_track("2ENexcMEMsYk0rVJigVD3i")["ingested_at"] == first_written


def test_sanitized_filename_is_resolved_by_id3_spotify_tag(songs):
    from mutagen.id3 import ID3, WOAS

    # On disk the downloader wrote "Don_t.mp3" while the manifest says "A.mp3".
    folder = songs.songs_root / "Bar_Club_Party_Candidates"
    (folder / "A.mp3").unlink()
    renamed = folder / "Don_t.mp3"
    renamed.write_bytes(b"audio-Song A")
    tag = ID3()
    tag.add(WOAS(url="https://open.spotify.com/track/2ENexcMEMsYk0rVJigVD3i"))
    tag.save(renamed)

    ingest(songs)
    rec = Library(songs.library_root).load_track("2ENexcMEMsYk0rVJigVD3i")
    assert rec["primary_source"]["path"] == "Bar_Club_Party_Candidates/Don_t.mp3"


def test_primary_falls_back_to_next_copy_and_unavailable_tracks(songs):
    (songs.songs_root / "Bar_Club_Party_Candidates/A.mp3").unlink()
    (songs.songs_root / "Night_Drive_Candidates/B.mp3").unlink()
    ingest(songs)
    lib = Library(songs.library_root)
    assert (
        lib.load_track("2ENexcMEMsYk0rVJigVD3i")["primary_source"]["path"]
        == "Roadtrip_Candidates/A.mp3"
    )
    assert lib.load_track("0O45fw2L5vsWpdsOdXwNAR")["available"] is False
    assert [r["track_id"] for r in select_tracks(lib, "mvp")] == ["2ENexcMEMsYk0rVJigVD3i"]
    assert len(select_tracks(lib, "all")) == 2
