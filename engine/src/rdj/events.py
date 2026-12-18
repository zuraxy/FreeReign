"""Event inventory of one track (ENG-040/045): what a transition must respect or can use, located
in time. Local attacks and grid, vocal lines, low end and harmony, beat by beat.

`structure` says where sections start; it can't say that a word begins half a beat earlier, that
the tracked downbeat sits 14 ms before the kick, or that two songs in "compatible" keys play
clashing chords in these four bars. This module measures that from the source audio, its stems
and its timed words, and keeps what it can't measure as unknown rather than as a good value.

`measure` is the only function that needs audio. Its result is a plain dict, saved next to the
other derived data of an experiment root (never in the analysis store) with the version of this
module and the stamps of everything it read, so a change in either makes it stale.

`status` says how each kind of event was obtained: `detected` (measured on the right signal),
`inferred` (from a weaker one, such as harmony on a mix with vocals in it), `annotated` (a person
said so) or `unknown`.
"""

from __future__ import annotations

import bisect
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from rdj.lab import digest
from rdj.store import atomic_write_json, read_json

VERSION = "1"
SR = 44_100
HOP = 220  # ~5 ms
HOP_S = HOP / SR
ATTACK_WIN_S = 0.06  # a beat's attack lies within this of where the tracker put the beat
ATTACK_MIN = 0.18  # weaker (relative to the track's strong attacks) counts as no attack
VOICE_HOP_S = 0.02
VOICE_FLOOR_DB = -45.0
VOICE_UNDER_PEAK_DB = 26.0  # the stem's 95th percentile less this is still singing
LINE_REST_S = 0.40  # a rest this long ends a line
HOLD_MAX_S = 2.5  # a held vowel is followed this far past its word's timestamp
ADLIB_MIN_S = 0.35
GRID_MIN_BEATS = 6
GRID_STEADY_MS = 22.0  # tracker frames are 20 ms apart, so ±10 ms of rounding is normal


# --------------------------------------------------------------------------- attacks


def flux(mono: np.ndarray, sr: int = SR) -> dict[str, np.ndarray]:
    """Rising energy per ~5 ms hop, in the low band (< 150 Hz: kicks, bass notes) and in the rest
    (snares, hats, consonants), each scaled so the track's strong attacks are about 1."""
    from scipy.signal import butter, sosfiltfilt

    x = np.asarray(mono, dtype=np.float64)
    if x.size < sr // 10:
        return {"low": np.zeros(1), "high": np.zeros(1)}
    low = sosfiltfilt(butter(4, 150.0, btype="lowpass", fs=sr, output="sos"), x)
    high = sosfiltfilt(butter(2, 1500.0, btype="highpass", fs=sr, output="sos"), x)
    out = {}
    for name, band, span in (("low", low, 3), ("high", high, 1)):
        n = band.size // HOP
        env = np.sqrt(np.mean(band[: n * HOP].reshape(n, HOP) ** 2, axis=1))
        if span > 1:
            env = np.convolve(env, np.ones(span) / span, mode="same")
        rise = np.maximum(0.0, env - np.concatenate([np.zeros(2), env[:-2]])[: env.size])
        ref = float(np.percentile(rise, 98)) if rise.size else 0.0
        floor = 0.02 * float(np.sqrt(np.mean(x**2)) + 1e-9)
        out[name] = rise / max(ref, floor)
    return out


def beat_attacks(fl: dict[str, np.ndarray], beats: np.ndarray) -> dict[str, np.ndarray]:
    """For each tracked beat: how strong its attack is, how strong in the low band alone, and
    where it is relative to the tracked time (NaN without a clear attack)."""
    both = np.maximum(fl["low"], fl["high"])
    w = int(round(ATTACK_WIN_S / HOP_S))
    strength, kick, offset = [], [], []
    for t in np.asarray(beats, dtype=float):
        i = int(round(t / HOP_S))
        lo, hi = max(i - w, 0), min(i + w + 1, both.size)
        if hi <= lo:
            strength.append(0.0), kick.append(0.0), offset.append(np.nan)
            continue
        seg = both[lo:hi]
        k = int(np.argmax(seg))
        s = float(seg[k])
        strength.append(min(s, 2.0))
        kick.append(min(float(fl["low"][lo:hi].max()), 2.0))
        offset.append((lo + k) * HOP_S - t if s >= ATTACK_MIN else np.nan)
    return {
        "strength": np.array(strength),
        "kick": np.array(kick),
        "offset_s": np.array(offset),
    }


