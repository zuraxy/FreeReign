"""Analyzer registry. Heavy analyzers import torch lazily so light commands work without it."""

from __future__ import annotations

from rdj.analyzers.base import Analyzer

TIERS = {"heavy": ["stems", "lyrics"]}


def build(name: str, **options) -> Analyzer:
    if name == "stems":
        from rdj.analyzers.stems import StemsAnalyzer

        return StemsAnalyzer(**options)
    if name == "lyrics":
        from rdj.analyzers.lyrics import LyricsAnalyzer

        return LyricsAnalyzer(**options)
    raise ValueError(f"unknown analyzer: {name}")
