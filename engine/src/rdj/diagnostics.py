"""Timed measurements on a rendered transition (ENG-042): pulse, lead, low end, harmony, integrity.

The automatic critic (`critic.py`, version 3) stays what it is: the fixed yardstick all earlier
experiments used. It can't see a double beat at the switch, a bass hole inside an overlap, two
singers, or a clipped word. These measurements can, because they get more to look at: what each
deck contributed to the sum, each deck's voice alone, and where the strong attacks and vocal
lines of both songs should land.

Every group says whether it was `measured` or is `unverified`, and gives numbers with times, not
a grade. A missing measurement is never a pass. None of this says a transition sounds good; only
a listener can.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import numpy as np

from rdj import events
from rdj.events import HOP_S, SR, flux

VERSION = "1"
FIND_S = 0.05  # an expected attack must sound within this
HEARD = 0.30  # ... and be at least this strong, next to the strong attacks around it
FAINT = 0.1  # ... and this strong next to the strongest of either deck
DOUBLE_MS = (28.0, 190.0)  # two decks' attacks this far apart are heard as two, not as a groove
HOLE = 1.6  # a gap this many times the usual spacing is a missing beat
MIN_HITS = 6
VOICE_UNDER_DB = 18.0  # a voice this far under its usual level no longer counts as singing
EDGE_S = 0.12  # vocal line edges are only known this well
LOW_HOLE_DB = 9.0
LOW_SHARED_DB = 4.0  # both decks' low ends within this of full = two basses
LOW_CANCEL_DB = 6.0
SILENCE_DB = -50.0
SEAM_RATIO = 6.0
CLIP = 1.0 - 1e-6


@dataclass(frozen=True)
class Take:
    """One rendered transition with everything the measurements look at. Times are seconds from
    the start of `mix`; all audio is (2, n) at SR and has the same length."""

    mix: np.ndarray
    a: np.ndarray  # what deck A put into the sum
    b: np.ndarray
    a_hits: np.ndarray  # where A's strong attacks should sound
    b_hits: np.ndarray
    period_s: float  # A's beat
    reveal_s: float
    window: tuple[float, float]  # the part to judge
    low_ref_db: float  # the weaker song's usual low end
    seams: tuple[float, ...]  # where the render was joined to the originals
    gaps: tuple[tuple[float, float], ...] = ()  # planned rests and bass gaps
    voice_a: np.ndarray | None = None  # each deck's voice as it went into the sum
    voice_b: np.ndarray | None = None
    lines_a: list[tuple[float, float]] | None = None  # where the sung lines would be in full
    lines_b: list[tuple[float, float]] | None = None
    voice_ref_db: tuple[float, float] | None = None  # each voice's usual level
    # the louder of the two originals' own low ends at these times, in the unit of `low_ref_db`
    a_strength: np.ndarray | None = None  # how strong each of `a_hits` is in the song itself
    b_strength: np.ndarray | None = None
    native_low: Callable[[np.ndarray], np.ndarray] | None = None
    level_step_db: float | None = None  # the mix after minus the mix before

    def in_gap(self, t: float, slack: float = 0.0) -> bool:
        return any(lo - slack <= t <= hi + slack for lo, hi in self.gaps)


def _unverified(reason: str, *keys: str) -> dict[str, Any]:
    return {"status": "unverified", "reason": reason} | dict.fromkeys(keys)


def _mono(x: np.ndarray) -> np.ndarray:
    return np.asarray(x, dtype=np.float32).mean(axis=0)


# --------------------------------------------------------------------------- pulse


def _find(
    t: Take, wants: list[np.ndarray], own: list[np.ndarray]
) -> list[tuple[np.ndarray, np.ndarray]]:
    """For each deck: which expected attacks are heard, and where they really are. An attack is
    lost when it is far weaker than in the song itself (`own`), compared with the deck's other
    attacks. Both decks share one scale, so a deck far under the other isn't heard either."""
    tracks = [_mono(t.a), _mono(t.b)]
    n = tracks[0].size // events.HOP * events.HOP
    fl = flux(np.concatenate([x[:n] for x in tracks]))
    both = np.maximum(fl["low"], fl["high"])
    w, half = int(round(FIND_S / HOP_S)), n // events.HOP
    at, size = [], []
    for d, want in enumerate(wants):
        seg = both[d * half : (d + 1) * half]
        here = np.full(want.size, np.nan)
        big = np.zeros(want.size)
        for k, x in enumerate(want):
            i = int(round(x / HOP_S))
            lo, hi = max(i - w, 0), min(i + w + 1, seg.size)
            if hi > lo:
                q = int(np.argmax(seg[lo:hi]))
                here[k], big[k] = (lo + q) * HOP_S, float(seg[lo + q])
        at.append(here)
        size.append(big)
    every = np.concatenate(size)
    ref = float(np.percentile(every, 75)) if every.size else 0.0
    if ref < HEARD:
        return [(x, np.zeros(x.size, dtype=bool)) for x in at]
    out = []
    for want, x, y, strength in zip(wants, at, size, own, strict=True):
        ratio = y / np.maximum(strength, 0.05)
        usual = float(np.percentile(ratio, 75)) if ratio.size else 0.0
        ok = (ratio >= HEARD * usual) & (y >= FAINT * ref)
        out.append((want + _smooth(x - want, ok), ok))
    return out


