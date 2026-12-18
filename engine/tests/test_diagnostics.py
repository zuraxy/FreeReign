"""Diagnostics on rendered audio (ENG-042), on landmarks with known answers at 120 BPM."""

from __future__ import annotations

import dataclasses

import numpy as np
import pytest

pytest.importorskip("scipy")

from rdj import diagnostics as dx  # noqa: E402

SR = dx.SR
DUR, SWITCH = 24.0, 12.0


def hits(times, low=0.4, high=0.4, dur=DUR):
    n = int(dur * SR)
    k = np.arange(6000) / SR
    one = high * np.exp(-k / 0.008) * np.sin(2 * np.pi * 2500 * k)
    one += low * np.exp(-k / 0.06) * np.sin(2 * np.pi * 60 * k)
    x = np.zeros(n + 6000)
    for t in times:
        i = int(round(t * SR))
        x[i : i + 6000] += one
    x = x[:n] + 0.004 * np.sin(2 * np.pi * 300 * np.arange(n) / SR)
    return np.stack([x, x]).astype(np.float32)


def hum(lo, hi, hz=500.0, amp=0.2, dur=DUR):
    t = np.arange(int(dur * SR)) / SR
    x = amp * np.sin(2 * np.pi * hz * t) * ((t >= lo) & (t < hi))
    return np.stack([x, x]).astype(np.float32)


def take(a_times, b_times, a=None, b=None, **kw):
    a = hits(a_times) if a is None else a
    b = hits(b_times) if b is None else b
    base = {
        "mix": a + b,
        "a": a,
        "b": b,
        "a_hits": np.asarray(a_times, dtype=float),
        "b_hits": np.asarray(b_times, dtype=float),
        "period_s": 0.5,
        "reveal_s": SWITCH,
        "window": (SWITCH - 6, SWITCH + 6),
        "low_ref_db": dx.beat_lows(a[:, : 6 * SR], np.arange(1.0, 5.0, 0.5)).mean(),
        "seams": (),
    }
    return dx.Take(**(base | kw))


A = np.arange(0.5, SWITCH - 0.01, 0.5)
B = np.arange(SWITCH, DUR - 0.5, 0.5)


# --------------------------------------------------------------------------- pulse


def test_a_steady_pulse_is_clean():
    p = dx.pulse(take(A, B))
    assert p["status"] == "measured"
    assert p["doubles"] == [] and p["holes"] == []
    assert p["dispersion_ms"] < 5 and abs(p["offset_ms"]) < 5


def test_two_attacks_120_ms_apart_at_the_switch_are_a_double():
    p = dx.pulse(take(np.append(A, SWITCH - 0.12), B))
    assert len(p["doubles"]) == 1
    assert p["doubles"][0]["apart_ms"] == pytest.approx(120, abs=8)
    assert p["doubles"][0]["at_s"] == pytest.approx(SWITCH, abs=0.15)


def test_a_missing_hit_is_a_hole_with_its_length():
    p = dx.pulse(take(A, B[1:]))
    assert [h["length_ms"] for h in p["holes"]] == [pytest.approx(1000, abs=10)]


def test_a_missing_hit_inside_a_declared_gap_is_not_a_fault():
    t = take(A, B[1:], gaps=((SWITCH - 0.6, SWITCH + 0.6),))
    assert dx.pulse(t)["holes"] == []


@pytest.mark.parametrize(
    "extra",
    [
        np.arange(0.75, DUR - 1, 0.5),  # offbeats
        np.arange(0.5 + 1 / 3, DUR - 1, 0.5),  # swing
        np.arange(10.0, 12.0, 0.125),  # a fill in sixteenths, from one deck
    ],
)
def test_patterns_one_deck_plays_by_itself_are_not_doubles(extra):
    a_extra, b_extra = extra[extra < SWITCH - 0.01], extra[extra > SWITCH]
    a = hits(np.union1d(A, a_extra.round(4)))
    b = hits(np.union1d(B, b_extra.round(4)))
    p = dx.pulse(take(np.union1d(A, a_extra.round(4)), np.union1d(B, b_extra.round(4)), a=a, b=b))
    assert p["doubles"] == [] and p["holes"] == []


def test_ghost_notes_are_not_doubles():
    quiet = hits([SWITCH - 0.12, SWITCH + 0.38], low=0.02, high=0.02)
    t = take(np.append(A, [SWITCH - 0.12]), B, a=hits(A) + quiet)
    assert dx.pulse(t)["doubles"] == []


def test_half_time_drums_are_not_holes():
    assert dx.pulse(take(A[1::2], B[::2]))["holes"] == []


def test_constant_offset_between_the_decks_is_measured():
    over = np.arange(8.0, 16.0, 0.5)
    p = dx.pulse(take(np.union1d(A, over), over + 0.045))
    assert p["offset_ms"] == pytest.approx(45, abs=6)
    assert len(p["doubles"]) >= 10


