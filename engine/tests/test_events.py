"""Event inventory (ENG-040/045): attacks, vocal lines, local grids and local harmony, from
synthetic audio and invented words."""

from __future__ import annotations

import numpy as np
import pytest

from rdj import events

SR = 44_100


def hits(times, seconds, freq=60.0, level=0.8, decay=0.04):
    """Mono drum-like hits: a low thump plus a click at each time."""
    n = int(seconds * SR)
    out = np.zeros(n + SR)
    k = np.arange(int(0.2 * SR)) / SR
    one = level * np.exp(-k / decay) * np.sin(2 * np.pi * freq * k + 0.5)
    one[:60] += 0.5 * level * np.hanning(60)
    for t in times:
        i = int(round(t * SR))
        out[i : i + one.size] += one
    return out[:n].astype(np.float32)


# --------------------------------------------------------------------------- attacks and grid


def test_attacks_find_where_the_hit_is_not_where_the_tracker_put_the_beat():
    true = 1.0 + 0.5 * np.arange(40)
    rng = np.random.default_rng(0)
    tracked = np.round((true + rng.uniform(-0.01, 0.01, 40)) / 0.02) * 0.02  # 20 ms frames
    got = events.beat_attacks(events.flux(hits(true, 22.0)), tracked)
    err = tracked + got["offset_s"] - true
    assert np.all(got["strength"] > 0.5)
    assert np.max(np.abs(err)) < 0.008


def test_a_missing_hit_is_weak_and_has_no_offset():
    true = [1.0 + 0.5 * i for i in range(20) if i != 9]
    got = events.beat_attacks(events.flux(hits(true, 12.0)), 1.0 + 0.5 * np.arange(20))
    assert got["strength"][9] < 0.1 and np.isnan(got["offset_s"][9])


def test_local_grid_removes_tracker_rounding_and_follows_local_tempo():
    true = 0.31 + 0.4837 * np.arange(120)
    beats = np.round(true / 0.02) * 0.02
    g = events.fit_grid(beats, 20.0, 35.0)
    assert g.period_s == pytest.approx(0.4837, abs=2e-4)
    k = round((27.0 - 0.31) / 0.4837)
    assert g.near(true[k]) == pytest.approx(true[k], abs=0.004)
    assert g.resid_ms < 12  # rounding alone is up to 10 ms


def test_local_grid_reports_a_jump_instead_of_averaging_it():
    beats = np.concatenate([0.5 * np.arange(40), 20.2 + 0.5 * np.arange(40)])
    assert events.fit_grid(beats, 2.0, 12.0).steady
    assert not events.fit_grid(beats, 14.0, 26.0).steady


def test_track_grid_sits_on_the_attacks_not_on_the_tracked_beats():
    true = 1.0 + 0.5 * np.arange(60)
    x = hits(true, 32.0)
    late = list(np.round(true / 0.02) * 0.02 + 0.02)  # a tracker that is always 20 ms late
    ev = events.TrackEvents.from_dict(
        "T", events.measure(np.stack([x, x]), late, late[::4], None, None, None)
    )
    assert ev.grid(5.0, 20.0).near(10.0) == pytest.approx(10.0, abs=0.006)


def test_too_few_beats_give_no_grid():
    assert events.fit_grid(np.array([1.0, 1.5]), 0.0, 5.0) is None


# --------------------------------------------------------------------------- voice


def words(*spans, score=0.8):
    return [{"start": a, "end": b, "score": score} for a, b in spans]


def activity(spans, seconds, hop=0.02):
    v = np.full(int(seconds / hop), -80.0)
    for a, b in spans:
        v[int(round(a / hop)) : int(round(b / hop))] = -15.0
    return v


def test_lines_break_at_rests_and_hold_the_last_vowel():
    act = activity([(1.0, 2.0), (3.0, 5.4)], 10.0)
    ls = events.voice_lines(words((1.0, 1.4), (1.5, 2.0), (3.0, 3.3), (3.4, 4.0)), act, 0.02)
    assert [(x.start, x.n_words) for x in ls] == [(1.0, 2), (3.0, 2)]
    assert ls[1].end == pytest.approx(5.4, abs=0.05)  # the last word is held past its timestamp
    assert all(x.source == "lyrics" for x in ls)


