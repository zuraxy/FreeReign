"""The experimental renderer (ENG-041/046) on synthetic decks with known landmarks."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("pedalboard")

from test_mixplan import OK, plan  # noqa: E402

from rdj import mixplan as mp  # noqa: E402
from rdj import mixrender as mr  # noqa: E402
from rdj.plan import Primitive  # noqa: E402

SR = mr.SR
AT_24 = mp.Anchor(12, 24.0, 24.0, "section")


def ticks(beat_s, seconds, first=0.0, freq=1800.0, low=70.0):
    """A click with a thump on every beat over a quiet tone."""
    n = int(seconds * SR)
    k = np.arange(4000) / SR
    one = 0.4 * np.exp(-k / 0.01) * np.sin(2 * np.pi * freq * k)
    one += 0.4 * np.exp(-k / 0.04) * np.sin(2 * np.pi * low * k)
    x = np.zeros(n + 4000)
    for i in range(int((seconds - first) / beat_s)):
        j = int(round((first + i * beat_s) * SR))
        x[j : j + 4000] += one
    x = x[:n] + 0.005 * np.sin(2 * np.pi * 220 * np.arange(n) / SR)
    return np.stack([x, x]).astype(np.float32)


def onsets(x, expected, win=0.04):
    """Where each expected click really is (seconds off)."""
    m = np.abs(x.mean(axis=0))
    out = []
    for t in expected:
        a = max(int((t - win) * SR), 0)
        seg = m[a : int((t + win) * SR)]
        out.append((a + int(np.argmax(seg > 0.4 * seg.max()))) / SR - t)
    return np.array(out)


def sources(beat_b=60 / 124, voice=False):
    a, b = ticks(0.5, 140.0), ticks(beat_b, 140.0, first=24.0 % beat_b, freq=2500.0)
    da, db = mr.Source(a, None, None), mr.Source(b, None, None)
    if voice:
        t = np.arange(a.shape[1]) / SR
        v = np.stack([0.2 * np.sin(2 * np.pi * 700 * t)] * 2).astype(np.float32)
        da = mr.Source(a + v, v, a)
        db = mr.Source(b + v, v, b)
    return da, db


def compiled(p, da, db):
    return mp.compile_plan(p, da.full.shape[1] / SR, db.full.shape[1] / SR, OK)


# --------------------------------------------------------------------------- time


@pytest.mark.parametrize("bpm_b", [116.6, 119.8, 121.5, 123.5])
def test_stretched_beats_land_on_as_beats_for_the_whole_overlap(bpm_b):
    """The regression this renderer exists for: Rubber Band's fine engine runs up to 1.3 ms per
    second off the speed it is asked for, 30 ms over a long blend (E26)."""
    da, db = sources(60 / bpm_b)
    p = plan(beat_b_s=60 / bpm_b, actions=plan().actions[1:], reveal_b=AT_24)
    r = mr.render(compiled(p, da, db), da, db)
    k = np.arange(-31, 16) * 0.5
    off = onsets(r.b_bus, k - r.start_s) * 1000
    assert np.max(np.abs(off)) < 3.0, np.round(off, 1)


def test_measured_landmarks_agree_with_the_source_map_through_the_ramp():
    da, db = sources()
    t = compiled(plan(actions=plan().actions[1:], reveal_b=AT_24), da, db)
    r = mr.render(t, da, db)
    beats = 24.0 + np.arange(17, 40) * 60 / 124
    expected = np.array([t.b_map.to_out(s) for s in beats]) - r.start_s
    keep = expected < r.segment.shape[1] / SR - 0.1
    assert np.max(np.abs(onsets(r.b_bus, expected[keep]))) < 0.004


def test_segment_splices_into_both_originals():
    da, db = sources()
    t = compiled(plan(), da, db)
    r = mr.render(t, da, db)
    i = int(round(r.a_until_s * SR))
    np.testing.assert_allclose(r.segment[:, :500], da.full[:, i : i + 500], atol=1e-6)
    j = r.b_next
    np.testing.assert_allclose(r.segment[:, -500:], db.full[:, j - 500 : j], atol=2e-3)
    pv = r.preview(da, db, 3.0)
    assert pv.shape[1] == r.segment.shape[1] + 2 * 3 * SR


def test_render_is_deterministic_and_silent_where_a_deck_is_off():
    da, db = sources()
    t = compiled(plan(), da, db)
    r, again = mr.render(t, da, db), mr.render(t, da, db)
    np.testing.assert_array_equal(r.segment, again.segment)
    assert not r.b_bus[:, : t.launch - t.start - 600].any()
    assert not r.a_bus[:, t.stop - t.start + 1 :].any()


# --------------------------------------------------------------------------- roles


def low_rms(x, lo, hi, r):
    from scipy.signal import butter, sosfiltfilt

    y = sosfiltfilt(butter(4, 150, fs=SR, output="sos"), x.mean(axis=0))
    return float(np.sqrt(np.mean(y[int((lo - r.start_s) * SR) : int((hi - r.start_s) * SR)] ** 2)))


def test_the_low_end_changes_hands_on_the_reveal():
    da, db = sources()
    r = mr.render(compiled(plan(), da, db), da, db)
    assert low_rms(r.b_bus, -6, -1, r) < 0.02 * low_rms(r.a_bus, -6, -1, r)
    assert low_rms(r.a_bus, 1, 6, r) < 0.02 * low_rms(r.b_bus, 1, 6, r)


def tone(x, lo, hi, r, freq=700.0):
    seg = x.mean(axis=0)[int((lo - r.start_s) * SR) : int((hi - r.start_s) * SR)]
    t = np.arange(seg.size) / SR
    return 2 * abs(np.mean(seg * np.exp(-2j * np.pi * freq * t)))


def test_a_route_to_the_instrumental_removes_the_voice_and_nothing_else():
    da, db = sources(voice=True)
    route = Primitive("A", "route", -16.0, -15.8, {"from": "full", "to": "instrumental"})
    acts = (*plan().actions[1:], route)
    r = mr.render(compiled(plan(actions=acts), da, db), da, db)
    assert tone(r.a_bus, -14, -9, r) == pytest.approx(0.2, rel=0.05)
    assert tone(r.a_bus, -7, -1, r) < 0.01
    before, after = low_rms(r.a_bus, -14, -9, r), low_rms(r.a_bus, -7, -2, r)
    assert after == pytest.approx(before, rel=0.05)  # the beat underneath doesn't move


def test_b_can_stay_instrumental_until_its_reveal():
    da, db = sources(voice=True)
    route = Primitive("B", "route", -0.5, 0.0, {"from": "instrumental", "to": "full"})
    r = mr.render(compiled(plan(actions=(*plan().actions[1:], route)), da, db), da, db)
    assert tone(r.b_bus, -10, -2, r) < 0.02 and tone(r.b_bus, 12.2, 14.2, r) > 0.15


def test_bs_level_is_held_until_a_is_gone_then_goes_home():
    da, db = sources()
    r = mr.render(compiled(plan(b_gain_db=-6.0, actions=plan().actions[1:]), da, db), da, db)
    at = lambda lo, hi: low_rms(r.b_bus, lo, hi, r)  # noqa: E731
    assert at(5, 8) / at(1, 4) == pytest.approx(1.0, rel=0.1)
    tail = (r.segment.shape[1]) / SR + r.start_s
    assert at(tail - 1.0, tail) / at(1, 4) == pytest.approx(2.0, rel=0.12)


def test_echo_is_fed_by_what_a_was_playing_and_ends_on_time():
    da, db = sources()
    silent = mr.Source(np.zeros_like(db.full), None, None)
    echo = {"delay_beats": 0.5, "feedback": 0.5, "wet": 0.6}
    p = plan(
        launch_beat=0.0,
        stop_beat=0.0,
        ramp_beat=0.0,
        matched=False,
        actions=(Primitive("A", "echo", -1.0, 6.0, echo),),
        low=((-1.0, 0.0, "A"), (0.0, 8.0, "B")),
    )
    r = mr.render(compiled(p, da, silent), da, silent)

    def peak(lo, hi):
        i, j = (int((x - r.start_s) * SR) for x in (lo, hi))
        return np.max(np.abs(r.a_bus[:, i:j]))

    assert peak(0.1, 1.0) > 0.05
    assert peak(3.02, 3.5) < 1e-4
