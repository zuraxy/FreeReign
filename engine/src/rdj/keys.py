"""Musical key from a 12-bin chroma profile, plus Camelot codes (ENG-004). numpy only.

Template matching: the Pearson correlation of the track's mean chroma with the Krumhansl-Kessler
major and minor key profiles, rotated to all 12 tonics. `confidence` is the gap between the best
and second-best correlation (0 = a toss-up). Relative major/minor pairs (8B / 8A) share most of
their notes, so they are the usual near-miss and are also neighbors on the Camelot wheel.
"""

from __future__ import annotations

from typing import Any

import numpy as np

NOTES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")

# Krumhansl & Kessler (1982) probe-tone profiles, tonic first.
KK_MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
KK_MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
PROFILES = {"major": KK_MAJOR, "minor": KK_MINOR}
PROFILE_NAME = "krumhansl-kessler"


def camelot(tonic: int, mode: str) -> str:
    """Camelot wheel code: C major = 8B, A minor = 8A; a fifth up adds 1 (mod 12)."""
    major_tonic = tonic if mode == "major" else (tonic + 3) % 12
    number = (7 * major_tonic + 7) % 12 + 1
    return f"{number}{'B' if mode == 'major' else 'A'}"


def _corr(a: np.ndarray, b: np.ndarray) -> float:
    a = a - a.mean()
    b = b - b.mean()
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    return float(a @ b) / denom if denom > 1e-12 else 0.0


def key_from_chroma(chroma: np.ndarray) -> dict[str, Any]:
    c = np.asarray(chroma, dtype=float).reshape(12)
    scored = []
    for mode, profile in PROFILES.items():
        for tonic in range(12):
            scored.append((_corr(c, np.roll(profile, tonic)), tonic, mode))
    # Stable order on ties: C major first, then by tonic.
    scored.sort(key=lambda s: -s[0])
    best, second = scored[0], scored[1]
    r, tonic, mode = best
    return {
        "key": f"{NOTES[tonic]} {mode}",
        "tonic": NOTES[tonic],
        "mode": mode,
        "camelot": camelot(tonic, mode),
        "score": round(r, 4),
        "confidence": round(min(max(r - second[0], 0.0), 1.0), 4),
        "top": [
            {"key": f"{NOTES[t]} {m}", "camelot": camelot(t, m), "score": round(s, 4)}
            for s, t, m in scored[:3]
        ],
    }
