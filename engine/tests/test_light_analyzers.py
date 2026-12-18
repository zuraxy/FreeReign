"""Light-tier analyzers (ENG-004) on synthetic audio. The beat model is replaced by a fake, so no
checkpoint download or GPU is needed; key/energy/structure run their real code."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from rdj import audio
from rdj.analyzers.base import TrackContext
from rdj.cli import build_parser
from rdj.ingest import ingest, select_tracks
from rdj.store import Library, Stamp

SR = 22_050
BAR_S = 2.0  # 120 BPM, 4/4

NOTE_HZ = {"C": 261.63, "E": 329.63, "G": 392.00, "F": 349.23, "A": 440.0, "B": 493.88}
NOTE_HZ |= {"D": 293.66, "F#": 369.99, "A#": 466.16, "C#": 277.18}


def _tone(freqs: list[float], seconds: float, amp: float = 0.2) -> np.ndarray:
    t = np.arange(int(seconds * SR)) / SR
    out = np.zeros_like(t)
    for f in freqs:
        for k, w in ((1, 1.0), (2, 0.4), (3, 0.2)):  # a few partials, like a real instrument
            out += w * np.sin(2 * np.pi * f * k * t)
    return (amp * out / (len(freqs) * 1.6)).astype(np.float32)


def _chords(names: list[list[str]], bar_s: float = BAR_S) -> np.ndarray:
    return np.concatenate([_tone([NOTE_HZ[n] for n in chord], bar_s) for chord in names])


C_MAJOR_CADENCE = [["C", "E", "G"], ["F", "A", "C"], ["G", "B", "D"], ["C", "E", "G"]] * 4


def _ctx(tmp_path: Path, mix: np.ndarray, sha: str = "sha-t1") -> TrackContext:
    songs = tmp_path / "songs"
    songs.mkdir(parents=True, exist_ok=True)
    sf.write(str(songs / "t1.wav"), mix, SR)
    record = {
        "track_id": "T1",
        "title": "Synthetic",
        "artists": "Test",
        "available": True,
        "primary_source": {"path": "t1.wav", "sha256": sha},
    }
    lib = Library(tmp_path / "library")
    lib.save_track(record)
    return TrackContext(record, lib, songs)


def _save_beats(ctx: TrackContext, n_bars: int) -> None:
    beats = np.arange(n_bars * 4) * BAR_S / 4
    result = {"beats": beats.tolist(), "downbeats": beats[::4].tolist(), "bpm": 120.0}
    stamp = Stamp("beats", "1", "beat_this==test:final0:minimal", ctx.source_hash, {})
    ctx.library.save_analysis(ctx.track_id, "beats", stamp, result)


def _save_stems(ctx: TrackContext, vocals: np.ndarray, instrumental: np.ndarray) -> None:
    arts = {}
    for name, data in (("vocals", vocals), ("instrumental", instrumental)):
        rel = f"stems/{name}.opus"
        audio.write_opus(ctx.track_dir / rel, data[None, :], SR)
        arts[name] = rel
    stamp = Stamp("stems", "1", "demucs==test:htdemucs_ft", ctx.source_hash, {"stems": 2})
    ctx.library.save_analysis(ctx.track_id, "stems", stamp, {"artifacts": arts})


# --------------------------------------------------------------------------- beats


def test_beats_summarizes_the_model_output(tmp_path):
    from rdj.analyzers.beats import BeatsAnalyzer

    ctx = _ctx(tmp_path, _chords(C_MAJOR_CADENCE[:4]))
    grid = 0.25 + np.arange(16) * 0.5
    analyzer = BeatsAnalyzer()
    analyzer._model = lambda signal, sr: (grid, grid[::4])  # stands in for beat_this
    res = analyzer.run(ctx)
    assert res["bpm"] == pytest.approx(120.0)
    assert res["beats_per_bar"] == 4 and res["meter_consistency"] == 1.0
    assert res["n_beats"] == 16 and res["n_bars"] == 4
    assert res["first_downbeat_s"] == 0.25
    assert res["duration_s"] == pytest.approx(8.0, abs=0.01)


def test_dependents_wait_for_beats_and_follow_them(tmp_path):
    pytest.importorskip("librosa")
    pytest.importorskip("pyloudnorm")
    from rdj.analyzers.energy import EnergyAnalyzer
    from rdj.analyzers.structure import StructureAnalyzer

    ctx = _ctx(tmp_path, _chords(C_MAJOR_CADENCE[:4]))
    for analyzer in (EnergyAnalyzer(), StructureAnalyzer()):
        assert analyzer.blocked_reason(ctx)
        assert analyzer.stamp(ctx) is None
    _save_beats(ctx, 4)
    for analyzer in (EnergyAnalyzer(), StructureAnalyzer()):
        assert analyzer.blocked_reason(ctx) is None
        assert analyzer.stamp(ctx).params["beats_from"] == "beat_this==test:final0:minimal@v1"


# --------------------------------------------------------------------------- key


def test_key_uses_the_instrumental_stem_when_there_is_one(tmp_path):
    pytest.importorskip("librosa")
    from rdj.analyzers.key import KeyAnalyzer

    other_key = [["F#", "A#", "C#"]] * 16  # the mix says F# major; the stem says C major
    ctx = _ctx(tmp_path, _chords(other_key))
    analyzer = KeyAnalyzer()
    assert analyzer.stamp(ctx).params == {"input": "mix"}
    assert analyzer.run(ctx)["tonic"] == "F#"

    cadence = _chords(C_MAJOR_CADENCE)
    _save_stems(ctx, vocals=np.zeros_like(cadence), instrumental=cadence)
    assert analyzer.stamp(ctx).params == {
        "input": "instrumental",
        "stems_from": "demucs==test:htdemucs_ft@v1",
    }
    res = analyzer.run(ctx)
    assert (res["key"], res["camelot"], res["input"]) == ("C major", "8B", "instrumental")
    assert res["confidence"] > 0
    assert len(res["chroma"]) == 12


# --------------------------------------------------------------------------- energy


def test_energy_levels_per_bar_and_loudness(tmp_path):
    pytest.importorskip("pyloudnorm")
    from rdj.analyzers.energy import EnergyAnalyzer

    quiet = _chords(C_MAJOR_CADENCE[:8]) * 0.1
    loud = _chords(C_MAJOR_CADENCE[:8])
    mix = np.concatenate([quiet, loud])
    ctx = _ctx(tmp_path, mix)
    _save_beats(ctx, 16)
    res = EnergyAnalyzer().run(ctx)
    assert len(res["bar_starts"]) == len(res["rms_db"]) == len(res["low_db"]) == 16
    assert res["rms_db"][12] - res["rms_db"][2] == pytest.approx(20.0, abs=1.0)
    assert -60 < res["lufs"] < 0
    assert res["vocals_db"] is None and res["instrumental_db"] is None

    _save_stems(ctx, vocals=np.zeros_like(mix), instrumental=mix)
    with_stems = EnergyAnalyzer()
    assert "stems_from" in with_stems.stamp(ctx).params
    res = with_stems.run(ctx)
    assert len(res["vocals_db"]) == 16
    assert max(res["vocals_db"]) < -60  # a silent vocal stem
    assert res["instrumental_db"][12] > res["instrumental_db"][2] + 15


# --------------------------------------------------------------------------- structure


def test_structure_finds_the_section_change_and_the_phrase_grid(tmp_path):
    pytest.importorskip("librosa")
    from rdj.analyzers.structure import StructureAnalyzer

    rng = np.random.default_rng(1)
    verse = _chords(C_MAJOR_CADENCE)  # 16 bars
    drop = _chords([["F#", "A#", "C#"]] * 16) + rng.normal(0, 0.05, 16 * int(BAR_S * SR))
    ctx = _ctx(tmp_path, np.concatenate([verse, drop.astype(np.float32)]))
    _save_beats(ctx, 32)
    res = StructureAnalyzer().run(ctx)
    assert res["n_bars"] == 32
    starts = [s["start_bar"] for s in res["sections"]]
    assert starts[0] == 0
    assert any(abs(b - 16) <= 1 for b in starts[1:])
    assert res["sections"][-1]["end_bar"] == 32
    assert res["phrase_offset"] == 0
    assert res["phrase_starts"] == [0, 8, 16, 24]
    assert res["phrase_starts_s"][2] == pytest.approx(32.0)


# --------------------------------------------------------------------------- selection + CLI


def test_party_selection_is_both_bar_club_lists(songs):
    ingest(songs)
    lib = Library(songs.library_root)
    # Fixture: A is on Bar_Club_Party_Candidates, B on Night Drive only (MVP but not party).
    assert [r["title"] for r in select_tracks(lib, "party")] == ["Song A"]
    assert {r["title"] for r in select_tracks(lib, "mvp")} == {"Song A", "Song B"}


def test_cli_accepts_the_light_tier_and_party_selection():
    args = build_parser().parse_args(["analyze", "--tier", "light", "--selection", "party"])
    assert (args.tier, args.selection) == ("light", "party")
    assert build_parser().parse_args(["status", "--selection", "party"]).selection == "party"