def test_lyric_lines_stay_apart_even_when_sung_without_a_rest():
    ws = [dict(w, line=i // 2) for i, w in enumerate(words((1, 1.5), (1.5, 2), (2, 2.5), (2.5, 3)))]
    ls = events.voice_lines(ws, activity([(1.0, 3.0)], 5.0), 0.02)
    assert [(x.start, x.end) for x in ls] == [(1.0, 2.0), (2.0, 3.0)]
    v = events.Voice(ls, [(w["start"], w["end"]) for w in ws])
    assert v.cut_at(2.0)["lost_s"] == 0.0  # between two lines, though the singing never stops


def test_singing_without_words_is_kept_as_an_uncertain_line():
    ls = events.voice_lines(words((1.0, 2.0)), activity([(1.0, 2.0), (6.0, 8.0)], 10.0), 0.02)
    assert [x.source for x in ls] == ["lyrics", "activity"]
    assert ls[1].confidence < ls[0].confidence


def test_a_word_with_no_sound_in_the_vocal_stem_is_doubted():
    ls = events.voice_lines(words((1.0, 2.0), (6.0, 7.0)), activity([(1.0, 2.0)], 10.0), 0.02)
    assert ls[0].confidence > 0.5 and ls[1].confidence < 0.3


def test_no_lyrics_and_no_stem_means_unknown_not_silent():
    assert events.voice_lines(None, None, 0.02) is None
    v = events.Voice(None, [])
    assert v.known is False and v.cut_at(3.0) is None


def test_cut_at_separates_a_chopped_word_from_a_rest_and_a_line_break():
    act = activity([(1.0, 2.0), (2.6, 3.4), (6.0, 7.0)], 10.0)
    ws = words((1.0, 1.4), (1.5, 2.0), (2.6, 3.0), (3.0, 3.4), (6.0, 7.0))
    v = events.Voice(events.voice_lines(ws, act, 0.02), [(w["start"], w["end"]) for w in ws])
    chopped = v.cut_at(1.7)
    assert chopped["in_word"] and chopped["lost_s"] == pytest.approx(0.3, abs=0.06)
    assert not v.cut_at(4.5)["in_word"] and v.cut_at(4.5)["lost_s"] == 0.0
    # exactly on a word's onset: nothing of it has been heard yet, so nothing is chopped
    assert not v.cut_at(6.0)["in_word"]


def test_pickup_is_the_line_that_starts_just_before_the_downbeat():
    ws = words((7.5, 7.9), (8.0, 9.0), (12.0, 13.0))
    act = activity([(7.5, 9.0), (12.0, 13.0)], 20.0)
    v = events.Voice(events.voice_lines(ws, act, 0.02), [(w["start"], w["end"]) for w in ws])
    assert v.pickup(8.0, 2.0).start == 7.5
    assert v.pickup(12.0, 2.0) is None  # the line starts on the downbeat: no pickup
    assert v.pickup(9.5, 2.0) is None  # the line before is over, not a pickup into this bar


# --------------------------------------------------------------------------- harmony


def chord(*pcs):
    c = np.full(12, 0.05)
    for p in pcs:
        c[p] = 1.0
    return c


def test_local_harmony_prefers_shared_chords_and_knows_when_it_cannot_tell():
    c_major, a_minor, f_sharp = chord(0, 4, 7), chord(9, 0, 4), chord(6, 10, 1)
    same, conf = events.harmony([c_major] * 4, [c_major] * 4)
    rel, _ = events.harmony([c_major] * 4, [a_minor] * 4)
    clash, _ = events.harmony([c_major] * 4, [f_sharp] * 4)
    assert same > rel > clash and conf > 0.5
    flat = np.ones(12)
    mid, conf = events.harmony([flat] * 4, [c_major] * 4)
    assert conf < 0.1 and mid == pytest.approx(0.5, abs=0.1)  # drums: no evidence either way
    assert events.harmony([], []) == (0.5, 0.0)


def test_harmony_sees_chords_out_of_phase():
    c, g = chord(0, 4, 7), chord(1, 5, 8)
    inphase, _ = events.harmony([c, c, g, g], [c, c, g, g])
    out, _ = events.harmony([c, c, g, g], [g, g, c, c])
    assert inphase > out + 0.3


# --------------------------------------------------------------------------- inventory


def test_inventory_round_trips_and_is_stale_when_its_inputs_change(tmp_path):
    beats = [0.5 + 0.5 * i for i in range(64)]
    mono = hits(beats, 34.0)
    raw = events.measure(
        np.stack([mono, mono]),
        beats=beats,
        downbeats=beats[::4],
        lyrics=words((8.1, 8.5)),
        vocals=None,
        instrumental=None,
    )
    ev = events.TrackEvents.from_dict("T", raw)
    assert len(ev.kick) == 64 and ev.kick[8] > 0.5
    assert ev.status["harmony"] == "inferred"  # from the full mix: no instrumental stem
    assert ev.status["voice"] == "inferred"
    key = {"beats": {"version": "1"}}
    path = events.save(tmp_path, "T", raw, key)
    assert events.load(tmp_path, "T", key).kick == ev.kick
    assert events.load(tmp_path, "T", {"beats": {"version": "2"}}) is None
    path.write_text("{}")
    assert events.load(tmp_path, "T", key) is None


def test_bass_return_needs_a_real_low_end_hit():
    beats = [0.5 * i for i in range(1, 65)]
    quiet, loud = beats[:32], beats[32:]
    x = hits(loud, 34.0) + hits(quiet, 34.0, freq=900.0, level=0.3)
    ev = events.TrackEvents.from_dict(
        "T", events.measure(np.stack([x, x]), beats, beats[::4], None, None, None)
    )
    assert ev.low_state(8, 16) < 0.2 < 0.8 < ev.low_state(40, 48)


def test_a_first_measurement_holds_the_same_plain_values_as_a_reloaded_one():
    """A numpy number in a fresh inventory made a plan that couldn't be saved."""
    beats = [0.5 + 0.5 * i for i in range(64)]
    mono = hits(beats, 34.0)
    t = np.arange(mono.size) / events.SR
    voice = 0.3 * np.sin(2 * np.pi * 300 * t) * (((t > 8.1) & (t < 11)) | ((t > 15) & (t < 18)))
    words_ = [
        {"word": "x", "start": np.float64(x), "end": np.float64(x + 0.4), "score": np.float64(0.8)}
        for x in (8.1, 8.7, 9.4)
    ]
    raw = events.measure(
        np.stack([mono, mono]), beats, beats[::4], words_, np.stack([voice, voice]), None
    )

    def leaves(x):
        for y in x.values() if isinstance(x, dict) else x if isinstance(x, list) else ():
            yield from leaves(y)
        if not isinstance(x, dict | list):
            yield x

    assert raw["lines"][-1]["source"] == "activity"  # an ad-lib that no lyric covers
    assert {type(x) for x in leaves(raw)} <= {int, float, str, bool, type(None)}