# --------------------------------------------------------------------------- local grid


@dataclass(frozen=True)
class Grid:
    """A straight beat grid over part of a track: beat k at `t0 + k * period_s`."""

    t0: float
    period_s: float
    resid_ms: float  # 90th percentile distance of the measured beats from the grid
    n: int

    @property
    def steady(self) -> bool:
        return self.resid_ms <= GRID_STEADY_MS

    def near(self, t: float) -> float:
        """The grid's beat closest to `t`."""
        return self.t0 + round((t - self.t0) / self.period_s) * self.period_s


def fit_grid(beats: np.ndarray, lo: float, hi: float) -> Grid | None:
    """A robust straight line through the beats in [lo, hi] (missed and extra beats are skipped
    by counting whole periods). None with too few beats to say."""
    b = np.asarray(beats, dtype=float)
    b = b[(b >= lo) & (b <= hi)]
    if b.size < GRID_MIN_BEATS:
        return None
    ibi = float(np.median(np.diff(b)))
    if ibi <= 0:
        return None
    k = np.concatenate([[0.0], np.cumsum(np.maximum(np.round(np.diff(b) / ibi), 0))])
    keep = np.ones(b.size, dtype=bool)
    slope, icpt = ibi, float(b[0])
    for _ in range(4):
        if keep.sum() < GRID_MIN_BEATS or np.ptp(k[keep]) == 0:
            break
        slope, icpt = np.polyfit(k[keep], b[keep], 1)
        r = np.abs(b - (icpt + slope * k))
        new = r <= max(3.0 * float(np.median(r)), 0.015)
        if new.sum() < 0.7 * b.size or np.array_equal(new, keep):
            break
        keep = new
    resid = np.abs(b - (icpt + slope * k))
    return Grid(float(icpt), float(slope), float(np.percentile(resid, 90)) * 1000.0, int(b.size))


# --------------------------------------------------------------------------- voice


@dataclass(frozen=True)
class Line:
    """A stretch of singing or rap without a rest."""

    start: float
    end: float
    n_words: int
    source: str  # lyrics | activity
    confidence: float


def _active(activity: np.ndarray) -> np.ndarray:
    loud = activity[activity > -70.0]
    top = float(np.percentile(loud, 95)) if loud.size else 0.0
    return activity > max(VOICE_FLOOR_DB, top - VOICE_UNDER_PEAK_DB)


def _runs(on: np.ndarray, hop: float, join_s: float) -> list[tuple[float, float]]:
    out: list[list[float]] = []
    edges = np.flatnonzero(np.diff(np.concatenate([[0], on.astype(int), [0]])))
    for a, b in zip(edges[::2], edges[1::2], strict=True):
        if out and a * hop - out[-1][1] < join_s:
            out[-1][1] = b * hop
        else:
            out.append([a * hop, b * hop])
    return [(float(a), float(b)) for a, b in out]


