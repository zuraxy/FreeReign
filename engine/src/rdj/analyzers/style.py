"""Style, mood and a style embedding (ENG-004b): Discogs-EffNet as ONNX on the full mix.

The planner's "vibe" (rule-2): two songs with matched tempos can still not belong together (E19).
Discogs-EffNet (MTG, Alonso-Jiménez et al.) was trained to tag 400 Discogs styles; its
penultimate layer is a 1,280-number embedding where songs of a similar style sit close. Small
heads on that embedding give danceability and five moods.

Input as Essentia's `TensorflowInputMusiCNN` (which these models were trained with): mono 16 kHz,
a 512-point STFT every 256 samples, 96 mel bands (Slaney), power, `log10(1 + 10000 x)`, cut into
patches of 128 frames every 62 frames. Per track: the mean embedding over patches, the mean style
activations (top 10 kept, plus the top style's parent genre) and the mean head probabilities.

Model files (CC BY-NC-SA 4.0, personal use; downloaded from essentia.upf.edu, never committed)
live in `RDJ_MODELS_DIR` (default `~/.cache/rdj/models`)/`discogs-effnet/`. The runtime is
onnxruntime on the CPU (the `style` extra).
"""

from __future__ import annotations

import hashlib
import json
import os
from importlib.metadata import version as pkg_version
from pathlib import Path
from typing import Any

import numpy as np

from rdj import audio
from rdj.analyzers.base import Analyzer, TrackContext
from rdj.store import Stamp

SAMPLE_RATE = 16_000
N_FFT, HOP, N_MELS = 512, 256, 96
PATCH, PATCH_HOP = 128, 62
BATCH = 64
EMBED_DIM = 1280
EFFNET = "discogs-effnet-bsdynamic-1"
HEADS = {  # name → (file stem, positive class)
    "danceability": ("danceability-discogs-effnet-1", "danceable"),
    "party": ("mood_party-discogs-effnet-1", "party"),
    "relaxed": ("mood_relaxed-discogs-effnet-1", "relaxed"),
    "sad": ("mood_sad-discogs-effnet-1", "sad"),
    "happy": ("mood_happy-discogs-effnet-1", "happy"),
    "aggressive": ("mood_aggressive-discogs-effnet-1", "aggressive"),
}
TOP_STYLES = 10


def models_dir() -> Path:
    root = os.environ.get("RDJ_MODELS_DIR") or str(Path.home() / ".cache" / "rdj" / "models")
    return Path(root) / "discogs-effnet"


def mel_patches(x: np.ndarray) -> np.ndarray:
    """(patches, 128, 96) log-mel input for EffNet from mono audio at 16 kHz."""
    import librosa

    mel = librosa.feature.melspectrogram(
        y=x, sr=SAMPLE_RATE, n_fft=N_FFT, hop_length=HOP, n_mels=N_MELS, power=2.0
    )
    feats = np.log10(1.0 + 10_000.0 * mel).T.astype(np.float32)  # frames × 96
    if feats.shape[0] < PATCH:
        feats = np.pad(feats, ((0, PATCH - feats.shape[0]), (0, 0)))
    starts = range(0, feats.shape[0] - PATCH + 1, PATCH_HOP)
    return np.stack([feats[s : s + PATCH] for s in starts])


class StyleAnalyzer(Analyzer):
    name = "style"
    version = "1"

    def __init__(self, directory: str | None = None):
        self.dir = Path(directory) if directory else models_dir()
        self._effnet: Any = None
        self._styles: list[str] = []
        self._heads: dict[str, tuple[Any, int]] = {}
        self._fingerprint: str | None = None

    @property
    def model_fingerprint(self) -> str:
        if self._fingerprint is None:
            path = self.dir / f"{EFFNET}.onnx"
            sha = hashlib.sha256(path.read_bytes()).hexdigest()[:12] if path.exists() else "missing"
            self._fingerprint = f"onnxruntime=={pkg_version('onnxruntime')}:{EFFNET}:{sha}"
        return self._fingerprint

    def stamp(self, ctx: TrackContext) -> Stamp:
        params = {"patch": PATCH, "patch_hop": PATCH_HOP, "heads": sorted(HEADS)}
        return Stamp(self.name, self.version, self.model_fingerprint, ctx.source_hash, params)

    def blocked_reason(self, ctx: TrackContext) -> str | None:
        missing = [f for f in self._files() if not (self.dir / f).exists()]
        return f"model files missing in {self.dir}: {', '.join(missing)}" if missing else None

    def _files(self) -> list[str]:
        stems = [EFFNET, *(stem for stem, _ in HEADS.values())]
        return [f"{s}.{ext}" for s in stems for ext in ("onnx", "json")]

    def setup(self, device: str) -> None:
        import onnxruntime as ort

        opts = ort.SessionOptions()
        opts.log_severity_level = 3
        cpu = ["CPUExecutionProvider"]
        self._effnet = ort.InferenceSession(str(self.dir / f"{EFFNET}.onnx"), opts, providers=cpu)
        self._styles = json.loads((self.dir / f"{EFFNET}.json").read_text("utf-8"))["classes"]
        for name, (stem, positive) in HEADS.items():
            sess = ort.InferenceSession(str(self.dir / f"{stem}.onnx"), opts, providers=cpu)
            classes = json.loads((self.dir / f"{stem}.json").read_text("utf-8"))["classes"]
            self._heads[name] = (sess, classes.index(positive))

    def teardown(self) -> None:
        self._effnet = None
        self._heads = {}

    def _run_effnet(self, patches: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        inp = self._effnet.get_inputs()[0].name
        acts, embs = [], []
        for i in range(0, len(patches), BATCH):
            by_width = {
                r.shape[-1]: r for r in self._effnet.run(None, {inp: patches[i : i + BATCH]})
            }
            acts.append(by_width[len(self._styles)])
            embs.append(by_width[EMBED_DIM])
        return np.concatenate(acts), np.concatenate(embs)

    def run(self, ctx: TrackContext) -> dict[str, Any]:
        assert self._effnet is not None, "setup() was not called"
        x, _ = audio.load(ctx.source_path, sample_rate=SAMPLE_RATE, mono=True)
        patches = mel_patches(x[0])
        acts, embs = self._run_effnet(patches)
        styles = acts.mean(axis=0)
        top = np.argsort(styles)[::-1][:TOP_STYLES]
        moods = {}
        for name, (sess, k) in self._heads.items():
            inp = sess.get_inputs()[0].name
            probs = sess.run(None, {inp: embs.astype(np.float32)})[0]
            moods[name] = round(float(probs[:, k].mean()), 4)
        return {
            "patches": int(len(patches)),
            "genre": self._styles[int(top[0])].split("---")[0],
            "styles_top": [
                {"style": self._styles[int(i)], "p": round(float(styles[i]), 4)} for i in top
            ],
            "moods": moods,
            "embedding": [round(float(v), 5) for v in embs.mean(axis=0)],
        }
