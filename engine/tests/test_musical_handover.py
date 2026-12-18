"""One change to a handover at a time, and the proof of it (ENG-057)."""

from __future__ import annotations

import dataclasses

import numpy as np
import pytest
from test_rule3 import STEMS, track

from rdj import cues, mixplan, rule3
from rdj import musical_handover as handover


def moment(a, b, x=40, y=16):
    sa, sb = cues.Side(*a), cues.Side(*b)
    w = cues.Window(
        cues.exit_cue(sa, x, x, "phrase"), cues.entry_cue(sb, y, y, "phrase"), 0.0, "score"
    )
    return rule3.moment(sa, sb, w, STEMS)


def bridge(m, prep=4, resolve=0, swap=0.0, n=0):
    return rule3.bridge(m, prep, resolve, swap, rule3.releases(m, resolve)[n])


def compiled(m, p):
    return mixplan.compile_plan(p, m.a.e.duration_s, m.b.e.duration_s, STEMS)


@pytest.fixture
def m():
    return moment(track("A", lines=[(36, 39.8)]), track("B", lines=[(15.75, 20)], bpm=121.0))


# --------------------------------------------------------------------------- preparation


def test_the_preparation_changes_only_b_s_gain(m):
    old = bridge(m)
    new = handover.with_prep(old, 0.35, 0.6)
    keep = lambda p: [x for x in p.actions if not (x.deck == "B" and x.kind == "gain")]  # noqa: E731
    assert keep(old) == keep(new)
    d = handover.diff(old, new)
    assert d["plan"] == {} and {x["deck"] for x in d["only_first"] + d["only_second"]} == {"B"}
    assert new.plan_id != old.plan_id
    assert handover.changed(old, new, "A") is None
    lo, hi = handover.changed(old, new, "B")
    assert -16 <= lo < hi <= -old.pickup_s / old.beat_a_s


def test_b_starts_at_silence_stays_under_and_is_whole_at_its_pickup(m):
    p = handover.with_prep(bridge(m), 0.35, 0.6)
    g = lambda b: float(mixplan.envelope(p.actions, "B", "gain", np.array([b]))[0])  # noqa: E731
    pickup = -handover._gains(p, "B")[-1].end_beat
    assert g(-16) == 0 and g(-8 - pickup / 2) == pytest.approx(0.35, abs=0.01)
    assert g(-pickup) == 1.0 and g(-pickup - 0.5) == pytest.approx(0.6, abs=0.01)
    old = bridge(m)
    assert mixplan.envelope(old.actions, "B", "gain", np.array([-8.0]))[0] == pytest.approx(0.75)
    compiled(m, p)


def test_a_cut_has_no_preparation_to_shape(m):
    with pytest.raises(ValueError, match="bridge"):
        handover.with_prep(rule3.cut(m, False), 0.3, 0.6)


# --------------------------------------------------------------------------- release


def test_a_release_changes_only_a_on_a_common_clock(m):
    stop, fade = handover.same_clock(bridge(m), handover.with_release(m, bridge(m), 2))
    assert stop.stop_beat == 0 and fade.stop_beat == 8
    assert stop.ramp_beat == fade.ramp_beat == 8
    assert compiled(m, stop).b_map == compiled(m, fade).b_map
    b = lambda p: [x for x in p.actions if x.deck == "B"]  # noqa: E731
    assert b(stop) == b(fade)
    assert handover.changed(stop, fade, "B") is None
    lo, hi = handover.changed(stop, fade, "A")
    assert lo == pytest.approx(0, abs=0.2) and hi == pytest.approx(8, abs=0.6)


def test_a_fade_gives_the_low_end_away_and_keeps_the_singer_out(m):
    sung = moment(track("A", lines=[(36, 39.8), (40.2, 44)]), track("B", bpm=121.0))
    fade = handover.with_release(sung, bridge(sung), 1)
    a = [x for x in fade.actions if x.deck == "A"]
    assert any(x.kind == "eq" and x.params["to_db"] == -80 for x in a)
    (route,) = [x for x in a if x.kind == "route"]
    assert route.params["to"] == "instrumental" and route.end_beat <= 0.8
    end = [x for x in a if x.kind == "gain"][-1]
    assert end.params["to"] == 0 and end.params["curve"] == "equal_power" and end.end_beat == 4


