"""Audio I/O without an ffmpeg dependency: soundfile (libsndfile) decodes MP3/FLAC/WAV and
encodes Ogg Opus; soxr resamples.

Arrays are float32, shaped (channels, samples).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf
import soxr

OPUS_SAMPLE_RATE = 48_000  # Opus only supports 8/12/16/24/48 kHz.


def load(path: Path, sample_rate: int | None = None, mono: bool = False) -> tuple[np.ndarray, int]:
    data, sr = sf.read(str(path), dtype="float32", always_2d=True)  # (samples, channels)
    audio = data.T
    if mono:
        audio = audio.mean(axis=0, keepdims=True)
    if sample_rate and sr != sample_rate:
        audio = resample(audio, sr, sample_rate)
        sr = sample_rate
    return np.ascontiguousarray(audio, dtype=np.float32), sr


def resample(audio: np.ndarray, sr_in: int, sr_out: int) -> np.ndarray:
    if sr_in == sr_out:
        return audio
    # soxr expects (samples, channels).
    return np.ascontiguousarray(
        soxr.resample(audio.T, sr_in, sr_out, quality="HQ").T, dtype=np.float32
    )


# libsndfile 1.2 Opus compression level -> measured stereo bitrate on a vocal stem:
# 0.4 ~ 314 kbps, 0.6 ~ 214, 0.7 ~ 164, 0.78 ~ 124, 0.8 ~ 114, 0.9 ~ 63.
# The sources are 128 kbps MP3s, so ~124 kbps Opus loses nothing meaningful.
DEFAULT_OPUS_LEVEL = 0.78


def write_opus(
    path: Path, audio: np.ndarray, sample_rate: int, level: float = DEFAULT_OPUS_LEVEL
) -> None:
    """Write Ogg Opus atomically. `level` is libsndfile's compression level (0 = largest)."""
    if sample_rate != OPUS_SAMPLE_RATE:
        audio = resample(audio, sample_rate, OPUS_SAMPLE_RATE)
    peak = float(np.max(np.abs(audio))) if audio.size else 0.0
    if peak > 1.0:  # Separation can overshoot slightly; avoid clipping in the lossy encode.
        audio = audio / peak
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.stem}.tmp{path.suffix}")
    try:
        sf.write(
            str(tmp),
            audio.T,
            OPUS_SAMPLE_RATE,
            format="OGG",
            subtype="OPUS",
            compression_level=max(0.0, min(1.0, level)),
        )
        tmp.replace(path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def opus_supported() -> bool:
    return "OPUS" in sf.available_subtypes("OGG")


def mp3_supported() -> bool:
    return "MP3" in sf.available_formats()
