"""The v4 study's first round: controlled pairs, the proof, and honest counts (ENG-057/062)."""

from __future__ import annotations

import copy
from types import SimpleNamespace

import numpy as np
import pytest

pytest.importorskip("pedalboard")

from test_mixsearch import deck  # noqa: E402

from rdj import duels, musical_handover, rounds  # noqa: E402

LISTENER = "test-ann"


@pytest.fixture(scope="module")
def songs():
    a = deck("A", lines=[(i, i + 3) for i in range(0, 36, 4)])
    b = deck("B", lines=[(7.75, 11), (15.75, 19), (23.75, 27)], freq=2500.0)
    return {"A": a, "B": b}


@pytest.fixture(scope="module")
def studio(songs, tmp_path_factory):
    return SimpleNamespace(
        decks=lambda a, b: (songs[a], songs[b]),
        tracker=None,
        lab_root=tmp_path_factory.mktemp("lab"),
    )


@pytest.fixture(scope="module", params=rounds.HALVES)
def duel(request, studio):
    need = [(request.param, s) for s in musical_handover.SITUATIONS]
    d, left_out = rounds.options(studio, "A", "B", need)
    assert d is not None, left_out
    return d


def test_only_the_deck_under_test_changes(duel):
    proof = duel["proof"]
    assert proof["ok"] and proof["same_clock"]
    assert proof["other_deck_null_db"] <= musical_handover.NULL_DB < proof["changed_deck_db"]
    assert proof["deck"] == {"prep": "B", "release": "A"}[duel["half"]]
    changed = {x["deck"] for k in ("only_first", "only_second") for x in proof["diff"][k]}
    assert changed == {proof["deck"]}


def test_the_reference_says_whether_it_is_rule_3_itself(duel):
    old, new = duel["arms"]
    assert (old["label"] in ("v3", "v3-clock")) and new["label"] == "v4"
    if duel["half"] == "prep":
        assert old["label"] == "v3"
    assert old["plan"]["planner_version"] == "rule-3" and new["plan"]["planner_version"] == "rule-4"


def test_the_clips_match_and_hold_the_whole_change(duel):
    assert duel["status"] == "ready" and not duel["same_sound"]
    assert duel["checks"]["loudness_spread_lu"] <= 0.5 and duel["checks"]["same_length"]
    lo, hi = duel["changed_ms"]
    assert 0 <= lo < hi <= duel["duration_ms"]
    assert set(duel["windows_ms"]) >= {"b_pickup", "a_ending", "b_landing"}


def test_a_hidden_second_change_is_caught(studio, songs):
    need = [("prep", s) for s in musical_handover.SITUATIONS]
    c = rounds.find(songs["A"], songs["B"], need)[0][0]
    import dataclasses

    louder = [
        dataclasses.replace(x, params=x.params | {"from": 0.7})
        if x.deck == "A" and x.kind == "gain"
        else x
        for x in c.new.actions
    ]
    cheat = dataclasses.replace(c, new=dataclasses.replace(c.new, actions=tuple(louder)))
    assert not rounds.prove(cheat, songs["A"], songs["B"])["ok"]


# --------------------------------------------------------------------------- the round


def fake(a, b, need):
    half, situation = need[0]
    return {
        "duel_id": f"{a}-{b}", "half": half, "situation": situation, "a": a, "b": b,
        "a_label": a, "b_label": b,
    }, {}  # fmt: skip


def test_a_round_is_balanced_and_uses_each_family_once():
    starts = {f"s{i:03}": f"f{i // 2}" for i in range(200)}  # two songs a family
    data = rounds.build("r1", 24, 7, starts, lambda a: sorted(starts), fake)
    got = [(d["half"], d["situation"]) for d in data["duels"]]
    assert len(got) == 24 and {got.count(c) for c in rounds.cells(24)} == {3}
    used = [starts[t] for d in data["duels"] for t in (d["a"], d["b"])]
    assert len(used) == len(set(used)) == 48
    assert data["unfilled"] == {}
    again = rounds.build("r1", 24, 7, starts, lambda a: sorted(starts), fake)
    assert [d["duel_id"] for d in again["duels"]] == [d["duel_id"] for d in data["duels"]]


def test_a_place_that_cannot_be_filled_is_reported():
    def picky(a, b, need):
        need = [c for c in need if c[1] != "post_chorus"]
        return fake(a, b, need) if need else (None, {"no post_chorus moment": 1})

    starts = {f"s{i:03}": f"f{i}" for i in range(80)}
    data = rounds.build("r1", 24, 1, starts, lambda a: sorted(starts), picky)
    assert data["unfilled"] == {"prep:post_chorus": 3, "release:post_chorus": 3}
    assert len(data["duels"]) == 18
    assert sum("made" not in c for c in data["contexts"]) == len(data["contexts"]) - 18


