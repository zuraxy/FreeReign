"""Key estimation from a chroma profile, and Camelot codes (ENG-004)."""

from __future__ import annotations

import numpy as np
import pytest

from rdj import keys


def _chord_chroma(*pitch_classes: int) -> np.ndarray:
    c = np.full(12, 0.05)
    c[list(pitch_classes)] = 1.0
    return c


@pytest.mark.parametrize(
    ("tonic", "mode", "code"),
    [
        (0, "major", "8B"),  # C
        (7, "major", "9B"),  # G
        (5, "major", "7B"),  # F
        (11, "major", "1B"),  # B
        (9, "minor", "8A"),  # A minor
        (4, "minor", "9A"),  # E minor
        (0, "minor", "5A"),  # C minor
    ],
)
def test_camelot(tonic, mode, code):
    assert keys.camelot(tonic, mode) == code


def test_major_scale_with_a_strong_tonic_triad_is_c_major():
    c = _chord_chroma(0, 2, 4, 5, 7, 9, 11) * 0.4
    c[[0, 4, 7]] = 1.0
    est = keys.key_from_chroma(c)
    assert (est["tonic"], est["mode"]) == ("C", "major")
    assert est["camelot"] == "8B"
    assert est["key"] == "C major"
    assert 0.0 < est["confidence"] <= 1.0
    assert len(est["top"]) == 3 and est["top"][0]["key"] == "C major"


def test_minor_triad_emphasis_gives_a_minor():
    c = _chord_chroma(9, 11, 0, 2, 4, 5, 7) * 0.4
    c[[9, 0, 4]] = 1.0
    est = keys.key_from_chroma(c)
    assert est["key"] == "A minor"
    assert est["camelot"] == "8A"


def test_flat_chroma_has_no_confidence():
    est = keys.key_from_chroma(np.ones(12))
    assert est["confidence"] == 0.0