def _smooth(off: np.ndarray, ok: np.ndarray, reach: int = 2) -> np.ndarray:
    """Each attack's offset as the median of the heard ones around it: one attack taken for its
    neighbour (a hat for a kick) is noise, a run that moves together is the render."""
    out = off.copy()
    heard = np.flatnonzero(ok)
    for q, k in enumerate(heard):
        out[k] = np.median(off[heard[max(q - reach, 0) : q + reach + 1]])
    return out


def pulse(t: Take) -> dict[str, Any]:
    keys = ("offset_ms", "drift_ms", "dispersion_ms", "doubles", "holes")
    lo, hi = t.window
    wants, own = [], []
    for w, strength in ((t.a_hits, t.a_strength), (t.b_hits, t.b_strength)):
        inside = (w >= lo) & (w <= hi)
        wants.append(w[inside])
        own.append(np.ones(int(inside.sum())) if strength is None else strength[inside])
    got = _find(t, wants, own)
    a, b = (x[ok] for x, ok in got)
    lost = np.concatenate([w[~ok] for w, (_, ok) in zip(wants, got, strict=True)])
    asked, found = wants[0].size + wants[1].size, a.size + b.size
    if found < MIN_HITS or found < 0.4 * asked:
        return _unverified(f"only {found} of {asked} expected attacks were found", *keys)

    # both decks sounding: how far apart are the attacks that belong together?
    pairs = []
    for x in a:
        if b.size:
            d = float(b[np.argmin(np.abs(b - x))] - x)
            if abs(d) < 0.25 * t.period_s:
                pairs.append((x, d))
    near = [(x, d) for x, d in pairs if abs(d) < DOUBLE_MS[1] / 1000]
    offset = drift = None
    if len(near) >= 4:
        xs, ds = np.array(near).T
        offset = round(1000 * float(np.median(ds)), 1)
        slope = np.polyfit(xs, ds, 1)[0] if np.ptp(xs) > 0 else 0.0
        drift = round(1000 * float(slope * np.ptp(xs)), 1)

    doubles = []
    for x, d in pairs:
        ms = abs(d) * 1000
        if not DOUBLE_MS[0] <= ms <= DOUBLE_MS[1] or t.in_gap(x):
            continue
        # a deck that plays attacks this close by itself (a fill, sixteenths) makes it a groove
        if min(_spacing(a, x, t.period_s), _spacing(b, x + d, t.period_s)) > 1.25 * abs(d):
            doubles.append({"at_s": round(float(x + d / 2), 3), "apart_ms": round(float(ms), 1)})

    merged = np.sort(np.concatenate([a, b]))
    merged = merged[np.concatenate([[True], np.diff(merged) > 0.03])]
    spaces = np.diff(merged)
    usual = float(np.median(spaces)) if spaces.size else t.period_s
    # drums that play every beat leave a hole after one missing beat; half-time drums don't
    usual = max(usual, t.period_s) if usual > 0.75 * t.period_s else t.period_s
    holes = [
        {"at_s": round(float(x), 3), "length_ms": round(1000 * float(s), 1)}
        for x, s in zip(merged[:-1], spaces, strict=True)
        if s > HOLE * usual and not t.in_gap(x + s / 2, slack=0.1) and _ours(x, x + s, a, b, lost)
    ]

    phase = np.concatenate([_resid(a, t.period_s), _resid(b, t.period_s)])
    return {
        "status": "measured",
        "found": int(found),
        "asked": int(asked),
        "offset_ms": offset
        if offset is not None
        else _handover_offset(a[a < t.reveal_s - 0.1], b[b > t.reveal_s - 0.1], t.period_s),
        "drift_ms": drift,
        "dispersion_ms": round(1000 * float(np.std(phase)), 1) if phase.size else None,
        "doubles": doubles,
        "holes": holes,
    }


