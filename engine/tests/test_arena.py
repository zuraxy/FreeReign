"""Arena battle clips and the vote store (ENG-026, D13). Synthetic audio in a tmp library."""

from __future__ import annotations

import json

import numpy as np
import pytest

pytest.importorskip("pedalboard")
pytest.importorskip("pyloudnorm")

import soundfile as sf  # noqa: E402
from test_planner import _store  # noqa: E402
from test_render import SR, clicks, deck, pick, plans  # noqa: E402

from rdj import arena, planner, render  # noqa: E402
from rdj.store import Library  # noqa: E402


def corr(x, y):
    x, y = x.ravel() - x.mean(), y.ravel() - y.mean()
    return float(x @ y / np.sqrt((x @ x) * (y @ y)))


# --------------------------------------------------------------------------- clips


def test_clip_is_the_same_length_with_the_exit_at_the_lead_in():
    for move in ("cut", "echo_out"):
        p = pick(move)
        a, b = deck(lufs=-9.0), deck(lufs=-9.0, freq=330.0)
        r = render.render(p, a, b)
        c = arena.clip(r, a, b)
        assert c.shape == (2, int(arena.CLIP_S * SR))
        # Before the segment the clip is A's original, ending at the exit's lead-in.
        pre = arena.LEAD_IN_S + r.start_s
        i0, i1 = int(1.0 * SR), int((pre - 0.1) * SR)
        a0 = int(round((r.a_until_s - pre) * SR))
        assert corr(c[:, i0:i1], a.audio[:, a0 + i0 : a0 + i1]) > 0.9999
        # After the segment it is B's original from `b_from_s`.
        j0 = int((pre + r.segment.shape[1] / SR + 0.1) * SR)
        j1 = int((arena.CLIP_S - arena.FADE_OUT_S - 0.1) * SR)
        b0 = int(round(r.b_from_s * SR)) - int(round((pre + r.segment.shape[1] / SR) * SR))
        assert corr(c[:, j0:j1], b.audio[:, b0 + j0 : b0 + j1]) > 0.9999


def test_clips_are_loudness_matched():
    p = pick("cut")
    loud = render.render(p, deck(lufs=-9.0, level=0.9), deck(lufs=-9.0, level=0.9, freq=330.0))
    quiet = render.render(p, deck(lufs=-20.0, level=0.1), deck(lufs=-20.0, level=0.1, freq=330.0))
    out = []
    for r, lvl in ((loud, 0.9), (quiet, 0.1)):
        a = deck(lufs=-9.0, level=lvl)
        b = deck(lufs=-9.0, level=lvl, freq=330.0)
        audio, lufs = arena.normalize(arena.clip(r, a, b))
        assert np.max(np.abs(audio)) <= arena.CEILING + 1e-6
        out.append(lufs)
    assert out[0] == pytest.approx(arena.TARGET_LUFS, abs=0.5)
    assert out[1] == pytest.approx(arena.TARGET_LUFS, abs=0.5)


# --------------------------------------------------------------------------- battles


def test_a_battle_pits_the_two_moves_against_each_other():
    first, second = arena.pick_battle_plans(plans())
    assert first.move != second.move
    assert first.score >= second.score


def test_with_one_move_the_battle_uses_two_cut_points():
    only_cuts = [p for p in plans() if p.move == "cut"]
    first, second = arena.pick_battle_plans(only_cuts)
    assert first.move == second.move == "cut"
    assert (first.exit.bar, first.entry.bar) != (second.exit.bar, second.entry.bar)
    assert arena.pick_battle_plans(only_cuts[:1]) is None


@pytest.fixture
def lib(tmp_path):
    library = Library(tmp_path / "library")
    songs = tmp_path / "songs"
    songs.mkdir()
    for tid, freq in {"A1": 220.0, "B2": 330.0, "C3": 440.0}.items():
        _store(library, tid)
        rec = library.load_track(tid)
        rec.update(title=f"Song {tid}", playlists=["Bar_Club_Party_Candidates"])
        rec["primary_source"]["path"] = f"{tid}.wav"
        library.save_track(rec)
        sf.write(songs / f"{tid}.wav", clicks(120.0, 70.0, freq=freq).T, SR)
    return library, songs


def test_build_set_writes_clips_and_a_battle_list(lib):
    library, songs = lib
    path = arena.build_set(library.root, songs, "party", n=2, seed=3, set_id="t1")
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["set_id"] == "t1" and data["clip_s"] == arena.CLIP_S
    assert len(data["battles"]) == 2
    for b in data["battles"]:
        assert b["battle_type"] == "same_pair"
        assert b["context"]["scene"] == "international"
        p1, p2 = b["plans"]
        assert p1["plan_id"] != p2["plan_id"]
        assert p1["clip_ms"] == p2["clip_ms"] == int(arena.CLIP_S * 1000)
        for p in (p1, p2):
            assert (path.parent / p["clip"]).exists()
            assert p["lufs"] == pytest.approx(arena.TARGET_LUFS, abs=0.5)
            assert p["planner_version"] == planner.PLANNER_VERSION and p["stamps"]
    assert {b["context"]["a"] for b in data["battles"]} <= {"A1", "B2", "C3"}
    assert len({b["context"]["a"] for b in data["battles"]}) == 2  # different songs A


