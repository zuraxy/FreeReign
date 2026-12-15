"""Rule planner `rule-2` (ENG-030, ENG-034): the moves of Q15 (b) and scoring that listens to
what is playing on both sides of a transition, not only tempo and loudness.

Why it exists: the first listening check (E19) found `rule-1`'s picks rough: B entered at its
intro (often without drums) 12 times in 14, A ended mid-vocal into an instrumental B, exits sat
in A's quiet outro, and half-time pairs counted as matched. `rule-1` stays as the baseline.

**Moves.** Cut-like (A stops on beat 0, B starts on beat 0): `cut`; `drop_mix` (a cut into B's
drop, a section start where B gets louder, with a short high-pass build on A); `echo_out`
(longer than `rule-1`'s, fed for 2 beats); `wash_out` (echo + reverb + a high-pass sweep, an
8-beat tail); `brake` (A slows to a stop over 2 beats). Overlapping (B starts under A, held at
A's tempo, then eased to its own): `blend` over 8 or 16 bars with a bass swap halfway (B's low
end is cut until then, A's from then on; equal-power fades) and `filter_fade` (8 bars: A is
high-passed away under B).

**Scoring.** Components in 0..1, a weighted sum per family (cut-like / overlap), then multiplied
by the factor of every **fault** found, so one bad trait can't hide behind good ones. Faults are
named in the plan's features and its "why". The windows: 4 bars before A's exit and 4 bars after
B lands (B's entry, or for overlaps the bar where A is gone). Levels compare to each song's own
"full" level (the 75th percentile of its bars), so a quiet intro or outro reads as quiet even in
a quiet song.

Changing enumeration, components, weights, faults or primitives changes what a plan is: bump
`VERSION`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from rdj import planner
from rdj.plan import CutPoint, Plan, Primitive

VERSION = "rule-2"
CUT_LIKE = ("cut", "drop_mix", "echo_out", "wash_out", "brake")
OVERLAP = {"blend": (8, 16), "filter_fade": (8,)}  # move → overlap lengths in bars
MOVES = (*CUT_LIKE, *OVERLAP)

WINDOW = 4  # bars compared on each side
FULL_PCT = 75  # a song's "full" level: this percentile of its bars (edges trimmed)
QUIET_DB = -6.0  # a window this far under its song's full level is quiet (an intro, an outro)
THIN_DB = 6.0  # B's low end this far under A's at the cut: the drums or bass drop out
DROP_RISE_DB = 3.0  # a drop: B's level rises at least this much into the entry bar
CUT_GAP_PCT = 4.0  # cut-like: a bigger tempo jump is a fault (nothing is stretched)
BLEND_GAP_PCT = 3.0  # overlaps: B is stretched to A's tempo; beyond this, no overlap (E22: most
# blends the critic heard out of step had a gap over 3%)
GRID_TOL_BEATS = 0.5  # overlaps: the downbeats over the overlap must span its bars within this
STRETCH_FAR_PCT = 5.0
BLEND_ENTRY_UNTIL = 0.4  # overlaps start B in its first 40%
VIBE_COS = (0.37, 0.78)  # style cosine at the library's 5th and 95th percentile (E20)
MAX_OVERLAP_S = 32.0  # no overlap longer than this (16 bars of a 65 BPM ballad is a minute)
GRID_STEADY = 0.1  # overlaps need both beat grids this steady (`ibi_spread`; E20: 86% are)
LEVEL_JUMP_DB = 6.0  # B lands this much louder or quieter than A was (against the direction)
LOUDNESS_GAP_LU = 4.0  # B plays at its own loudness after the segment: a bigger gap is heard
TIMING_EXIT_UNTIL = 0.5  # exits up to half of A score full timing (reels leave A at a median 29%)
TIMING_ENTRY_UNTIL_S = 60.0  # entries in B's first minute score full timing (reels: median 17%)
TIMING_FLOOR = 0.3
VOCAL_SOON_BARS = 8

FAULTS = {
    "thin_entry": 0.5,  # B's drums / bass drop well under A's
    "sparse_entry": 0.5,  # B lands in a quiet stretch of itself
    "quiet_exit": 0.6,  # A leaves from a quiet stretch (an outro): sounds like a playlist skip
    "energy_hole": 0.5,  # overlap: both songs quiet at once
    "vocal_dropout": 0.6,  # A sings into the cut, then B has no vocals for 8 bars
    "line_chopped": 0.8,  # A's vocal line runs through the cut, or B enters mid-line
    "half_time": 0.6,  # tempos match only at half or double time: the feel changes
    "tempo_gap": 0.5,  # cut-like with a tempo jump over 4%
    "stretch_far": 0.7,  # overlap with B stretched over 5%
    "key_clash": 0.6,  # overlap with confidently clashing keys (3+ steps)
    "vocal_clash": 0.6,  # overlap with both songs singing over a quarter of it
    "level_jump": 0.6,  # B lands over 6 dB louder or quieter than A was, against the direction
    "loudness_gap": 0.7,  # the songs' loudness differs by over 4 LU
}

# Effects are seasoning: a DJ who brakes every other change sounds like a gimmick (E22: `brake`
# took 16 of 39 top picks before this). A plain prior on the move, not a fault.
MOVE_PRIOR = {"brake": 0.8, "wash_out": 0.9}

WEIGHTS = {
    # E21 (reel benchmark): vibe 0.10 → 0.20, timing 0.10 added, the rest scaled by 7/9
    "cut": {
        "tempo": 0.156,
        "key": 0.117,
        "phrase": 0.117,
        "energy": 0.078,
        "groove": 0.117,
        "vocals": 0.078,
        "vibe": 0.20,
        "fit": 0.037,
        "timing": 0.10,
    },
    "overlap": {
        "tempo": 0.117,
        "key": 0.156,
        "phrase": 0.117,
        "energy": 0.039,
        "groove": 0.078,
        "vocals": 0.117,
        "vibe": 0.20,
        "fit": 0.076,
        "timing": 0.10,
    },
}

NAMES = {
    "cut": "Cut",
    "drop_mix": "Drop mix",
    "echo_out": "Echo out",
    "wash_out": "Wash out",
    "brake": "Brake",
    "blend": "Blend",
    "filter_fade": "Filter fade",
}


# --------------------------------------------------------------------------- per-track numbers


@dataclass(frozen=True)
class _Track:
    v: planner.TrackView
    full: float  # FULL_PCT percentile of the bars' mix level
    vocal: list[bool]
    prefix: list[float]  # prefix sums of rms_db
    low_prefix: list[float]  # prefix sums of the low end (the mix level when unknown)


def _pct(xs: list[float], q: float) -> float:
    s = sorted(xs)
    if not s:
        return 0.0
    k = (len(s) - 1) * q / 100.0
    lo = math.floor(k)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def _prefix(xs: list[float]) -> list[float]:
    out = [0.0]
    for x in xs:
        out.append(out[-1] + x)
    return out


def _track(v: planner.TrackView) -> _Track:
    n = len(v.rms_db)
    trim = max(1, n // 20)
    body = v.rms_db[trim : n - trim] or v.rms_db
    return _Track(
        v=v,
        full=_pct(body, FULL_PCT),
        vocal=[planner._vocal(v, i) for i in range(n)],
        prefix=_prefix(v.rms_db),
        low_prefix=_prefix(list(v.low_db) if v.low_db else list(v.rms_db)),
    )


def _mean(prefix: list[float], i: int, j: int) -> float | None:
    i, j = max(i, 0), min(j, len(prefix) - 1)
    return (prefix[j] - prefix[i]) / (j - i) if j > i else None


def _vibe(a: planner.TrackView, b: planner.TrackView) -> float:
    """Cosine of the two style embeddings, rescaled so the library's 5th percentile is 0 and
    its 95th is 1 (E20: raw cosines between songs run 0.37–0.78)."""
    if not a.style or not b.style:
        return 0.5  # unknown: says nothing either way
    dot = sum(x * y for x, y in zip(a.style, b.style, strict=False))
    return planner._clip((dot - VIBE_COS[0]) / (VIBE_COS[1] - VIBE_COS[0]))


# --------------------------------------------------------------------------- one candidate


@dataclass
class Candidate:
    move: str
    bars: int  # overlap length (0 for cut-like)
    ex: CutPoint
    en: CutPoint
    features: dict[str, Any]
    components: dict[str, float]
    faults: list[str]
    score: float


def _score(comps: dict[str, float], family: str, faults: list[str], prior: float = 1.0) -> float:
    w = WEIGHTS[family]
    s = sum(w[k] * comps[k] for k in w)
    for f in faults:
        s *= FAULTS[f]
    return round(s * prior, 4)


def _timing(exit_position: float, entry_s: float) -> float:
    """Leave A by its middle and enter B in its first minute, as the reels do (E21) and as the
    listening check asked for (E19: late exits sound like the next song of a playlist)."""
    late = max(0.0, exit_position - TIMING_EXIT_UNTIL) / (1.0 - TIMING_EXIT_UNTIL)
    e = max(TIMING_FLOOR, 1.0 - (1.0 - TIMING_FLOOR) * late)
    n = max(TIMING_FLOOR, 1.0 - max(0.0, entry_s - TIMING_ENTRY_UNTIL_S) / 90.0)
    return round(e * n, 4)


def _energy(delta: float, direction: str) -> float:
    scale = planner.ENERGY_SCALE_DB
    if direction == "up":
        return planner._clip((delta + scale / 2) / (1.5 * scale))
    if direction == "down":
        return planner._clip((-delta + scale / 2) / (1.5 * scale))
    return math.exp(-abs(delta) / scale)


def _phrase(kind: str, first_bar_ok: bool) -> float:
    if kind == "section":
        return 1.0
    if kind == "start":
        return 1.0 if first_bar_ok else 0.7
    return 0.8


def _common(
    ta: _Track, tb: _Track, ex: CutPoint, land: int, vibe: float, a_from: int | None = None
) -> dict[str, Any]:
    """`a_from`: the bar A's level is read before (its exit; for overlaps, where B comes in)."""
    a, b = ta.v, tb.v
    gap, fold = planner.tempo_gap(a.bpm, b.bpm)
    a_ref = ex.bar if a_from is None else a_from
    a_ref_lvl = _mean(ta.prefix, a_ref - WINDOW, a_ref)
    a_lvl = _mean(ta.prefix, ex.bar - WINDOW, ex.bar)
    b_lvl = _mean(tb.prefix, land, land + WINDOW)
    a_low = _mean(ta.low_prefix, ex.bar - WINDOW, ex.bar)
    b_low = _mean(tb.low_prefix, land, land + WINDOW)
    return {
        "bpm_a": a.bpm,
        "bpm_b": b.bpm,
        "bpm_gap_pct": gap,
        "tempo_fold": fold,
        "camelot_a": a.camelot,
        "camelot_b": b.camelot,
        "camelot_distance": planner.camelot_distance(a.camelot, b.camelot),
        "key_confidence": round(min(a.key_confidence, b.key_confidence), 4),
        "a_exit_rel_db": round(a_lvl - ta.full, 2) if a_lvl is not None else 0.0,
        "b_land_rel_db": round(b_lvl - tb.full, 2) if b_lvl is not None else 0.0,
        "low_drop_db": round(a_low - b_low, 2) if a_low is not None and b_low is not None else 0.0,
        "energy_delta_db": round(b_lvl - a_ref_lvl, 2)
        if a_ref_lvl is not None and b_lvl is not None
        else 0.0,
        "lufs_gap": round(b.lufs - a.lufs, 2) if a.lufs is not None and b.lufs is not None else 0.0,
        "a_sings_at_exit": ta.vocal[ex.bar - 1] if ex.bar >= 1 else False,
        "b_vocal_soon": any(tb.vocal[land : land + VOCAL_SOON_BARS]),
        "exit_position": round(ex.bar / a.n_bars, 3),
        "vibe": round(vibe, 4),
    }


