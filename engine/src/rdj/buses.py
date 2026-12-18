"""Deck audio for the experimental renderer (ENG-046): a track's original plus its two stems,
checked against the original before anything may be routed through them.

A stem is only useful if it starts on the same sample as the source. `align` measures the delay
at several places by cross-correlation: one constant delay is removed, a delay that changes means
the stem came from other audio or drifted, and the stems are refused. It also measures what the
two stems fail to add up to (`residual_db`) and how much of the voice is left in the instrumental
(`bleed_db`). With refused or missing stems the plan compiler must use a plan on the full mix.
There are two stems only: vocals and everything else. Nothing here isolates drums or bass.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from rdj import audio, events, lab, planner, render
from rdj.labels import TrackLabels
from rdj.store import Library

SR = render.SR
PROBES = 6
PROBE_S = 3.0
MAX_OFFSET = 2400  # samples (~54 ms)
OFFSET_SPREAD = 2  # samples the probes may disagree by
RESIDUAL_MAX_DB = -14.0  # the stems' sum must be at least this close to the source
BLEED_MAX_DB = -8.0
GAIN_RANGE = (0.8, 2.0)


@dataclass(frozen=True)
class Buses:
    """One deck: every bus is (2, n) float32 at SR on the source's own timeline."""

    view: planner.TrackView
    events: events.TrackEvents
    full: np.ndarray
    vocals: np.ndarray | None
    instrumental: np.ndarray | None
    stem_check: dict[str, Any]

    @property
    def track_id(self) -> str:
        return self.view.track_id

    @property
    def duration_s(self) -> float:
        return self.full.shape[1] / SR

    def deck(self) -> render.Deck:
        """The same audio as a schema 1 deck."""
        return render.Deck(self.full, 60.0 / self.view.bpm, self.view.lufs)


def _shift(x: np.ndarray, by: int) -> np.ndarray:
    """`x` moved `by` samples earlier, keeping its length."""
    if by == 0:
        return x
    out = np.zeros_like(x)
    if by > 0:
        out[:, :-by] = x[:, by:]
    else:
        out[:, -by:] = x[:, :by]
    return out


def _level(x: np.ndarray) -> float:
    return 20.0 * float(np.log10(np.sqrt(np.mean(np.square(x, dtype=np.float64))) + 1e-9))


def _delay(ref: np.ndarray, x: np.ndarray) -> tuple[int, float]:
    """How many samples `x` lags `ref`, within MAX_OFFSET, and the normalized correlation."""
    from scipy.signal import correlate

    r = np.diff(ref)
    y = np.diff(x)
    c = correlate(y, r, mode="full", method="fft")
    mid = r.size - 1
    c = c[mid - MAX_OFFSET : mid + MAX_OFFSET + 1]
    k = int(np.argmax(c))
    norm = float(np.linalg.norm(r) * np.linalg.norm(y))
    return k - MAX_OFFSET, float(c[k]) / norm if norm > 0 else 0.0


def _gains(full: np.ndarray, vocals: np.ndarray, instrumental: np.ndarray) -> list[float]:
    """The two constant gains that make the stems add up to the source best. The stem writer
    turns a stem down as a whole when it peaks over full scale, so these are rarely both 1."""
    step = 7  # every 7th sample is plenty for two numbers
    x = np.stack([vocals[:, ::step].ravel(), instrumental[:, ::step].ravel()]).astype(np.float64)
    y = full[:, ::step].ravel().astype(np.float64)
    gram = x @ x.T
    gram[np.diag_indices(2)] += 1e-9 * max(np.trace(gram), 1e-12)
    return [round(float(g), 4) for g in np.linalg.solve(gram, x @ y)]