def voice_lines(
    words: list[dict[str, Any]] | None, activity: np.ndarray | None, hop: float
) -> list[Line] | None:
    """Lines from word timings checked against the vocal stem's level. A lyric line (the word's
    `line`, when given) always ends a line here too, because rap and choruses run on without a
    rest. Stretches of singing that no word covers are kept as `activity` lines. None when there
    is nothing to go on."""
    if words is None and activity is None:
        return None
    on = _active(activity) if activity is not None else None

    def share(a: float, b: float) -> float:
        i, j = int(a / hop), max(int(b / hop), int(a / hop) + 1)
        return float(np.mean(on[i:j])) if on is not None and i < on.size else 0.0

    timed = sorted(
        (w for w in words or [] if w.get("start") is not None and w.get("end") is not None),
        key=lambda w: (w["start"], w["end"]),
    )
    groups: list[list[dict[str, Any]]] = []
    for w in timed:
        last = groups[-1][-1] if groups else None
        rest = w["start"] - last["end"] if last else LINE_REST_S
        held = last is not None and rest < 2 * LINE_REST_S and share(last["end"], w["start"]) > 0.8
        if last and w.get("line") == last.get("line") and (rest < LINE_REST_S or held):
            groups[-1].append(w)
        else:
            groups.append([w])
    out = []
    for g, nxt in zip(groups, [*groups[1:], None], strict=False):
        start, end = float(g[0]["start"]), float(max(w["end"] for w in g))
        conf = float(np.mean([w.get("score") or 0.0 for w in g]))
        if on is not None:
            conf *= 0.2 + 0.8 * min(share(start, end) / 0.6, 1.0)
            limit = min(end + HOLD_MAX_S, nxt[0]["start"] if nxt else np.inf)
            i = int(round(end / hop))
            while i < on.size and i * hop < limit and on[i]:
                i += 1
            end = max(end, min(i * hop, limit))
        else:
            conf *= 0.7
        out.append(Line(round(start, 3), round(end, 3), len(g), "lyrics", round(conf, 3)))
    if on is not None:
        for a, b in _runs(on, hop, 0.25):
            covered = sum(max(0.0, min(b, x.end) - max(a, x.start)) for x in out if x.n_words)
            if b - a >= ADLIB_MIN_S and covered < 0.3 * (b - a):
                out.append(Line(round(a, 3), round(b, 3), 0, "activity", 0.4))
    return sorted(out, key=lambda x: (x.start, x.end))


class Voice:
    """Questions about a track's singing at a moment in time."""

    def __init__(self, lines: list[Line] | None, words: list[tuple[float, float]]):
        self.known = lines is not None
        self.lines = lines or []
        self.words = sorted(words)
        self._starts = [x.start for x in self.lines]

    def line_over(self, t: float) -> Line | None:
        """The line being sung at `t` (its first instant doesn't count)."""
        for x in self.lines[: bisect.bisect_left(self._starts, t)][::-1][:4]:
            if x.start < t - 0.02 and x.end > t + 0.02:
                return x
        return None

    def cut_at(self, t: float) -> dict[str, Any] | None:
        """What stopping (or starting) at `t` does to the line around it: whether a word is
        split, seconds of the line after `t` and before it. None when singing is unknown."""
        if not self.known:
            return None
        x = self.line_over(t)
        if x is None:
            return {"in_word": False, "lost_s": 0.0, "sung_s": 0.0, "confidence": 1.0}
        in_word = any(a + 0.03 < t < b - 0.03 for a, b in self.words)
        return {
            "in_word": in_word or x.source == "activity",
            "lost_s": round(x.end - t, 3),
            "sung_s": round(t - x.start, 3),
            "confidence": x.confidence,
        }

    def pickup(self, t: float, within_s: float) -> Line | None:
        """The line that begins shortly before `t` and runs into it."""
        x = self.line_over(t)
        return x if x is not None and t - x.start <= within_s else None

    def next_line(self, t: float, min_conf: float = 0.0) -> Line | None:
        """The first line that starts at or after `t`."""
        i = bisect.bisect_left(self._starts, t - 0.05)
        return next((x for x in self.lines[i:] if x.confidence >= min_conf), None)

    def seconds(self, lo: float, hi: float) -> float:
        """Seconds of singing in [lo, hi], weighted by how sure each line is."""
        return sum(max(0.0, min(hi, x.end) - max(lo, x.start)) * x.confidence for x in self.lines)


# --------------------------------------------------------------------------- harmony


def clarity(c: np.ndarray) -> float:
    """0 for a flat chroma vector (drums, noise), toward 1 for a few strong pitch classes."""
    c = np.asarray(c, dtype=float)
    top = float(c.max()) if c.size else 0.0
    return float(np.clip((1.0 - float(np.median(c)) / top) * 1.1, 0.0, 1.0)) if top > 0 else 0.0


