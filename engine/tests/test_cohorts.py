"""One frozen family map for every question, and every record that uses a song up (ENG-060)."""

import json

import pytest
from test_duels import arm, duel, save

from rdj import cohorts, evidence, lab
from rdj.config import PARTY_PLAYLISTS
from rdj.store import Library

PARTY = sorted(PARTY_PLAYLISTS)[0]


def track(tid, title, artists="X", party=True):
    return {
        "track_id": tid,
        "title": title,
        "artists": artists,
        "available": True,
        "playlists": [PARTY] if party else [],
    }


def library(tmp_path, tracks, reels=()):
    lib = Library(tmp_path / "library")
    for t in tracks:
        lib.save_track(t)
    folder = lib.root / "_reels" / "_reports"
    folder.mkdir(parents=True, exist_ok=True)
    rows = [{"reel": str(i), "segments": [{"track_id": t} for t in r]} for i, r in enumerate(reels)]
    (folder / "reel-matches-20260101.json").write_text(json.dumps({"reels": rows}))
    return lib


def test_a_song_off_the_party_list_still_joins_its_neighbours(tmp_path):
    # "b" links two party songs through a reel, but is itself on no party list
    lib = library(
        tmp_path,
        [track("a", "One"), track("b", "Two", party=False), track("c", "Three")],
        reels=[["a", "b", "c"]],
    )
    got = cohorts.build(lib)
    assert got["family"] == {"a": "a", "b": "a", "c": "a"}
    assert got["party"] == ["a", "c"]
    # the old way, from the party list alone, kept them apart: not fresh any more
    assert got["moved"] == ["c"] and got["quarantined"] == ["a"]


def test_edits_outside_the_party_list_can_rename_a_family(tmp_path):
    lib = library(tmp_path, [track("a", "Song (Remix)", party=False), track("b", "Song")])
    got = cohorts.build(lib)
    assert got["family"]["b"] == "a" and got["quarantined"] == ["a"]


def test_the_digest_names_the_map_and_is_stable(tmp_path):
    lib = library(tmp_path, [track("a", "One"), track("b", "Two")])
    one, two = cohorts.build(lib), cohorts.build(lib)
    assert one["digest"] == two["digest"]
    lib.save_track(track("c", "One"))
    assert cohorts.build(lib)["digest"] != one["digest"]


def test_a_frozen_map_is_kept_and_a_conflicting_join_stops_everything(tmp_path):
    lib = library(tmp_path, [track("a", "One"), track("b", "Two"), track("c", "Three")])
    first = cohorts.freeze(tmp_path)
    assert cohorts.freeze(tmp_path) == first
    lib.save_track(track("d", "Four"))  # new songs may join
    assert cohorts.freeze(tmp_path)["family"]["d"] == "d"
    library(tmp_path, [], reels=[["b", "c"]])  # but c changes families now
    with pytest.raises(cohorts.ConflictingFamilies, match="c"):
        cohorts.freeze(tmp_path)


def test_every_record_that_names_a_song_uses_its_family_up(tmp_path):
    names = "abcdefghijklmnopqrs"
    library(tmp_path, [track(x, f"Song {x}") for x in names], reels=[["a", "b"]])
    two = duel(0, a="c", b="d")
    two["arms"][1] = arm("z") | {"b": "e"}  # its second version goes to another song
    save(tmp_path, [two])
    path = tmp_path / "learn" / "duels" / "batch.json"
    data = json.loads(path.read_text())
    data["contexts"] = [{"a": "f", "b": "g", "left_out": "a defect"}, {"a": "h"}]
    path.write_text(json.dumps(data))
    run = lab.Run(tmp_path, "planner-eval", {"x": 1})
    run.put_json("rows.json", [{"a": "i", "b": "j"}])
    run.finish({})
    cohorts.expose(tmp_path, [("k", "l", "m")], "a fixture by hand")
    listening = tmp_path / "library" / "_listening" / "20260101"
    listening.mkdir(parents=True)
    (listening / "01-cut.json").write_text(json.dumps({"plan": {"a": "n", "b": "o"}}))
    source = tmp_path / "source"
    (source / "_mixes" / "p__q").mkdir(parents=True)
    (tmp_path / lab.SNAPSHOT).write_text(json.dumps({"source_library": str(source)}))
    battles = [{"context": {"a": "q", "b": "q"}, "plans": [{"b": "q"}]}]
    arena = source / "_arena" / "sets" / "s1"
    arena.mkdir(parents=True)
    (arena / "battles.json").write_text(json.dumps({"battles": battles}))
    (source / "_reports").mkdir()
    (source / "_reports" / "transition-eval-1.json").write_text(
        json.dumps({"rows": [{"a": "X - Song r", "b": "X - Nobody"}]})
    )
    got = cohorts.touched(tmp_path, cohorts.freeze(tmp_path)["family"])
    assert set(got) == set("acdefghijklmnopqr")  # b is in a's family; s was never used
    assert got["q"] == ["arena", "mixes"] and got["r"] == ["transition-eval"]
    assert got["e"] == ["duels:batch"] and got["k"] == ["fixture"] and got["p"] == ["mixes"]


def test_a_sealed_run_keeps_its_songs_used(tmp_path):
    library(tmp_path, [track("a", "One"), track("b", "Two")])
    save(tmp_path, [duel(0, a="a", b="b")], cohort="confirmation", name="sealed")
    assert set(cohorts.touched(tmp_path, {"a": "a", "b": "b"})) == {"a", "b"}


def test_fresh_songs_leave_out_used_quarantined_and_other_partitions(tmp_path):
    tracks = [track(f"t{i:02}", f"Song {i}") for i in range(60)]
    library(tmp_path, tracks, reels=[["t00", "t01"]])
    cohorts.expose(tmp_path, [("t05",)], "listened to")
    fmap = cohorts.freeze(tmp_path)
    parts = {p: cohorts.fresh(tmp_path, fmap, p) for p in ("development", "validation")}
    for name, songs in parts.items():
        assert songs and not {"t00", "t01", "t05"} & set(songs)
        assert {evidence.partition(f) for f in songs.values()} == {name}
    cap = cohorts.capacity(tmp_path, fmap)
    assert cap["development"]["families"] == len(set(parts["development"].values()))
    assert cap["development"]["pairs"] == cap["development"]["families"] // 2
    assert cap["development"]["triplets"] == cap["development"]["families"] // 3
