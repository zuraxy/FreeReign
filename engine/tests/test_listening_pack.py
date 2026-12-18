"""A listening pack for one invited person: what it holds, what it keeps back, and the way home."""

import json

import numpy as np
import pytest
import soundfile as sf
from test_duels import answer, duel, save

from rdj import duels, listening_pack, reviewset


def clips(lab_root, ds):
    folder = reviewset.clips_dir(lab_root)
    folder.mkdir(parents=True, exist_ok=True)
    for d in ds:
        for arm in d["arms"]:
            sf.write(folder / arm["clip"]["file"], np.full((44100, 2), 0.1), 44100)


def about(tid):
    return {"title": tid, "artist": "X", "bpm": 120, "camelot": "8A", "genre": "Pop"}


def cover(tid):
    return (b"\xff\xd8pic", "image/jpeg") if tid.startswith("a") else None


def make(lab_root, out, ds=None, listener="ann", **kw):
    ds = ds or [duel(0), duel(1)]
    save(lab_root, ds, **kw)
    clips(lab_root, ds)
    return listening_pack.build(lab_root, listener, out, about, cover)


def reply(pack, *votes, **kw):
    return {"pack": pack["pack"], "listener": pack["listener"], "votes": list(votes), **kw}


def vote(d, outcome="left", n=0, **kw):
    heard = {"left": [[0, 30000]], "right": [[0, 30000]]}
    at = "2026-12-16T10:00:00.000Z"
    row = {"vote_id": f"vote-{d}-{n}", "duel_id": d, "outcome": outcome, "played": heard}
    return row | {"first_play": "left", "answered": at, **kw}


def test_a_pack_has_the_listeners_own_order_and_sides(tmp_path):
    lab, out = tmp_path / "lab", tmp_path / "out"
    make(lab, out)
    pack = json.loads((out / "pack.json").read_text(encoding="utf-8"))
    assert pack["listener"] == "ann" and len(pack["duels"]) == 2
    assert pack["duels"][0]["duel_id"] == duels.next_duel(lab, "ann")["duel"]["duel_id"]
    for d in pack["duels"]:
        assert d["songs"]["a"]["bpm"] == 120
        for side in duels.SIDES:
            assert sf.info(out / d["media"][side]).format == "MP3"
    assert len(pack["covers"]) == 2
    for path in pack["covers"].values():
        assert (out / path).read_bytes() == b"\xff\xd8pic"


def test_every_data_file_has_a_copy_that_a_page_opened_from_disk_can_load(tmp_path):
    out = tmp_path / "out"
    make(tmp_path / "lab", out)
    files = [out / "pack.json", *sorted((out / "results").glob("*.json"))]
    assert len(files) == 3
    for file in files:
        name = file.relative_to(out).as_posix()
        text = (out / f"{name}.js").read_text(encoding="utf-8")
        start = f'(globalThis.rdjFiles ??= {{}})["{name}"] = '
        assert text.startswith(start)
        assert json.loads(text.removeprefix(start).rstrip(";\n")) == json.loads(
            file.read_text(encoding="utf-8")
        )


def test_the_list_of_duels_gives_no_version_away(tmp_path):
    out = tmp_path / "out"
    make(tmp_path / "lab", out, [duel(0), duel(1), duel(2, repeat_of="duel-0")])
    text = (out / "pack.json").read_text(encoding="utf-8")
    names = " ".join(str(p.relative_to(out)) for p in out.rglob("*"))
    for secret in ("plan-", "rule-", "bridge", "radual", "x0", "y0", "cue", "repeat", "swapped"):
        assert secret not in text and secret not in names


def test_what_the_versions_did_is_in_a_file_of_its_own(tmp_path):
    lab, out = tmp_path / "lab", tmp_path / "out"
    make(lab, out)
    answer(lab, "bob", "duel-0", "both_good")
    answer(lab, "test-x", "duel-0", "both_bad")
    out = tmp_path / "second"
    listening_pack.build(lab, "ann", out, about, cover)
    got = json.loads((out / "results" / "duel-0.json").read_text(encoding="utf-8"))
    assert got["left"]["technique"] == "Gradual blend"
    assert got["listeners"] == 1 and got["both_good"] == 1 and got["both_bad"] == 0


