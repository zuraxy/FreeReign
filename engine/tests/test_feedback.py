"""The feedback index: every answer next to its clips, in the listener's own A and B."""

import json

import soundfile as sf
from test_duels import answer, duel, note, save
from test_listening_pack import clips

from rdj import duels, feedback


def test_the_index_names_the_clips_as_the_listener_heard_them(tmp_path):
    lab, out = tmp_path / "lab", tmp_path / "out"
    ds = [duel(0), duel(1), duel(2)]
    save(lab, ds)
    clips(lab, ds)
    answer(lab, "ann", "duel-1", "both_bad")
    answer(lab, "ann", "duel-0", "left", heard=False)
    note(lab, "ann", "duel-0", left="too | early", both="line one\nline two")
    answer(lab, "bob", "duel-2")
    got = feedback.build(lab, ["batch"], "ann", out, lambda tid: f"songs/{tid}.mp3")
    assert got["counts"] == {"both_bad": 1, "left": 1}
    assert [r["duel_id"] for r in got["rounds"]] == ["duel-1", "duel-0"]
    assert got["unanswered"] == ["duel-2"]
    for r in got["rounds"]:
        d = next(x for x in ds if x["duel_id"] == r["duel_id"])
        view = duels.shown(lab, "ann", d)
        for side, letter in (("left", "A"), ("right", "B")):
            v = r["versions"][letter]
            assert v["label"] == d["arms"][view[side]]["label"]
            assert sf.info(out / v["clip"]).frames == 44100
    text = (out / "README.md").read_text(encoding="utf-8")
    assert "> line one\n> line two" in text and "too | early" in text
    assert "songs/a0.mp3" in text and str(out / "clips" / "01-A.flac") in text
    assert json.loads((out / "feedback.json").read_text(encoding="utf-8")) == got


def test_the_second_answer_is_told_in_the_same_a_and_b(tmp_path):
    lab, out = tmp_path / "lab", tmp_path / "out"
    ds = [duel(0)]
    save(lab, ds)
    clips(lab, ds)
    more = {"keep": "left", "confidence": "sure", "mark": {"side": "right", "ms": 12500}}
    answer(lab, "ann", "duel-0", "both_bad", **more, tags={"right": [duels.TAGS[0]]})
    for who in ("bob", "cat", "dan", "eve"):  # some of them see the sides the other way around
        answer(lab, who, "duel-0", "left", keep="left")
    got = feedback.build(lab, ["batch"], "ann", out, lambda tid: None)["rounds"][0]
    assert got["keep"] == "left" and got["confidence"] == "sure"
    assert got["mark"] == {"side": "right", "ms": 12500}
    assert got["versions"]["B"]["tags"] == [duels.TAGS[0]] and got["versions"]["A"]["tags"] == []
    assert {o["keep"] for o in got["others"]} == {"left", "right"}
    assert all(o["keep"] == o["outcome"] for o in got["others"])
    text = (out / "README.md").read_text(encoding="utf-8")
    assert "Would keep: only A (sure)" in text
    assert "Marked 0:12.5 in B" in text and duels.TAGS[0].replace("_", " ") in text


def test_a_repeat_points_at_the_round_it_repeats(tmp_path):
    lab, out = tmp_path / "lab", tmp_path / "out"
    ds = [duel(0), duel(1, repeat_of="duel-0")]
    save(lab, ds)
    clips(lab, ds)
    answer(lab, "ann", "duel-0")
    answer(lab, "ann", "duel-1", "both_bad")
    got = feedback.build(lab, ["batch"], "ann", out, lambda tid: None)
    assert got["rounds"][1]["repeat_of_round"] == 1
    assert "repeat of round 1" in (out / "README.md").read_text(encoding="utf-8")


def test_what_someone_wrote_about_the_set_comes_before_the_rounds(tmp_path):
    lab, out = tmp_path / "lab", tmp_path / "out"
    save(lab, [duel(0)])
    clips(lab, [duel(0)])
    answer(lab, "ann", "duel-0")
    feedback.build(lab, ["batch"], "ann", out, lambda tid: None, "## What stands out\n\nSongs.")
    text = (out / "README.md").read_text(encoding="utf-8")
    assert text.index("## What stands out") < text.index("## Rounds")


