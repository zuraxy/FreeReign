"""Planner `rule-3` (ENG-040/045): windows around musical events, and the sequences built on
them. Tracks and their events are built in memory."""

from __future__ import annotations

import dataclasses
import random

import numpy as np
import pytest
from test_planner import OPM, view

from rdj import cues, events, mixplan, planner, rule3

BEAT = 0.5


def track(
    tid="A", lines=(), bpm=120.0, n_bars=64, kick=1.0, low=-12.0, rms=-12.0, chroma=None, **kw
):
    """A view and its events: steady beats, given singing (start bar, end bar), kicks and lows
    per bar (a number, or a list with one value a bar)."""
    v = view(tid, bpm=bpm, n_bars=n_bars, first=0.5, **kw)
    beat = 60.0 / bpm
    beats = [0.5 + i * beat for i in range(4 * n_bars)]
    bar = 4 * beat
    per = lambda x: [float(x)] * n_bars if np.isscalar(x) else list(x)  # noqa: E731
    each = lambda x: [y for y in per(x) for _ in range(4)]  # noqa: E731
    v = dataclasses.replace(v, rms_db=per(rms), low_db=per(low), duration_s=0.5 + n_bars * bar)
    spans = [(0.5 + a * bar, 0.5 + b * bar) for a, b in lines]
    ls = [events.Line(a, b, 4, "lyrics", 0.9) for a, b in spans]
    words = [(a + k * (b - a) / 4, a + (k + 1) * (b - a) / 4) for a, b in spans for k in range(4)]
    c = np.full(12, 0.1) if chroma is None else np.asarray(chroma, float)
    return v, events.TrackEvents(
        track_id=tid,
        beats=beats,
        downbeats=v.downbeats,
        offset_s=[0.0] * len(beats),
        strength=[1.0] * len(beats),
        kick=each(kick),
        low_db=each(low),
        rms_db=each(rms),
        chroma=np.tile(c, (len(beats), 1)),
        voice=events.Voice(ls, words),
        voice_db=None,
        status={},
        duration_s=0.5 + n_bars * bar,
    )


STEMS = {"A": True, "B": True}


def windows(a, b, **kw):
    return rule3.windows(*a, *b, **kw)


def plans(a, b, **kw):
    return rule3.plan(*a, *b, stems=kw.pop("stems", STEMS), **kw)


# --------------------------------------------------------------------------- windows


def test_neighbouring_downbeats_are_candidates_when_the_phrase_bar_is_in_mid_line():
    # A's line ends one bar before the phrase grid; B's singing starts one bar after its own
    a = track("A", lines=[(i, i + 3.6) for i in range(3, 60, 8)])
    b = track("B", lines=[(17.0, 20.0)])
    got = windows(a, b)
    assert {(w.exit.bar, w.entry.bar) for w in got.windows} & {(39, 17), (31, 17), (47, 17)}
    old = {p.bar for p in planner.entry_points(b[0])}
    assert 17 not in old


def test_every_window_keeps_its_structural_anchor():
    got = windows(track("A"), track("B"))
    for w in got.windows:
        assert (
            abs(w.exit.bar - w.exit.anchor_bar) <= 2 and abs(w.entry.bar - w.entry.anchor_bar) <= 2
        )


def test_budget_diversity_and_attrition_are_reported():
    got = windows(track("A"), track("B"), budget=24)
    assert len(got.windows) == 24 == got.log["kept"]
    assert got.log["generated"] >= got.log["ahead"] > got.log["kept"]
    pairs = [(w.exit.bar, w.entry.bar) for w in got.windows]
    assert len(set(pairs)) == 24
    assert len({x for x, _ in pairs}) >= 5 and len({y for _, y in pairs}) >= 5
    wider = windows(track("A"), track("B"), budget=None)
    assert set(pairs) <= {(w.exit.bar, w.entry.bar) for w in wider.windows}


def test_results_do_not_depend_on_input_order():
    a, b = track("A", lines=[(10, 12.5), (30, 33)]), track("B", lines=[(7.5, 10)])
    first = [p.plan_id for p in plans(a, b).plans]
    va, ea = a
    rng = random.Random(1)
    shuffled = lambda xs: rng.sample(list(xs), len(xs))  # noqa: E731
    va = dataclasses.replace(
        va, sections=shuffled(va.sections), phrase_starts=shuffled(va.phrase_starts)
    )
    ea = dataclasses.replace(
        ea,
        voice=events.Voice(
            sorted(shuffled(ea.voice.lines), key=lambda x: x.start), shuffled(ea.voice.words)
        ),
    )
    assert [p.plan_id for p in plans((va, ea), b).plans] == first


def test_playhead_hides_moments_that_have_passed():
    a, b = track("A"), track("B")
    at = a[0].downbeats[40]
    got = plans(a, b, playhead_s=at)
    assert got.plans
    for p in got.plans:
        first = min([p.launch_beat, p.stop_beat, *(x.start_beat for x in p.actions)])
        assert p.reveal_a.time_s + first * p.beat_a_s >= at + cues.LEAD_TIME_S
    late = plans(a, b, playhead_s=a[0].downbeats[62])
    assert late.plans == [] and "playhead" in late.reason


