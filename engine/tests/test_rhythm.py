"""Pure light-tier helpers (ENG-004): tempo, meter, bars, levels, novelty and phrases."""

from __future__ import annotations

import numpy as np
import pytest

from rdj import rhythm


def _grid(bpm: float, n: int, start: float = 0.5) -> np.ndarray:
    return start + np.arange(n) * 60.0 / bpm


def test_bpm_and_spread_from_a_steady_grid():
    beats = _grid(128.0, 64)
    bpm, spread = rhythm.bpm_from_beats(beats)
    assert bpm == pytest.approx(128.0, abs=0.01)
    assert spread == pytest.approx(0.0, abs=1e-6)


def test_bpm_ignores_a_single_missed_beat():
    beats = np.delete(_grid(120.0, 40), 20)  # one gap twice as long
    bpm, _ = rhythm.bpm_from_beats(beats)
    assert bpm == pytest.approx(120.0, abs=0.01)


@pytest.mark.parametrize("bpm", [124.0, 126.5, 87.3, 171.0])
def test_bpm_is_exact_from_beats_on_a_20ms_frame_grid(bpm):
    # beat_this reports beats at 50 frames/s; the median interval snaps to a few values
    # (E14: 42 distinct BPMs in 1,111 tracks), so the tempo must come from the whole grid.
    beats = np.round(_grid(bpm, 400) / 0.02) * 0.02
    got, _ = rhythm.bpm_from_beats(beats)
    assert got == pytest.approx(bpm, abs=0.05)


def test_bpm_ignores_a_tempo_glitch_and_a_doubled_beat():
    beats = _grid(126.0, 200)
    beats = np.sort(np.append(beats, beats[50] + 0.1))  # a spurious extra beat
    beats[120:] += 0.07  # a skip in the grid
    got, _ = rhythm.bpm_from_beats(np.round(beats / 0.02) * 0.02)
    assert got == pytest.approx(126.0, abs=0.05)


def test_bpm_needs_beats():
    assert rhythm.bpm_from_beats(np.array([1.0])) == (None, None)


def test_meter_from_beats_and_downbeats():
    beats = _grid(120.0, 33)
    downbeats = beats[::4]
    meter, consistency = rhythm.beats_per_bar(beats, downbeats)
    assert meter == 4
    assert consistency == 1.0


def test_meter_reports_inconsistent_bars():
    beats = _grid(120.0, 33)
    downbeats = np.concatenate([beats[:16:4], beats[16::3]])  # 4 bars of 4, then bars of 3
    meter, consistency = rhythm.beats_per_bar(beats, downbeats)
    assert meter == 3
    assert 0.0 < consistency < 1.0


def test_bars_end_at_the_next_downbeat_and_the_last_is_capped():
    bars = rhythm.bar_bounds(np.array([1.0, 3.0, 5.0, 7.0]), duration=8.0)
    assert bars == [(1.0, 3.0), (3.0, 5.0), (5.0, 7.0), (7.0, 8.0)]
    assert rhythm.bar_bounds(np.array([1.0, 3.0]), duration=30.0)[-1] == (3.0, 5.0)


def test_rms_db_per_bar():
    sr = 1000
    x = np.concatenate([np.full(sr, 0.5), np.zeros(sr)])
    levels = rhythm.rms_db_per_bar(x, sr, [(0.0, 1.0), (1.0, 2.0)])
    assert levels[0] == pytest.approx(20 * np.log10(0.5), abs=0.01)
    assert levels[1] == rhythm.SILENCE_DB


def test_band_rms_db_separates_low_from_high():
    sr = 8000
    t = np.arange(sr) / sr
    bass = 0.5 * np.sin(2 * np.pi * 60 * t)
    hats = 0.5 * np.sin(2 * np.pi * 3000 * t)
    assert rhythm.band_rms_db(bass, sr, 0, 150) > rhythm.band_rms_db(hats, sr, 0, 150) + 40


def test_novelty_peaks_where_sections_change():
    rng = np.random.default_rng(0)
    a = rng.normal(0, 0.1, (24, 6)) + np.array([1, 0, 0, 0, 0, 0])
    b = rng.normal(0, 0.1, (24, 6)) + np.array([0, 0, 0, 1, 0, 0])
    feats = np.vstack([a, b])
    nov = rhythm.novelty(feats, width=8)
    assert int(np.argmax(nov)) == 24
    assert rhythm.boundaries(nov, min_gap=4) == [0, 24, 48]


def test_phrase_offset_follows_the_novelty():
    nov = np.zeros(40)
    nov[[3, 11, 19, 27, 35]] = 1.0
    assert rhythm.phrase_offset(nov, length=8) == 3
    assert rhythm.phrase_starts(40, offset=3, length=8) == [0, 3, 11, 19, 27, 35]
    assert rhythm.phrase_starts(16, offset=0, length=8) == [0, 8]