def test_a_second_set_goes_on_counting_and_every_song_is_listed_once(tmp_path):
    lab, out = tmp_path / "lab", tmp_path / "out"
    first, second = [duel(0), duel(1)], [duel(2, a="a0", a_label="Song 0")]
    save(lab, first)
    save(lab, second, name="later")
    clips(lab, first + second)
    for d in ("duel-2", "duel-1", "duel-0"):  # the order of the sets comes before the time
        answer(lab, "ann", d)
    got = feedback.build(lab, ["batch", "later"], "ann", out, lambda tid: f"songs/{tid}.mp3")
    assert [(r["round"], r["set"]) for r in got["rounds"]] == [
        (1, "batch"),
        (2, "batch"),
        (3, "later"),
    ]
    assert got["rounds"][2]["versions"]["B"]["clip"] == "clips/03-B.flac"
    assert [s["rounds"] for s in got["sets"]] == [[1, 2], [3, 3]]
    by_label = {s["label"]: s for s in got["songs"]}
    assert len(got["songs"]) == 5 and len(by_label["Song 0"]["rounds"]) == 2
    text = (out / "README.md").read_text(encoding="utf-8")
    assert "| Song 0 | [1](#round-1), [3](#round-3) | `songs/a0.mp3` |" in text or (
        "| Song 0 | [2](#round-2), [3](#round-3) | `songs/a0.mp3` |" in text
    )


def test_what_others_said_is_told_in_the_same_a_and_b(tmp_path):
    lab, out = tmp_path / "lab", tmp_path / "out"
    ds = [duel(n) for n in range(6)]
    save(lab, ds)
    clips(lab, ds)
    for d in ds:
        answer(lab, "ann", d["duel_id"])
        answer(lab, "bob", d["duel_id"], "left")
        note(lab, "bob", d["duel_id"], left="bob left", both="bob both")
        answer(lab, "test-x", d["duel_id"])
    got = feedback.build(lab, ["batch"], "ann", out, lambda tid: None)
    turned = set()
    for r in got["rounds"]:
        d = next(x for x in ds if x["duel_id"] == r["duel_id"])
        same = duels.shown(lab, "ann", d)["left"] == duels.shown(lab, "bob", d)["left"]
        turned.add(same)
        (bob,) = r["others"]
        assert bob["listener"] == "bob" and bob["both"] == "bob both"
        assert bob["outcome"] == ("left" if same else "right")
        assert bob["A" if same else "B"] == "bob left"
    assert turned == {True, False}
    assert "bob both" in (out / "README.md").read_text(encoding="utf-8")


def test_a_version_with_a_role_is_named_in_its_round(tmp_path):
    lab, out = tmp_path / "lab", tmp_path / "out"
    d = duel(0)
    for a, role in zip(d["arms"], ("dj-moment", "own-moment"), strict=True):
        a["label"] = role
    save(lab, [d])
    clips(lab, [d])
    answer(lab, "ann", "duel-0")
    feedback.build(lab, ["batch"], "ann", out, lambda tid: None)
    dj_left = duels.shown(lab, "ann", d)["left"] == 0
    a, b = ("dj-moment", "own-moment") if dj_left else ("own-moment", "dj-moment")
    assert f"| Version | {a} | {b} |" in (out / "README.md").read_text(encoding="utf-8")


def test_the_report_names_everyone_and_shows_their_verdicts_side_by_side(tmp_path):
    lab, out = tmp_path / "lab", tmp_path / "out"
    ds = [duel(n) for n in range(6)]
    save(lab, ds)
    clips(lab, ds)
    for d in ds:
        answer(lab, "ann", d["duel_id"], "both_bad")
    for d in ds[:5]:
        kw = {"played": {"left": [[0, 30000]], "right": []}} if d is ds[0] else {}
        answer(lab, "bob", d["duel_id"], "left", **kw)
        note(lab, "bob", d["duel_id"], both="I voted A")
    got = feedback.build(lab, ["batch"], "ann", out, lambda tid: None, file_name="Both.md")
    assert not (out / "README.md").exists()
    text = (out / "Both.md").read_text(encoding="utf-8")
    assert text.startswith("# Listening feedback: ann and bob on `batch`")
    assert got["others"] == [{"listener": "bob", "rounds": 5}]
    assert "| # | Song A to song B | ann | bob |" in text
    (unanswered,) = [r for r in got["rounds"] if not r["others"]]
    row = next(x for x in text.splitlines() if x.startswith(f"| [{unanswered['round']}]"))
    assert "| both are bad | – |" in row
    for r in got["rounds"]:
        d = next(x for x in ds if x["duel_id"] == r["duel_id"])
        swapped = duels.shown(lab, "ann", d)["left"] != duels.shown(lab, "bob", d)["left"]
        part = text.split(f"### Round {r['round']}\n")[1].split("### Round")[0]
        for o in r["others"]:
            assert o["sides_swapped"] is swapped
            assert ("bob saw A and B the other way around" in part) is swapped
            unheard = d is ds[0]
            assert o["left_out_because"] == (["unheard"] if unheard else [])
            assert ("bob's vote isn't used for learning (unheard)" in part) is unheard
