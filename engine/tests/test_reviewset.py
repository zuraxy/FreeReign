"""Comparison sets (ENG-043): same span, same level, honest gaps."""

from __future__ import annotations

import json
from dataclasses import replace

import numpy as np
import pytest

pytest.importorskip("pedalboard")
pytest.importorskip("pyloudnorm")

from test_mixsearch import deck  # noqa: E402

from rdj import contrasts, mixsearch, planner, reviewset  # noqa: E402
from rdj.render import SR  # noqa: E402


@pytest.fixture(scope="module")
def pair():
    a = deck("A", lines=[(i, i + 3) for i in range(0, 36, 4)])
    b = deck("B", lines=[(8, 11), (12, 15), (16, 19), (20, 23)], freq=2500.0)
    return a, b


@pytest.fixture(scope="module")
def entry(pair, tmp_path_factory):
    a, b = pair
    root = tmp_path_factory.mktemp("lab")
    arms = [reviewset.version_arm(v, a, b) for v in reviewset.PLANNERS]
    c = reviewset.compare(
        a, b, arms, reviewset.clips_dir(root), "versions", "low", name="t", question="q"
    )
    reviewset.add(root, "t1", [c])
    return root, c, arms


def test_three_versions_have_one_length_and_one_loudness(entry):
    _, c, _ = entry
    clips = [x["clip"] for x in c["arms"]]
    assert c["status"] == "ready" and len(clips) == 3
    assert len({x["samples"] for x in clips}) == 1
    assert max(x["lufs"] for x in clips) - min(x["lufs"] for x in clips) <= 0.5
    assert max(x["true_peak_db"] for x in clips) <= -1.0


def test_every_version_has_clean_music_around_all_it_does(entry):
    _, c, arms = entry
    lo, hi = c["required_ms"]
    assert lo >= 1000 * reviewset.MIN_CLEAN_S - 2
    assert c["duration_ms"] - hi >= 1000 * 1.5
    for x in arms:
        s = x.candidate
        assert 1000 * (s.event_s - s.span[0]) <= c["event_ms"] - lo + 2
        assert 1000 * (s.span[1] - s.event_s) <= hi - c["event_ms"]


def test_clips_continue_into_the_originals_without_a_seam(pair, entry):
    a, b = pair
    c = next(x for x in entry[2] if x.label == "rule-2").candidate
    x = reviewset.window(c, a.full, b.full, c.reveal_s, c.reveal_s + 2.0, 5.0)
    n = int(2.0 * SR)
    ctx = int(mixsearch.CONTEXT_S * SR)
    i = c.a_until - ctx
    assert np.array_equal(x[:, : n + 1000], a.full[:, i - n : i + 1000])


def test_a_version_without_enough_music_is_unavailable_not_padded(pair, entry):
    a, b = pair
    c = entry[2][1].candidate
    assert reviewset.window(c, a.full, b.full, c.reveal_s, 1000.0, 5.0) is None
    far = replace(c, span=(c.span[0] - 1000.0, c.span[1]))
    arms = [entry[2][0], reviewset.Arm("far", far), reviewset.Arm("none", None, "why")]
    got = reviewset.compare(
        a, b, arms, reviewset.clips_dir(entry[0]), "versions", "low", name="x", question="q"
    )
    assert [x["available"] for x in got["arms"]] == [True, False, False]
    assert got["arms"][2]["reason"] == "why" and got["status"] == "unavailable"


def test_equal_sound_is_marked(pair, entry):
    a, b = pair
    one = entry[2][0]
    got = reviewset.compare(
        a,
        b,
        [one, reviewset.Arm("again", one.candidate), entry[2][1]],
        reviewset.clips_dir(entry[0]),
        "versions",
        "low",
        name="x",
        question="q",
    )
    assert got["arms"][1]["same_as"] == one.label and got["arms"][0]["same_as"] is None


def test_sets_are_added_to_and_verified(entry):
    root, c, _ = entry
    json.dumps(c)
    reviewset.add(root, "t1", [c])
    data = reviewset.load_set(root, "t1")
    assert [x["comparison_id"] for x in data["comparisons"]] == [c["comparison_id"]]
    assert reviewset.verify(root, "t1") == []
    clip = reviewset.clips_dir(root) / c["arms"][0]["clip"]["file"]
    raw = clip.read_bytes()
    clip.write_bytes(raw[:-10])
    assert reviewset.verify(root, "t1")
    clip.write_bytes(raw)
    with pytest.raises(ValueError):
        reviewset.set_path(root, "../x")


# --------------------------------------------------------------------------- contrasts


def test_recipes_change_one_thing(pair):
    a, b = pair
    plans = planner.plan_pair(a.view, b.view)
    blend = next(p for p in plans if p.move == "blend")
    x, y = contrasts.moment_of(blend)
    moved = contrasts.build({"label": "m", "archived": True, "low_swap": -4}, a, b, blend)
    assert moved.plan_id != blend.plan_id
    same = [q for q in moved.primitives if q.kind != "eq"]
    assert same == [q for q in blend.primitives if q.kind != "eq"]
    assert {q.start_beat for q in moved.primitives if q.kind == "eq"} == {-4.0}
    p = contrasts.build({"label": "b", "bridge": {"prep": 2}}, a, b, blend)
    assert (p.reveal_a.bar, p.reveal_b.bar) == (x, y) and p.launch_beat == -8
    q = contrasts.build({"label": "c", "cut": {"plain": True}, "entry_off": -1}, a, b, blend)
    assert q.reveal_b.bar == y - 1 and q.pickup_s == 0


def test_a_recipe_that_cannot_be_built_is_an_unavailable_arm(pair):
    a, b = pair
    cut = next(p for p in planner.plan_pair(a.view, b.view) if p.move == "cut")
    arm = reviewset.contrast_arm({"label": "m", "archived": True, "low_swap": -4}, a, b, cut)
    assert arm.candidate is None and "bass" in arm.reason