def _level_faults(f: dict[str, Any], direction: str) -> list[str]:
    out = []
    d = f["energy_delta_db"]
    against = {"hold": abs(d), "up": -d, "down": d}[direction]
    if against > LEVEL_JUMP_DB:
        out.append("level_jump")
    if abs(f["lufs_gap"]) > LOUDNESS_GAP_LU:
        out.append("loudness_gap")
    return out


def _cut_like(ta, tb, ex, en, move, direction, vibe) -> Candidate | None:
    b = tb.v
    f = _common(ta, tb, ex, en.bar, vibe)
    gap, fold = f["bpm_gap_pct"], f["tempo_fold"]
    before = _mean(tb.prefix, en.bar - WINDOW, en.bar)
    after = _mean(tb.prefix, en.bar, en.bar + WINDOW)
    is_drop = (
        en.bar > 0
        and before is not None
        and after is not None
        and after - before >= DROP_RISE_DB
        and f["b_land_rel_db"] >= -3.0
    )
    if move == "drop_mix" and not is_drop:
        return None
    chopped = bool(ta.vocal[ex.bar - 1] and ta.vocal[ex.bar]) if ex.bar >= 1 else False
    b_mid_line = bool(en.bar > 0 and tb.vocal[en.bar - 1] and tb.vocal[en.bar])
    f |= {
        "entry_position": round(en.bar / b.n_bars, 3),
        "a_line_through": chopped,
        "b_mid_line": b_mid_line,
        "b_drop": is_drop,
        "exit_kind": ex.kind,
        "entry_kind": en.kind,
    }
    faults = []
    if f["low_drop_db"] > THIN_DB:
        faults.append("thin_entry")
    if f["b_land_rel_db"] < QUIET_DB:
        faults.append("sparse_entry")
    if f["a_exit_rel_db"] < QUIET_DB:
        faults.append("quiet_exit")
    if f["a_sings_at_exit"] and not f["b_vocal_soon"]:
        faults.append("vocal_dropout")
    if chopped or b_mid_line:
        faults.append("line_chopped")
    if fold != 1.0:
        faults.append("half_time")
    if abs(gap) > CUT_GAP_PCT:
        faults.append("tempo_gap")
    faults += _level_faults(f, direction)
    dist, conf = f["camelot_distance"], f["key_confidence"]
    if move == "cut":
        fit = 1.0 if abs(gap) <= 2.0 and dist <= 1 else 0.6
    elif move in ("echo_out", "wash_out"):
        fit = 1.0 if f["a_sings_at_exit"] or abs(gap) > 2.0 or dist >= 2 else 0.7
    elif move == "brake":
        fit = 1.0 if f["b_land_rel_db"] >= -3.0 else 0.4
    else:  # drop_mix
        fit = 1.0
    dropout = f["a_sings_at_exit"] and not f["b_vocal_soon"]
    comps = {
        "tempo": round(math.exp(-abs(gap) / 3.0), 4),
        "key": round(planner._key_component(dist, conf), 4),
        "phrase": round((_phrase(ex.kind, False) + _phrase(en.kind, False)) / 2, 4),
        "energy": round(_energy(f["energy_delta_db"], direction), 4),
        "groove": round(math.exp(-max(0.0, f["low_drop_db"]) / THIN_DB), 4),
        "vocals": 1.0 - 0.5 * dropout - 0.5 * chopped,
        "vibe": vibe,
        "fit": fit,
        "timing": _timing(f["exit_position"], en.time_s),
    }
    score = _score(comps, "cut", faults, MOVE_PRIOR.get(move, 1.0))
    return Candidate(move, 0, ex, en, f, comps, faults, score)


