"""Labels, groups and models from synthetic answers only. Nothing here is a person's opinion."""

import json

import numpy as np
import pytest
from tests_support import measured, world

from rdj import evidence, preference
from rdj.evidence import FEATURES, Dataset, Row


def vote(n, outcome, **kw):
    return {
        "vote_id": f"v{n}",
        "duel_id": f"d{n}",
        "time": f"2026-01-01T00:{n // 60:02d}:{n % 60:02d}Z",
        "listener": "r-1",
        "a": f"a{n}",
        "b": f"b{n}",
        "left": {"measured": measured()},
        "right": {"measured": measured({"double_beat": 4})},
        "outcome": outcome,
        "blind": True,
        "heard": True,
        "first_play": "left",
        **kw,
    }


def test_features_leave_out_everything_but_the_sound():
    one = measured({"double_beat": 2}, score=0.9, version="rule-1")
    two = measured({"double_beat": 2}, score=0.1, version="rule-3")
    assert evidence.features(one) == evidence.features(two)
    assert evidence.features({"available": False}) is None
    old = measured()
    old["diagnostics"]["version"] = "0"
    assert evidence.features(old) is None


def test_families_join_edits_and_reel_neighbors():
    tracks = [
        {"track_id": "1", "title": "Song (feat. X)", "artists": "Ann, Bob"},
        {"track_id": "2", "title": "Song - Remastered 2011", "artists": "Ann"},
        {"track_id": "3", "title": "Song", "artists": "Cat"},
        {"track_id": "4", "title": "Other", "artists": "Cat"},
    ]
    f = evidence.families(tracks, [("3", "4"), ("4", "missing")])
    assert f["1"] == f["2"] != f["3"] == f["4"]


def test_partition_is_fixed_and_uses_every_part():
    got = [evidence.partition(f"t{i}") for i in range(400)]
    assert got == [evidence.partition(f"t{i}") for i in range(400)]
    assert {p for p in got if got.count(p) > 30} == {"development", "validation", "confirmation"}


def test_duel_outcomes_become_the_right_labels():
    votes = [vote(0, "left"), vote(1, "right"), vote(2, "tie"), vote(3, "both_bad")]
    data, bad = evidence.from_duels(votes, {})
    assert [r.y for r in data.rows] == [1.0, 0.0, 0.5]
    assert data.both_bad == 1
    rows = evidence.acceptance([], {}, bad).rows
    assert [r.y for r in rows] == [0.0, 0.0]  # two negatives, and no positive from a win


def test_both_good_is_no_preference_and_two_acceptances():
    data, verdicts = evidence.from_duels([vote(0, "both_good")], {})
    assert [r.y for r in data.rows] == [0.5] and data.both_bad == 0
    assert [r.y for r in evidence.acceptance([], {}, verdicts).rows] == [1.0, 1.0]


def test_would_play_it_says_something_about_each_version():
    votes = [vote(0, "left", keep="left"), vote(1, "both_bad", keep="unsure")]
    votes += [vote(2, "right", keep="unsure"), vote(3, "right", keep="neither")]
    data, verdicts = evidence.from_duels(votes, {})
    assert [r.y for r in data.rows] == [1.0, 0.0, 0.0]
    got = {r.id: r.y for r in evidence.acceptance([], {}, verdicts).rows}
    assert got == {
        "v0:left": 1.0, "v0:right": 0.0, "v1:left": 0.0, "v1:right": 0.0,
        "v3:left": 0.0, "v3:right": 0.0,
    }  # fmt: skip


def test_unusable_votes_are_kept_out_with_a_reason():
    votes = [
        vote(0, "left", synthetic=True),
        vote(1, "left", heard=False),
        vote(2, "left", repeat_of="d0"),
        vote(3, "left", same_sound=True),
        vote(4, "left", blind=False),
        vote(5, "left"),
        vote(6, "right", duel_id="d5"),
    ]
    data, _ = evidence.from_duels(votes, {})
    assert [r.id for r in data.rows] == ["v5"]
    why = ("duplicate", "identical", "not_blind", "repeat", "synthetic", "unheard")
    assert data.excluded == dict.fromkeys(why, 1)


def review(n, marks, eligible=True):
    return {
        "review_id": f"x{n}",
        "reviewer": "r-1",
        "eligible": eligible,
        "excluded": [] if eligible else ["partial"],
        "first_play": "A",
        "tracks": [f"a{n}", f"b{n}"],
        "arms": [
            {
                "name": k,
                "label": f"v{k}",
                "same_as": None,
                "clip": k,
                "available": True,
                "marks": {"bad": "x" in m, "good": "g" in m, "best": "h" in m},
                "measured": measured({"double_beat": "ABC".index(k)}),
            }
            for k, m in zip("ABC", marks, strict=True)
        ],
    }


def test_marks_become_acceptance_and_favorites_separately():
    r = review(0, ["xh", "xg", "g"])
    rows = evidence.acceptance([r], {})
    assert [(x.id, x.y) for x in rows.rows] == [("x0:A", 0.0), ("x0:C", 1.0)]
    assert rows.excluded == {"mixed": 1}
    hearts = evidence.favorites([r], {})  # A is rejected and still the favorite
    got = [(x.id, x.y, x.weight) for x in hearts.rows]
    assert got == [("x0:AB", 1.0, 0.5), ("x0:AC", 1.0, 0.5)]