def test_opposing_drift_is_measured_even_when_the_mean_offset_is_zero():
    over = np.arange(8.0, 16.0, 0.5)
    late = over + np.linspace(-0.04, 0.04, over.size)
    p = dx.pulse(take(over, late))
    assert abs(p["offset_ms"]) < 8
    assert p["drift_ms"] == pytest.approx(80, abs=12)


def test_no_evidence_is_unverified_not_perfect():
    quiet = hum(0, DUR, amp=0.001)
    p = dx.pulse(take([], [], a=quiet, b=quiet))
    assert p["status"] == "unverified" and p["offset_ms"] is None


# --------------------------------------------------------------------------- lead


def test_whole_lines_one_after_the_other_are_clean():
    t = take(
        A,
        B,
        voice_a=hum(7, 11),
        voice_b=hum(12.5, 16),
        lines_a=[(7.0, 11.0)],
        lines_b=[(12.5, 16.0)],
        voice_ref_db=(-17.0, -17.0),
    )
    v = dx.lead(t)
    assert v["status"] == "measured"
    assert v["clipped"] == [] and v["compete_s"] == pytest.approx(0, abs=0.05)
    assert v["b_first_line_s"] == pytest.approx(0.5, abs=0.06)


def test_a_chopped_release_and_a_clipped_pickup_are_found():
    t = take(
        A,
        B,
        voice_a=hum(7, 12),
        voice_b=hum(12, 16),
        lines_a=[(7.0, 13.5)],
        lines_b=[(11.6, 16.0)],
        voice_ref_db=(-17.0, -17.0),
    )
    got = {(c["deck"], c["edge"]): c["lost_s"] for c in dx.lead(t)["clipped"]}
    assert got[("A", "release")] == pytest.approx(1.5, abs=0.1)
    assert got[("B", "attack")] == pytest.approx(0.4, abs=0.1)


def test_two_voices_compete():
    t = take(
        A,
        B,
        voice_a=hum(8, 12),
        voice_b=hum(10, 14),
        lines_a=[(8.0, 12.0)],
        lines_b=[(10.0, 14.0)],
        voice_ref_db=(-17.0, -17.0),
    )
    assert dx.lead(t)["compete_s"] == pytest.approx(2.0, abs=0.1)


def test_a_line_left_out_on_purpose_is_not_clipped():
    t = take(
        A,
        B,
        voice_a=hum(0, 0.1),
        voice_b=hum(12.5, 16),
        lines_a=[(9.0, 13.0)],
        lines_b=[(12.5, 16.0)],
        voice_ref_db=(-17.0, -17.0),
    )
    assert dx.lead(t)["clipped"] == []


def test_lead_without_stems_is_unverified():
    v = dx.lead(take(A, B, lines_a=[(1.0, 2.0)], lines_b=[]))
    assert v["status"] == "unverified" and v["compete_s"] is None


# --------------------------------------------------------------------------- low end


def test_one_low_end_is_clean_and_its_owner_changes_once():
    v = dx.low_end(take(A, B))
    assert v["status"] == "measured" and v["hole_beats"] == 0 and v["shared_beats"] == 0
    assert v["owners"] == "A" * 12 + "B" * 12


def test_weak_bass_after_the_switch_is_counted_in_beats():
    weak = hits(B, low=0.03)
    v = dx.low_end(take(A, B, b=weak))
    assert v["hole_beats"] == 12 and v["longest_hole_beats"] == 12


def test_a_planned_bass_gap_is_reported_apart():
    b = hits(B[:4], low=0.03) + hits(B[4:])
    v = dx.low_end(take(A, B, b=b, gaps=((SWITCH, SWITCH + 2.0),)))
    assert v["hole_beats"] == 0 and v["planned_gap_beats"] == 4


def test_inverted_polarity_is_found_when_two_low_ends_cancel():
    over = np.arange(8.0, 16.0, 0.5)
    ref = take(A, B).low_ref_db
    v = dx.low_end(take(over, over, b=-hits(over), low_ref_db=ref))
    assert v["cancelled_beats"] >= 14


# --------------------------------------------------------------------------- integrity


def test_clean_audio_passes_integrity():
    r = dx.integrity(take(A, B, seams=(6.0, 18.0)))
    assert r["true_peak_db"] < 0 and r["clipped_share"] == 0
    assert r["silence_s"] == 0 and r["bad_seams"] == []


