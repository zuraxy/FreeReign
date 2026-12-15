"""Sections and phrases (light tier, ENG-004). Needs `beats`.

Each bar (from the first downbeat) gets one feature row: mean chroma (harmony), mean MFCCs
(timbre) and log RMS (energy) of the full mix. Section boundaries are peaks of a Foote novelty
curve over those rows (`rdj.rhythm.novelty`), so a drop, a breakdown or a key change starts a
section. Phrases are an 8-bar grid whose offset is chosen to land on the most novelty, because
pop and dance music mostly changes on 8-bar phrases, often after a pickup or a short intro.

Sections carry no labels (intro, chorus, drop). The planner reads levels from `energy` per bar;
labels can come later, from a model, if the benchmark says they help.
"""

from __future__ import annotations

from importlib.metadata import version as pkg_version
from typing import Any

import numpy as np

from rdj import audio, rhythm
from rdj.analyzers.base import Analyzer, TrackContext, dependency_tag, load_dependency
from rdj.store import Stamp

SAMPLE_RATE = 22_050
HOP = 512
NOVELTY_WIDTH = 8  # bars on each side
PHRASE_BARS = 8
MIN_SECTION_BARS = 4


class StructureAnalyzer(Analyzer):
    name = "structure"
    version = "1"

    @property
    def model_fingerprint(self) -> str:
        return f"librosa=={pkg_version('librosa')}:chroma+mfcc+rms"

    def blocked_reason(self, ctx: TrackContext) -> str | None:
        return None if load_dependency(ctx, "beats") else "needs beats (run the beats pass first)"

    def stamp(self, ctx: TrackContext) -> Stamp | None:
        beats = load_dependency(ctx, "beats")
        if beats is None:
            return None
        params = {
            "beats_from": dependency_tag(beats),
            "width": NOVELTY_WIDTH,
            "phrase_bars": PHRASE_BARS,
            "min_section_bars": MIN_SECTION_BARS,
        }
        return Stamp(self.name, self.version, self.model_fingerprint, ctx.source_hash, params)

    def run(self, ctx: TrackContext) -> dict[str, Any]:
        import librosa

        beats = load_dependency(ctx, "beats")
        assert beats is not None, "blocked_reason() should have caught this"
        x, sr = audio.load(ctx.source_path, sample_rate=SAMPLE_RATE, mono=True)
        y = x[0]
        bars = rhythm.bar_bounds(np.asarray(beats["downbeats"]), y.size / sr)
        n = len(bars)
        if n == 0:
            return {"n_bars": 0, "sections": [], "phrase_offset": 0, "phrase_starts": []}

        chroma = librosa.feature.chroma_stft(y=y, sr=sr, hop_length=HOP)
        mfcc = librosa.feature.mfcc(y=y, sr=sr, hop_length=HOP, n_mfcc=13)
        rms = librosa.feature.rms(y=y, hop_length=HOP)
        frames = min(chroma.shape[1], mfcc.shape[1], rms.shape[1])
        frame_feats = np.vstack(
            [chroma[:, :frames], mfcc[:, :frames], np.log(rms[:, :frames] + 1e-6)]
        )
        times = librosa.frames_to_time(np.arange(frames), sr=sr, hop_length=HOP)
        rows = []
        for start, end in bars:
            mask = (times >= start) & (times < end)
            if not mask.any():  # a bar shorter than one frame: take the nearest frame
                mask = np.zeros(frames, dtype=bool)
                mask[min(int(np.searchsorted(times, start)), frames - 1)] = True
            rows.append(frame_feats[:, mask].mean(axis=1))
        feats = np.array(rows)

        nov = rhythm.novelty(feats, width=NOVELTY_WIDTH)
        cuts = rhythm.boundaries(nov, min_gap=MIN_SECTION_BARS)
        offset = rhythm.phrase_offset(nov, length=PHRASE_BARS)
        phrases = rhythm.phrase_starts(n, offset, length=PHRASE_BARS)
        bar_start = [round(a, 3) for a, _ in bars]
        end_s = round(bars[-1][1], 3)

        def time_of(bar: int) -> float:
            return bar_start[bar] if bar < n else end_s

        return {
            "n_bars": n,
            "sections": [
                {"start_bar": a, "end_bar": b, "start_s": time_of(a), "end_s": time_of(b)}
                for a, b in zip(cuts[:-1], cuts[1:], strict=True)
            ],
            "phrase_offset": offset,
            "phrase_starts": phrases,
            "phrase_starts_s": [time_of(b) for b in phrases],
            "novelty": [round(float(v), 4) for v in nov],
        }
