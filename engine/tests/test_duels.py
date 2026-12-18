"""Duel sets, blind payloads, votes and the sampler, on invented songs and listeners."""

import json
from types import SimpleNamespace

import numpy as np
import pytest
from tests_support import measured, world

from rdj import duel_sampler, duels, evidence, preference


def arm(label, faults=None):
    sha = f"{label}-sha"
    return {
        "label": label,
        "plan_id": f"plan-{label}",
        "plan": {"move": "bridge", "planner_version": "rule-3"},
        "clip": {"sha256": sha, "file": f"{sha}.flac"},
        "measured": measured(faults),
    }


def duel(n, **kw):
    return {
        "duel_id": f"duel-{n}",
        "a": f"a{n}",
        "b": f"b{n}",
        "a_label": f"Song {n}",
        "b_label": f"Next {n}",
        "status": "ready",
        "duration_ms": 30000,
        "event_ms": 15000,
        "required_ms": [5000, 25000],
        "same_sound": False,
        "stratum": "cue",
        "repeat_of": None,
        "arms": [arm(f"x{n}"), arm(f"y{n}", {"double_beat": 4})],
        **kw,
    }


def save(lab_root, ds, cohort="discovery", name="batch"):
    data = {"set": name, "cohort": cohort, "created": "2026-01-01T00:00:00Z", "duels": ds}
    return duels.save_set(lab_root, data)


def answer(lab_root, who, d, outcome="left", heard=True, **kw):
    part = [[0, 30000]] if heard else [[0, 6000]]
    return duels.record(
        lab_root,
        {
            "vote_id": f"vote-{who}-{d}",
            "reviewer": who,
            "duel_id": d,
            "outcome": outcome,
            "played": {"left": [[0, 30000]], "right": part},
            "first_play": "left",
            **kw,
        },
    )


def test_nothing_shown_before_a_vote_gives_a_version_away(tmp_path):
    save(tmp_path, [duel(0), duel(1), duel(2, repeat_of="duel-0")])
    for _ in range(3):
        got = duels.next_duel(tmp_path, "ann")
        text = json.dumps(got)
        for secret in ("plan-", "rule-", "bridge", "x0", "y0", "cue", "repeat", "sha", "swapped"):
            assert secret not in text
        assert got["total"] == 3
        answer(tmp_path, "ann", got["duel"]["duel_id"])
    assert duels.next_duel(tmp_path, "ann")["duel"] is None
    assert duels.next_duel(tmp_path, "bob")["answered"] == 0


def test_sides_are_mixed_and_a_repeat_turns_them_around(tmp_path):
    save(tmp_path, [duel(n) for n in range(60)])
    ds = duels.load_sets(tmp_path)[0]["duels"]
    views = [duels.shown(tmp_path, "ann", d) for d in ds]
    assert 15 < sum(v["swapped"] for v in views) < 45
    assert 15 < sum(v["suggested_first"] == "left" for v in views) < 45
    first = duels.shown(tmp_path, "ann", ds[0])
    again = duels.shown(tmp_path, "ann", duel(99, repeat_of="duel-0"))
    assert again["left"] == first["right"]


def test_a_vote_is_completed_from_the_set_and_kept_once(tmp_path):
    save(tmp_path, [duel(0)])
    v = answer(tmp_path, "ann", "duel-0")
    view = duels.shown(tmp_path, "ann", duel(0))
    assert v["left"]["label"] == ("x0", "y0")[view["left"]]
    assert v["heard"] and v["blind"] and not v["synthetic"] and v["cohort"] == "discovery"
    assert answer(tmp_path, "ann", "duel-0") == v  # the same one, sent again
    with pytest.raises(duels.BadVote, match="already"):
        answer(tmp_path, "ann", "duel-0", vote_id="another-id")
    assert len(duels.load_votes(tmp_path)) == 1


def test_a_vote_counts_once_both_transitions_were_played_a_little(tmp_path):
    save(tmp_path, [duel(0)])
    assert not answer(tmp_path, "ann", "duel-0", heard=False)["heard"]  # known to be partial
    data, _ = evidence.from_duels(duels.load_votes(tmp_path), {})
    assert len(data.rows) == 1 and data.excluded == {}