def harmony(
    a: list[np.ndarray] | np.ndarray, b: list[np.ndarray] | np.ndarray
) -> tuple[float, float]:
    """(How well two aligned runs of chroma vectors sit together, 0..1; how much the evidence is
    worth, 0..1). Compared step by step, so the right chords in the wrong order count against it.
    Without evidence the answer is 0.5."""
    n = min(len(a), len(b))
    if n == 0:
        return 0.5, 0.0
    fit = weight = 0.0
    for x, y in zip(a[:n], b[:n], strict=True):
        x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
        w = clarity(x) * clarity(y)
        if w <= 0:
            continue
        u, v = x - x.mean(), y - y.mean()
        d = float(np.linalg.norm(u) * np.linalg.norm(v))
        fit += w * (float(np.dot(u, v)) / d if d > 0 else 0.0)
        weight += w
    conf = weight / n
    score = 0.5 + 0.5 * fit / weight if weight > 0 else 0.5
    trust = min(conf / 0.3, 1.0)
    return round(trust * score + (1 - trust) * 0.5, 4), round(conf, 4)


# --------------------------------------------------------------------------- inventory


@dataclass(frozen=True)
class TrackEvents:
    track_id: str
    beats: list[float]
    downbeats: list[float]
    offset_s: list[float | None]  # attack time less tracked beat time
    strength: list[float]
    kick: list[float]
    low_db: list[float]
    rms_db: list[float]
    chroma: np.ndarray  # (beats, 12)
    voice: Voice
    voice_db: list[int] | None  # the vocal stem every VOICE_HOP_S
    status: dict[str, str]
    duration_s: float
    extra: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, track_id: str, d: dict[str, Any]) -> TrackEvents:
        lines = d["lines"]
        return cls(
            track_id=track_id,
            beats=d["beats"],
            downbeats=d["downbeats"],
            offset_s=d["offset_s"],
            strength=d["strength"],
            kick=d["kick"],
            low_db=d["low_db"],
            rms_db=d["rms_db"],
            chroma=np.asarray(d["chroma"], dtype=float).reshape(-1, 12),
            voice=Voice(
                None if lines is None else [Line(**x) for x in lines],
                [(a, b) for a, b in d["words"]],
            ),
            voice_db=d["voice_db"],
            status=d["status"],
            duration_s=d["duration_s"],
        )

    @property
    def low_full(self) -> float:
        """The low end's own full level: the 75th percentile over the track's beats."""
        return float(np.percentile(self.low_db, 75)) if self.low_db else -120.0

    def beat_index(self, t: float) -> int:
        """The index of the tracked beat closest to `t`."""
        i = bisect.bisect_left(self.beats, t)
        if i >= len(self.beats):
            return len(self.beats) - 1
        return i if i == 0 or self.beats[i] - t <= t - self.beats[i - 1] else i - 1

    def attack_times(self) -> np.ndarray:
        """The beats, moved onto their measured attacks where there is one."""
        off = np.array([0.0 if o is None else o for o in self.offset_s])
        return np.asarray(self.beats) + off

    def grid(self, lo: float, hi: float) -> Grid | None:
        """The local beat grid, moved onto the attacks when they agree on where they are: the
        tracker's period is good, its phase carries the tracker's own bias."""
        g = fit_grid(np.asarray(self.beats), lo, hi)
        if g is None:
            return None
        off = [
            t - g.near(t)
            for t, s, b in zip(self.attack_times(), self.strength, self.beats, strict=True)
            if lo <= b <= hi and s >= 2 * ATTACK_MIN
        ]
        if len(off) < 4 or np.subtract(*np.percentile(off, [75, 25])) > 0.03:
            return g
        return Grid(g.t0 + float(np.median(off)), g.period_s, g.resid_ms, g.n)

    def low_state(self, i: int, j: int) -> float:
        """How present the low end is over beats i..j-1: 1 at the track's full low level with
        kicks or bass notes on the beats, 0 without."""
        i, j = max(i, 0), min(j, len(self.low_db))
        if j <= i:
            return 0.0
        level = float(np.mean(self.low_db[i:j])) - self.low_full
        hits = float(np.mean([k >= ATTACK_MIN for k in self.kick[i:j]]))
        return round(float(np.clip(1.0 + level / 12.0, 0.0, 1.0)) * (0.4 + 0.6 * hits), 4)


def _beat_spans(beats: list[float], duration: float) -> list[tuple[float, float]]:
    if len(beats) < 2:
        return [(b, duration) for b in beats]
    last = beats[-1] + float(np.median(np.diff(beats)))
    return list(zip(beats, [*beats[1:], min(last, duration)], strict=True))