def test_blocked_pairs_stay_blocked():
    with pytest.raises(planner.RouteBlocked):
        plans(track("A", labels=OPM), track("B"))


# --------------------------------------------------------------------------- sequences


def test_all_plans_compile_and_come_best_first():
    a, b = track("A", lines=[(20, 27.5)]), track("B", lines=[(15.5, 20)])
    got = plans(a, b)
    assert len({p.plan_id for p in got.plans}) == len(got.plans) > 10
    scores = [p.score for p in got.plans]
    assert scores == sorted(scores, reverse=True)
    for p in got.plans:
        mixplan.compile_plan(p, a[1].duration_s, b[1].duration_s, STEMS)
    assert {p.technique for p in got.plans} >= {"cut", "bridge", "reset"}
    prep = {s for p in got.plans for s in p.steps if s.startswith("prepare")}
    assert len(prep) >= 4  # several preparation lengths, not one template


def test_the_best_plan_keeps_bs_pickup_whole():
    b = track("B", lines=[(15.5, 19.0)])  # sings from two beats before bar 16
    got = plans(track("A"), b)
    onto = [p for p in got.plans if p.reveal_b.bar == 16]
    assert onto
    for p in onto:
        assert p.pickup_s == pytest.approx(1.0, abs=0.05)
        t = mixplan.compile_plan(p, 200, 200, STEMS)
        assert t.b_map.to_src(t.launch / mixplan.SR) <= b[0].downbeats[16] - 1.0 + 0.02
        assert p.features["b_lost_s"] == 0.0


def test_two_voices_are_kept_apart_with_a_stem_or_by_choosing_another_plan():
    a = track("A", lines=[(i, i + 7.9) for i in range(0, 64, 8)])  # A never stops singing
    b = track("B", lines=[(i, i + 7.9) for i in range(0, 64, 8)])
    best = plans(a, b).plans[0]
    assert best.features["collide_s"] < 0.5
    without = plans(a, b, stems={"A": False, "B": False}).plans
    assert without and not any(x.kind == "route" for p in without for x in p.actions)
    assert without[0].features["collide_s"] < 1.5


def test_bass_moves_when_b_really_has_bass():
    # B's kick arrives at bar 20, four bars after the section that the phrase grid offers
    kick = [0.0] * 20 + [1.0] * 44
    low = [-50.0] * 20 + [-10.0] * 44
    got = plans(track("A"), track("B", kick=kick, low=low))
    held = [p for p in got.plans if p.reveal_b.bar == 16 and p.technique == "bridge"]
    assert any(
        x.kind == "eq" and x.deck == "B" and x.start_beat == 16.0 for p in held for x in p.actions
    )
    assert got.plans[0].features["low_hole_beats"] <= 2


def test_different_tempos_never_overlap_two_drum_parts():
    got = plans(track("A"), track("B", bpm=150.0, lines=[(15.5, 18)]))
    assert got.plans
    for p in got.plans:
        assert p.technique in ("cut", "reset") and not p.matched
        mixplan.compile_plan(p, 200, 200, STEMS)


def test_half_time_is_not_treated_as_a_match():
    got = plans(track("A", bpm=80.0), track("B", bpm=160.0))
    assert all(not p.matched for p in got.plans)
    assert got.plans[0].features["tempo_fold"] == 2.0


def test_unsteady_beats_get_no_overlap():
    a = track("A")
    wobble = np.array(a[1].beats) + 0.06 * np.sin(np.arange(len(a[1].beats)) * 2.1)
    ev = dataclasses.replace(a[1], beats=list(wobble))
    assert all(not p.matched for p in plans((a[0], ev), track("B")).plans)


def test_missing_voice_information_is_a_cost_not_a_pass():
    b = track("B")
    known = plans(track("A"), b).plans[0]
    va, ea = track("A")
    blind = plans((va, dataclasses.replace(ea, voice=events.Voice(None, []))), b).plans[0]
    assert blind.features["voice_known"] is False
    assert blind.components["uncertainty"] > known.components["uncertainty"]


def test_clashing_harmony_costs_more_the_longer_it_is_heard():
    c = [1, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0]
    fs = [0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0]
    got = plans(track("A", chroma=c), track("B", chroma=fs)).plans
    cost = {}
    for p in got:
        if p.technique == "bridge":
            cost.setdefault(p.features["overlap_beats"], p.components["harmony"])
    lengths = sorted(cost)
    assert cost[lengths[-1]] > cost[lengths[0]]
    same = plans(track("A", chroma=c), track("B", chroma=c)).plans[0]
    assert same.components["harmony"] < 0.02


def test_no_place_to_mix_gives_a_reason_not_a_plan():
    got = plans(track("A"), track("B", n_bars=12))
    assert got.plans == [] and got.reason


def test_a_filter_build_is_not_better_just_for_being_longer():
    got = plans(track("A"), track("B"))
    builds = {}
    for p in got.plans:
        if p.technique == "reset":
            key = (p.reveal_a.bar, p.reveal_b.bar)
            builds.setdefault(key, {})[p.features["build_beats"]] = p
    both = [v for v in builds.values() if 16.0 in v and 32.0 in v]
    assert both
    for v in both:
        assert v[32.0].score < v[16.0].score
        assert v[32.0].features["low_gap_beats"] > v[16.0].features["low_gap_beats"]