def test_votes_on_something_never_played_and_test_votes_are_not_learned_from(tmp_path):
    save(tmp_path, [duel(0)])
    only_a = {"left": [[0, 30000]], "right": [[0, 4000]]}  # B: not up to its transition
    answer(tmp_path, "ann", "duel-0", played=only_a)
    assert answer(tmp_path, "test-x", "duel-0")["synthetic"]
    data, _ = evidence.from_duels(duels.load_votes(tmp_path), {})
    assert data.rows == [] and data.excluded == {"synthetic": 1, "unheard": 1}


def note(lab_root, who="ann", d="duel-0", left="", right="", both="", **kw):
    texts = {"left": left, "right": right, "both": both}
    return duels.write_note(lab_root, {"reviewer": who, "duel_id": d, "notes": texts}, **kw)


def test_notes_belong_to_a_version_and_the_last_text_counts(tmp_path):
    save(tmp_path, [duel(0)])
    assert duels.next_duel(tmp_path, "ann")["notes"] is None
    note(tmp_path, left="too early")
    row = note(tmp_path, left="too early", both="wrong songs")
    view = duels.shown(tmp_path, "ann", duel(0))
    assert row["left"] == {"label": ("x0", "y0")[view["left"]], "text": "too early"}
    assert not row["after_vote"]
    texts = {"left": "too early", "right": "", "both": "wrong songs"}
    assert duels.next_duel(tmp_path, "ann")["notes"] == texts
    assert duels.next_duel(tmp_path, "bob")["notes"] is None
    assert note(tmp_path, left="too early", both="wrong songs") == row  # nothing new
    assert len(duels.load_notes(tmp_path)) == 2


def test_a_note_after_the_answer_says_so_and_leaves_the_vote_alone(tmp_path):
    save(tmp_path, [duel(0)])
    answer(tmp_path, "ann", "duel-0")
    before = duels.votes_path(tmp_path).read_bytes()
    assert note(tmp_path, right="nice echo")["after_vote"]
    assert duels.votes_path(tmp_path).read_bytes() == before


@pytest.mark.parametrize(
    "change",
    [
        {"reviewer": "No Name!"},
        {"duel_id": "nope"},
        {"notes": "text"},
        {"notes": {"left": 3}},
        {"notes": {"left": "x" * 2001}},
    ],
)
def test_bad_notes_are_refused(tmp_path, change):
    save(tmp_path, [duel(0)])
    sub = {"reviewer": "ann", "duel_id": "duel-0", "notes": {"left": "a"}}
    with pytest.raises(duels.BadVote):
        duels.write_note(tmp_path, sub | change)
    assert duels.load_notes(tmp_path) == []


@pytest.mark.parametrize(
    "change",
    [
        {"outcome": "win"},
        {"duel_id": "nope"},
        {"reviewer": "No Name!"},
        {"vote_id": "x"},
        {"played": {"left": [[0, 99_000_000]]}},
        {"played": {"left": [["a", 1]]}},
    ],
)
def test_bad_votes_are_refused(tmp_path, change):
    save(tmp_path, [duel(0)])
    with pytest.raises(duels.BadVote):
        answer(tmp_path, "ann", "duel-0", **change)
    assert duels.load_votes(tmp_path) == []


def test_the_result_is_shown_only_after_an_answer(tmp_path):
    save(tmp_path, [duel(0)])
    assert duels.result(tmp_path, "ann", "duel-0") is None
    answer(tmp_path, "bob", "duel-0")
    assert duels.result(tmp_path, "ann", "duel-0") is None
    answer(tmp_path, "ann", "duel-0")
    got = duels.result(tmp_path, "ann", "duel-0")
    assert got["outcome"] == "left" and got["listeners"] == 2
    assert got["left"]["technique"] == "Gradual blend"
    assert "rule-" not in json.dumps(got)