def test_two_hearts_share_one_unit_and_none_or_all_say_nothing():
    got = evidence.favorites([review(0, ["h", "", "h"])], {})
    assert sum(r.weight for r in got.rows) == 1.0
    assert {(r.id, r.y) for r in got.rows} == {("x0:AB", 1.0), ("x0:BC", 0.0)}
    none = evidence.favorites([review(1, ["h", "h", "h"]), review(2, ["g", "x", ""])], {})
    assert none.rows == [] and none.excluded == {"no_direction": 2}
    part = evidence.favorites([review(3, ["h", "", ""], eligible=False)], {})
    assert part.rows == [] and part.excluded == {"partial": 1}


def test_songs_heard_together_stay_in_one_fold():
    votes = [
        vote(0, "left", a="s1", b="s2"),
        vote(1, "left", a="s2", b="s3"),
        vote(2, "left", a="s3", b="s1"),
        vote(3, "left", a="s8", b="s9"),
        vote(4, "right", a="s9", b="s8"),
    ]
    rows = evidence.from_duels(votes, {})[0].rows
    assert len({r.group for r in rows}) == 2
    assert sorted(map(sorted, evidence.folds(rows, 5))) == [[0, 1, 2], [3, 4]]


# --------------------------------------------------------------------------- models


def test_recovers_a_known_taste_and_beats_the_baselines():
    report, model = preference.train(world(n=320))  # 160 answers are not always enough
    assert report["status"] == "trained_shadow"
    assert next(iter(report["weights"])) == "cut_lines" and report["weights"]["cut_lines"] < 0
    assert report["held_out"]["beats_every_baseline"]
    assert model["shadow"] is True


def test_no_taste_means_no_claim():
    report, _ = preference.train(world(strength=0.0, seed=3))
    assert not report["held_out"]["beats_every_baseline"]


def test_a_lean_to_one_side_goes_into_the_bias_and_never_into_advice():
    data = world(n=240, bias=1.5, seed=1)
    f = preference.fit(data)
    assert f.nuisance[0] > 0.7
    x = np.array([r.x for r in data.rows])
    assert np.allclose(f.predict(x) + f.predict(-x), 1.0)
    assert f.predict(np.zeros((1, len(FEATURES))))[0] == 0.5


def test_training_is_repeatable():
    a, b = (preference.train(world(), seed=5)[1] for _ in range(2))
    assert a["model_id"] == b["model_id"]


@pytest.mark.parametrize("target", preference.TARGETS)
def test_no_evidence_gives_a_report_and_no_model(target):
    report, model = preference.train(Dataset(target, [], {}, 0))
    assert model is None and report["status"] == "insufficient_data"
    assert report["missing"] and report["ask_next"]


def test_many_answers_about_one_song_are_not_enough():
    report, model = preference.train(world(groups=1))
    assert model is None
    assert any("groups needed" in m for m in report["missing"])


def test_acceptance_needs_both_kinds_and_learns_faults():
    rng = np.random.default_rng(0)
    rows = []
    for i in range(120):
        x = np.abs(rng.normal(0, 1, len(FEATURES)))
        good = float(rng.random() < 1 / (1 + np.exp(3 * x[0] - 2)))
        rows.append(Row(f"r{i}", tuple(x), good, f"g{i % 30}", "r-1"))
    report, _ = preference.train(Dataset("acceptance", rows, {}, 120))
    assert report["weights"]["pulse_faults"] < 0
    only_bad = Dataset("acceptance", [r for r in rows if r.y == 0], {}, 120)
    assert preference.train(only_bad)[1] is None


def test_stale_or_edited_models_are_refused(tmp_path, monkeypatch):
    _, model = preference.train(world())
    path = preference.save(tmp_path, model)
    assert preference.load(path)["model_id"] == model["model_id"]
    assert preference.newest(tmp_path, "preference")["model_id"] == model["model_id"]
    edited = json.loads(path.read_text())
    edited["weights"][0] += 1
    path.write_text(json.dumps(edited))
    with pytest.raises(preference.IncompatibleModel, match="changed"):
        preference.load(path)
    preference.save(tmp_path, model)
    monkeypatch.setattr(evidence, "EXTRACTION", "pref-next")
    with pytest.raises(preference.IncompatibleModel, match="extraction"):
        preference.load(path)
    assert preference.newest(tmp_path, "preference") is None


def test_advice_never_forces_a_winner():
    _, model = preference.train(world())
    good, bad = measured(), measured({"a_line_clipped_s": 2.0, "b_line_clipped_s": 2.0})
    assert preference.advise([bad, good], 0, None, None)["advice"] == "none"
    assert preference.advise([bad, good], 0, model, None)["version"] == 1
    assert preference.advise([good, bad], 0, model, None)["advice"] == "same"
    assert preference.advise([good, good], 1, model, None)["advice"] == "same"
    rng = np.random.default_rng(0)
    rows = [
        Row(f"r{i}", tuple(rng.normal(0, 1, len(FEATURES))), float(i % 8 == 0), f"g{i % 20}", "r")
        for i in range(160)
    ]
    _, no = preference.train(Dataset("acceptance", rows, {}, 160))
    assert preference.advise([bad, good], 0, model, no)["advice"] == "refuse"
