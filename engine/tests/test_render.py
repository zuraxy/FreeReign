"""Segment renderer (ENG-006, D5). Synthetic audio only: click trains on a beat grid."""

from __future__ import annotations

import json

import numpy as np
import pytest

pytest.importorskip("pedalboard")

from test_planner import view  # noqa: E402

from rdj import planner, render  # noqa: E402
from rdj.plan import Plan, Primitive  # noqa: E402

SR = render.SR


def clicks(bpm: float, seconds: float, first: float = 0.5, freq: float = 220.0, level=0.5):
    """Stereo: a decaying tone burst on every beat, plus a quiet bed so silence is detectable."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = 0.02 * np.sin(2 * np.pi * freq * t)
    beat = 60.0 / bpm
    burst = np.sin(2 * np.pi * freq * 2 * np.arange(int(0.1 * SR)) / SR)
    burst *= np.exp(-np.arange(burst.size) / (0.02 * SR))
    for k in range(int((seconds - first) / beat)):
        i = int(round((first + k * beat) * SR))
        out[i : i + burst.size] += level * burst[: max(0, min(burst.size, n - i))]
    return np.stack([out, out]).astype(np.float32)


def deck(bpm=120.0, lufs=-9.0, seconds=140.0, **kw):
    return render.Deck(clicks(bpm, seconds, **kw), 60.0 / bpm, lufs)


def plans(**kw):
    return planner.plan_pair(view("A", **kw.pop("a", {})), view("B", **kw.pop("b", {})))


def pick(move, ps=None):
    return next(p for p in (ps or plans()) if p.move == move)


def rms(x):
    return float(np.sqrt(np.mean(np.square(x)))) if x.size else 0.0


def at(r: render.Render, beats: float, beat_s: float) -> int:
    """Segment sample index of a time in beats from the transition point."""
    return int(round((beats * beat_s - r.start_s) * SR))


# --------------------------------------------------------------------------- splices


def test_cut_splices_seamlessly_into_both_originals():
    p = pick("cut")
    a, b = deck(lufs=-9.0), deck(lufs=-9.0, freq=330.0)
    r = render.render(p, a, b)
    assert r.a_until_s == pytest.approx(p.exit.time_s + r.start_s, abs=1 / SR)
    i0 = int(round(r.a_until_s * SR))
    np.testing.assert_allclose(r.segment[:, :64], a.audio[:, i0 : i0 + 64], atol=1e-6)
    j = int(round(r.b_from_s * SR))
    np.testing.assert_allclose(r.segment[:, -64:], b.audio[:, j - 64 : j], atol=1e-5)
    assert r.b_gain_db == 0.0


def test_cut_stops_a_and_starts_b_on_the_transition_point():
    p = pick("cut")
    a, b = deck(), deck(freq=330.0)
    r = render.render(p, a, b)
    zero = at(r, 0.0, a.beat_s)
    # A's last bit before the cut is A; just after, B from its entry downbeat
    j = int(round(p.entry.time_s * SR))
    np.testing.assert_allclose(
        r.segment[:, zero + 500 : zero + 1500], b.audio[:, j + 500 : j + 1500], atol=1e-6
    )
    i = int(round(p.exit.time_s * SR))
    np.testing.assert_allclose(
        r.segment[:, zero - 2000 : zero - 1000], a.audio[:, i - 2000 : i - 1000], atol=1e-6
    )


def test_preview_is_a_until_then_segment_then_b():
    p = pick("cut")
    a, b = deck(), deck(freq=330.0)
    r = render.render(p, a, b)
    pv = r.preview(a, b, context_s=5.0)
    n = int(5.0 * SR)
    assert pv.shape[1] == 2 * n + r.segment.shape[1]
    np.testing.assert_allclose(pv[:, n : n + r.segment.shape[1]], r.segment)


def test_render_is_deterministic():
    p = pick("echo_out")
    a, b = deck(), deck(freq=330.0)
    np.testing.assert_array_equal(render.render(p, a, b).segment, render.render(p, a, b).segment)


# --------------------------------------------------------------------------- effects


def test_echo_tail_rings_after_the_stop_and_dies_by_its_end():
    p = pick("echo_out")
    a = deck()
    silent_b = render.Deck(np.zeros_like(a.audio), a.beat_s, None)
    r = render.render(p, a, silent_b)
    echo = next(x for x in p.primitives if x.kind == "echo")
    after_stop = r.segment[:, at(r, 0.5, a.beat_s) : at(r, 2.0, a.beat_s)]
    after_end = r.segment[:, at(r, echo.end_beat, a.beat_s) + 10 :]
    assert rms(after_stop) > 0.01  # the tail is there with A's dry signal stopped
    assert rms(after_end) < 1e-4


def test_cut_has_no_tail():
    p = pick("cut")
    a = deck()
    silent_b = render.Deck(np.zeros_like(a.audio), a.beat_s, None)
    r = render.render(p, a, silent_b)
    assert rms(r.segment[:, at(r, 0.1, a.beat_s) :]) < 1e-4


def test_highpass_sweep_removes_the_low_end_of_the_tail():
    p = pick("echo_out")
    low = render.Deck(clicks(120.0, 140.0, freq=60.0), 0.5, None)
    silent = render.Deck(np.zeros_like(low.audio), 0.5, None)
    no_filter = Plan(
        **{**p.__dict__, "primitives": tuple(x for x in p.primitives if x.kind != "filter")}
    )
    r = render.render(p, low, silent)
    without = render.render(no_filter, low, silent).segment
    late = slice(at(r, 2.0, 0.5), at(r, 3.5, 0.5))
    assert rms(r.segment[:, late]) < 0.3 * rms(without[:, late])


def test_loudness_match_ramps_back_to_unity():
    p = pick("cut")
    a, b = deck(lufs=-12.0), deck(lufs=-8.0, freq=330.0)
    r = render.render(p, a, b)
    assert r.b_gain_db == pytest.approx(-4.0)
    j = int(round(p.entry.time_s * SR))
    zero = at(r, 0.0, a.beat_s)
    start = r.segment[:, zero + 100 : zero + 2000]
    ratio = rms(start) / rms(b.audio[:, j + 100 : j + 2000])
    assert ratio == pytest.approx(10 ** (-4 / 20), rel=0.05)
    k = int(round(r.b_from_s * SR))
    np.testing.assert_allclose(r.segment[:, -32:], b.audio[:, k - 32 : k], atol=1e-4)


def test_small_or_unknown_loudness_gaps_are_left_alone():
    p = pick("cut")
    assert render.render(p, deck(lufs=-9.0), deck(lufs=-9.5)).b_gain_db == 0.0
    assert render.render(p, deck(lufs=None), deck(lufs=-3.0)).b_gain_db == 0.0
    assert render.render(p, deck(lufs=-20.0), deck(lufs=-3.0)).b_gain_db == -render.MAX_MATCH_DB


def test_stretch_ramps_b_from_a_tempo_back_to_its_own():
    p = pick("cut", plans(b={"bpm": 126.0}))
    a, b = deck(120.0), deck(126.0, freq=330.0)
    ratio = 120.0 / 126.0
    ramp = Primitive("B", "stretch", 0.0, 16.0, {"from_ratio": ratio, "to_ratio": 1.0})
    stretched = Plan(**{**p.__dict__, "primitives": (*p.primitives, ramp)})
    r = render.render(stretched, a, b)
    # B's 16 input beats, played at a mean speed of ~0.976, take longer than 16 beats
    zero = at(r, 0.0, a.beat_s)
    assert (r.segment.shape[1] - zero) / SR > 16 * b.beat_s / ((ratio + 1.0) / 2) * 0.99
    # after the ramp B is at its own speed and the splice into B's original is seamless
    k = int(round(r.b_from_s * SR))
    np.testing.assert_allclose(r.segment[:, -32:], b.audio[:, k - 32 : k], atol=2e-3)


def test_unknown_primitive_is_refused():
    p = pick("cut")
    bad = Plan(**{**p.__dict__, "primitives": (*p.primitives, Primitive("A", "flanger", 0.0))})
    with pytest.raises(ValueError, match="flanger"):
        render.render(bad, deck(), deck())


def test_loud_sums_are_limited_below_full_scale():
    p = pick("echo_out")
    a, b = deck(level=3.0), deck(level=3.0, freq=330.0)
    r = render.render(p, a, b)
    assert r.limited and np.max(np.abs(r.segment)) <= 1.0


# --------------------------------------------------------------------------- CLI


def test_cli_mix_writes_a_preview_and_its_plan(tmp_path, capsys):
    import soundfile as sf
    from test_planner import _store

    from rdj.cli import main
    from rdj.store import Library

    lib = Library(tmp_path / "library")
    songs = tmp_path / "songs"
    songs.mkdir()
    for tid, freq in (("A1", 220.0), ("B2", 330.0)):
        _store(lib, tid)
        rec = lib.load_track(tid)
        rec["primary_source"]["path"] = f"{tid}.wav"
        lib.save_track(rec)
        sf.write(songs / f"{tid}.wav", clicks(120.0, 70.0, freq=freq).T, SR)
    argv = ["--songs-root", str(songs), "--library-root", str(tmp_path / "library")]
    assert main([*argv, "mix", "A1", "B2", "--move", "echo_out", "--context", "4"]) == 0
    out = capsys.readouterr().out
    wav = next((tmp_path / "library" / "_mixes").rglob("*.wav"))
    meta = json.loads(wav.with_suffix(".json").read_text())
    assert meta["plan"]["move"] == "echo_out" and meta["plan"]["plan_id"] in wav.name
    assert meta["render"]["a_until_s"] < meta["plan"]["exit"]["time_s"]
    info = sf.info(str(wav))
    assert info.samplerate == SR and info.channels == 2
    assert str(wav) in out


def test_limiter_leaves_samples_far_from_an_over_untouched():
    x = np.full((2, SR), 0.5, dtype=np.float32)
    x[:, SR // 2] = 1.6
    y, limited = render._limit(x)
    assert limited and np.max(np.abs(y)) <= 1.0
    far = int(0.02 * SR)
    np.testing.assert_array_equal(y[:, : SR // 2 - far], x[:, : SR // 2 - far])
    np.testing.assert_array_equal(y[:, SR // 2 + far :], x[:, SR // 2 + far :])
    assert render._limit(np.full((2, 100), 0.9, np.float32))[1] is False


def test_limiter_keeps_unity_gain_at_the_splices():
    x = np.full((2, SR), 0.5, dtype=np.float32)
    x[:, 10] = 1.4  # an over right after the start, as in a loud master
    x[:, SR // 2] = 1.6
    y, _ = render._limit(x)
    np.testing.assert_array_equal(y[:, :10], x[:, :10])
    assert y[0, 10] == 1.0  # clipped, not turned down around it
    np.testing.assert_array_equal(y[:, 11:400], x[:, 11:400])