def _db(x: float) -> float:
    return round(20.0 * float(np.log10(max(x, 1e-6))), 1)


def _chroma(mono: np.ndarray, spans: list[tuple[float, float]]) -> list[list[float]]:
    import librosa
    import soxr

    sr, hop = 22_050, 1024
    y = soxr.resample(mono.astype(np.float32), SR, sr)
    c = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop, norm=None)
    top = float(np.percentile(c.max(axis=0), 90)) or 1.0
    out = []
    for a, b in spans:
        i = int(a * sr / hop)
        j = max(int(b * sr / hop), i + 1)
        seg = c[:, i:j]
        v = seg.mean(axis=1) / top if seg.size else np.zeros(12)
        out.append([round(float(x), 3) for x in np.minimum(v, 2.0)])
    return out


def measure(
    audio: np.ndarray,
    beats: list[float],
    downbeats: list[float],
    lyrics: list[dict[str, Any]] | None,
    vocals: np.ndarray | None,
    instrumental: np.ndarray | None,
) -> dict[str, Any]:
    """The inventory of one track, as JSON-ready data. Audio is (channels, samples) at SR."""
    from scipy.signal import butter, sosfiltfilt

    mono = np.asarray(audio, dtype=np.float32).mean(axis=0)
    duration = mono.size / SR
    att = beat_attacks(flux(mono), np.asarray(beats))
    low = sosfiltfilt(butter(4, 150.0, btype="lowpass", fs=SR, output="sos"), mono)
    spans = _beat_spans(beats, duration)

    def level(x: np.ndarray, a: float, b: float) -> float:
        seg = x[int(a * SR) : int(b * SR)]
        return _db(float(np.sqrt(np.mean(np.square(seg, dtype=np.float64))))) if seg.size else -120

    act = None
    if vocals is not None:
        v = np.asarray(vocals, dtype=np.float64).mean(axis=0)
        h = int(round(VOICE_HOP_S * SR))
        n = v.size // h
        act = 20 * np.log10(np.sqrt(np.mean(v[: n * h].reshape(n, h) ** 2, axis=1)) + 1e-6)
    lines = voice_lines(lyrics, act, VOICE_HOP_S)
    pitched = mono if instrumental is None else np.asarray(instrumental).mean(axis=0)
    voice = "unknown" if lines is None else "detected" if act is not None else "inferred"
    return {
        "duration_s": round(duration, 3),
        "beats": [round(float(x), 4) for x in beats],
        "downbeats": [round(float(x), 4) for x in downbeats],
        "offset_s": [None if np.isnan(x) else round(float(x), 4) for x in att["offset_s"]],
        "strength": [round(float(x), 3) for x in att["strength"]],
        "kick": [round(float(x), 3) for x in att["kick"]],
        "low_db": [level(low, a, b) for a, b in spans],
        "rms_db": [level(mono, a, b) for a, b in spans],
        "chroma": _chroma(pitched, spans),
        "words": [
            [round(float(w["start"]), 3), round(float(w["end"]), 3)]
            for w in lyrics or []
            if w.get("start") is not None and w.get("end") is not None
        ],
        "lines": None if lines is None else [x.__dict__ for x in lines],
        "voice_db": None if act is None else [int(round(x)) for x in act],
        "status": {
            "pulse": "detected",
            "low": "detected",
            "voice": voice,
            "harmony": "detected" if instrumental is not None else "inferred",
        },
    }


# --------------------------------------------------------------------------- files


def _path(root: Path, track_id: str) -> Path:
    return Path(root) / "events" / f"{track_id}.json"


def save(root: Path, track_id: str, raw: dict[str, Any], inputs: dict[str, Any]) -> Path:
    path = _path(root, track_id)
    body = {"version": VERSION, "inputs": inputs, "content": digest(raw), "events": raw}
    atomic_write_json(path, body)
    return path


def load(root: Path, track_id: str, inputs: dict[str, Any]) -> TrackEvents | None:
    """The saved inventory if this module's version and everything it read still match."""
    d = read_json(_path(root, track_id))
    if not d or d.get("version") != VERSION or d.get("inputs") != inputs or "events" not in d:
        return None
    return (
        TrackEvents.from_dict(track_id, d["events"])
        if digest(d["events"]) == d["content"]
        else None
    )
