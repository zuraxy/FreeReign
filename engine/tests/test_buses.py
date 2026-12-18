"""Stem buses (ENG-046): alignment against the source, refusal and fallback. Synthetic audio."""

from __future__ import annotations

import numpy as np
from test_events import SR, hits

from rdj import buses


def voice(seconds, freq=440.0):
    t = np.arange(int(seconds * SR)) / SR
    return (0.2 * np.sin(2 * np.pi * freq * t) * (np.sin(2 * np.pi * 0.4 * t) > 0)).astype(
        np.float32
    )


def stereo(x):
    return np.stack([x, x]).astype(np.float32)


def parts(seconds=24.0):
    inst = hits(0.37 + 0.5 * np.arange(int(seconds * 2) - 2), seconds)
    voc = voice(seconds)
    return stereo(inst + voc), stereo(voc), stereo(inst)


def test_good_stems_are_usable_and_left_where_they_are():
    full, voc, inst = parts()
    v, i, check = buses.align(full, voc, inst)
    assert check["usable"] and check["offset_samples"] == 0
    assert check["residual_db"] < -40
    np.testing.assert_array_equal(i, inst)


def test_a_constant_delay_is_removed():
    full, voc, inst = parts()
    late = lambda x: np.pad(x, ((0, 0), (700, 0)))[:, : x.shape[1]]  # noqa: E731
    v, i, check = buses.align(full, late(voc), late(inst))
    assert check["usable"] and check["offset_samples"] == 700
    assert np.max(np.abs(i[:, 1000:-1000] - inst[:, 1000:-1000])) < 1e-6


def test_a_stem_turned_down_by_its_writer_gets_its_level_back():
    full, voc, inst = parts()
    v, i, check = buses.align(full, voc, inst * 0.8)
    assert check["usable"] and check["gains"] == [1.0, 1.25]
    np.testing.assert_allclose(i, inst, atol=1e-3)


def test_a_drifting_or_wrong_stem_is_refused_with_a_reason():
    full, voc, inst = parts()
    n = inst.shape[1]
    drift = np.interp(np.arange(n) * 1.0015, np.arange(n), inst[0])
    _, _, check = buses.align(full, voc, stereo(drift))
    assert not check["usable"] and check["reason"]
    _, _, check = buses.align(full, voc, np.zeros_like(inst))
    assert not check["usable"]
    _, _, check = buses.align(full, voc[:, : n // 2], inst[:, : n // 2])
    assert not check["usable"] and "length" in check["reason"]


def test_bleed_of_the_voice_into_the_instrumental_is_measured():
    full, voc, inst = parts()
    clean = buses.align(full, voc, inst)[2]["bleed_db"]
    dirty = buses.align(full, voc * 0.5, inst + voc * 0.5)[2]["bleed_db"]
    assert dirty > clean + 10