def test_a_release_duel_never_goes_into_a_pack(tmp_path):
    with pytest.raises(ValueError, match="no duels"):
        make(tmp_path / "lab", tmp_path / "out", cohort="confirmation")


def test_a_pack_leaves_out_what_its_listener_answered(tmp_path):
    lab = tmp_path / "lab"
    make(lab, tmp_path / "out")
    answer(lab, "ann", "duel-0")
    pack = listening_pack.build(lab, "ann", tmp_path / "again", about, cover)
    assert [d["duel_id"] for d in pack["duels"]] == ["duel-1"]


def test_a_folder_that_holds_something_is_left_alone(tmp_path):
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "mine.txt").write_text("x")
    with pytest.raises(FileExistsError):
        make(tmp_path / "lab", tmp_path / "out")


def test_answers_come_home_once(tmp_path):
    lab = tmp_path / "lab"
    pack = make(lab, tmp_path / "out")
    sent = reply(pack, vote("duel-0"), vote("duel-1", "both_bad"))
    assert listening_pack.receive(lab, sent) == {
        "added": 2,
        "already": 0,
        "notes": 0,
        "refused": [],
    }
    assert listening_pack.receive(lab, sent) == {
        "added": 0,
        "already": 2,
        "notes": 0,
        "refused": [],
    }
    votes = duels.load_votes(lab)
    assert [v["outcome"] for v in votes] == ["left", "both_bad"]
    assert votes[0]["who"] == "ann" and votes[0]["heard"] and not votes[0]["synthetic"]
    assert votes[0]["pack"] == {"id": pack["pack"], "answered": "2026-12-16T10:00:00.000Z"}


def test_one_bad_answer_does_not_stop_the_others(tmp_path):
    lab = tmp_path / "lab"
    pack = make(lab, tmp_path / "out")
    sent = reply(pack, vote("duel-9"), "nonsense", vote("duel-0", "maybe"), vote("duel-1"))
    got = listening_pack.receive(lab, sent)
    assert got["added"] == 1 and len(got["refused"]) == 3


def test_a_second_different_answer_to_a_duel_is_refused(tmp_path):
    lab = tmp_path / "lab"
    pack = make(lab, tmp_path / "out")
    listening_pack.receive(lab, reply(pack, vote("duel-0")))
    got = listening_pack.receive(lab, reply(pack, vote("duel-0", "right", n=1)))
    assert got["added"] == 0 and "already answered" in got["refused"][0]
    assert duels.load_votes(lab)[0]["outcome"] == "left"


def test_answers_must_belong_to_a_pack_made_here_for_that_person(tmp_path):
    lab = tmp_path / "lab"
    pack = make(lab, tmp_path / "out")
    for wrong in (
        {**reply(pack, vote("duel-0")), "listener": "bob"},
        {**reply(pack, vote("duel-0")), "pack": "0" * 16},
        {**reply(pack, vote("duel-0")), "pack": "../../secret"},
        {**reply(pack), "votes": "x"},
        [],
    ):
        with pytest.raises(duels.BadVote):
            listening_pack.receive(lab, wrong)
    assert duels.load_votes(lab) == []


def test_notes_come_home_with_the_answers_and_an_old_copy_changes_nothing(tmp_path):
    lab = tmp_path / "lab"
    pack = make(lab, tmp_path / "out")

    def written(text, at):
        texts = {"left": text, "right": "", "both": ""}
        return {"duel_id": "duel-0", "notes": texts, "written": f"2026-12-16T{at}.000Z"}

    first = reply(pack, vote("duel-0"), notes=[written("early", "09:59:00")])
    later = reply(pack, vote("duel-0"), notes=[written("early, and loud", "10:05:00")])
    assert listening_pack.receive(lab, first)["notes"] == 1
    assert listening_pack.receive(lab, later)["notes"] == 1
    assert listening_pack.receive(lab, first)["notes"] == 0
    assert listening_pack.receive(lab, later)["notes"] == 0
    rows = duels.load_notes(lab)
    assert [r["left"]["text"] for r in rows] == ["early", "early, and loud"]
    assert [r["after_vote"] for r in rows] == [False, True]