def test_replacing_pairs_keeps_the_others_and_the_whole_history():
    starts = {f"s{i:03}": f"f{i}" for i in range(200)}
    first = rounds.build("r1", 24, 7, starts, lambda a: sorted(starts), fake)
    drop = {first["duels"][4]["duel_id"]: "too small to hear"}
    left = {t: f for t, f in starts.items() if not any(t in c.values() for c in first["contexts"])}
    got = rounds.build("r1", 24, 8, left, lambda a: sorted(left), fake, old=first, drop=drop)
    ids = [d["duel_id"] for d in got["duels"]]
    assert len(ids) == len(set(ids)) == 24 and not drop.keys() & set(ids)
    assert set(ids) >= {d["duel_id"] for d in first["duels"]} - drop.keys()
    cell = lambda d: (d["half"], d["situation"])  # noqa: E731
    assert {[cell(d) for d in got["duels"]].count(c) for c in rounds.cells(24)} == {3}
    assert len(got["contexts"]) > len(first["contexts"])
    assert got["replaces"]["dropped"] == drop and got["replaces"]["seed"] == 7


def test_a_difference_nobody_can_hear_is_measured_where_it_is():
    t = np.arange(4 * 44100) / 44100
    x = np.stack([np.sin(440 * t)] * 2, 1)
    y = x.copy()
    y[44100:88200] *= 1.5  # half of x's level more, for one second
    assert rounds.loudest_change(x, y, [500, 3500]) == pytest.approx(-6.0, abs=0.5)
    assert rounds.loudest_change(x, y, [2500, 3500]) < -60


def test_an_unbalanced_round_is_refused():
    with pytest.raises(ValueError, match="multiple"):
        rounds.cells(20)


# --------------------------------------------------------------------------- answers


def vote(who, d, outcome, new="right", keep=None, played=((0, 30000),)):
    old = "left" if new == "right" else "right"
    side = {
        new: {"label": "v4", "played": [list(x) for x in played]},
        old: {"label": "v3", "played": [[0, 30000]]},
    }
    return {"who": who, "duel_id": d, "outcome": outcome, "synthetic": False, "keep": keep} | side


def data():
    ds = [
        {"duel_id": f"d{i}", "half": rounds.HALVES[i % 2], "changed_ms": [5000, 15000]}
        for i in range(24)
    ]
    return {"set": "r1", "duels": ds}


def test_the_change_in_keeps_counts_every_resolved_pair():
    votes = [
        vote("ann", "d0", "right", keep="right"),
        vote("ann", "d2", "left", new="left", keep="both"),
        vote("ann", "d4", "left", keep="left"),
        vote("ann", "d6", "both_bad"),
        vote("ann", "d8", "right", keep="right"),
        vote("ann", "d10", "tie"),
    ]
    got = rounds.analyze(data(), votes)["listeners"]["ann"]["prep"]
    assert got["better_new"] == 3 and got["better_old"] == 1
    assert got["resolved"] == 5 and got["delta_keep"] == pytest.approx(0.2)
    assert got["keep_unknown"] == 1


def test_half_heard_answers_are_kept_out_of_the_count():
    votes = [vote("ann", "d0", "right", keep="right", played=((0, 9000),))]
    got = rounds.analyze(data(), votes)["listeners"]["ann"]["prep"]
    assert got["answers"] == 1 and got["heard"] == 0 and got["delta_keep"] is None


def test_no_answers_means_wait_and_so_does_one_listener():
    assert rounds.analyze(data(), [])["next"].startswith("wait")
    one = [vote("ann", f"d{i}", "right", keep="right") for i in range(24)]
    assert not rounds.analyze(data(), one)["enough"]
    two = one + [vote("bob", f"d{i}", "left", keep="left") for i in range(24)]
    got = rounds.analyze(data(), two)
    assert got["enough"] and got["heard_by_all"] == 24


def test_a_listener_who_says_they_heard_everything_counts_and_the_log_still_shows():
    votes = [
        vote("ann", "d0", "right", keep="right", played=((0, 9000),)),
        vote("bob", "d0", "right", keep="right", played=((0, 9000),)),
    ]
    got = rounds.analyze(data(), votes, said=["ann"])
    ann, bob = got["listeners"]["ann"]["prep"], got["listeners"]["bob"]["prep"]
    assert ann["heard"] == 1 and ann["logged"] == 0 and ann["better_new"] == 1
    assert bob["heard"] == 0 and bob["logged"] == 0
    assert got["heard_by_all"] == 0 and got["on_their_word"] == ["ann"]
    both = rounds.analyze(data(), votes, said=["bob", "ann"])
    assert both["heard_by_all"] == 1 and both["heard_by_all_logged"] == 0
    assert both["on_their_word"] == ["ann", "bob"]