def align(
    full: np.ndarray, vocals: np.ndarray, instrumental: np.ndarray
) -> tuple[np.ndarray | None, np.ndarray | None, dict[str, Any]]:
    """(vocals, instrumental, check). Both stems come back on the source's samples, or None."""

    def refuse(why: str, **more: Any):
        return None, None, {**more, "usable": False, "reason": why}

    n = full.shape[1]
    if abs(vocals.shape[1] - n) > 0.1 * SR or abs(instrumental.shape[1] - n) > 0.1 * SR:
        return refuse("stem length differs from the source")
    fit = lambda x: x[:, :n] if x.shape[1] >= n else np.pad(x, ((0, 0), (0, n - x.shape[1])))  # noqa: E731
    vocals, instrumental = fit(vocals), fit(instrumental)
    total = vocals.mean(axis=0) + instrumental.mean(axis=0)
    mono = full.mean(axis=0)
    size = int(PROBE_S * SR)
    starts = np.linspace(0.08 * n, 0.9 * n - size, PROBES).astype(int)
    lags, corr = [], []
    for s in starts:
        a, b = mono[max(s, 0) : s + size], total[max(s, 0) : s + size]
        if a.size < size // 2 or _level(a) < -50:
            continue
        lag, c = _delay(a, b)
        if c > 0.5:
            lags.append(lag), corr.append(c)
    if len(lags) < 2:
        return refuse("the stems don't match the source", probes=len(lags))
    off = int(np.median(lags))
    if max(lags) - min(lags) > OFFSET_SPREAD:
        return refuse("the stems drift against the source", offsets=lags)
    vocals, instrumental = _shift(vocals, off), _shift(instrumental, off)
    gains = _gains(full, vocals, instrumental)
    if not all(GAIN_RANGE[0] <= g <= GAIN_RANGE[1] for g in gains):
        return refuse("the stems' levels don't match the source", gains=gains)
    vocals, instrumental = (
        x if abs(g - 1.0) < 0.01 else (x * g).astype(np.float32)
        for x, g in zip((vocals, instrumental), gains, strict=True)
    )
    residual = _level(full - vocals - instrumental) - _level(full)
    # Bleed: how much of the vocal stem's own signal the instrumental still correlates with,
    # where the voice is loud.
    v, i = vocals.mean(axis=0), instrumental.mean(axis=0)
    hop = SR // 2
    frames = v[: v.size // hop * hop].reshape(-1, hop)
    loud = np.sqrt(np.mean(frames**2, axis=1))
    pick = np.flatnonzero(loud >= np.percentile(loud, 80)) if loud.size else np.zeros(0, int)
    num = den = 0.0
    for k in pick:
        x, y = v[k * hop : (k + 1) * hop], i[k * hop : (k + 1) * hop]
        num += float(np.dot(x, y))
        den += float(np.dot(x, x))
    bleed = 20.0 * float(np.log10(max(abs(num / den), 1e-4))) if den > 0 else -80.0
    check = {
        "usable": True,
        "reason": None,
        "offset_samples": off,
        "gains": gains,
        "correlation": round(min(corr), 4),
        "residual_db": round(residual, 1),
        "bleed_db": round(bleed, 1),
    }
    if residual > RESIDUAL_MAX_DB:
        return refuse("the stems don't add up to the source", **check)
    if bleed > BLEED_MAX_DB:
        return refuse("too much voice left in the instrumental", **check)
    return vocals, instrumental, check


def _lyrics(library: Library, track_id: str) -> list[dict[str, Any]] | None:
    res = library.load_analysis(track_id, "lyrics")
    if not res or not res.get("aligned"):
        return None
    return [
        {**w, "line": i} for i, s in enumerate(res.get("segments", [])) for w in s.get("words", [])
    ]


def load(
    library: Library, songs_root: Path, track_id: str, labels: dict[str, TrackLabels]
) -> Buses:
    """A track's buses and event inventory from an experiment root's library. Stems come from
    the snapshot (fetched on first use); the inventory is measured once and reused while what it
    read is unchanged."""
    lab_root = library.root.parent
    view = planner.load_view(library, track_id, labels)
    rec = library.load_track(track_id)
    full = render.load_deck(Path(songs_root), rec, view.bpm, view.lufs, view.stamps).audio
    sha = rec["primary_source"]["sha256"]
    res = library.load_analysis(track_id, "stems")
    paths = lab.ensure_stems(lab_root, track_id)
    vocals = inst = None
    if not paths or not res:
        check: dict[str, Any] = {"usable": False, "reason": "no stems"}
    elif res["stamp"]["source_hash"] != sha:
        check = {"usable": False, "reason": "the stems were made from other audio"}
    else:
        vocals, inst = (audio.load(p, sample_rate=SR)[0] for p in paths)
        vocals, inst, check = align(full, vocals, inst)
    beats = library.load_analysis(track_id, "beats")
    words = _lyrics(library, track_id)
    ly = library.load_analysis(track_id, "lyrics") if words is not None else None
    inputs = {
        "source": sha,
        "beats": beats["stamp"],
        "lyrics": ly["stamp"] if ly else None,
        "stems": res["stamp"] if res and check["usable"] else None,
    }
    ev = events.load(lab_root, track_id, inputs)
    if ev is None:
        raw = events.measure(full, beats["beats"], beats["downbeats"], words, vocals, inst)
        events.save(lab_root, track_id, raw, inputs)
        ev = events.TrackEvents.from_dict(track_id, raw)
    return Buses(view, ev, full, vocals, inst, check)