def test_a_release_keeps_a_shaped_preparation(m):
    shaped = handover.with_prep(bridge(m), 0.35, 0.6)
    out = handover.with_release(m, shaped, 1)
    assert [x for x in out.actions if x.deck == "B"] == [x for x in shaped.actions if x.deck == "B"]


def test_a_keeps_its_level_while_it_leads(m):
    p = handover.keep_a(handover.with_release(m, bridge(m), 1), 1.0)
    t = np.arange(-16, 0, 0.5)
    assert np.all(mixplan.envelope(p.actions, "A", "gain", t) == 1.0)
    assert mixplan.envelope(p.actions, "A", "gain", np.array([4.0]))[0] == pytest.approx(0)
    compiled(m, p)


# --------------------------------------------------------------------------- events


def test_events_are_in_order_on_the_right_clock(m):
    p = handover.with_prep(handover.with_release(m, bridge(m), 1), 0.35, 0.6)
    t = compiled(m, p)
    ev = {x["event"]: x for x in handover.audible(m, t)}
    assert list(ev) == sorted(ev, key=lambda k: ev[k]["beat"])
    # A's line ends 0.2 bars before its bar 40; B's starts a quarter bar before its bar 16
    assert ev["a_last_word"]["source_s"] == pytest.approx(0.5 + 39.8 * 2, abs=0.01)
    assert ev["b_pickup"]["source_s"] == pytest.approx(m.b0 - p.pickup_s, abs=0.01)
    assert ev["a_dry_stop"]["beat"] == 4 and ev["b_backing"]["beat"] < -4
    assert ev["b_backing"]["sample"] == round(ev["b_backing"]["out_s"] * mixplan.SR) - t.start


def test_listening_windows_cover_the_changed_parts(m):
    p = handover.with_release(m, bridge(m), 2)
    w = handover.windows(m, compiled(m, p))
    assert set(w) == {
        "preparation", "a_ending", "b_pickup", "transfer", "a_tail", "b_landing",
    }  # fmt: skip
    assert w["preparation"][0] == pytest.approx(-8.0) and w["a_tail"][1] == pytest.approx(4.5)


# --------------------------------------------------------------------------- situations


def test_a_pickup_a_finished_chorus_and_a_strong_pair_are_told_apart(m):
    assert handover.situations(m)[0] == "vocal_pickup"
    a = track("A", rms=[-12.0] * 40 + [-18.0] * 24)
    got = handover.situations(moment(a, track("B", rms=[-20.0] * 16 + [-12.0] * 48)))
    assert "strong_to_strong" in got and "vocal_pickup" not in got
    quiet = track("A", rms=[-12.0] * 30 + [-22.0] * 34)
    assert handover.situations(moment(quiet, track("B"))) == []


def test_a_clear_riff_under_a_singer_competes_and_drums_do_not():
    a = track("A", lines=[(34, 39.9)], rms=[-20.0] * 64)
    tonal = np.zeros(12)
    tonal[[0, 4, 7]] = 1.0
    assert "competing_hook" in handover.situations(moment(a, track("B", chroma=tonal)))
    assert "competing_hook" not in handover.situations(moment(a, track("B")))


def test_an_arrival_that_dies_is_not_established():
    lasting = cues.Side(*track("B"))
    dying = cues.Side(*track("B", rms=[-12.0] * 20 + [-24.0] * 44, low=[-12.0] * 20 + [-40.0] * 44))
    assert handover.persistence(lasting, 16) > 0.9 > 0.3 > handover.persistence(dying, 16)


# --------------------------------------------------------------------------- proof


def test_a_hidden_change_to_the_other_deck_fails_the_proof():
    x = np.random.default_rng(0).normal(0, 0.1, (2, 1000)).astype(np.float32)
    assert handover.bus_gap_db(x, 0, x[:, 100:], 100) < handover.NULL_DB
    assert handover.bus_gap_db(x, 0, 1.05 * x, 0) > handover.NULL_DB
    assert handover.bus_gap_db(x, 0, np.roll(x, 1, axis=1), 0) > handover.NULL_DB


def test_the_policy_has_a_name_for_its_settings():
    one = handover.Policy()
    assert one.digest == handover.Policy().digest
    assert dataclasses.replace(one, a_level=0.9).digest != one.digest