def test_votes_are_counted_per_version_not_per_side(tmp_path):
    save(tmp_path, [duel(0)])
    who = [f"w{i}" for i in range(12)]
    for w in who:  # everyone prefers the first version, wherever it is
        view = duels.shown(tmp_path, w, duel(0))
        answer(tmp_path, w, "duel-0", "left" if view["left"] == 0 else "right")
    assert len({duels.shown(tmp_path, w, duel(0))["left"] for w in who}) == 2
    for w in who:
        got = duels.result(tmp_path, w, "duel-0")
        assert got[got["outcome"]]["picks"] == 12
        assert got["left"]["picks"] + got["right"]["picks"] == 12


def test_results_leave_out_tests_and_unheard_answers_of_others(tmp_path):
    save(tmp_path, [duel(0)])
    answer(tmp_path, "test-x", "duel-0")
    answer(tmp_path, "bob", "duel-0", played={"left": [[0, 30000]]})
    answer(tmp_path, "cat", "duel-0", "both_good")
    answer(tmp_path, "ann", "duel-0", "both_bad")
    got = duels.result(tmp_path, "ann", "duel-0")
    assert (got["listeners"], got["both_good"], got["both_bad"]) == (2, 1, 1)
    assert duels.result(tmp_path, "test-x", "duel-0")["listeners"] == 3


def test_release_duels_never_show_a_result(tmp_path):
    save(tmp_path, [duel(0)], cohort="confirmation")
    answer(tmp_path, "ann", "duel-0")
    assert duels.result(tmp_path, "ann", "duel-0") is None


def test_answers_of_today_are_counted_per_listener(tmp_path):
    save(tmp_path, [duel(0), duel(1)])
    assert duels.next_duel(tmp_path, "ann")["today"] == 0
    answer(tmp_path, "ann", "duel-0")
    old = duels.load_votes(tmp_path)[0] | {"time": "2020-01-01T00:00:00+00:00", "duel_id": "z"}
    with duels.votes_path(tmp_path).open("a") as f:
        f.write(json.dumps(old) + "\n")
    assert duels.next_duel(tmp_path, "ann")["today"] == 1
    assert duels.next_duel(tmp_path, "bob")["today"] == 0


def test_media_addresses_work_for_known_listeners_only(tmp_path):
    save(tmp_path, [duel(0)])
    url = duels.next_duel(tmp_path, "ann")["duel"]["media"]["left"]
    token = url.rsplit("/", 1)[1]
    assert duels.clip_for(tmp_path, token) is None
    duels.register(tmp_path, "ann")
    side = duels.shown(tmp_path, "ann", duel(0))["left"]
    assert duels.clip_for(tmp_path, token) == duel(0)["arms"][side]["clip"]["file"]
    assert duels.clip_for(tmp_path, "../../secret") is None


def test_sets_never_change(tmp_path):
    save(tmp_path, [duel(0)])
    with pytest.raises(FileExistsError):
        save(tmp_path, [duel(1)])


# --------------------------------------------------------------------------- the sampler


def test_the_first_batch_has_the_planned_strata():
    got = duel_sampler.schedule(24, np.random.default_rng(0))
    assert {k: got.count(k) for k in duel_sampler.SCHEDULE} == duel_sampler.SCHEDULE
    assert all(len(duel_sampler.schedule(n, np.random.default_rng(0))) == n for n in range(1, 60))


def test_without_a_model_every_pair_is_as_likely():
    vectors = [evidence.features(measured({"double_beat": n})) for n in range(3)]
    pairs, lanes, share, p = duel_sampler.mixture(vectors, None)
    assert len(pairs) == 3 and list(lanes) == ["uniform"] and share == {"uniform": 1.0}
    assert np.allclose(p, 1 / 3)


def test_with_a_model_lanes_mix_and_nothing_is_impossible():
    _, model = preference.train(world(n=320))
    vectors = [
        evidence.features(measured(f))
        for f in ({}, {"a_line_clipped_s": 1.0}, {"a_line_clipped_s": 3.0, "b_line_clipped_s": 3.0})
    ]
    pairs, lanes, share, p = duel_sampler.mixture(vectors, model)
    assert share == pytest.approx(duel_sampler.LANES)
    assert p.sum() == pytest.approx(1.0)
    assert p.min() >= 0.2 / len(pairs) - 1e-12  # the uniform lane reaches everything
    assert pairs[int(np.argmax(lanes["strong"]))] == (0, 1)  # the two with the least cut off
    assert np.allclose(p, sum(duel_sampler.LANES[k] * lanes[k] for k in lanes))