def _ours(x: float, y: float, a: np.ndarray, b: np.ndarray, lost: np.ndarray) -> bool:
    """Did the transition make this gap (a handover, or an attack that should have sounded), or
    does the song rest here by itself?"""

    def has(deck: np.ndarray, t: float) -> bool:
        return bool(deck.size) and float(np.min(np.abs(deck - t))) < 0.03

    same = (has(a, x) and has(a, y)) or (has(b, x) and has(b, y))
    return not same or bool(np.any((lost > x + 0.05) & (lost < y - 0.05)))


def _spacing(x: np.ndarray, at: float, reach: float) -> float:
    """The closest two attacks one deck plays by itself around a moment."""
    near = x[np.abs(x - at) <= 1.1 * reach]
    return float(np.diff(near).min()) if near.size > 1 else np.inf


def _resid(x: np.ndarray, period: float) -> np.ndarray:
    """Distance of each attack from the nearest eighth of a steady grid through them."""
    if x.size < 3:
        return np.zeros(0)
    step = period / 2
    ang = np.exp(2j * np.pi * x / step)
    phase = np.angle(np.mean(ang)) / (2 * np.pi) * step
    r = (x - phase + step / 2) % step - step / 2
    return r[np.abs(r) < step / 5]


def _handover_offset(a: np.ndarray, b: np.ndarray, period: float) -> float | None:
    """One deck after the other: how far B's first beat sits from where A's beat would go on.
    Both are read off a line through their beats, so a change of tempo is not an offset."""
    a, b = a[-8:], b[:8]
    if a.size < 4 or b.size < 4:
        return None
    step, at = _line(a, period)
    _, first = _line(b, period)
    d = (first - at + step / 2) % step - step / 2
    return round(1000 * float(d), 1)


def _line(x: np.ndarray, period: float) -> tuple[float, float]:
    own = float(np.median(np.diff(x)))
    beat = own / max(round(own / period), 1)  # attacks may skip beats
    k = np.round((x - x[0]) / beat)
    slope, at = np.polyfit(k, x, 1)
    return float(slope), float(at)


# --------------------------------------------------------------------------- lead


def _frames_db(x: np.ndarray, hop_s: float = 0.02) -> np.ndarray:
    m = _mono(x).astype(np.float64)
    h = int(round(hop_s * SR))
    n = m.size // h
    return 20 * np.log10(np.sqrt(np.mean(m[: n * h].reshape(n, h) ** 2, axis=1)) + 1e-7)


