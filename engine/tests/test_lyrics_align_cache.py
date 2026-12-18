"""The lyrics pass keeps a bounded number of alignment models on the GPU (ENG-019).

E4 crashed every 24-75 tracks: each newly detected language loaded another wav2vec2 model
(some ~1.2 GB) and none were released until the pass ended, so an 8 GB card filled up.
"""

from __future__ import annotations

import sys
import types

from rdj.analyzers import lyrics
from rdj.analyzers.lyrics import LyricsAnalyzer


def _fake_whisperx(monkeypatch, unsupported=("la",)):
    attempts: list[str] = []

    def load_align_model(language_code, device):
        attempts.append(language_code)
        if language_code in unsupported:
            raise ValueError(f"no default align-model for language: {language_code}")
        return (f"model-{language_code}", {"language": language_code})

    monkeypatch.setitem(
        sys.modules, "whisperx", types.SimpleNamespace(load_align_model=load_align_model)
    )
    released: list[int] = []
    monkeypatch.setattr(lyrics, "_release_gpu", lambda: released.append(1))
    return attempts, released


def test_align_cache_holds_at_most_two_models(monkeypatch):
    attempts, released = _fake_whisperx(monkeypatch)
    a = LyricsAnalyzer()
    for lang in ["en", "es", "en", "ko", "en", "ko"]:
        model, meta = a._align_model(lang)
        assert model == f"model-{lang}"
        assert meta["language"] == lang
    assert attempts == ["en", "es", "ko"]  # cache hits don't reload
    assert set(a._align_cache) == {"en", "ko"}  # es was least recently used
    assert released == [1]  # GPU memory released once, when es was dropped


def test_evicted_language_reloads_when_it_comes_back(monkeypatch):
    attempts, _ = _fake_whisperx(monkeypatch)
    a = LyricsAnalyzer()
    for lang in ["en", "es", "ko", "en"]:  # loading ko drops en (least recently used)
        a._align_model(lang)
    assert attempts == ["en", "es", "ko", "en"]
    assert set(a._align_cache) == {"ko", "en"}


def test_language_without_model_is_remembered_and_not_counted(monkeypatch):
    attempts, released = _fake_whisperx(monkeypatch)
    a = LyricsAnalyzer()
    assert a._align_model("la") is None
    assert a._align_model("la") is None
    a._align_model("en")
    a._align_model("es")
    assert attempts == ["la", "en", "es"]  # "la" tried once only
    assert set(a._align_cache) == {"en", "es"}  # the missing model takes no slot
    assert released == []


def test_each_track_releases_gpu_memory(monkeypatch):
    # Torch keeps freed blocks reserved; across tracks that left too little room for Whisper.
    released: list[int] = []
    monkeypatch.setattr(lyrics, "_release_gpu", lambda: released.append(1))
    monkeypatch.setattr(LyricsAnalyzer, "_run", lambda self, ctx: {"language": "en"})
    a = LyricsAnalyzer()
    assert a.run(ctx=None) == {"language": "en"}
    assert a.run(ctx=None) == {"language": "en"}
    assert released == [1, 1]


def test_a_failing_track_still_releases_gpu_memory(monkeypatch):
    released: list[int] = []
    monkeypatch.setattr(lyrics, "_release_gpu", lambda: released.append(1))

    def boom(self, ctx):
        raise RuntimeError("CUDA failed with error out of memory")

    monkeypatch.setattr(LyricsAnalyzer, "_run", boom)
    a = LyricsAnalyzer()
    try:
        a.run(ctx=None)
    except RuntimeError:
        pass
    else:
        raise AssertionError("the error must reach the runner")
    assert released == [1]


def test_teardown_clears_everything(monkeypatch):
    _fake_whisperx(monkeypatch)
    monkeypatch.setattr("rdj.analyzers.stems._free_gpu", lambda: None)
    a = LyricsAnalyzer()
    a._align_model("en")
    a._align_model("la")
    a.teardown()
    assert a._align_cache == {}
    assert a._no_align_model == set()