def test_clipping_silence_steps_and_seams_are_found():
    t = take(A, B)
    mix = t.mix.copy()
    i = int(10.1 * SR)
    mix[:, i:] = np.roll(mix[:, i:], 40, axis=1)
    mix[:, i : i + 1] = 0.5
    mix[:, int(14 * SR) : int(15 * SR)] = 0.0
    mix[:, int(16 * SR) : int(16.1 * SR)] = 1.0
    r = dx.integrity(dataclasses.replace(t, mix=mix, seams=(10.1, 18.0)))
    assert r["clipped_share"] > 0 and r["true_peak_db"] > -0.1
    assert r["silence_s"] == pytest.approx(1.0, abs=0.15)
    assert [s["at_s"] for s in r["bad_seams"]] == [10.1]


# --------------------------------------------------------------------------- together


def test_measure_lists_faults_and_what_it_could_not_check():
    clean = dx.measure(take(A, B))
    assert clean["version"] == dx.VERSION
    assert clean["faults"] == {}
    assert "lead" in clean["unverified"]
    bad = dx.measure(take(A, B[1:], b=hits(B[1:], low=0.02)))
    assert {"beat_hole", "low_hole"} <= set(bad["faults"])


def test_harmony_counts_only_what_is_exposed():
    c = np.eye(12)
    short = dx.harmony([c[0]] * 4, [c[6]] * 4, beats=4)
    long = dx.harmony([c[0]] * 32, [c[6]] * 32, beats=32)
    assert long["tension"] > short["tension"] > 0
    assert dx.harmony([], [], beats=0)["status"] == "unverified"


# --------------------------------------------------------------------------- what real songs taught


def test_a_rest_the_song_itself_has_is_not_a_hole():
    a = A[(A < 8) | (A > 9.4)]  # the song rests for three beats, long before the switch
    assert dx.pulse(take(a, B))["holes"] == []


def test_a_strong_attack_the_render_lost_is_a_hole():
    a = hits(A[(A < 8) | (A > 8.6)])  # 8.0 and 8.5 should sound and don't
    holes = dx.pulse(take(A, B, a=a))["holes"]
    assert [h["length_ms"] for h in holes] == [pytest.approx(1500, abs=10)]


def test_one_badly_placed_attack_is_noise_and_a_shifted_run_is_not():
    over = np.arange(8.0, 16.0, 0.5)
    one = over.copy()
    one[6] += 0.045
    assert dx.pulse(take(over, over, b=hits(one)))["doubles"] == []
    run = over.copy()
    run[4:] += 0.045
    assert len(dx.pulse(take(over, over, b=hits(run)))["doubles"]) >= 8


def test_a_tempo_change_at_the_switch_is_not_an_offset():
    b = SWITCH + 0.53 * np.arange(20)
    assert abs(dx.pulse(take(A, b))["offset_ms"]) < 8


def test_thin_bass_that_is_in_the_song_is_not_the_renders_fault():
    quiet = lambda t: np.full(np.size(t), -60.0)  # noqa: E731
    v = dx.low_end(take(A, B, b=hits(B, low=0.03), native_low=quiet))
    assert v["hole_beats"] == 0 and v["thin_in_song_beats"] == 12


def test_masters_that_clip_by_themselves_are_not_rejected():
    t = take(A, B)
    loud = np.clip(t.mix * 4, -1, 1)
    own = dataclasses.replace(t, mix=loud, a=np.clip(t.a * 4, -1, 1), b=np.clip(t.b * 4, -1, 1))
    assert "clipping" not in dx.measure(own)["faults"]
    worse = dataclasses.replace(own, mix=np.clip(loud * 4, -1, 1))
    assert "clipping" in dx.measure(worse)["faults"]


def test_results_are_plain_json():
    import json

    t = take(np.append(A, SWITCH - 0.12), B[1:], voice_a=hum(7, 12), voice_b=hum(12, 16))
    t = dataclasses.replace(t, lines_a=[(7.0, 13.5)], lines_b=[(11.6, 16.0)])
    json.dumps(dx.measure(t))


def test_an_attack_is_lost_only_next_to_what_the_song_has_there():
    soft = [8.0, 8.5]  # weak in the song itself, so weak in the mix
    a = hits([x for x in A if x not in soft]) + hits(soft, low=0.08, high=0.08)
    strength = np.where(np.isin(A, soft), 0.2, 1.0)
    assert dx.pulse(take(A, B, a=a, a_strength=strength))["holes"] == []
    assert dx.pulse(take(A, B, a=a))["holes"] != []


def test_a_pickup_at_another_tempo_does_not_move_the_handover():
    b = SWITCH + 0.53 * np.arange(-3, 20)
    assert abs(dx.pulse(take(A, b))["offset_ms"]) < 8


def test_the_limiter_is_measured_where_it_works():
    t = take(A, B)
    assert dx.integrity(t)["limiter_db"] == pytest.approx(0, abs=0.01)
    assert dx.integrity(dataclasses.replace(t, mix=t.mix * 0.5))["limited_share"] == 1.0