def lead(t: Take) -> dict[str, Any]:
    keys = ("compete_s", "clipped", "b_first_line_s")
    if t.voice_a is None or t.voice_b is None or t.lines_a is None or t.lines_b is None:
        return _unverified("no voice stem or no vocal lines for both songs", *keys)
    ref = t.voice_ref_db or (-20.0, -20.0)
    hop = 0.02
    heard, clipped = {}, []
    for deck, voice, lines, r in (
        ("A", t.voice_a, t.lines_a, ref[0]),
        ("B", t.voice_b, t.lines_b, ref[1]),
    ):
        on = _frames_db(voice, hop) > r - VOICE_UNDER_DB
        mask = np.zeros(on.size, dtype=bool)
        for s, e in lines:
            i, j = max(int(s / hop), 0), min(int(np.ceil(e / hop)), on.size)
            if j <= i or e < t.window[0] or s > t.window[1]:
                continue
            mask[i:j] |= on[i:j]
            idx = np.flatnonzero(on[i:j])
            sung = idx.size * hop
            if sung < 0.15:
                continue  # left out whole: a choice, not a chopped word
            if s >= 0:
                head = idx[0] * hop
                if head > EDGE_S:
                    clipped.append(_clip(deck, "attack", s, head))
            if e <= on.size * hop:
                tail = (j - i - 1 - idx[-1]) * hop
                if tail > EDGE_S:
                    clipped.append(_clip(deck, "release", e - tail, tail))
        heard[deck] = mask
    n = min(heard["A"].size, heard["B"].size)
    both = heard["A"][:n] & heard["B"][:n]
    i0 = int(max(t.reveal_s - 1.0, 0) / hop)
    later = np.flatnonzero(heard["B"][i0:])
    return {
        "status": "measured",
        "compete_s": round(float(both.sum()) * hop, 2),
        "clipped": clipped,
        "b_first_line_s": round((i0 + later[0]) * hop - t.reveal_s, 2) if later.size else None,
    }


def _clip(deck: str, edge: str, at: float, lost: float) -> dict[str, Any]:
    return {
        "deck": deck,
        "edge": edge,
        "at_s": round(float(at), 2),
        "lost_s": round(float(lost), 2),
    }


# --------------------------------------------------------------------------- low end


def _low(x: np.ndarray) -> np.ndarray:
    from scipy.signal import butter, sosfiltfilt

    sos = butter(4, 150.0, btype="lowpass", fs=SR, output="sos")
    return sosfiltfilt(sos, _mono(x).astype(np.float64))


def _spans_db(low: np.ndarray, starts: np.ndarray, period: float) -> np.ndarray:
    out = []
    for s in starts:
        seg = low[max(int(s * SR), 0) : int((s + period) * SR)]
        out.append(20 * np.log10(np.sqrt(np.mean(seg**2)) + 1e-6) if seg.size else -120.0)
    return np.array(out)


def beat_lows(x: np.ndarray, starts: np.ndarray, period: float = 0.5) -> np.ndarray:
    """Level under 150 Hz in each beat, in dB: the unit of the event inventory's `low_db`."""
    return _spans_db(_low(x), np.asarray(starts), period)


def low_end(t: Take) -> dict[str, Any]:
    p = t.period_s
    n0 = int(np.ceil((t.window[0] - t.reveal_s) / p - 1e-6))
    n1 = int(np.floor((t.window[1] - t.reveal_s) / p + 1e-6))
    starts = t.reveal_s + p * np.arange(n0, n1)
    if starts.size < 4 or t.low_ref_db < -60:
        return _unverified("no low end to compare with", "hole_beats", "shared_beats")
    mix, a, b = (_spans_db(_low(x), starts - 0.02, p) for x in (t.mix, t.a, t.b))
    floor = t.low_ref_db - LOW_HOLE_DB
    thin = mix < floor
    planned = np.array([t.in_gap(s + p / 2) for s in starts])
    full = t.low_ref_db - LOW_SHARED_DB
    shared = (a > full) & (b > full)
    cancelled = (np.maximum(a, b) > floor) & (mix < np.maximum(a, b) - LOW_CANCEL_DB)
    owners = np.where(np.maximum(a, b) < floor, "-", np.where(a >= b, "A", "B"))
    song = np.zeros(starts.size, dtype=bool)
    if t.native_low is not None:
        song = np.asarray(t.native_low(starts + p / 2)) < floor
    hole = thin & ~planned & ~song
    run = longest = 0
    for x in hole:
        run = run + 1 if x else 0
        longest = max(longest, run)
    return {
        "status": "measured",
        "hole_beats": int(hole.sum()),
        "longest_hole_beats": int(longest),
        "planned_gap_beats": int((thin & planned).sum()),
        "thin_in_song_beats": int((thin & song & ~planned).sum()),
        "shared_beats": int(shared.sum()),
        "cancelled_beats": int(cancelled.sum()),
        "owners": "".join(owners),
        "deepest_db": round(float((mix - t.low_ref_db).min()), 1),
    }