# --------------------------------------------------------------------------- votes


def _set(lib):
    library, songs = lib
    path = arena.build_set(library.root, songs, "party", n=1, seed=1, set_id="t1")
    return library, json.loads(path.read_text(encoding="utf-8"))["battles"][0]


def submitted(battle, swapped=False, **kw):
    p1, p2 = battle["plans"]
    left, right = (p2, p1) if swapped else (p1, p2)
    return {
        "vote_id": kw.pop("vote_id", "abc123"),
        "set_id": "t1",
        "battle_id": battle["battle_id"],
        "left_plan": left["plan_id"],
        "right_plan": right["plan_id"],
        "outcome": kw.pop("outcome", "left"),
        "listened_ms_left": kw.pop("left_ms", 30000),
        "listened_ms_right": kw.pop("right_ms", 30000),
        "listener": "listener-1",
        "app_version": "web-0.1",
        **kw,
    }


def test_a_vote_is_completed_from_the_battle_and_appended(lib):
    library, battle = _set(lib)
    v = arena.record_vote(library.root, submitted(battle, swapped=True))
    p1, p2 = battle["plans"]
    assert v["swapped"] is True
    assert v["left"]["plan_id"] == p2["plan_id"] and v["right"]["plan_id"] == p1["plan_id"]
    assert v["left"]["move"] == p2["move"] and v["left"]["stamps"] == p2["stamps"]
    assert v["lufs_left"] == p2["lufs"] and v["clip_ms_right"] == p1["clip_ms"]
    assert v["context"] == battle["context"] and v["battle_type"] == "same_pair"
    assert v["heard_both"] is True and v["blind"] is True and v["time"].endswith("Z")
    assert arena.load_votes(library.root) == [v]


def test_a_vote_after_hearing_one_side_is_flagged(lib):
    library, battle = _set(lib)
    v = arena.record_vote(library.root, submitted(battle, right_ms=1200))
    assert v["heard_both"] is False


@pytest.mark.parametrize(
    "bad",
    [
        {"outcome": "maybe"},
        {"battle_id": "nope"},
        {"left_plan": "0000000000000000"},
        {"listener": "Jane Doe <jane@example.com>"},
    ],
)
def test_bad_votes_are_refused(lib, bad):
    library, battle = _set(lib)
    with pytest.raises(arena.BadVote):
        arena.record_vote(library.root, {**submitted(battle), **bad})
    assert arena.load_votes(library.root) == []


def test_merge_adds_only_new_votes(lib, tmp_path):
    library, battle = _set(lib)
    arena.record_vote(library.root, submitted(battle, vote_id="one"))
    returned = tmp_path / "from-a-listener.jsonl"
    returned.write_text(
        "\n".join(json.dumps(submitted(battle, vote_id=i, outcome="tie")) for i in ("one", "two")),
        encoding="utf-8",
    )
    assert arena.merge_votes(library.root, returned) == (1, 1)
    assert [v["vote_id"] for v in arena.load_votes(library.root)] == ["one", "two"]


def test_the_api_serves_sets_clips_and_takes_votes(lib):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from rdj.api import create_app

    library, battle = _set(lib)
    client = TestClient(create_app(library_root=library.root, songs_root=lib[1]))
    assert client.get("/api/arena/sets").json() == [{"set_id": "t1", "battles": 1}]
    data = client.get("/api/arena/sets/t1").json()
    clip = data["battles"][0]["plans"][0]["clip"]
    r = client.get(f"/api/arena/sets/t1/{clip}")
    assert r.status_code == 200 and len(r.content) > 1000
    assert client.get("/api/arena/sets/t1/../../track.json").status_code == 404
    ok = client.post("/api/arena/votes", json=submitted(battle))
    assert ok.status_code == 200 and ok.json()["vote_id"] == "abc123"
    bad = client.post("/api/arena/votes", json={**submitted(battle), "outcome": "x"})
    assert bad.status_code == 422


def test_cli_builds_a_set_and_prints_the_board_and_gate(lib, capsys):
    from rdj.cli import main

    library, songs = lib
    roots = ["--songs-root", str(songs), "--library-root", str(library.root)]
    assert main([*roots, "arena", "build", "--battles", "1", "--seed", "1", "--set-id", "t1"]) == 0
    battle = json.loads((arena.set_dir(library.root, "t1") / "battles.json").read_text())[
        "battles"
    ][0]
    for i, outcome in enumerate(["left", "left", "right", "tie"]):
        arena.record_vote(library.root, submitted(battle, vote_id=f"v{i}", outcome=outcome))
    capsys.readouterr()
    assert main([*roots, "arena", "board"]) == 0
    out = capsys.readouterr().out
    assert "4 votes" in out and "95% interval" in out
    moves = {p["move"] for p in battle["plans"]}
    assert all(m in out for m in moves)
    # One planner on both sides: nothing to compare, so the gate does not pass.
    assert main([*roots, "arena", "gate", "rule-2", "rule-1"]) == 1
