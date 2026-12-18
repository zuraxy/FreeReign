"""The experimental plan (ENG-041/045/046): its clock, its identity and what it refuses."""

from __future__ import annotations

import dataclasses

import numpy as np
import pytest

from rdj import mixplan as mp
from rdj.plan import Primitive


def plan(**kw):
    """A legal 8-bar blend at 120 → 124 BPM: B under A without bass, swap on the reveal."""
    base = dict(
        planner_version="rule-3",
        a="A",
        b="B",
        technique="bridge",
        steps=("prepare:rhythm_under:8", "transfer:bass_swap", "resolve:fade:4"),
        reveal_a=mp.Anchor(40, 80.0, 80.01, "section"),
        reveal_b=mp.Anchor(8, 16.0, 15.99, "section"),
        beat_a_s=0.5,
        beat_b_s=60 / 124,
        matched=True,
        launch_beat=-32.0,
        stop_beat=16.0,
        ramp_beat=16.0,
        ramp_beats=8.0,
        actions=(
            Primitive("B", "gain", -32.0, -16.0, {"from": 0.0, "to": 0.7, "curve": "linear"}),
            Primitive("B", "eq", 0.0, 0.25, {"band": "low", "from_db": -80.0, "to_db": 0.0}),
            Primitive("A", "eq", 0.0, 0.25, {"band": "low", "from_db": 0.0, "to_db": -80.0}),
            Primitive("A", "gain", 0.0, 16.0, {"from": 1.0, "to": 0.0, "curve": "linear"}),
        ),
        low=((-32.0, 0.0, "A"), (0.0, 24.0, "B")),
        lead=((-32.0, 0.0, "A"), (0.0, 24.0, "B")),
        b_gain_db=-2.0,
    )
    return mp.MixPlan(**{**base, **kw})


OK = {"A": True, "B": True}


def refused(code, p, **kw):
    with pytest.raises(mp.IllegalPlan) as e:
        mp.compile_plan(p, a_s=200.0, b_s=200.0, stems=kw.pop("stems", OK), **kw)
    assert e.value.code == code, str(e.value)


# --------------------------------------------------------------------------- clock


def test_both_reveals_land_on_time_zero_and_the_maps_invert():
    t = mp.compile_plan(plan(), a_s=200.0, b_s=200.0, stems=OK)
    assert t.a_map.to_src(0.0) == 80.0 and t.b_map.to_src(0.0) == 16.0
    for x in (-16.0, -3.3, 0.0, 5.0, 8.0, 9.1, 11.9, 12.5, 20.0):
        assert t.b_map.to_out(t.b_map.to_src(x)) == pytest.approx(x, abs=1e-9)


def test_matched_beats_coincide_until_the_ramp_then_b_returns_to_its_own_speed():
    t = mp.compile_plan(plan(), a_s=200.0, b_s=200.0, stems=OK)
    for k in range(-32, 17):  # A's beat k and B's beat k sound together
        assert t.b_map.to_src(k * 0.5) == pytest.approx(16.0 + k * 60 / 124, abs=1e-9)
    end = t.b_map.ramp_end_s
    assert t.b_map.to_src(end + 3.0) - t.b_map.to_src(end) == pytest.approx(3.0)
    # the ramp consumes exactly 8 of B's beats
    assert t.b_map.to_src(end) - t.b_map.to_src(8.0) == pytest.approx(8 * 60 / 124)


def test_a_pickup_is_counted_backwards_through_the_stretch():
    p = plan()
    # 0.6 s of B before its target takes 0.6 / r output seconds, as the spec defines it
    r = (60 / 124) / 0.5
    assert p.out_before_reveal(0.6) == pytest.approx(0.6 / r)


def test_nearly_equal_tempos_are_stretched_when_the_overlap_is_long_enough_to_drift():
    # 0.15% is 'near unity', but over 24 s of overlap it is 36 ms: audible as a flam
    later = mp.Anchor(12, 24.0, 24.0, "section")
    long = mp.compile_plan(
        plan(beat_b_s=0.5 * 1.0015, reveal_b=later), a_s=200.0, b_s=200.0, stems=OK
    )
    assert long.b_map.rate == pytest.approx(1.0015)
    short = plan(
        beat_b_s=0.5 * 1.0015,
        launch_beat=-2.0,
        stop_beat=0.0,
        ramp_beat=0.0,
        actions=(),
        low=((-2.0, 0.0, "A"), (0.0, 8.0, "B")),
    )
    cut_low = Primitive("B", "eq", 0.0, 0.25, {"band": "low", "from_db": -80.0, "to_db": 0.0})
    t = mp.compile_plan(dataclasses.replace(short, actions=(cut_low,)), 200.0, 200.0, OK)
    assert t.b_map.rate == 1.0


def test_segment_bounds_are_whole_samples_and_cover_everything():
    t = mp.compile_plan(plan(), a_s=200.0, b_s=200.0, stems=OK)
    assert isinstance(t.start, int) and isinstance(t.end, int)
    assert t.start <= -32 * 0.5 * mp.SR and t.end >= t.b_map.ramp_end_s * mp.SR


# --------------------------------------------------------------------------- identity


def test_identity_covers_what_is_heard_and_nothing_else():
    p = plan()
    assert p.plan_id == plan(score=0.9, why="because", features={"x": 1}).plan_id
    assert p.plan_id != plan(b_gain_db=-1.0).plan_id
    assert p.plan_id != plan(stop_beat=15.0).plan_id
    assert p.plan_id != plan(reveal_b=mp.Anchor(8, 16.004, 15.99, "section")).plan_id
    d = p.to_dict()
    assert d["plan_id"] == p.plan_id and mp.MixPlan.from_dict(d).plan_id == p.plan_id


