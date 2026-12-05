"""Official lyrics in the lyrics pass (Decisions Q7 (b), ENG-023).

When `library/_lyrics_ref/lrclib/<id>.json` holds a reference that fits the recording, the lyrics
pass keeps the official words and times them with WhisperX alignment. Whisper's own words stay
when there's no reference, the reference looks like another version, or its alignment is clearly
worse. A reference enters the stamp only when present, so tracks without one keep their results.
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

HEARD = [f"w{i}" for i in range(40)]  # what Whisper transcribed
# The official text: the same words in 4 lines, one word different, plus a line Whisper missed.
REF_LINES = [
    " ".join(HEARD[0:10]),
    " ".join(HEARD[10:20]).replace("w15", "wfifteen"),
    "missed line one two three four five six",
    " ".join(HEARD[20:30]),
    " ".join(HEARD[30:40]),
]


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


def _reference(ctx, lines=REF_LINES, found=True, rid=42):
    path = ctx.library.reference_lyrics_path(ctx.track_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {"found": found, "source": "lrclib"}
    if found:
        data.update({"id": rid, "duration": 60.0, "plainLyrics": "[Verse]\n" + "\n".join(lines)})
    path.write_text(json.dumps(data), encoding="utf-8")


def _override(ctx, **values):
    (ctx.track_dir / "overrides.json").write_text(json.dumps(values), encoding="utf-8")


class FakeASR:
    def __init__(self, words=HEARD):
        self.words = words

    def transcribe(self, samples, batch_size=None, language=None):
        half = len(self.words) // 2
        return {
            "language": language or "en",
            "segments": [
                {"start": 0.0, "end": 20.0, "text": " ".join(self.words[:half])},
                {"start": 30.0, "end": 50.0, "text": " ".join(self.words[half:])},
            ],
        }


def fake_align(scores):
    """whisperx.align stand-in: spreads each segment's words evenly over its window. The n-th
    call scores every word `scores[n]` (call 0 = Whisper's segments, call 1 = the reference)."""
    calls: list[int] = []

    def align(segments, model, metadata, samples, device, return_char_alignments=False):
        score = scores[min(len(calls), len(scores) - 1)]
        calls.append(len(segments))
        out = []
        for seg in segments:
            words = seg["text"].split()
            step = (seg["end"] - seg["start"]) / max(1, len(words))
            out.append(
                {
                    "start": seg["start"],
                    "end": seg["end"],
                    "text": seg["text"],
                    "words": [
                        {
                            "word": w,
                            "start": seg["start"] + k * step,
                            "end": seg["start"] + (k + 1) * step,
                            "score": score,
                        }
                        for k, w in enumerate(words)
                    ],
                }
            )
        return {"segments": out}

    return align


def _ready(a, monkeypatch, asr=None, scores=(0.7, 0.7)):
    a._asr = asr or FakeASR()
    monkeypatch.setitem(sys.modules, "whisperx", types.SimpleNamespace(align=fake_align(scores)))
    monkeypatch.setattr(
        lyrics.audio, "load", lambda *args, **kw: (np.zeros((1, 16_000 * 60), np.float32), 16_000)
    )
    monkeypatch.setattr(LyricsAnalyzer, "_align_model", lambda self, language: ("model", {}))


# --------------------------------------------------------------------------- stamp


def test_reference_enters_the_stamp_only_when_present(ctx):
    plain = LyricsAnalyzer().stamp(ctx)
    assert "reference" not in plain.params
    _reference(ctx)
    with_ref = LyricsAnalyzer().stamp(ctx)
    assert with_ref.params["reference"].startswith("lrclib:42:")
    _reference(ctx, lines=REF_LINES[:-1])
    assert LyricsAnalyzer().stamp(ctx).params["reference"] != with_ref.params["reference"]


def test_a_cached_miss_is_not_a_reference(ctx):
    _reference(ctx, found=False)
    assert "reference" not in LyricsAnalyzer().stamp(ctx).params


def test_override_can_switch_the_reference_off(ctx):
    _reference(ctx)
    _override(ctx, lyrics_reference=False)
    assert "reference" not in LyricsAnalyzer().stamp(ctx).params


def test_instrumental_tracks_ignore_references(ctx):
    _reference(ctx)
    _override(ctx, instrumental=True)
    assert "reference" not in LyricsAnalyzer().stamp(ctx).params


# --------------------------------------------------------------------------- run


def test_run_without_reference_is_unchanged(ctx, monkeypatch):
    a = LyricsAnalyzer()
    _ready(a, monkeypatch)
    out = a._run(ctx)
    assert "text_source" not in out and "reference" not in out
    assert out["word_count"] == 40


def test_run_uses_the_official_text_when_it_fits(ctx, monkeypatch):
    _reference(ctx)
    a = LyricsAnalyzer()
    _ready(a, monkeypatch)
    out = a._run(ctx)
    assert out["text_source"] == "reference"
    assert [s["text"] for s in out["segments"]] == REF_LINES
    assert out["word_count"] == 48 and out["timed_word_count"] == 48
    assert out["reference"]["id"] == 42 and out["reference"]["source"] == "lrclib"
    assert out["reference"]["insertion_rate"] == 0.0
    # Whisper's own words are kept alongside, for comparison and for Q6.
    assert sum(len(s["words"]) for s in out["whisper_segments"]) == 40
    # Lines are aligned inside the window Whisper's matching words came from.
    assert out["segments"][0]["start"] <= 0.5 and out["segments"][-1]["end"] >= 49.5


def test_run_keeps_whisper_when_the_reference_is_another_version(ctx, monkeypatch):
    heard = HEARD + [f"x{i}" for i in range(15)]  # an extra verse the reference doesn't have
    _reference(ctx)
    a = LyricsAnalyzer()
    _ready(a, monkeypatch, asr=FakeASR(heard))
    out = a._run(ctx)
    assert out["text_source"] == "whisper"
    assert "version" in out["reference_rejected"]
    assert out["word_count"] == len(heard)
    assert "whisper_segments" not in out


def test_run_keeps_whisper_when_the_official_text_aligns_badly(ctx, monkeypatch):
    # Whisper's words align at 0.7 but the official lines only at 0.3: the text likely doesn't
    # match what is sung, so Whisper's words are kept.
    _reference(ctx)
    a = LyricsAnalyzer()
    _ready(a, monkeypatch, scores=(0.7, 0.3))
    out = a._run(ctx)
    assert out["text_source"] == "whisper"
    assert "score" in out["reference_rejected"]
    assert out["word_count"] == 40
    assert out["reference"]["mean_score"] == 0.3


def test_run_accepts_official_text_that_aligns_somewhat_worse(ctx, monkeypatch):
    # Official text includes lines Whisper skipped (harder audio), so it naturally scores a bit
    # lower. A 0.15 drop was the typical near miss in E11, and listening found those songs fit
    # (ENG-024), so it is accepted.
    _reference(ctx)
    a = LyricsAnalyzer()
    _ready(a, monkeypatch, scores=(0.7, 0.55))
    out = a._run(ctx)
    assert out["text_source"] == "reference"
    assert "reference_rejected" not in out