def _regular(v: planner.TrackView, i: int, j: int) -> bool:
    """Do downbeats i..j span (j - i) bars of the track's tempo, within GRID_TOL_BEATS?"""
    if j >= len(v.downbeats):
        return False
    beat = 60.0 / v.bpm
    return abs((v.downbeats[j] - v.downbeats[i]) - 4 * (j - i) * beat) <= GRID_TOL_BEATS * beat


def _overlap(ta, tb, ex, en, move, bars, direction, vibe) -> Candidate | None:
    a, b = ta.v, tb.v
    gap, fold = planner.tempo_gap(a.bpm, b.bpm)
    if fold != 1.0 or abs(gap) > BLEND_GAP_PCT:
        return None
    if bars * 4 * 60.0 / a.bpm > MAX_OVERLAP_S:
        return None
    if any(s is not None and s > GRID_STEADY for s in (a.grid_spread, b.grid_spread)):
        return None  # an unsteady grid can't hold two songs in step
    start = ex.bar - bars  # A's bar where B comes in
    land = en.bar + bars  # B's bar when A is gone
    if start < math.ceil(planner.EXIT_FROM * a.n_bars) or land + 16 > b.n_bars:
        return None
    if not (_regular(a, start, ex.bar) and _regular(b, en.bar, land)):
        return None  # a missed downbeat: bar numbers there don't match time
    f = _common(ta, tb, ex, land, vibe, a_from=start)
    clash = sum(1 for i in range(bars) if ta.vocal[start + i] and tb.vocal[en.bar + i])
    hole = [max(a.rms_db[start + i] - ta.full, b.rms_db[en.bar + i] - tb.full) for i in range(bars)]
    phrase_in = start in set(a.phrase_starts) | set(a.sections)
    f |= {
        "overlap_bars": bars,
        "a_overlap_from_bar": start,
        "b_land_bar": land,
        "entry_position": round(en.bar / b.n_bars, 3),
        "vocal_clash_bars": clash,
        "overlap_rel_db": round(sum(hole) / len(hole), 2),
        # A fades out over the second half: what is left is B alone
        "b_second_half_rel_db": round(
            sum(b.rms_db[en.bar + i] - tb.full for i in range(bars // 2, bars))
            / (bars - bars // 2),
            2,
        ),
        "exit_kind": ex.kind,
        "entry_kind": en.kind,
        "overlap_on_phrase": phrase_in,
    }
    faults = []
    if f["overlap_rel_db"] < QUIET_DB or f["b_second_half_rel_db"] < QUIET_DB:
        faults.append("energy_hole")
    if f["b_land_rel_db"] < QUIET_DB:
        faults.append("sparse_entry")
    if f["low_drop_db"] > THIN_DB:
        faults.append("thin_entry")
    if clash > bars / 4:
        faults.append("vocal_clash")
    if abs(gap) > STRETCH_FAR_PCT:
        faults.append("stretch_far")
    faults += _level_faults(f, direction)
    dist, conf = f["camelot_distance"], f["key_confidence"]
    if dist >= 3 and conf >= planner.KEY_CONFIDENT / 2:
        faults.append("key_clash")
    phrase = (_phrase(ex.kind, False) + _phrase(en.kind, True)) / 2
    comps = {
        "tempo": round(math.exp(-abs(gap) / 6.0), 4),
        "key": round(planner._key_component(dist, conf), 4),
        "phrase": round(phrase * (1.0 if phrase_in else 0.6), 4),
        "energy": round(_energy(f["energy_delta_db"], direction), 4),
        "groove": round(math.exp(-max(0.0, f["low_drop_db"]) / THIN_DB), 4),
        "vocals": round(1.0 - clash / bars, 4),
        "vibe": vibe,
        "fit": 1.0 if move == "blend" or f["a_exit_rel_db"] >= QUIET_DB else 0.8,
        "timing": _timing(f["exit_position"], en.time_s),
    }
    return Candidate(move, bars, ex, en, f, comps, faults, _score(comps, "overlap", faults))


# --------------------------------------------------------------------------- primitives, why


def _fade(deck: str, s: float, e: float, up: bool) -> Primitive:
    lo, hi = (0.0, 1.0) if up else (1.0, 0.0)
    return Primitive(deck, "gain", s, e, {"from": lo, "to": hi, "curve": "equal_power"})


def _low(deck: str, s: float, up: bool) -> Primitive:
    lo, hi = (-80.0, 0.0) if up else (0.0, -80.0)
    return Primitive(deck, "eq", s, s + 0.25, {"band": "low", "from_db": lo, "to_db": hi})


def _hpf(s: float, e: float, to_hz: float) -> Primitive:
    return Primitive("A", "filter", s, e, {"type": "hpf", "from_hz": 20.0, "to_hz": to_hz})


def primitives(c: Candidate, a: planner.TrackView, b: planner.TrackView) -> tuple[Primitive, ...]:
    start0 = Primitive("B", "start", 0.0, params={"from_s": c.en.time_s})
    stop = Primitive("A", "stop", 0.0)
    if c.move == "cut":
        return (stop, start0)
    if c.move == "drop_mix":
        return (_hpf(-4.0, 0.0, 400.0), stop, start0)
    if c.move == "echo_out":
        echo = {"delay_beats": 0.5, "feedback": 0.55, "wet": 0.8}
        return (Primitive("A", "echo", -2.0, 6.0, echo), _hpf(-2.0, 6.0, 1000.0), stop, start0)
    if c.move == "wash_out":
        return (
            Primitive("A", "echo", -2.0, 8.0, {"delay_beats": 0.75, "feedback": 0.6, "wet": 0.6}),
            Primitive("A", "reverb", -2.0, 8.0, {"room_size": 0.9, "damping": 0.4, "wet": 0.5}),
            _hpf(-4.0, 8.0, 2000.0),
            stop,
            start0,
        )
    if c.move == "brake":
        return (Primitive("A", "brake", -2.0, 0.0), stop, start0)
    beats = 4.0 * c.bars
    ratio = round(a.bpm / b.bpm, 6)  # B at A's tempo during the overlap
    prims = [Primitive("B", "start", -beats, params={"from_s": c.en.time_s})]
    if abs(ratio - 1.0) > 0.002:
        prims += [
            Primitive("B", "stretch", 0.0, beats, {"from_ratio": ratio, "to_ratio": ratio}),
            Primitive("B", "stretch", beats, beats + 8.0, {"from_ratio": ratio, "to_ratio": 1.0}),
        ]
    if c.move == "blend":
        half = -beats / 2
        prims += [
            _fade("B", -beats, half, up=True),
            _fade("A", half, 0.0, up=False),
            _low("B", half, up=True),
            _low("A", half, up=False),
        ]
    else:  # filter_fade
        prims += [
            _fade("B", -beats, -beats / 2, up=True),
            _low("B", -0.25, up=True),
            _hpf(-beats, 0.0, 1500.0),
            _fade("A", -8.0, 0.0, up=False),
        ]
    prims.append(stop)
    return tuple(prims)


FAULT_WORDS = {
    "thin_entry": "B's drums drop out",
    "sparse_entry": "B comes in on a quiet stretch",
    "quiet_exit": "A leaves from a quiet stretch",
    "energy_hole": "both songs are quiet in the overlap",
    "vocal_dropout": "A's singing gives way to no vocals",
    "line_chopped": "a vocal line is cut mid-way",
    "half_time": "the tempos match only at half time",
    "tempo_gap": "a tempo jump",
    "stretch_far": "B is stretched a lot",
    "key_clash": "the keys clash under the overlap",
    "vocal_clash": "both songs sing at once",
    "level_jump": "the level jumps",
    "loudness_gap": "the songs differ in loudness",
}


def _why(c: Candidate, a: planner.TrackView, b: planner.TrackView) -> str:
    f = c.features
    mm = planner._mmss
    if c.bars:
        head = (
            f"{NAMES[c.move]} over {c.bars} bars: B from bar {c.en.bar} ({mm(c.en.time_s)}) "
            f"under A bars {f['a_overlap_from_bar']}–{c.ex.bar}, A gone at {mm(c.ex.time_s)}"
        )
    else:
        drop = ", its drop" if f.get("b_drop") else ""
        head = (
            f"{NAMES[c.move]} at A bar {c.ex.bar} ({mm(c.ex.time_s)}) into B bar "
            f"{c.en.bar} ({mm(c.en.time_s)}{drop})"
        )
    tempo = f"{a.bpm:.0f} → {b.bpm:.0f} BPM ({f['bpm_gap_pct']:+.1f}%"
    if f["tempo_fold"] != 1.0:
        tempo += ", at " + ("half" if f["tempo_fold"] == 2.0 else "double") + " time"
    tempo += ")"
    parts = [
        head,
        f"keys {a.camelot} → {b.camelot} ({planner._key_words(f['camelot_distance'])})",
        tempo,
    ]
    if a.style and b.style:
        parts.append(f"vibe match {f['vibe']:.2f}")
    if c.faults:
        parts.append("but " + ", ".join(FAULT_WORDS[x] for x in c.faults))
    return "; ".join(parts) + "."


# --------------------------------------------------------------------------- planning


def _blend_entries(b: planner.TrackView) -> list[CutPoint]:
    return planner._points(b, 0, int(BLEND_ENTRY_UNTIL * b.n_bars))


def candidates(
    a: planner.TrackView, b: planner.TrackView, direction: str = "hold"
) -> list[Candidate]:
    """Every rule-2 candidate from A to B, best first (scores only, no Plan objects yet).
    Raises RouteBlocked for a pair the route rules forbid."""
    reason = planner.block_reason(a.labels, b.labels)
    if reason:
        raise planner.RouteBlocked(reason)
    ta, tb = _track(a), _track(b)
    vibe = _vibe(a, b)
    out: list[Candidate] = []
    blend_entries = _blend_entries(b)
    for ex in planner.exit_points(a):
        for en in planner.entry_points(b):
            for move in CUT_LIKE:
                c = _cut_like(ta, tb, ex, en, move, direction, vibe)
                if c:
                    out.append(c)
        for en in blend_entries:
            for move, lengths in OVERLAP.items():
                for bars in lengths:
                    c = _overlap(ta, tb, ex, en, move, bars, direction, vibe)
                    if c:
                        out.append(c)
    out.sort(key=lambda c: (-c.score, c.move, c.bars, c.ex.bar, c.en.bar))
    return out


def to_plan(c: Candidate, a: planner.TrackView, b: planner.TrackView, direction: str) -> Plan:
    return Plan(
        planner_version=VERSION,
        a=a.track_id,
        b=b.track_id,
        move=c.move,
        exit=c.ex,
        entry=c.en,
        primitives=primitives(c, a, b),
        features={**c.features, "direction": direction, "faults": list(c.faults)},
        components=c.components,
        score=c.score,
        why=_why(c, a, b),
        inputs={"a": a.stamps, "b": b.stamps},
        labels={"a": planner._labels_dict(a.labels), "b": planner._labels_dict(b.labels)},
    )


def plan_pair(
    a: planner.TrackView, b: planner.TrackView, direction: str = "hold", limit: int | None = None
) -> list[Plan]:
    """Every rule-2 plan from A to B (or the best `limit`), best first."""
    cands = candidates(a, b, direction)
    if limit is not None:
        cands = cands[:limit]
    return [to_plan(c, a, b, direction) for c in cands]