def test_a_lane_with_nothing_to_say_gives_its_share_away():
    _, model = preference.train(world(n=320))
    same = [evidence.features(measured())] * 3
    _, lanes, share, p = duel_sampler.mixture(same, model)
    assert set(lanes) == {"strong", "uniform"}  # no disagreement about identical features
    assert share == pytest.approx({"strong": 5 / 7, "uniform": 2 / 7})
    assert p.sum() == pytest.approx(1.0)


def studio(options=3):
    def opts(a, b, stratum):
        arms = [(f"{a}{b}{i}", measured({"double_beat": i})) for i in range(options)]
        for i, (_, m) in enumerate(arms):
            m["plan"]["plan_id"] = f"{a}{b}{i}"
        return {"arms": arms, "left_out": {"defect": 1}}

    def render(a, b, chosen, stratum):
        n = f"{a}-{b}"
        return duel(n, arms=[arm(c) for c in chosen], a=a, b=b)

    songs = {f"s{i:03d}": f"s{i:03d}" for i in range(80)}
    return {
        "starts": songs,
        "followers": lambda a: sorted(songs),
        "options": opts,
        "render": render,
    }


def test_a_batch_uses_fresh_songs_and_logs_every_probability():
    got = duel_sampler.build("b1", "discovery", 24, 7, **studio(), used=frozenset({"s000"}))
    ds = got["duels"]
    assert len(ds) == 24 and got["unfilled"] == {}
    new = [d for d in ds if not d["repeat_of"]]
    songs = [x for d in new for x in (d["a"], d["b"])]
    assert len(songs) == len(set(songs)) and "s000" not in songs
    for d in new:
        s = d["sampling"]
        assert sum(e["p"] for e in s["eligible"]) == pytest.approx(1.0, abs=1e-5)
        assert s["p_pair"] == pytest.approx(1 / 3) and 0 < s["p_context"] < 1
        assert s["not_eligible"] == {"defect": 1}
    again = [d for d in ds if d["repeat_of"]]
    assert len(again) == 2 and {d["repeat_of"] for d in again} <= {d["duel_id"] for d in new}
    assert got["support"]["effective_sample_size"] == 22.0
    same = duel_sampler.build("b1", "discovery", 24, 7, **studio(), used=frozenset({"s000"}))
    assert [d["duel_id"] for d in same["duels"]] == [d["duel_id"] for d in ds]


def test_strata_that_cannot_be_filled_are_reported():
    got = duel_sampler.build("b1", "discovery", 6, 7, **studio(options=1))
    assert got["duels"] == [] and sum(got["unfilled"].values()) == 6
    assert all("left_out" in c for c in got["contexts"])


def plan(a, b, technique="bridge", launch=-16, low="early", lead="x", steps=("p",)):
    at = lambda bar: SimpleNamespace(bar=bar)  # noqa: E731
    return SimpleNamespace(
        reveal_a=at(a), reveal_b=at(b), technique=technique, launch_beat=launch,
        low=low, lead=lead, steps=steps, matched=technique == "bridge",
    )  # fmt: skip


def test_each_stratum_changes_what_it_asks_about():
    best = plan(80, 8)
    later, near = plan(84, 8), plan(81, 8)
    other_low = plan(80, 8, low="late")
    cut = plan(80, 8, technique="cut", launch=0)
    longer = plan(80, 8, launch=-32, low="late")
    plans = [best, near, longer, other_low, cut, later]
    assert duel_sampler.pick(plans, [], "cue") == [best, later]
    assert duel_sampler.pick(plans, [], "handover") == [best, other_low]
    assert duel_sampler.pick(plans, [], "technique") == [best, cut]
    assert duel_sampler.pick(plans, ["old"], "full_plan") == [best, "old"]
    assert duel_sampler.pick([], ["old"], "cue") == []


# --------------------------------------------------------------------------- the v4 questions


def study(lab_root, n=3):
    data = {"set": "v4-r01", "cohort": "discovery", "created": "2026-02-01T00:00:00Z"}
    ds = [duel(i, stratum="prep:vocal_pickup", half="prep") for i in range(n)]
    return duels.save_set(lab_root, data | {"study": "v4", "round": 1, "duels": ds})