def test_what_a_listener_said_is_kept_per_set_and_never_rewritten(tmp_path):
    rounds.say_heard(tmp_path, "r1", ["ann"], "we heard both in full", "ann")
    rounds.say_heard(tmp_path, "r2", ["bob"], "same", "bob")
    first = (tmp_path / "learn" / rounds.SAID_HEARD).read_text()
    rounds.say_heard(tmp_path, "r1", ["bob"], "me too", "bob")
    assert (tmp_path / "learn" / rounds.SAID_HEARD).read_text().startswith(first)
    assert rounds.said_heard(tmp_path, "r1") == {"ann", "bob"}
    assert rounds.said_heard(tmp_path, "r3") == set()
    with pytest.raises(ValueError, match="said"):
        rounds.say_heard(tmp_path, "r1", ["ann"], " ", "ann")


def test_test_listeners_never_count():
    v = vote("test-x", "d0", "right", keep="right") | {"synthetic": True}
    assert rounds.analyze(data(), [v])["listeners"] == {}


# --------------------------------------------------------------------------- verification


def test_verification_finds_what_was_tampered_with(studio, duel):
    fmap = {"family": {"A": "A", "B": "B"}, "quarantined": [], "digest": "m"}
    good = {"set": "r1", "families": "m", "duels": [duel]}

    def ours(data):
        found = rounds.verify(studio.lab_root, data, fmap)
        return [x for x in found if "isn't a development song" not in x]

    assert ours(good) == []
    assert "too small to hear" in " ".join(ours(good | {"duels": [duel | {"change_db": -25.0}]}))
    lucky = copy.deepcopy(good)  # a track ID may hold any two letters
    lucky["duels"][0]["b"] = "B"
    lucky["duels"][0]["b_label"] = "Songv3Title"
    assert ours(lucky) == []
    worse = copy.deepcopy(good)
    worse["duels"][0]["proof"]["other_deck_null_db"] = -20.0
    worse["duels"][0]["arms"][0]["clip"]["sha256"] = "0" * 64
    text = " ".join(ours(worse))
    assert "one deck" in text and "missing or changed" in text
    assert "another family map" in " ".join(ours(good | {"families": "x"}))
    assert "used 2 times" in " ".join(ours(good | {"duels": [duel, duel]}))


def test_the_page_never_learns_what_is_being_tested(studio, duel):
    data = {"set": "r1", "cohort": "discovery", "duels": [duel]}
    text = str(duels._payload(studio.lab_root, LISTENER, data, duel))
    for secret in ("v3", "v4", duel["situation"], "proof", "rule-", duel["arms"][0]["plan_id"]):
        assert secret not in text
    assert np.isfinite(duel["event_ms"])


# --------------------------------------------------------------------------- what was heard, and why


def test_an_unheard_handover_doesnt_count_even_when_most_was_played():
    d = data()["duels"][0] | {
        "windows_ms": {"b_pickup": [14000, 16000], "b_landing": [40000, 48000]},
    }
    skipped = vote("ann", "d0", "right", played=((0, 14100), (15900, 30000)))
    assert rounds.missed(skipped, d) == ["b_pickup"]  # the landing isn't part of the change
    assert rounds.missed(vote("ann", "d0", "right"), d) == []


def test_reasons_are_counted_for_the_version_they_are_about():
    v = vote("ann", "d0", "right", keep="right")
    old = next(s for s in ("left", "right") if v[s]["label"] != "v4")
    v[old] = v[old] | {"tags": ["two_leads", "b_early"]}
    got = rounds.analyze(data(), [v])
    row = got["listeners"]["ann"][data()["duels"][0]["half"]]
    assert row["tags_old"] == {"b_early": 1, "two_leads": 1} and row["tags_new"] == {}


def test_agreement_needs_two_people_on_the_same_pair():
    votes = [vote("ann", "d0", "right"), vote("bob", "d0", "right")]
    votes += [vote("ann", "d1", "right"), vote("bob", "d1", "left")]
    assert rounds.analyze(data(), votes[:1])["agreement"] == {"pairs": 0, "same_answer": 0}
    assert rounds.analyze(data(), votes)["agreement"] == {"pairs": 2, "same_answer": 1}
