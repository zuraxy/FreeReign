"""Analyzer registry. Heavy analyzers import torch lazily so light commands work without it."""

from __future__ import annotations

from rdj.analyzers.base import Analyzer

# Passes run in this order; a later analyzer may read an earlier one's result.
TIERS = {
    "heavy": ["stems", "lyrics"],
    # ENG-004. `key` and `energy` use stems when a track has them, so run after the heavy tier.
    "light": ["beats", "key", "energy", "structure"],
    # ENG-004b: style, mood and a style embedding (Discogs-EffNet, ONNX on the CPU).
    "style": ["style"],
}

# The package each analyzer needs, to tell "not installed" from "not done" (`rdj status`).
REQUIRES = {
    "stems": "demucs",
    "lyrics": "whisperx",
    "beats": "beat_this",
    "key": "librosa",
    "energy": "pyloudnorm",
    "structure": "librosa",
    "style": "onnxruntime",
}


def build(name: str, **options) -> Analyzer:
    if name == "stems":
        from rdj.analyzers.stems import StemsAnalyzer

        return StemsAnalyzer(**options)
    if name == "lyrics":
        from rdj.analyzers.lyrics import LyricsAnalyzer

        return LyricsAnalyzer(**options)
    if name == "beats":
        from rdj.analyzers.beats import BeatsAnalyzer

        return BeatsAnalyzer(**options)
    if name == "key":
        from rdj.analyzers.key import KeyAnalyzer

        return KeyAnalyzer(**options)
    if name == "energy":
        from rdj.analyzers.energy import EnergyAnalyzer

        return EnergyAnalyzer(**options)
    if name == "structure":
        from rdj.analyzers.structure import StructureAnalyzer

        return StructureAnalyzer(**options)
    if name == "style":
        from rdj.analyzers.style import StyleAnalyzer

        return StyleAnalyzer(**options)
    raise ValueError(f"unknown analyzer: {name}")
