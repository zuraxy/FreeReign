"""Style analyzer (ENG-004b): the EffNet input, and the result shape with fake ONNX sessions.
No model files needed."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("librosa")

from rdj.analyzers import style  # noqa: E402


def test_mel_patches_have_the_effnet_shape_and_scale():
    x = (
        0.1 * np.sin(2 * np.pi * 440 * np.arange(10 * style.SAMPLE_RATE) / style.SAMPLE_RATE)
    ).astype(np.float32)
    p = style.mel_patches(x)
    frames = 10 * style.SAMPLE_RATE // style.HOP + 1
    assert p.shape == ((frames - style.PATCH) // style.PATCH_HOP + 1, style.PATCH, style.N_MELS)
    assert p.dtype == np.float32 and p.min() >= 0.0  # log10(1 + 10000 x) of a power ≥ 0


def test_a_short_clip_still_gives_one_patch():
    p = style.mel_patches(np.zeros(style.SAMPLE_RATE, np.float32))
    assert p.shape == (1, style.PATCH, style.N_MELS)


class _Out:
    def __init__(self, name):
        self.name = name


class FakeEffnet:
    def get_inputs(self):
        return [_Out("melspectrogram")]

    def run(self, _, feeds):
        n = len(next(iter(feeds.values())))
        acts = np.zeros((n, 3), np.float32)
        acts[:, 1] = 0.9
        return [acts, np.ones((n, style.EMBED_DIM), np.float32)]


class FakeHead:
    def get_inputs(self):
        return [_Out("embeddings")]

    def run(self, _, feeds):
        n = len(next(iter(feeds.values())))
        return [np.tile([0.25, 0.75], (n, 1)).astype(np.float32)]


def test_run_averages_patches_into_genre_styles_moods_and_an_embedding(monkeypatch, tmp_path):
    a = style.StyleAnalyzer(directory=str(tmp_path))
    a._effnet = FakeEffnet()
    a._styles = ["Pop---K-pop", "Electronic---House", "Hip Hop---Trap"]
    a._heads = {name: (FakeHead(), 1) for name in style.HEADS}
    monkeypatch.setattr(
        style.audio, "load", lambda *_a, **_k: (np.zeros((1, 5 * style.SAMPLE_RATE), np.float32), 0)
    )

    class Ctx:
        source_path = "x.mp3"

    out = a.run(Ctx())
    assert out["genre"] == "Electronic"
    assert out["styles_top"][0] == {"style": "Electronic---House", "p": pytest.approx(0.9)}
    assert set(out["moods"]) == set(style.HEADS) and out["moods"]["party"] == 0.75
    assert len(out["embedding"]) == style.EMBED_DIM


def test_missing_model_files_block_with_a_clear_reason(tmp_path):
    a = style.StyleAnalyzer(directory=str(tmp_path))
    reason = a.blocked_reason(None)
    assert reason and "model files missing" in reason and style.EFFNET in reason
