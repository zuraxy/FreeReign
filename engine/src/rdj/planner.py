"""Rule planner, `rule-1` (ENG-005): enumerate `cut` and `echo_out` plans from song A to song B and
score them with the D6 features. This is the baseline every later planner must beat (D13).
`rule-2` (`rdj/rule2.py`, ENG-030/034) is the default since 15 Dec; `plan_pair` and
`next_tracks` take a `version` to run either. This module keeps the shared parts: TrackView,
loading, route rules, cut points.

Pipeline (D4): load each track's light-tier results into a `TrackView` (overrides win, D10) →
check the MVP route rules (ENG-025) → enumerate exit points in A and entry points in B, always at
analyzed phrase or section starts → score every (exit, entry, move) → templated "why".

Scoring: every component is in 0..1 and the score is their weighted sum (weights per move, in
`WEIGHTS`). Thresholds are here, not in the analyzers, so tuning them needs no re-analysis.
Changing enumeration, components or weights changes what a plan is: bump `PLANNER_VERSION`.

Not yet used (no move needs them): the low end (`energy.low_db`, for overlapping moves such as
`blend`) and LUFS beyond reporting (the renderer matches loudness).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any

from rdj.labels import OPM, TrackLabels
from rdj.plan import CutPoint, Plan, Primitive
from rdj.store import Library

RULE_1 = "rule-1"
PLANNER_VERSION = "rule-2"  # the default planner (rule2.VERSION)
VERSIONS = (RULE_1, "rule-2")
MOVES = ("cut", "echo_out")  # rule-1's moves
WORDPLAY_MOVES = frozenset({"wordplay_cut", "toneplay_cut"})  # D6; not built yet (ENG-011)
LIGHT_ANALYZERS = ("beats", "key", "energy", "structure")

# Where cuts may happen, as shares of each track's bars.
EXIT_FROM = 0.25  # leave A after its first quarter...
EXIT_MIN_BARS_LEFT = 4  # ...and before its last 4 bars
ENTRY_UNTIL = 0.6  # enter B in its first 60%...
ENTRY_MIN_BARS_LEFT = 16  # ...with at least 16 bars left to play
ENERGY_BARS = 4  # bars compared on each side of the cut

# A bar "has vocals" when the vocal stem is above this level and not far under the instrumental.
VOCAL_ON_DB = -32.0
VOCAL_UNDER_INST_DB = 18.0
KEY_CONFIDENT = 0.1  # key confidence at which a key counts fully (E14: median 0.08)
TEMPO_SCALE_PCT = 6.0  # tempo component = exp(-|gap| / this)
ENERGY_SCALE_DB = 6.0

WEIGHTS: dict[str, dict[str, float]] = {
    # A hard cut exposes tempo and key at once: the beat must keep going.
    "cut": {
        "tempo": 0.25,
        "key": 0.20,
        "phrase": 0.20,
        "vocals": 0.20,
        "energy": 0.10,
        "placement": 0.05,
    },
    # The echo tail covers tempo and key gaps, so where the cut falls matters more.
    "echo_out": {
        "tempo": 0.10,
        "key": 0.10,
        "phrase": 0.25,
        "vocals": 0.25,
        "energy": 0.15,
        "placement": 0.15,
    },
}

ECHO = {"delay_beats": 0.5, "feedback": 0.55, "wet": 0.8, "from_beat": -1.0, "tail_beats": 4.0}


class RouteBlocked(ValueError):
    """The MVP route rules forbid this pair."""


class MissingAnalysis(ValueError):
    """A track lacks a light-tier result the planner needs."""


@dataclass(frozen=True)
class TrackView:
    """What the planner knows about one track. Bar i starts at downbeats[i]."""

    track_id: str
    label: str
    bpm: float
    downbeats: list[float]
    camelot: str
    key_confidence: float
    lufs: float | None
    rms_db: list[float]
    vocals_db: list[float] | None
    instrumental_db: list[float] | None
    sections: list[int]
    phrase_starts: list[int]
    labels: TrackLabels
    stamps: dict[str, dict[str, Any]]
    duration_s: float | None = None
    low_db: list[float] | None = None  # per-bar low end (< 150 Hz), from `energy`
    style: list[float] | None = None  # unit-length style embedding (ENG-004b), if analyzed
    grid_spread: float | None = None  # beats' `ibi_spread`: ~0 = a steady beat grid

    @property
    def n_bars(self) -> int:
        return len(self.downbeats)


# --------------------------------------------------------------------------- pure helpers

_CAMELOT = re.compile(r"^(1[0-2]|[1-9])([AB])$")


def camelot_distance(a: str, b: str) -> int:
    """Steps on the Camelot wheel: around the wheel, plus one to switch minor/major (A/B)."""
    ma, mb = _CAMELOT.match(a), _CAMELOT.match(b)
    if not ma or not mb:
        raise ValueError(f"not a Camelot code: {a!r} / {b!r}")
    diff = abs(int(ma[1]) - int(mb[1]))
    return min(diff, 12 - diff) + (ma[2] != mb[2])


def tempo_gap(bpm_a: float, bpm_b: float) -> tuple[float, float]:
    """(Gap in % of B's tempo against A's, after folding B by ½, 1 or 2; the fold used).
    A beat tracker may report half or double time, and DJs mix 80 into 160 the same way."""
    fold = min((0.5, 1.0, 2.0), key=lambda f: abs(math.log((bpm_b / f) / bpm_a)))
    return round((bpm_b / fold / bpm_a - 1.0) * 100.0, 2) + 0.0, fold  # + 0.0: no "-0.0"


def block_reason(a: TrackLabels, b: TrackLabels) -> str | None:
    """Owner rule (6 Dec): no transition joins an OPM track and a non-OPM one in the MVP."""
    if (a.scene == OPM) != (b.scene == OPM):
        return (
            f"OPM and non-OPM don't mix in the MVP (A is {a.scene}, B is {b.scene}; "
            "owner rule, 6 Dec; relabel with `scene` in overrides.json)"
        )
    return None


def allowed_moves(a: TrackLabels, b: TrackLabels) -> set[str]:
    """Owner rule (6 Dec): mixed-language tracks get beat-led moves, no wordplay."""
    moves = set(MOVES) | set(WORDPLAY_MOVES)
    if a.mixed_language or b.mixed_language:
        moves -= WORDPLAY_MOVES
    return moves


def _points(v: TrackView, lo: int, hi: int) -> list[CutPoint]:
    sections = set(v.sections)
    bars = sorted({b for b in (*v.phrase_starts, *v.sections) if lo <= b <= hi and b < v.n_bars})
    return [
        CutPoint(b, v.downbeats[b], "start" if b == 0 else "section" if b in sections else "phrase")
        for b in bars
    ]


def exit_points(a: TrackView) -> list[CutPoint]:
    return _points(a, math.ceil(EXIT_FROM * a.n_bars), a.n_bars - EXIT_MIN_BARS_LEFT)


def entry_points(b: TrackView) -> list[CutPoint]:
    return _points(b, 0, min(int(ENTRY_UNTIL * b.n_bars), b.n_bars - ENTRY_MIN_BARS_LEFT))


def _vocal(v: TrackView, bar: int) -> bool:
    if v.vocals_db is None or not 0 <= bar < len(v.vocals_db):
        return False
    inst = v.instrumental_db[bar] if v.instrumental_db else -120.0
    return v.vocals_db[bar] > VOCAL_ON_DB and v.vocals_db[bar] > inst - VOCAL_UNDER_INST_DB


def _mean(xs: list[float]) -> float | None:
    return sum(xs) / len(xs) if xs else None


def _clip(x: float) -> float:
    return min(max(x, 0.0), 1.0)


def _mmss(t: float) -> str:
    m, s = divmod(int(round(t)), 60)
    return f"{m}:{s:02d}"


def _key_words(d: int) -> str:
    return {0: "same key", 1: "neighbors on the wheel", 2: "two steps apart"}.get(
        d, f"a clash, {d} steps apart"
    )


# --------------------------------------------------------------------------- scoring


def _features(a: TrackView, b: TrackView, ex: CutPoint, en: CutPoint) -> dict[str, Any]:
    gap, fold = tempo_gap(a.bpm, b.bpm)
    before = _mean(a.rms_db[max(0, ex.bar - ENERGY_BARS) : ex.bar])
    after = _mean(b.rms_db[en.bar : en.bar + ENERGY_BARS])
    return {
        "bpm_a": a.bpm,
        "bpm_b": b.bpm,
        "bpm_gap_pct": gap,
        "tempo_fold": fold,
        "camelot_a": a.camelot,
        "camelot_b": b.camelot,
        "camelot_distance": camelot_distance(a.camelot, b.camelot),
        "key_confidence": round(min(a.key_confidence, b.key_confidence), 4),
        "a_vocal_through": _vocal(a, ex.bar - 1) and _vocal(a, ex.bar),
        "b_vocal_through": en.bar > 0 and _vocal(b, en.bar - 1) and _vocal(b, en.bar),
        "b_entry_vocal": _vocal(b, en.bar),
        "energy_delta_db": round(after - before, 2)
        if before is not None and after is not None
        else 0.0,
        "lufs_delta": round(b.lufs - a.lufs, 2)
        if a.lufs is not None and b.lufs is not None
        else None,
        "exit_kind": ex.kind,
        "entry_kind": en.kind,
        "exit_position": round(ex.bar / a.n_bars, 3),
        "entry_position": round(en.bar / b.n_bars, 3),
    }


def _key_component(distance: int, confidence: float) -> float:
    compat = {0: 1.0, 1: 0.85, 2: 0.5}.get(distance, _clip(1.0 - distance / 4.0))
    trust = _clip(confidence / KEY_CONFIDENT)
    return trust * compat + (1.0 - trust) * 0.5  # an unsure key says little either way


def _components(f: dict[str, Any], direction: str) -> dict[str, float]:
    strong = {"start", "section"}
    n_strong = (f["exit_kind"] in strong) + (f["entry_kind"] in strong)
    delta = f["energy_delta_db"]
    if direction == "up":
        energy = _clip((delta + ENERGY_SCALE_DB / 2) / (1.5 * ENERGY_SCALE_DB))
    elif direction == "down":
        energy = _clip((-delta + ENERGY_SCALE_DB / 2) / (1.5 * ENERGY_SCALE_DB))
    else:
        energy = math.exp(-abs(delta) / ENERGY_SCALE_DB)
    late_exit = _clip((f["exit_position"] - EXIT_FROM) / 0.5)
    early_entry = _clip(1.0 - f["entry_position"] / ENTRY_UNTIL)
    return {
        "tempo": round(math.exp(-abs(f["bpm_gap_pct"]) / TEMPO_SCALE_PCT), 4),
        "key": round(_key_component(f["camelot_distance"], f["key_confidence"]), 4),
        "phrase": (0.5, 0.75, 1.0)[n_strong],
        "vocals": 1.0 - 0.5 * f["a_vocal_through"] - 0.5 * f["b_vocal_through"],
        "energy": round(energy, 4),
        "placement": round(0.5 * late_exit + 0.5 * early_entry, 4),
    }


def _primitives(move: str, entry: CutPoint) -> tuple[Primitive, ...]:
    start_b = Primitive("B", "start", 0.0, params={"from_s": entry.time_s})
    if move == "cut":
        return (Primitive("A", "stop", 0.0), start_b)
    if move == "echo_out":
        tail = ECHO["tail_beats"]
        return (
            Primitive(
                "A",
                "echo",
                ECHO["from_beat"],
                tail,
                {k: ECHO[k] for k in ("delay_beats", "feedback", "wet")},
            ),
            Primitive(
                "A",
                "filter",
                ECHO["from_beat"],
                tail,
                {"type": "hpf", "from_hz": 20.0, "to_hz": 1000.0},
            ),
            Primitive("A", "stop", 0.0),
            start_b,
        )
    raise ValueError(f"no primitives for move {move!r}")


def _why(move: str, a: TrackView, b: TrackView, ex: CutPoint, en: CutPoint, f: dict) -> str:
    where_a = {"section": ", a section change", "phrase": ", a phrase start"}.get(ex.kind, "")
    where_b = {"start": ", its first downbeat", "section": ", a section start"}.get(en.kind, "")
    tempo = f"{a.bpm:.0f} → {b.bpm:.0f} BPM ({f['bpm_gap_pct']:+.1f}%"
    if f["tempo_fold"] != 1.0:
        tempo += ", counting B at " + ("half" if f["tempo_fold"] == 2.0 else "double") + " time"
    tempo += ")"
    delta = f["energy_delta_db"]
    energy = (
        "energy level"
        if abs(delta) < 1.5
        else f"energy {'up' if delta > 0 else 'down'} {abs(delta):.0f} dB"
    )
    name = {"cut": "Cut", "echo_out": "Echo out"}[move]
    parts = [
        f"{name} at A bar {ex.bar} ({_mmss(ex.time_s)}{where_a}) into B bar {en.bar} "
        f"({_mmss(en.time_s)}{where_b})",
        f"keys {a.camelot} → {b.camelot} ({_key_words(f['camelot_distance'])}"
        + (", unsure" if f["key_confidence"] < KEY_CONFIDENT / 4 else "")
        + ")",
        tempo,
        energy,
    ]
    if f["a_vocal_through"]:
        parts.append("A's vocal line runs through the cut")
    if f["b_vocal_through"]:
        parts.append("B comes in mid-line")
    return "; ".join(parts) + "."


# --------------------------------------------------------------------------- planning


def _labels_dict(lab: TrackLabels) -> dict[str, Any]:
    return {"scene": lab.scene, "mixed_language": lab.mixed_language}


def plan_pair(
    a: TrackView,
    b: TrackView,
    direction: str = "hold",
    version: str | None = None,
    limit: int | None = None,
) -> list[Plan]:
    """Every plan from A to B (or the best `limit`), best first, by `version` (default
    PLANNER_VERSION). Raises RouteBlocked for a forbidden pair."""
    if direction not in ("hold", "up", "down"):
        raise ValueError("direction must be hold, up or down")
    version = version or PLANNER_VERSION
    if version not in VERSIONS:
        raise ValueError(f"unknown planner {version!r}; known: {', '.join(VERSIONS)}")
    if version != RULE_1:
        from rdj import rule2

        return rule2.plan_pair(a, b, direction, limit)
    return _rule1(a, b, direction)[:limit]


def _rule1(a: TrackView, b: TrackView, direction: str) -> list[Plan]:
    reason = block_reason(a.labels, b.labels)
    if reason:
        raise RouteBlocked(reason)
    moves = [m for m in MOVES if m in allowed_moves(a.labels, b.labels)]
    plans = []
    for ex in exit_points(a):
        for en in entry_points(b):
            f = _features(a, b, ex, en)
            comps = _components(f, direction)
            for move in moves:
                w = WEIGHTS[move]
                plans.append(
                    Plan(
                        planner_version=RULE_1,
                        a=a.track_id,
                        b=b.track_id,
                        move=move,
                        exit=ex,
                        entry=en,
                        primitives=_primitives(move, en),
                        features={**f, "direction": direction},
                        components=comps,
                        score=round(sum(w[k] * comps[k] for k in w), 4),
                        why=_why(move, a, b, ex, en, f),
                        inputs={"a": a.stamps, "b": b.stamps},
                        labels={"a": _labels_dict(a.labels), "b": _labels_dict(b.labels)},
                    )
                )
    # Deterministic order: score, then a fixed tie-break.
    plans.sort(key=lambda p: (-p.score, p.move, p.exit.bar, p.entry.bar))
    return plans


def next_tracks(
    a: TrackView,
    pool: list[TrackView],
    k: int = 10,
    direction: str = "hold",
    version: str | None = None,
) -> list[Plan]:
    """The best plan into each other track in `pool`, best first, top `k`. Pairs the route rules
    forbid are skipped. Feeds the reel metric's hit@10 (ENG-009) and later the compass."""
    best = []
    for b in pool:
        if b.track_id == a.track_id or block_reason(a.labels, b.labels):
            continue
        plans = plan_pair(a, b, direction, version=version, limit=1)
        if plans:
            best.append(plans[0])
    best.sort(key=lambda p: (-p.score, p.b))
    return best[:k]


