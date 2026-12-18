"""Renderer primitives for overlapping moves (ENG-034): B under A, gains, the bass swap EQ,
low-pass sweeps, reverb, brake, back-to-back stretches. Synthetic audio only."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("pedalboard")
pytest.importorskip("scipy")

from test_render import at, deck, pick, rms  # noqa: E402

from rdj import render  # noqa: E402
from rdj.plan import Plan, Primitive  # noqa: E402

SR = render.SR


def with_prims(p: Plan, *prims: Primitive) -> Plan:
    return Plan(**{**p.__dict__, "primitives": prims})


def tone(hz: float, seconds: float = 140.0, level: float = 0.3) -> np.ndarray:
    t = np.arange(int(seconds * SR)) / SR
    x = level * np.sin(2 * np.pi * hz * t)
    return np.stack([x, x]).astype(np.float32)


def silent() -> render.Deck:
    return render.Deck(np.zeros((2, 140 * SR), np.float32), 0.5, None)


def band_rms(x: np.ndarray, lo: float, hi: float) -> float:
    spec = np.abs(np.fft.rfft(x[0]))
    f = np.fft.rfftfreq(x.shape[1], 1 / SR)
    return float(np.sqrt(np.mean(spec[(f >= lo) & (f < hi)] ** 2)))


def blend_prims(entry_s: float, beats: float = 16.0, ratio: float = 1.0) -> tuple[Primitive, ...]:
    half = -beats / 2
    return (
        Primitive("B", "start", -beats, params={"from_s": entry_s}),
        Primitive("B", "stretch", 0.0, beats, {"from_ratio": ratio, "to_ratio": ratio}),
        Primitive("B", "stretch", beats, beats + 8.0, {"from_ratio": ratio, "to_ratio": 1.0}),
        Primitive("B", "gain", -beats, half, {"from": 0.0, "to": 1.0, "curve": "equal_power"}),
        Primitive("A", "gain", half, 0.0, {"from": 1.0, "to": 0.0, "curve": "equal_power"}),
        Primitive("B", "eq", half, half + 0.25, {"band": "low", "from_db": -80.0, "to_db": 0.0}),
        Primitive("A", "eq", half, half + 0.25, {"band": "low", "from_db": 0.0, "to_db": -80.0}),
        Primitive("A", "stop", 0.0),
    )


def test_a_blend_starts_b_under_a_and_still_splices_into_both_originals():
    p = pick("cut")
    a, b = deck(120.0), deck(120.0, freq=330.0)
    plan = with_prims(p, *blend_prims(p.entry.time_s))
    r = render.render(plan, a, b)
    assert r.start_s == pytest.approx(-(16.0 + render.PRE_BEATS) * a.beat_s, abs=1e-6)
    i = int(round(r.a_until_s * SR))
    np.testing.assert_allclose(r.segment[:, :32], a.audio[:, i : i + 32], atol=1e-6)
    k = int(round(r.b_from_s * SR))
    np.testing.assert_allclose(r.segment[:, -32:], b.audio[:, k - 32 : k], atol=2e-3)
    # B is audible before the transition point; A alone is silent after it
    mid = at(r, -4.0, a.beat_s)
    b_only = render.render(plan, silent(), b)
    assert rms(b_only.segment[:, mid : mid + SR // 2]) > 0.01
    a_only = render.render(plan, a, silent())
    after = at(a_only, 0.5, a.beat_s)
    assert rms(a_only.segment[:, after : after + SR]) < 1e-4


def test_eq_at_unity_on_both_sides_changes_nothing():
    p = pick("cut")
    a = render.Deck(tone(60.0) + tone(1000.0), 0.5, -9.0)
    b = deck(120.0)
    flat = Primitive("A", "eq", -4.0, -2.0, {"band": "low", "from_db": 0.0, "to_db": 0.0})
    noop = Primitive("A", "gain", -4.0, -2.0, {"from": 1.0, "to": 1.0})  # same segment span
    plain = render.render(with_prims(p, *p.primitives, noop), a, b).segment
    eqd = render.render(with_prims(p, *p.primitives, flat), a, b).segment
    np.testing.assert_allclose(eqd, plain, atol=1e-6)


def test_the_low_band_kill_removes_the_bass_and_keeps_the_rest():
    p = pick("cut")
    a = render.Deck(tone(60.0) + tone(2000.0), 0.5, -9.0)
    b = silent()
    kill = Primitive("A", "eq", -8.0, -7.75, {"band": "low", "from_db": 0.0, "to_db": -80.0})
    r = render.render(with_prims(p, *p.primitives, kill), a, b)
    noop = Primitive("A", "gain", -8.0, -7.75, {"from": 1.0, "to": 1.0})  # same segment span
    plain = render.render(with_prims(p, *p.primitives, noop), a, b)
    i0, i1 = at(r, -6.0, a.beat_s), at(r, -1.0, a.beat_s)
    j0, j1 = at(plain, -6.0, a.beat_s), at(plain, -1.0, a.beat_s)
    killed, kept = r.segment[:, i0:i1], plain.segment[:, j0:j1]
    assert band_rms(killed, 40, 90) < 0.03 * band_rms(kept, 40, 90)
    assert band_rms(killed, 1500, 2500) == pytest.approx(band_rms(kept, 1500, 2500), rel=0.05)


def test_equal_power_gain_is_half_power_at_its_midpoint():
    p = pick("cut")
    a = render.Deck(tone(500.0), 0.5, -9.0)
    fade = Primitive("A", "gain", -8.0, 0.0, {"from": 1.0, "to": 0.0, "curve": "equal_power"})
    r = render.render(with_prims(p, *p.primitives, fade), a, silent())
    mid = at(r, -4.0, a.beat_s)
    start = at(r, -8.0, a.beat_s)
    level = rms(r.segment[:, mid - 200 : mid + 200]) / rms(r.segment[:, start - 400 : start])
    assert level == pytest.approx(np.sqrt(0.5), abs=0.03)


def test_lowpass_sweep_dulls_a():
    p = pick("cut")
    a = render.Deck(tone(4000.0), 0.5, -9.0)
    lpf = Primitive("A", "filter", -8.0, -4.0, {"type": "lpf", "from_hz": 20000.0, "to_hz": 200.0})
    r = render.render(with_prims(p, *p.primitives, lpf), a, silent())
    i = at(r, -3.0, a.beat_s)
    assert rms(r.segment[:, i : i + 4000]) < 0.05 * rms(a.audio[:, :4000])


def test_reverb_tail_rings_after_the_stop_and_dies_by_its_end():
    p = pick("cut")
    a = deck(120.0)
    verb = Primitive("A", "reverb", -2.0, 8.0, {"room_size": 0.9, "wet": 0.6})
    r = render.render(with_prims(p, *p.primitives, verb), a, silent())
    assert rms(r.segment[:, at(r, 1.0, a.beat_s) : at(r, 2.0, a.beat_s)]) > 1e-3
    assert rms(r.segment[:, at(r, 8.05, a.beat_s) :]) < 1e-6


def test_brake_slows_a_to_a_stop_using_half_the_material():
    p = pick("cut")
    src = np.tile(np.linspace(-0.5, 0.5, 140 * SR, dtype=np.float32), (2, 1))
    a = render.Deck(src, 0.5, -9.0)
    brake = Primitive("A", "brake", -4.0, 0.0)
    r = render.render(with_prims(p, *p.primitives, brake), a, silent())
    i0, i1 = at(r, -4.0, a.beat_s), at(r, 0.0, a.beat_s)
    seg = r.segment[0]
    # the source is a ramp, so the value read is the read position: it moves half as far
    k = i1 - int(0.02 * SR)
    slope = 1.0 / (src.shape[1] - 1)
    moved = (seg[k] - seg[i0]) / slope
    expected = (k - i0) - (k - i0) ** 2 / (2 * (i1 - i0))
    assert moved == pytest.approx(expected, rel=0.02)
    assert np.all(seg[i1 : i1 + SR] == 0.0)


def test_stretches_must_run_back_to_back():
    p = pick("cut")
    bad = with_prims(
        p,
        *p.primitives,
        Primitive("B", "stretch", 0.0, 8.0, {"from_ratio": 1.0, "to_ratio": 1.0}),
        Primitive("B", "stretch", 9.0, 16.0, {"from_ratio": 1.0, "to_ratio": 1.0}),
    )
    with pytest.raises(ValueError, match="back to back"):
        render.render(bad, deck(120.0), deck(120.0))
