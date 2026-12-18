"""Automatic transition critic (ENG-033): synthetic previews with known faults."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("scipy")

from rdj import critic  # noqa: E402

SR = 22_050


def track(bpm: float, seconds: float, bass: bool = True, level: float = 0.3, first: float = 0.0):
    """A click on every beat over a steady pad, plus a 55 Hz bass line when `bass`."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    x = 0.05 * np.sin(2 * np.pi * 440 * t)
    if bass:
        x += 0.2 * np.sin(2 * np.pi * 55 * t)
    beat = 60.0 / bpm
    burst = np.sin(2 * np.pi * 1000 * np.arange(int(0.05 * SR)) / SR) * np.exp(
        -np.arange(int(0.05 * SR)) / (0.01 * SR)
    )
    beats = []
    k = 0
    while first + k * beat < seconds - 0.06:
        i = int((first + k * beat) * SR)
        x[i : i + burst.size] += level * burst
        beats.append(first + k * beat)
        k += 1
    return x.astype(np.float32), beats


def joined(a, b, gap_s: float = 0.0):
    xa, ba = a
    xb, bb = b
    gap = np.zeros(int(gap_s * SR), np.float32)
    off = (xa.size + gap.size) / SR
    return np.concatenate([xa, gap, xb])[None, :], ba + [off + t for t in bb], xa.size / SR


def test_a_clean_cut_on_the_beat_has_no_faults():
    a = track(120.0, 20.0)
    b = track(120.0, 20.0)
    audio, beats, swap = joined(a, b)
    c = critic.critique(audio, SR, swap - 1.0, swap + 2.0, swap, beats)
    assert c.faults == [] and c.score == 1.0
    assert all(0.9 < r < 1.1 for r in c.measures["beat_ratio_across"])


def test_a_silent_gap_is_silence_a_dip_and_a_beat_break():
    a = track(120.0, 20.0)
    b = track(120.0, 20.0)
    audio, beats, swap = joined(a, b, gap_s=1.5)
    c = critic.critique(audio, SR, swap - 0.5, swap + 2.0, swap + 0.75, beats)
    assert {"silence", "level_dip", "beat_break"} <= set(c.faults)
    assert c.score < 0.5


def test_losing_the_bass_is_a_dropout():
    a = track(120.0, 20.0, bass=True)
    b = track(120.0, 20.0, bass=False)
    audio, beats, swap = joined(a, b)
    c = critic.critique(audio, SR, swap - 1.0, swap + 2.0, swap, beats)
    assert "bass_dropout" in c.faults and c.measures["bass_drop_db"] > 10


def test_a_much_quieter_b_is_a_level_jump():
    a = track(120.0, 20.0)
    xb, bb = track(120.0, 20.0)
    audio, beats, swap = joined(a, (xb * 0.2, bb))
    c = critic.critique(audio, SR, swap - 1.0, swap + 2.0, swap, beats)
    assert "level_jump" in c.faults and c.measures["jump_db"] < -6


def test_two_beat_grids_out_of_step_in_an_overlap_are_a_trainwreck():
    xa, ba = track(120.0, 30.0)
    xb, bb = track(120.0, 30.0, first=0.21)  # same tempo, off by ~0.4 beat
    mix = xa + xb
    beats = sorted(ba + bb)  # what a tracker sees when the grids disagree
    c = critic.critique(mix[None, :], SR, 10.0, 22.0, 20.0, beats, overlap=True)
    assert "trainwreck" in c.faults


def test_a_beat_tracker_switching_to_double_or_half_time_is_not_a_break():
    xa, ba = track(120.0, 20.0)
    xb, bb = track(120.0, 20.0)
    audio, beats, swap = joined((xa, ba), (xb, bb))
    half = [t for t in beats if t < swap] + [t for t in beats if t >= swap][::2]
    c = critic.critique(audio, SR, swap - 1.0, swap + 2.0, swap, half)
    assert "beat_break" not in c.faults


def test_a_beat_off_the_grid_at_the_cut_is_a_break():
    xa, ba = track(120.0, 20.0)
    xb, bb = track(120.0, 20.0)
    audio, beats, swap = joined((xa, ba), (xb, bb))
    late = [t for t in beats if t < swap] + [t + 0.18 for t in beats if t >= swap]
    c = critic.critique(audio, SR, swap - 1.0, swap + 2.0, swap, late)
    assert "beat_break" in c.faults


def test_overlap_alignment_is_judged_on_a_and_b_tracked_alone():
    xa, ba = track(120.0, 30.0)
    in_step = [t for t in ba]
    double = sorted(ba + [t + 0.25 for t in ba])  # B tracked at double time, still in step
    apart = [t + 0.06 for t in ba]  # B 60 ms late: a flam on every beat
    mix = (xa + xa)[None, :]
    ok = critic.critique(mix, SR, 10.0, 22.0, 20.0, ba, True, a_beats=ba, b_beats=in_step)
    ok2 = critic.critique(mix, SR, 10.0, 22.0, 20.0, ba, True, a_beats=ba, b_beats=double)
    bad = critic.critique(mix, SR, 10.0, 22.0, 20.0, ba, True, a_beats=ba, b_beats=apart)
    assert "trainwreck" not in ok.faults and "trainwreck" not in ok2.faults
    assert "trainwreck" in bad.faults and bad.measures["overlap_offset_ms"][0] == 60


def test_clipping_is_counted():
    a = track(120.0, 20.0)
    b = track(120.0, 20.0)
    audio, beats, swap = joined(a, b)
    loud = np.clip(audio * 20.0, -1.0, 1.0)
    c = critic.critique(loud, SR, swap - 1.0, swap + 2.0, swap, beats)
    assert "clipping" in c.faults


def test_clipping_in_the_songs_own_masters_around_the_segment_is_not_counted():
    a = track(120.0, 20.0)
    b = track(120.0, 20.0)
    audio, beats, swap = joined(a, b)
    loud = audio.copy()
    loud[:, : int(5 * SR)] = 1.0  # A's own master, well before the segment
    c = critic.critique(loud, SR, swap - 1.0, swap + 2.0, swap, beats)
    assert "clipping" not in c.faults


def test_without_beats_only_levels_are_judged():
    a = track(120.0, 20.0)
    b = track(120.0, 20.0)
    audio, _, swap = joined(a, b)
    c = critic.critique(audio, SR, swap - 1.0, swap + 2.0, swap, None)
    assert c.faults == [] and "beat_ratio_across" not in c.measures
    assert c.to_dict()["critic_version"] == critic.VERSION
