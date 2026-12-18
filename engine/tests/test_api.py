"""Engine HTTP API (ENG-007). A tmp library with synthetic audio; no real songs."""

from __future__ import annotations

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("pedalboard")

import soundfile as sf  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from test_planner import _store  # noqa: E402
from test_render import SR, clicks  # noqa: E402

from rdj import planner, rule2  # noqa: E402
from rdj.api import create_app  # noqa: E402
from rdj.store import Library  # noqa: E402


@pytest.fixture
def client(tmp_path):
    lib = Library(tmp_path / "library")
    songs = tmp_path / "songs"
    songs.mkdir()
    tracks = {"A1": 220.0, "B2": 330.0, "C3": 440.0, "D4": 550.0}
    for tid, freq in tracks.items():
        _store(lib, tid, overrides={"scene": "opm"} if tid == "D4" else None)
        rec = lib.load_track(tid)
        rec.update(title=f"Song {tid}", album="Album", playlists=["Bar_Club_Party_Candidates"])
        rec["primary_source"]["path"] = f"{tid}.wav"
        lib.save_track(rec)
        sf.write(songs / f"{tid}.wav", clicks(120.0, 70.0, freq=freq).T, SR)
    app = create_app(library_root=lib.root, songs_root=songs, selection="party")
    return TestClient(app)


def test_health_counts_the_tracks(client):
    r = client.get("/api/health").json()
    assert r["tracks"] == 4 and r["planner_version"] == planner.PLANNER_VERSION


def test_tracks_and_search(client):
    tracks = client.get("/api/tracks").json()
    assert {t["id"] for t in tracks} == {"A1", "B2", "C3", "D4"}
    t = client.get("/api/tracks/A1").json()
    assert t["title"] == "Song A1" and t["bpm"] == 120.0 and t["camelot"] == "8A"
    assert 0 <= t["energy"] <= 100 and t["duration_s"] > 60
    assert [x["id"] for x in client.get("/api/tracks", params={"q": "song b2"}).json()] == ["B2"]
    assert client.get("/api/tracks/nope").status_code == 404


def test_next_is_plan_gated_and_respects_the_route_rules(client):
    nxt = client.get("/api/tracks/A1/next", params={"k": 10}).json()
    ids = [x["track"]["id"] for x in nxt]
    assert set(ids) == {"B2", "C3"}  # D4 is OPM: no plans from A1
    first = nxt[0]["plan"]
    assert first["move"] in rule2.MOVES and first["why"]
    assert set(first["components"]) >= {"tempo", "key"}


def test_transition_renders_a_segment_and_serves_the_audio(client):
    r = client.get("/api/transition", params={"a": "A1", "b": "B2", "after_s": 20}).json()
    assert r["plan"]["exit"]["time_s"] > 20
    assert r["render"]["a_until_s"] > 20 and r["render"]["segment_s"] > 0
    seg = client.get(r["segment_url"])
    assert seg.status_code == 200 and seg.headers["content-type"] == "audio/wav"
    again = client.get("/api/transition", params={"a": "A1", "b": "B2", "after_s": 20}).json()
    assert again["plan"]["plan_id"] == r["plan"]["plan_id"]  # cached, same plan
    audio = client.get(r["a_url"], headers={"Range": "bytes=0-99"})
    assert audio.status_code == 206 and len(audio.content) == 100


def test_transition_errors(client):
    blocked = client.get("/api/transition", params={"a": "A1", "b": "D4"})
    assert blocked.status_code == 409 and "OPM" in blocked.json()["detail"]
    late = client.get("/api/transition", params={"a": "A1", "b": "B2", "after_s": 69})
    assert late.status_code == 409
    assert client.get("/api/segments/../../etc").status_code == 404


def test_the_listening_room_is_only_there_with_an_experiment_root(client, tmp_path):
    assert client.get("/api/review/pairs").status_code == 404
    lib = tmp_path / "library"
    app = create_app(lib, tmp_path / "songs", "party", lab_root=tmp_path / "lab", device="cpu")
    room = TestClient(app, base_url="http://127.0.0.1:8765")
    assert room.get("/api/review/pairs").json() == {"comparisons": [], "can_render": True}
    assert room.get("/api/health").json()["tracks"] == 4