def test_a_study_pair_asks_more_and_still_gives_nothing_away(tmp_path):
    study(tmp_path)
    got = duels.next_duel(tmp_path, "ann", only="v4-r01")["duel"]
    assert got["ask"]["direction"] == "hold"
    assert not any(s in json.dumps(got) for s in ("prep", "vocal_pickup", "v4", "plan-"))
    save(tmp_path, [duel(50)], name="old")
    assert "ask" not in duels._payload(tmp_path, "ann", {"set": "old"}, duel(50))


def test_the_second_question_and_the_reasons_are_kept_with_the_vote(tmp_path):
    study(tmp_path)
    v = answer(
        tmp_path, "ann", "duel-0", "left", keep="both", confidence="sure",
        tags={"left": ["b_early"], "right": ["a_fragment", "bass"]},
        mark={"side": "right", "ms": 14200},
    )  # fmt: skip
    assert v["keep"] == "both" and v["confidence"] == "sure"
    assert v["right"]["tags"] == ["a_fragment", "bass"] and v["left"]["tags"] == ["b_early"]
    assert v["mark"] == {"side": "right", "ms": 14200}
    plain = answer(tmp_path, "ann", "duel-1")
    assert not {"keep", "confidence", "mark"} & set(plain) and "tags" not in plain["left"]


@pytest.mark.parametrize(
    "bad",
    [
        {"keep": "maybe"},
        {"confidence": 5},
        {"tags": {"left": ["nope"]}},
        {"tags": ["bass"]},
        {"mark": {"side": "middle", "ms": 1}},
        {"mark": {"side": "left", "ms": 10**9}},
    ],
)
def test_answers_outside_the_form_are_refused(tmp_path, bad):
    study(tmp_path)
    with pytest.raises(duels.BadVote):
        answer(tmp_path, "ann", "duel-0", **bad)
    assert duels.load_votes(tmp_path) == []


def test_skipped_pairs_come_back_at_the_end(tmp_path):
    study(tmp_path)
    first = duels.next_duel(tmp_path, "ann", only="v4-r01")["duel"]["duel_id"]
    got = duels.next_duel(tmp_path, "ann", [first], "v4-r01")
    assert got["duel"]["duel_id"] != first and got["answered"] == 0
    everything = [f"duel-{i}" for i in range(3)]
    assert duels.next_duel(tmp_path, "ann", everything, "v4-r01")["duel"] is not None


def test_everything_open_is_one_run_with_the_study_first(tmp_path):
    save(tmp_path, [duel(7), duel(8)], name="old")
    study(tmp_path)
    answer(tmp_path, "ann", "duel-8")
    order = []
    while got := duels.next_duel(tmp_path, "ann")["duel"]:
        order.append(got["duel_id"])
        answer(tmp_path, "ann", got["duel_id"])
    assert sorted(order[:3]) == ["duel-0", "duel-1", "duel-2"] and order[3:] == ["duel-7"]


def test_one_set_can_still_be_asked_alone(tmp_path):
    save(tmp_path, [duel(7)], name="old")
    study(tmp_path)
    got = duels.next_duel(tmp_path, "ann", only="v4-r01")
    assert got["total"] == 3 and got["duel"]["duel_id"] != "duel-7"


def test_what_is_open_is_listed_and_any_of_it_can_come_first(tmp_path):
    save(tmp_path, [duel(n) for n in range(4)])
    answer(tmp_path, "ann", "duel-2")
    got = duels.next_duel(tmp_path, "ann")
    ids = [x["duel_id"] for x in got["left"]]
    assert sorted(ids) == ["duel-0", "duel-1", "duel-3"] and ids[0] == got["duel"]["duel_id"]
    assert got["left"][0].keys() == {"duel_id", "pair"}  # nothing about the versions
    again = duels.next_duel(tmp_path, "ann", first=ids[2])
    assert again["duel"]["duel_id"] == ids[2] and len(again["left"]) == 3
    assert duels.next_duel(tmp_path, "ann", first="duel-2")["duel"]["duel_id"] == ids[0]