def test_serialized_plans_dispatch_on_schema():
    from test_planner import view

    from rdj import planner

    old = planner.plan_pair(view("A"), view("B"))[0]
    assert mp.load_plan(old.to_dict()).plan_id == old.plan_id
    assert mp.load_plan(plan().to_dict()).plan_id == plan().plan_id
    with pytest.raises(ValueError, match="schema"):
        mp.load_plan({**plan().to_dict(), "schema": "mix-99"})


# --------------------------------------------------------------------------- refusals


def test_refuses_sources_that_do_not_exist():
    refused("before_source", plan(reveal_b=mp.Anchor(1, 3.0, 3.0, "start")))
    p = plan(reveal_b=mp.Anchor(95, 190.0, 190.0, "phrase"))
    refused("past_source", p)


def test_refuses_two_bass_lines_at_once_unless_a_reason_is_given():
    both = tuple(a for a in plan().actions if not (a.deck == "B" and a.kind == "eq"))
    refused("double_bass", plan(actions=both))
    ok = plan(actions=both, intent=((-32.0, 0.0, "shared_low", "sub drone under a kick"),))
    mp.compile_plan(ok, 200.0, 200.0, OK)


def test_refuses_a_low_end_nobody_plays():
    late = Primitive("B", "eq", 4.0, 4.25, {"band": "low", "from_db": -80.0, "to_db": 0.0})
    acts = tuple(late if (a.deck, a.kind) == ("B", "eq") else a for a in plan().actions)
    refused("no_bass_owner", plan(actions=acts))
    mp.compile_plan(
        plan(actions=acts, intent=((0.0, 4.5, "gap", "one bar of air before the drop"),)),
        200.0,
        200.0,
        OK,
    )


def test_refuses_effects_that_have_nothing_to_play():
    echo = {"delay_beats": 0.5, "feedback": 0.5, "wet": 0.6}
    p = plan(actions=(*plan().actions, Primitive("A", "echo", 14.0, 20.0, echo)))
    refused("effect_on_silence", p)  # A has already been faded out when the echo starts
    p = plan(actions=(*plan().actions, Primitive("A", "echo", 17.0, 20.0, echo)))
    refused("effect_after_stop", p)
    p = plan(
        stop_beat=0.0,
        ramp_beat=0.0,
        actions=(plan().actions[0], plan().actions[1], Primitive("A", "echo", -1.0, 40.0, echo)),
    )
    refused("endless_tail", p)


def test_refuses_a_chopped_pickup():
    refused("pickup_chopped", plan(launch_beat=-4.0, pickup_s=2.5, actions=plan().actions[1:]))


def test_refuses_stem_routes_without_usable_stems():
    r = Primitive("A", "route", -16.0, -15.9, {"from": "full", "to": "instrumental"})
    p = plan(actions=(*plan().actions, r))
    mp.compile_plan(p, 200.0, 200.0, OK)
    refused("no_stems", p, stems={"A": False, "B": True})


def test_refuses_conflicting_automation_and_unknown_instructions():
    g = Primitive("A", "gain", 8.0, 12.0, {"from": 1.0, "to": 0.5, "curve": "linear"})
    refused("conflict", plan(actions=(*plan().actions, g)))
    refused("unknown_action", plan(actions=(*plan().actions, Primitive("A", "flanger", 0.0, 1.0))))
    r = Primitive("A", "route", -16.0, -15.9, {"from": "full", "to": "drums"})
    refused("unknown_action", plan(actions=(*plan().actions, r)))
    e = Primitive("B", "echo", 0.0, 2.0, {"delay_beats": 0.5, "feedback": 0.5, "wet": 0.6})
    refused("unknown_action", plan(actions=(*plan().actions, e)))
    refused("conflict", plan(stop_beat=-40.0))


def test_refuses_two_unmatched_beats_for_longer_than_a_beat():
    refused("unmatched_overlap", plan(matched=False))
    refused(
        "overlap_too_long",
        plan(beat_a_s=0.75, beat_b_s=0.75, reveal_b=mp.Anchor(9, 30.0, 30.0, "phrase")),
    )


def test_a_voice_alone_may_lead_in_at_another_tempo():
    voice = Primitive("B", "route", -0.1, 0.0, {"from": "vocals", "to": "full"})
    p = plan(
        matched=False,
        launch_beat=-3.0,
        stop_beat=0.0,
        ramp_beat=0.0,
        actions=(),
        low=((-3.0, 0.0, "A"), (0.0, 8.0, "B")),
    )
    refused("unmatched_overlap", p)
    mp.compile_plan(dataclasses.replace(p, actions=(voice,)), 200.0, 200.0, OK)


# --------------------------------------------------------------------------- envelopes


def test_envelopes_hold_their_ends_and_chain():
    acts = (
        Primitive("B", "gain", -8.0, -4.0, {"from": 0.0, "to": 0.5, "curve": "linear"}),
        Primitive("B", "gain", 0.0, 4.0, {"from": 0.5, "to": 1.0, "curve": "linear"}),
    )
    x = mp.envelope(acts, "B", "gain", np.array([-10.0, -6.0, -2.0, 2.0, 9.0]))
    np.testing.assert_allclose(x, [0.0, 0.25, 0.5, 0.75, 1.0])
    assert mp.envelope(acts, "A", "gain", np.array([0.0]))[0] == 1.0
