"""Manual lyrics corrections in `overrides.json` (D10), for ENG-020/021.

`lyrics_language` replaces auto-detection for one track; `instrumental: true` stores "no lyrics"
instead of letting Whisper invent text. Tracks without overrides keep their current stamp, so
correcting a few tracks never re-runs the rest.
"""

from __future__ import annotations

import json
import sys
import types

import numpy as np
import pytest

from rdj.analyzers import lyrics
from rdj.analyzers.base import TrackContext
from rdj.analyzers.lyrics import LyricsAnalyzer
from rdj.store import Library, Stamp


@pytest.fixture
def ctx(tmp_path, monkeypatch) -> TrackContext:
    monkeypatch.setattr(
        LyricsAnalyzer, "model_fingerprint", property(lambda self: "whisperx==test:large-v3")
    )
    lib = Library(tmp_path / "library")
    record = {"track_id": "t1", "primary_source": {"path": "t1.mp3", "sha256": "h1"}}
    lib.save_track(record)
    lib.save_analysis(
        "t1",
        "stems",
        Stamp("stems", "1", "demucs==4.1.0:htdemucs_ft", "h1", {}),
        {"artifacts": {"vocals": "stems/vocals.opus"}},
    )
    vocals = lib.track_dir("t1") / "stems" / "vocals.opus"
    vocals.parent.mkdir(parents=True, exist_ok=True)
    vocals.write_bytes(b"")
    return TrackContext(record, lib, tmp_path / "songs")


def _override(ctx: TrackContext, **values) -> None:
    (ctx.track_dir / "overrides.json").write_text(json.dumps(values), encoding="utf-8")


class FakeASR:
    def __init__(self, detected="nn"):
        self.detected = detected
        self.languages: list[str | None] = []

    def transcribe(self, samples, batch_size=None, language=None):
        self.languages.append(language)
        return {
            "language": language or self.detected,
            "segments": [{"start": 0.0, "end": 1.0, "text": "hello", "words": []}],
        }


def _ready(a: LyricsAnalyzer, monkeypatch, asr: FakeASR) -> None:
    a._asr = asr
    monkeypatch.setitem(sys.modules, "whisperx", types.SimpleNamespace(align=None))
    monkeypatch.setattr(
        lyrics.audio, "load", lambda *args, **kw: (np.zeros((1, 16_000), dtype=np.float32), 16_000)
    )
    monkeypatch.setattr(LyricsAnalyzer, "_align_model", lambda self, language: None)


def test_stamp_without_overrides_is_unchanged(ctx):
    stamp = LyricsAnalyzer().stamp(ctx)
    assert stamp.params == {
        "batch_size": 8,
        "language": None,
        "vocals_from": "demucs==4.1.0:htdemucs_ft@v1",
    }


def test_language_override_is_stamped_and_makes_the_result_stale(ctx):
    before = LyricsAnalyzer().stamp(ctx)
    _override(ctx, lyrics_language="en")
    after = LyricsAnalyzer().stamp(ctx)
    assert after.params["language"] == "en"
    assert after != before


def test_override_beats_the_cli_language(ctx):
    _override(ctx, lyrics_language="tl")
    assert LyricsAnalyzer(language="en").stamp(ctx).params["language"] == "tl"


def test_run_transcribes_in_the_override_language(ctx, monkeypatch):
    _override(ctx, lyrics_language="en")
    a, asr = LyricsAnalyzer(), FakeASR()
    _ready(a, monkeypatch, asr)
    result = a._run(ctx)
    assert asr.languages == ["en"]
    assert result["language"] == "en"
    assert result["language_from"] == "override"


def test_run_without_override_still_auto_detects(ctx, monkeypatch):
    a, asr = LyricsAnalyzer(), FakeASR(detected="es")
    _ready(a, monkeypatch, asr)
    result = a._run(ctx)
    assert asr.languages == [None]
    assert result["language"] == "es"
    assert "language_from" not in result  # output for untouched tracks is unchanged


def test_instrumental_override_stores_no_lyrics_without_running_whisper(ctx, monkeypatch):
    _override(ctx, instrumental=True)
    assert LyricsAnalyzer().stamp(ctx).params["instrumental"] is True
    a, asr = LyricsAnalyzer(), FakeASR()
    _ready(a, monkeypatch, asr)
    result = a._run(ctx)
    assert asr.languages == []  # Whisper never ran
    assert result["segments"] == []
    assert result["word_count"] == 0
    assert result["instrumental"] is True