# --------------------------------------------------------------------------- loading


def load_view(library: Library, track_id: str, labels: dict[str, TrackLabels]) -> TrackView:
    """A track's light-tier results as a TrackView. `overrides.json` wins (D10): `bpm` (number)
    and `key` (Camelot code, e.g. "8A"; counts as fully confident)."""
    rec = library.load_track(track_id)
    if rec is None:
        raise MissingAnalysis(f"{track_id}: no such track")
    res = {n: library.load_analysis(track_id, n) for n in LIGHT_ANALYZERS}
    missing = [n for n, r in res.items() if not r]
    if missing:
        raise MissingAnalysis(
            f"{track_id}: no {', '.join(missing)} result (run `rdj analyze --tier light`)"
        )
    beats, key, energy, structure = (res[n] for n in LIGHT_ANALYZERS)
    o = library.load_overrides(track_id)
    camelot, confidence = key["camelot"], float(key.get("confidence") or 0.0)
    if o.get("key"):
        if not _CAMELOT.match(str(o["key"])):
            raise ValueError(f"{track_id}: overrides.json key must be a Camelot code like 8A")
        camelot, confidence = str(o["key"]), 1.0
    bpm = float(o["bpm"]) if o.get("bpm") else float(beats.get("bpm") or 0.0)
    if bpm <= 0:
        raise MissingAnalysis(f"{track_id}: no BPM (too few beats)")
    return TrackView(
        track_id=track_id,
        label=f"{rec.get('artists', '?')} - {rec.get('title', '?')}",
        bpm=bpm,
        downbeats=list(beats["downbeats"]),
        camelot=camelot,
        key_confidence=confidence,
        lufs=energy.get("lufs"),
        rms_db=list(energy["rms_db"]),
        vocals_db=energy.get("vocals_db"),
        instrumental_db=energy.get("instrumental_db"),
        sections=[s["start_bar"] for s in structure.get("sections", [])],
        phrase_starts=list(structure.get("phrase_starts", [])),
        labels=labels[track_id],
        stamps={n: r["stamp"] for n, r in res.items()},
        duration_s=beats.get("duration_s"),
        low_db=energy.get("low_db"),
        style=_style(library, track_id),
        grid_spread=beats.get("ibi_spread"),
    )


STYLE_ANALYZER = "style"  # ENG-004b


def _style(library: Library, track_id: str) -> list[float] | None:
    """The track's unit-length style embedding, when the `style` analyzer has run on it."""
    res = library.load_analysis(track_id, STYLE_ANALYZER)
    emb = (res or {}).get("embedding")
    if not emb:
        return None
    norm = math.sqrt(sum(x * x for x in emb)) or 1.0
    return [x / norm for x in emb]