def test_a_bad_note_does_not_stop_the_answers(tmp_path):
    lab = tmp_path / "lab"
    pack = make(lab, tmp_path / "out")
    bad = [{"duel_id": "duel-9", "notes": {}}, 5, {"duel_id": "duel-0", "notes": {"left": "x"}}]
    got = listening_pack.receive(lab, reply(pack, vote("duel-0"), notes=bad))
    assert got["added"] == 1 and got["notes"] == 0 and len(got["refused"]) == 3


# --------------------------------------------------------------------------- the v4 study


def study_pack(lab_root, out):
    save(lab_root, [duel(8)], name="old")
    ds = [duel(0), duel(1)]
    data = {"set": "v4-r01", "cohort": "discovery", "created": "2026-02-01T00:00:00Z"}
    duels.save_set(lab_root, data | {"study": "v4", "round": 1, "duels": ds})
    clips(lab_root, [*ds, duel(8)])
    return listening_pack.build(lab_root, "ann", out, about, cover, "v4-r01")


def test_a_pack_holds_one_set_or_everything_that_is_open(tmp_path):
    lab = tmp_path / "lab"
    pack = study_pack(lab, tmp_path / "out")
    assert {d["duel_id"] for d in pack["duels"]} == {"duel-0", "duel-1"}
    assert all("ask" in d for d in pack["duels"]) and pack["earlier"] == []
    answer(lab, "ann", "duel-0")
    whole = listening_pack.build(lab, "ann", tmp_path / "out2", about, cover)
    assert [d["duel_id"] for d in whole["duels"]] == ["duel-1", "duel-8"]
    assert "ask" not in whole["duels"][1]


def test_a_pack_names_the_listeners_own_earlier_packs(tmp_path):
    """Its page picks up answers that the browser still has from those."""
    lab = tmp_path / "lab"
    mine = study_pack(lab, tmp_path / "out")
    listening_pack.build(lab, "bob", tmp_path / "bob", about, cover)
    whole = listening_pack.build(lab, "ann", tmp_path / "out2", about, cover)
    assert whole["earlier"] == [mine["pack"]]


def test_answers_for_another_version_of_a_pack_are_refused(tmp_path):
    lab = tmp_path / "lab"
    pack = study_pack(lab, tmp_path / "out")
    with pytest.raises(duels.BadVote, match="another version"):
        listening_pack.receive(lab, reply(pack, vote("duel-0"), manifest="0" * 64))
    path = duels.set_path(lab, "v4-r01")
    data = json.loads(path.read_text())
    data["duels"][0]["arms"][0]["plan_id"] = "another"
    path.write_text(json.dumps(data))
    with pytest.raises(duels.BadVote, match="changed"):
        listening_pack.receive(lab, reply(pack, vote("duel-0"), manifest=pack["manifest"]))
    assert duels.load_votes(lab) == []


def test_study_answers_come_home_whole_and_only_once(tmp_path):
    lab = tmp_path / "lab"
    pack = study_pack(lab, tmp_path / "out")
    said = vote("duel-0", keep="left", tags={"right": ["b_weak"]}, confidence="unsure")
    sent = reply(pack, said, manifest=pack["manifest"])
    assert listening_pack.receive(lab, sent)["added"] == 1
    assert listening_pack.receive(lab, sent)["already"] == 1
    (v,) = duels.load_votes(lab)
    assert v["keep"] == "left" and v["right"]["tags"] == ["b_weak"] and v["set"] == "v4-r01"
