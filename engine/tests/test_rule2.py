"""Rule planner `rule-2` (ENG-030, ENG-034): faults from what is playing on both sides, the
new moves and their primitives. Track data in memory; one test renders synthetic audio."""

from __future__ import annotations

from dataclasses import replace

import pytest
from test_planner import view

from rdj import planner, rule2


def v(tid="A", n_bars=64, **kw):
    low = kw.pop("low", None)
    style = kw.pop("style", None)
    grid = kw.pop("grid_spread", None)
    base = view(tid, n_bars=n_bars, **kw)
    low = low if low is not None else [-14.0] * n_bars
    return replace(base, low_db=low, style=style, grid_spread=grid)


def plans(a, b, **kw):
    return planner.plan_pair(a, b, version="rule-2", **kw)


def faults(p):
    return set(p.features["faults"])


def test_rule2_is_the_default_and_rule1_is_still_there():
    a, b = v("A"), v("B")
    assert planner.PLANNER_VERSION == rule2.VERSION
    assert {p.planner_version for p in planner.plan_pair(a, b)} == {"rule-2"}
    assert {p.planner_version for p in planner.plan_pair(a, b, version="rule-1")} == {"rule-1"}
    with pytest.raises(ValueError, match="unknown planner"):
        planner.plan_pair(a, b, version="rule-9")


def test_limit_keeps_the_best_plans_in_order():
    a, b = v("A"), v("B")
    every = plans(a, b)
    assert [p.plan_id for p in plans(a, b, limit=3)] == [p.plan_id for p in every[:3]]
    assert {p.move for p in every} >= {"cut", "echo_out", "wash_out", "brake", "blend"}


def test_a_thin_intro_is_a_fault_and_the_planner_enters_where_b_is_full():
    # B's first 16 bars: quiet, no low end (a sparse intro); then full
    rms = [-24.0] * 16 + [-10.0] * 48
    low = [-40.0] * 16 + [-12.0] * 48
    a, b = v("A"), v("B", rms=rms, low=low)
    ps = plans(a, b)
    at_intro = [p for p in ps if p.move == "cut" and p.entry.bar == 0]
    assert at_intro and {"thin_entry", "sparse_entry"} <= faults(at_intro[0])
    best = next(p for p in ps if p.move in rule2.CUT_LIKE)
    assert best.entry.bar >= 16 and not faults(best) & {"thin_entry", "sparse_entry"}


def test_a_drop_mix_lands_only_on_a_drop():
    rms = [-20.0] * 16 + [-9.0] * 48  # B gets 11 dB louder at bar 16
    a, b = v("A"), v("B", rms=rms, low=[-30.0] * 16 + [-12.0] * 48)
    drops = [p for p in plans(a, b) if p.move == "drop_mix"]
    assert drops and {p.entry.bar for p in drops} == {16}
    assert drops[0].features["b_drop"] and "drop" in drops[0].why
    assert [p.kind for p in drops[0].primitives] == ["filter", "stop", "start"]


def test_singing_into_an_instrumental_b_is_a_vocal_dropout():
    b_voc = [-90.0] * 64  # B never sings
    a, b = v("A"), v("B", vocals=b_voc)
    p = next(p for p in plans(a, b) if p.move == "cut")
    assert p.features["a_sings_at_exit"] and "vocal_dropout" in faults(p)
    with_voice = next(p for p in plans(a, v("C")) if p.move == "cut")
    assert "vocal_dropout" not in faults(with_voice)


def test_leaving_from_a_quiet_outro_is_a_fault():
    rms = [-10.0] * 48 + [-24.0] * 16  # A's last 16 bars are a quiet outro
    a = v("A", rms=rms)
    ps = [p for p in plans(a, v("B")) if p.move == "cut"]
    late = [p for p in ps if p.exit.bar >= 52]
    assert late and all("quiet_exit" in faults(p) for p in late)
    assert ps[0].exit.bar <= 48


def test_half_time_counts_as_a_feel_change_and_gets_no_overlap():
    a, b = v("A", bpm=120.0), v("B", bpm=60.0)
    ps = plans(a, b)
    assert ps and all("half_time" in faults(p) for p in ps)
    assert not {p.move for p in ps} & set(rule2.OVERLAP)


def test_a_tempo_jump_is_a_fault_for_cuts_and_stretched_in_a_blend():
    a, b = v("A", bpm=120.0), v("B", bpm=126.0)  # +5%: a fault for cuts, too far to blend
    ps = plans(a, b)
    cut = next(p for p in ps if p.move == "cut")
    assert "tempo_gap" in faults(cut)
    assert not {p.move for p in ps} & set(rule2.OVERLAP)
    b = v("B", bpm=123.0)  # +2.5%: blended, B stretched to A's tempo
    blend = next(p for p in plans(a, b) if p.move == "blend")
    stretches = [x for x in blend.primitives if x.kind == "stretch"]
    assert len(stretches) == 2
    assert stretches[0].params["from_ratio"] == pytest.approx(120.0 / 123.0, abs=1e-6)
    assert stretches[1].params["to_ratio"] == 1.0


