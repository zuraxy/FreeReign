"""What the arena page shows around the sound: covers, loudness over time, and what a transition
did, in words. Nothing here is an analysis or feeds one."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from rdj.store import read_json

BARS = 120  # bars in a drawn wave
PICTURES = ("image/jpeg", "image/png", "image/webp")
TECHNIQUES = {
    "blend": "Bass swap blend",
    "brake": "Brake",
    "bridge": "Gradual blend",
    "cut": "Straight cut",
    "drop_mix": "Drop mix",
    "echo_out": "Echo out",
    "filter_fade": "Filter fade",
    "reset": "Filter build",
    "wash_out": "Reverb wash",
}


def cover(songs_root: Path, record: dict[str, Any]) -> tuple[bytes, str] | None:
    """The picture inside a song's own file: (bytes, MIME type)."""
    from mutagen import MutagenError
    from mutagen.id3 import ID3

    source = (record.get("primary_source") or {}).get("path")
    if not source:
        return None
    try:
        found = ID3(Path(songs_root) / source).getall("APIC")
    except (MutagenError, OSError):
        return None
    return next(((p.data, p.mime) for p in found if p.mime in PICTURES), None)


def song(tid: str, track: dict[str, Any], library: Path) -> dict[str, Any]:
    """Title, artist, BPM, key and genre of a track of the catalog."""
    style = read_json(Path(library) / tid / "analysis" / "style.json") or {}
    card = {k: track[k] for k in ("title", "artist", "bpm", "camelot")}
    return card | {"genre": style.get("genre")}


def wave(path: Path, n: int = BARS) -> list[int]:
    """Loudness over time as `n` heights of 0-100, empty when the clip can't be read."""
    import soundfile as sf

    try:
        return list(_wave(Path(path), n))
    except (sf.LibsndfileError, OSError):
        return []


@lru_cache(maxsize=256)
def _wave(path: Path, n: int) -> tuple[int, ...]:
    import soundfile as sf

    x, _ = sf.read(path, dtype="float32", always_2d=True)
    level = [
        float(np.sqrt(np.mean(part**2))) if len(part) else 0.0 for part in np.array_split(x, n)
    ]
    top = max(level) or 1.0
    return tuple(round(100 * v / top) for v in level)


def technique(plan: dict[str, Any]) -> dict[str, Any]:
    """Name, length and cut points of a plan of either schema. Never says which planner made it."""
    move = str(plan.get("move") or plan.get("technique") or "transition")
    acts = plan.get("actions") or plan.get("primitives") or []
    beats = [0.0] + [
        v for a in acts for v in (a.get("start_beat"), a.get("end_beat")) if v is not None
    ]
    beats += [plan[k] for k in ("launch_beat", "stop_beat") if plan.get(k) is not None]
    length = max(beats) - min(beats)
    bpm = (plan.get("features") or {}).get("bpm_a")
    beat = plan.get("beat_a_s") or (60.0 / bpm if bpm else None)
    known = len(beats) > 1 and beat
    return {
        "technique": TECHNIQUES.get(move, move.replace("_", " ").capitalize()),
        "bars": round(length / 4, 1) if known else None,
        "seconds": round(length * beat, 1) if known else None,
        "leaves_s": (plan.get("reveal_a") or plan.get("exit") or {}).get("time_s"),
        "enters_s": (plan.get("reveal_b") or plan.get("entry") or {}).get("time_s"),
    }