# --------------------------------------------------------------------------- harmony


def harmony(a: Any, b: Any, beats: float) -> dict[str, Any]:
    """How the two songs' harmony sits where both are heard, from their chroma per beat."""
    if len(a) == 0 or len(b) == 0 or beats <= 0:
        return _unverified("the songs are not heard together", "fit", "tension")
    fit, conf = events.harmony(a, b)
    if conf < 0.02:
        return _unverified("no clear pitches where both play", "fit", "tension")
    return {
        "status": "measured",
        "fit": fit,
        "confidence": conf,
        "exposed_beats": round(beats, 1),
        "tension": round(conf * max(0.0, 1.0 - 2.0 * fit) * min(beats / 16.0, 2.0), 4),
    }


# --------------------------------------------------------------------------- integrity


def true_peak_db(x: np.ndarray) -> float:
    """Peak between samples, from 4× oversampling around the loudest parts."""
    from scipy.signal import resample_poly

    top = -120.0
    for ch in np.atleast_2d(x):
        if not ch.size or not np.any(ch):
            continue
        peak = np.abs(ch)
        n = SR // 10
        blocks = peak[: peak.size // n * n].reshape(-1, n).max(axis=1) if peak.size >= n else [0]
        for i in np.argsort(blocks)[-12:]:
            seg = ch[max(i * n - 64, 0) : (i + 1) * n + 64]
            top = max(top, 20 * np.log10(np.abs(resample_poly(seg, 4, 1)).max() + 1e-9))
        top = max(top, 20 * np.log10(peak.max() + 1e-9))
    return round(float(top), 2)


def integrity(t: Take) -> dict[str, Any]:
    m = _mono(t.mix)
    db = _frames_db(t.mix, 0.05)
    run = worst = 0.0
    for i, x in enumerate(db):
        at = i * 0.05
        run = run + 0.05 if x < SILENCE_DB and not t.in_gap(at) else 0.0
        worst = max(worst, run)
    bad = []
    for s in t.seams:
        i = int(round(s * SR))
        if not 600 < i < m.size - 600:
            continue
        jump = np.abs(np.diff(m[i - 500 : i + 500], 2))
        here, around = jump[490:508].max(), np.percentile(jump, 99)
        if here > SEAM_RATIO * max(around, 1e-4):
            bad.append({"at_s": s, "ratio": round(float(here / max(around, 1e-4)), 1)})
    share = lambda x: float(np.mean(np.abs(x) >= CLIP))  # noqa: E731
    own = max(share(t.a), share(t.b))  # many masters and decoded MP3s clip by themselves
    raw = np.abs(_mono(t.a + t.b))
    loud = raw > 0.3
    cut = (
        20 * np.log10(np.maximum(np.abs(m[loud]), 1e-4) / raw[loud]) if loud.any() else np.zeros(1)
    )
    return {
        "status": "measured",
        "clipped_share": round(share(t.mix), 6),
        "clipped_in_songs": round(own, 6),
        "true_peak_db": true_peak_db(t.mix),
        "limiter_db": round(float(min(cut.min(), 0.0)), 2),
        "limited_share": round(float(np.mean(cut < -3.0)), 5),
        "silence_s": round(worst, 2) if worst >= 0.3 else 0,
        "level_step_db": t.level_step_db,
        "bad_seams": bad,
    }


# --------------------------------------------------------------------------- together


def faults(d: dict[str, Any]) -> dict[str, float]:
    """What was measured to be wrong, as sizes in natural units. Thresholds sit where the
    measurement is sure, not where a listener starts to mind."""
    out: dict[str, float] = {}
    p, v, low, h, r = (d[k] for k in ("pulse", "lead", "low", "harmony", "integrity"))
    if p["status"] == "measured":
        # one near miss under 45 ms is within what the attack finder gets wrong
        if len(p["doubles"]) >= 2 or any(x["apart_ms"] >= 45 for x in p["doubles"]):
            out["double_beat"] = len(p["doubles"])
        if p["holes"]:
            out["beat_hole"] = round(sum(x["length_ms"] for x in p["holes"]) / 1000, 2)
        if p["drift_ms"] is not None and abs(p["drift_ms"]) > 25:
            out["drift_ms"] = abs(p["drift_ms"])
    if v["status"] == "measured":
        for deck in "AB":
            lost = sum(c["lost_s"] for c in v["clipped"] if c["deck"] == deck)
            if lost >= 0.2:
                out[f"{deck.lower()}_line_clipped_s"] = round(lost, 2)
        if v["compete_s"] >= 0.3:
            out["voices_compete_s"] = v["compete_s"]
    if low["status"] == "measured":
        if low["longest_hole_beats"] >= 2:
            out["low_hole"] = low["hole_beats"]
        if low["shared_beats"] >= 3:
            out["double_bass"] = low["shared_beats"]
        if low["cancelled_beats"] >= 2:
            out["low_cancelled"] = low["cancelled_beats"]
    if h["status"] == "measured" and h["tension"] >= 0.15:
        out["harmony"] = h["tension"]
    over = r["clipped_share"] - 2 * r["clipped_in_songs"]
    if over > 1e-3:
        out["clipping"] = round(over, 6)
    if r["silence_s"]:
        out["silence_s"] = r["silence_s"]
    if r["limited_share"] > 0.005:
        out["limited_share"] = r["limited_share"]
    if r["bad_seams"]:
        out["seam"] = len(r["bad_seams"])
    if r["level_step_db"] is not None and r["level_step_db"] < -4:
        out["level_drop_db"] = -r["level_step_db"]
    return out


# What a fault costs when finalists are compared: (per unit, most it can cost).
PRICE = {
    "double_beat": (0.06, 0.30),
    "beat_hole": (0.08, 0.30),
    "drift_ms": (0.004, 0.20),
    "a_line_clipped_s": (0.25, 0.35),
    "b_line_clipped_s": (0.30, 0.40),
    "voices_compete_s": (0.15, 0.45),
    "low_hole": (0.02, 0.24),
    "double_bass": (0.03, 0.24),
    "low_cancelled": (0.04, 0.24),
    "harmony": (0.50, 0.30),
    "clipping": (50.0, 0.30),
    "silence_s": (0.40, 0.50),
    "limited_share": (4.0, 0.15),
    "seam": (0.25, 0.50),
    "level_drop_db": (0.03, 0.20),
}
UNVERIFIED = 0.05  # per group that could not be checked


def penalty(d: dict[str, Any]) -> float:
    cost = sum(min(PRICE[k][0] * v, PRICE[k][1]) for k, v in d["faults"].items())
    return round(cost + UNVERIFIED * len([g for g in d["unverified"] if g != "harmony"]), 4)


def measure(t: Take, chroma: tuple[Any, Any, float] = ((), (), 0.0)) -> dict[str, Any]:
    d: dict[str, Any] = {
        "version": VERSION,
        "pulse": pulse(t),
        "lead": lead(t),
        "low": low_end(t),
        "harmony": harmony(*chroma),
        "integrity": integrity(t),
    }
    d["unverified"] = [k for k in d if isinstance(d[k], dict) and d[k]["status"] == "unverified"]
    d["faults"] = faults(d)
    d["penalty"] = penalty(d)
    return d