def test_blend_primitives_start_b_under_a_and_swap_the_bass_halfway():
    a, b = v("A"), v("B")
    blend = next(p for p in plans(a, b) if p.move == "blend")
    bars = blend.features["overlap_bars"]
    by = {(x.deck, x.kind): x for x in blend.primitives}
    assert by[("B", "start")].start_beat == -4.0 * bars
    assert by[("B", "eq")].start_beat == by[("A", "eq")].start_beat == -2.0 * bars
    assert by[("A", "stop")].start_beat == 0.0
    assert blend.features["b_land_bar"] == blend.entry.bar + bars
    assert "Blend over" in blend.why


def test_overlapping_vocals_are_a_clash():
    a, b = v("A"), v("B")  # both sing everywhere
    blend = next(p for p in plans(a, b) if p.move == "blend")
    assert "vocal_clash" in faults(blend)
    quiet_b = v("B", vocals=[-90.0] * 64)
    blend2 = next(p for p in plans(a, quiet_b) if p.move == "blend")
    assert "vocal_clash" not in faults(blend2)


def test_a_closer_vibe_ranks_higher():
    a = v("A", style=[1.0, 0.0])
    near, far = v("B", style=[1.0, 0.0]), v("C", style=[-1.0, 0.0])
    ranked = planner.next_tracks(a, [near, far], k=2, version="rule-2")
    assert [p.b for p in ranked] == ["B", "C"]
    assert ranked[0].features["vibe"] > ranked[1].features["vibe"]
    unknown = plans(a, v("D"))[0]
    assert unknown.features["vibe"] == 0.5


def test_overlaps_need_steady_grids_and_stay_under_half_a_minute():
    shaky = v("B", grid_spread=0.5)
    assert not {p.move for p in plans(v("A"), shaky)} & set(rule2.OVERLAP)
    slow = plans(v("A", bpm=65.0), v("B", bpm=65.0))  # 16 bars at 65 BPM = 59 s
    bars = {p.features["overlap_bars"] for p in slow if p.move in rule2.OVERLAP}
    assert bars == {8}


def test_a_missed_downbeat_in_the_overlap_rules_the_overlap_out():
    a = v("A")
    gappy = replace(a, downbeats=a.downbeats[:40] + [t + 2.0 for t in a.downbeats[40:]])
    assert rule2._regular(a, 30, 46) and not rule2._regular(gappy, 30, 46)
    ps = plans(gappy, v("B"))
    overlaps = [p for p in ps if p.move in rule2.OVERLAP]
    assert overlaps  # the overlaps elsewhere are still there
    assert not any(p.features["a_overlap_from_bar"] < 40 <= p.exit.bar for p in overlaps)


def test_b_still_quiet_when_a_fades_is_an_energy_hole():
    b = v("B", rms=[-30.0] * 24 + [-12.0] * 40)  # B's first 24 bars far under its full level
    blends = [
        p
        for p in plans(v("A"), b)
        if p.move == "blend" and p.entry.bar == 16 and p.features["overlap_bars"] == 8
    ]
    assert blends and all("energy_hole" in faults(p) for p in blends)


def test_b_landing_much_quieter_on_a_hold_is_a_level_jump():
    a = v("A")  # -12 dB everywhere
    b = v("B", rms=[-22.0] * 64)
    assert all("level_jump" in faults(p) for p in plans(a, b, direction="hold"))
    assert not any("level_jump" in faults(p) for p in plans(a, b, direction="down"))
    loud = replace(v("B"), lufs=a.lufs + 6.0)
    assert all("loudness_gap" in faults(p) for p in plans(a, loud))


def test_timing_prefers_leaving_a_by_its_middle_and_entering_b_early():
    assert rule2._timing(0.3, 20.0) == 1.0
    assert rule2._timing(1.0, 20.0) == rule2.TIMING_FLOOR
    assert rule2._timing(0.3, 200.0) == rule2.TIMING_FLOOR
    ps = [p for p in plans(v("A"), v("B")) if p.move == "cut" and p.entry.bar == 16]
    early = min(ps, key=lambda p: p.exit.bar)
    late = max(ps, key=lambda p: p.exit.bar)
    assert early.components["timing"] > late.components["timing"]


def test_effect_moves_carry_a_prior_so_they_season_rather_than_dominate():
    ps = plans(v("A"), v("B"))
    cut = next(p for p in ps if p.move == "cut")
    brake = next(p for p in ps if p.move == "brake" and p.exit == cut.exit and p.entry == cut.entry)
    assert brake.score < cut.score


def test_every_rule2_move_renders():
    pytest.importorskip("pedalboard")
    pytest.importorskip("scipy")
    from test_render import deck

    from rdj import render

    rms = [-20.0] * 16 + [-9.0] * 48  # a drop at bar 16, so drop_mix has a landing
    a = v("A", bpm=120.0)
    b = v("B", bpm=122.0, vocals=[-90.0] * 64, rms=rms, low=[-30.0] * 16 + [-12.0] * 48)
    seen = {}
    for p in plans(a, b):
        seen.setdefault(p.move, p)
    assert set(seen) == set(rule2.MOVES)
    da, db = deck(120.0, seconds=140.0), deck(122.0, seconds=140.0, freq=330.0)
    for move, p in seen.items():
        r = render.render(p, da, db)
        assert r.segment.shape[1] > 0 and r.peak_dbfs <= 0.0, move
