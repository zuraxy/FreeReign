"""The experimental transition plan, schema `mix-1` (ENG-041/045/046), and its compiler.

Schema 1 (`plan.py`) stays what it is: one move, one swap, one constant beat. This schema
separates the things a listener hears change: when B first sounds, when it takes the low end,
when it takes the lead, when A's dry signal ends, and when B is back at its own speed and level.

**One clock.** Time 0 is the *reveal*: A's anchor downbeat and B's anchor downbeat sound
together there. Action times are beats of A's local tempo around the reveal, before and after it
(so beat -8 is two bars before). A always plays at its own speed. B plays at `rate` = B's beat /
A's beat while both are heard, then ramps to 1 over `ramp_beats` of its own beats. `SourceMap`
is the only place that knows this; previews, checks, exports and the player use it instead of
projecting B's native speed backwards.

**The compiler refuses, never repairs.** `compile_plan` turns a plan into whole output samples or
raises `IllegalPlan` with a code: a launch before B's audio starts, a pickup that would be
chopped, two bass lines at once or none without a stated reason, an effect fed by silence, a
tail without an end, a stem route without usable stems, unmatched drums together, contradictory
automation. Exceptions a planner wants on purpose are declared in `intent`.

`plan_id` covers everything audible, including the renderer's version; scores, features and
reasons stay outside it.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass, field, fields
from typing import Any

import numpy as np

from rdj.plan import Plan, Primitive

SCHEMA = "mix-1"
RENDERER = "mix-render-1"  # bump when the same plan would sound different
SR = 44_100
PRE_BEATS = 1.0  # A's original, before the first thing happens
SETTLE_BEATS = 16.0  # B's level returns home over this, after its speed has
MAX_OVERLAP_S = 32.0
UNMATCHED_BEATS = 1.0  # B's unmatched drums may touch A's for at most this
TAIL_BEATS = 16.0
DRIFT_OK_S = 0.004  # a tempo difference that moves the beats less than this needs no stretch
AUDIBLE = 0.1  # gains under this (-20 dB) don't count as playing
LOW_ON_DB = -12.0
LOW_OVERLAP_BEATS = 0.75
LOW_GAP_BEATS = 1.0
ROUTES = ("full", "instrumental", "vocals")
KINDS = {"A": {"gain", "eq", "filter", "echo", "route"}, "B": {"gain", "eq", "route"}}
DEFAULTS = {"gain": 1.0, "eq": 0.0}


class IllegalPlan(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code


@dataclass(frozen=True)
class Anchor:
    bar: int
    time_s: float  # where the beat is heard: the local grid on the attacks
    tracked_s: float  # the analyzer's downbeat, for reference
    kind: str  # start | section | phrase | downbeat


@dataclass(frozen=True)
class MixPlan:
    planner_version: str
    a: str
    b: str
    technique: str  # cut | bridge | reset
    steps: tuple[str, ...]  # prepare:…, transfer:…, resolve:…
    reveal_a: Anchor
    reveal_b: Anchor
    beat_a_s: float
    beat_b_s: float
    matched: bool  # B is held at A's tempo until `ramp_beat`
    launch_beat: float  # B's first sample
    stop_beat: float  # A's last dry sample
    ramp_beat: float
    ramp_beats: float
    actions: tuple[Primitive, ...]
    low: tuple[tuple[float, float, str], ...]  # who owns the low end, beat by beat
    lead: tuple[tuple[float, float, str], ...]  # who owns the lead
    b_gain_db: float = 0.0  # held until A is gone, then home
    pickup_s: float = 0.0  # seconds of B before its anchor that must not be lost
    intent: tuple[tuple[float, float, str, str], ...] = ()  # (from, to, what, why)
    features: dict[str, Any] = field(default_factory=dict)
    components: dict[str, float] = field(default_factory=dict)
    score: float = 0.0
    why: str = ""
    inputs: dict[str, Any] = field(default_factory=dict)
    labels: dict[str, Any] = field(default_factory=dict)
    fallback: dict[str, Any] | None = None  # {"of": plan_id, "reason": …}
    schema: str = SCHEMA

    @property
    def rate(self) -> float:
        """B's speed under A, before deciding whether it is worth a stretch."""
        return self.beat_b_s / self.beat_a_s if self.matched else 1.0

    def out_before_reveal(self, source_s: float) -> float:
        """Output seconds that `source_s` of B before its anchor take."""
        return source_s / self.rate

    @property
    def plan_id(self) -> str:
        keep = (
            "schema planner_version a b technique reveal_a reveal_b beat_a_s beat_b_s matched "
            "launch_beat stop_beat ramp_beat ramp_beats actions b_gain_db"
        ).split()
        d = asdict(self)
        core = {"renderer": RENDERER, **{k: d[k] for k in keep}}
        blob = json.dumps(core, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(blob).hexdigest()[:16]

    def to_dict(self) -> dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "move": self.technique,
            **json.loads(json.dumps(asdict(self))),
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> MixPlan:
        if d.get("schema") != SCHEMA:
            raise ValueError(f"not a {SCHEMA} plan: schema {d.get('schema')!r}")
        known = {f.name for f in fields(cls)}
        unknown = set(d) - known - {"plan_id", "move"}
        if unknown:
            raise ValueError(f"unknown plan fields: {', '.join(sorted(unknown))}")
        v = {k: x for k, x in d.items() if k in known}
        tuples = lambda xs: tuple(tuple(x) for x in xs)  # noqa: E731
        return cls(
            **{
                **v,
                "steps": tuple(v["steps"]),
                "reveal_a": Anchor(**v["reveal_a"]),
                "reveal_b": Anchor(**v["reveal_b"]),
                "actions": tuple(Primitive(**p) for p in v["actions"]),
                "low": tuples(v["low"]),
                "lead": tuples(v["lead"]),
                "intent": tuples(v.get("intent", ())),
            }
        )


def load_plan(d: dict[str, Any]) -> Plan | MixPlan:
    """A saved plan of either schema."""
    from rdj.replay import plan_from_dict

    if d.get("schema") == 1:
        return plan_from_dict(d)
    if d.get("schema") == SCHEMA:
        return MixPlan.from_dict(d)
    raise ValueError(f"unknown plan schema {d.get('schema')!r}")


# --------------------------------------------------------------------------- clock


@dataclass(frozen=True)
class SourceMap:
    """Output seconds (0 = the reveal) ↔ a deck's own seconds. Constant `rate` until
    `ramp_start_s`, then the speed moves linearly (in source samples) to 1 over `ramp_src_s`
    source seconds, then 1."""

    anchor_s: float
    rate: float = 1.0
    ramp_start_s: float = 0.0
    ramp_src_s: float = 0.0

    @property
    def _ramp_src0(self) -> float:
        return self.anchor_s + self.rate * self.ramp_start_s

    @property
    def ramp_out_s(self) -> float:
        if self.rate == 1.0 or self.ramp_src_s == 0:
            return self.ramp_src_s
        return self.ramp_src_s / (1.0 - self.rate) * math.log(1.0 / self.rate)

    @property
    def ramp_end_s(self) -> float:
        return self.ramp_start_s + self.ramp_out_s

    def to_src(self, t: float) -> float:
        if self.rate == 1.0:
            return self.anchor_s + t
        if t <= self.ramp_start_s:
            return self.anchor_s + self.rate * t
        if t >= self.ramp_end_s:
            return self._ramp_src0 + self.ramp_src_s + (t - self.ramp_end_s)
        k = (1.0 - self.rate) / self.ramp_src_s
        return self._ramp_src0 + self.rate / k * math.expm1(k * (t - self.ramp_start_s))

    def to_out(self, s: float) -> float:
        if self.rate == 1.0:
            return s - self.anchor_s
        if s <= self._ramp_src0:
            return (s - self.anchor_s) / self.rate
        if s >= self._ramp_src0 + self.ramp_src_s:
            return self.ramp_end_s + (s - self._ramp_src0 - self.ramp_src_s)
        k = (1.0 - self.rate) / self.ramp_src_s
        return self.ramp_start_s + math.log1p(k * (s - self._ramp_src0) / self.rate) / k

    def to_dict(self) -> dict[str, float]:
        return asdict(self)


@dataclass(frozen=True)
class Timeline:
    """A compiled plan: output sample 0 is the reveal."""

    plan: MixPlan
    start: int  # the segment's first sample (A's original before it)
    end: int  # one past its last (B's original after it)
    a_map: SourceMap
    b_map: SourceMap
    launch: int
    stop: int
    gain_home: int  # B's level is back at 0 dB here
    tail_end: int  # A's last wet sample

    def beat(self, beats: float) -> float:
        return beats * self.plan.beat_a_s

    @property
    def a_until_s(self) -> float:
        return self.a_map.to_src(self.start / SR)

    @property
    def b_from_s(self) -> float:
        return self.b_map.to_src(self.end / SR)


def envelope(actions: tuple[Primitive, ...], deck: str, kind: str, beats: np.ndarray) -> np.ndarray:
    """A deck's `gain` (linear) or low `eq` (dB) at the given beats. Between two actions the
    earlier one's end value holds."""
    acts = sorted(
        (p for p in actions if p.deck == deck and p.kind == kind), key=lambda p: p.start_beat
    )
    lo, hi = ("from", "to") if kind == "gain" else ("from_db", "to_db")
    beats = np.asarray(beats, dtype=float)
    out = np.full(beats.shape, float(acts[0].params[lo]) if acts else DEFAULTS[kind])
    for p in acts:
        v0, v1 = float(p.params[lo]), float(p.params[hi])
        span = max(p.end_beat - p.start_beat, 1e-9)
        x = np.clip((beats - p.start_beat) / span, 0.0, 1.0)
        if p.params.get("curve", "linear") == "equal_power":
            x = np.sin(0.5 * np.pi * x) if v1 >= v0 else 1.0 - np.cos(0.5 * np.pi * x)
        out = np.where(beats >= p.start_beat, v0 + (v1 - v0) * x, out)
    return out


# --------------------------------------------------------------------------- compiling


def _check_actions(p: MixPlan, stems: dict[str, bool]) -> None:
    by: dict[tuple[str, str], list[Primitive]] = {}
    for x in p.actions:
        if x.deck not in KINDS or x.kind not in KINDS[x.deck] or x.end_beat is None:
            raise IllegalPlan("unknown_action", f"{x.deck} {x.kind}")
        if x.kind == "route":
            if x.params.get("from") not in ROUTES or x.params.get("to") not in ROUTES:
                raise IllegalPlan("unknown_action", f"route {x.params}")
            if not stems.get(x.deck):
                raise IllegalPlan("no_stems", f"deck {x.deck} has no usable stems")
        if x.kind == "filter" and x.params.get("type") != "hpf":
            raise IllegalPlan("unknown_action", f"filter {x.params}")
        if x.end_beat < x.start_beat:
            raise IllegalPlan("conflict", f"{x.deck} {x.kind} ends before it starts")
        by.setdefault((x.deck, x.kind), []).append(x)
    for (deck, kind), xs in by.items():
        xs.sort(key=lambda x: x.start_beat)
        if kind in ("filter", "echo") and len(xs) > 1:
            raise IllegalPlan("conflict", f"more than one {kind} on {deck}")
        for x, y in zip(xs, xs[1:], strict=False):
            ends = {"gain": ("to", "from"), "eq": ("to_db", "from_db"), "route": ("to", "from")}
            end, begin = ends[kind]
            if y.start_beat < x.end_beat or x.params[end] != y.params[begin]:
                raise IllegalPlan("conflict", f"two {kind} moves on {deck} disagree")


def _declared(p: MixPlan, what: str, beats: np.ndarray) -> np.ndarray:
    ok = np.zeros(beats.shape, dtype=bool)
    for lo, hi, kind, why in p.intent:
        if kind == what and why:
            ok |= (beats >= lo) & (beats <= hi)
    return ok


def _longest(on: np.ndarray, step: float) -> float:
    best = run = 0
    for x in on:
        run = run + 1 if x else 0
        best = max(best, run)
    return best * step


def _check_low(p: MixPlan) -> None:
    """One bass line at a time, and always one, unless the plan says why not."""
    step = 0.125
    end = max(p.stop_beat, 0.0) + 8.0
    t = np.arange(p.launch_beat, end, step) + step / 2
    on = {}
    voices = [x for x in p.actions if (x.deck, x.kind) == ("B", "route")]
    voices = [x for x in voices if x.params["from"] == "vocals"]
    a_cappella = min((x.start_beat for x in voices), default=-np.inf)
    for deck, alive in (("A", t < p.stop_beat), ("B", t >= p.launch_beat)):
        level = 20 * np.log10(np.maximum(envelope(p.actions, deck, "gain", t), 1e-6))
        level = level + envelope(p.actions, deck, "eq", t)
        if deck == "B":  # a voice has no low end
            level = np.where(t < a_cappella, -80.0, level)
        if deck == "A":
            for f in (x for x in p.actions if x.kind == "filter"):
                frac = np.clip((t - f.start_beat) / max(f.end_beat - f.start_beat, 1e-9), 0, 1)
                hz = f.params["from_hz"] * (f.params["to_hz"] / f.params["from_hz"]) ** frac
                level = np.where((hz > 150.0) & (t >= f.start_beat), -80.0, level)
        on[deck] = alive & (level > LOW_ON_DB)
    both = on["A"] & on["B"] & ~_declared(p, "shared_low", t)
    if _longest(both, step) > LOW_OVERLAP_BEATS:
        at = float(t[both][0])
        raise IllegalPlan("double_bass", f"both low ends play from beat {at:.1f}")
    none = ~on["A"] & ~on["B"] & ~_declared(p, "gap", t)
    if _longest(none, step) > LOW_GAP_BEATS:
        at = float(t[none][0])
        raise IllegalPlan("no_bass_owner", f"nobody plays the low end from beat {at:.1f}")


def compile_plan(p: MixPlan, a_s: float, b_s: float, stems: dict[str, bool]) -> Timeline:
    """`a_s`, `b_s`: the two tracks' lengths; `stems`: which decks have usable stems."""
    if p.schema != SCHEMA:
        raise IllegalPlan("unknown_schema", str(p.schema))
    if p.stop_beat < p.launch_beat - 0.01 and not any(i[2] == "gap" for i in p.intent):
        raise IllegalPlan("conflict", "A stops before B starts")
    _check_actions(p, stems)
    beat = p.beat_a_s
    overlap_beats = p.stop_beat - p.launch_beat
    drums_from = p.launch_beat  # when B's own beat first sounds: a voice alone has none
    voiced = [x for x in p.actions if (x.deck, x.kind) == ("B", "route")]
    if voiced and min(voiced, key=lambda x: x.start_beat).params["from"] == "vocals":
        drums_from = min(x.start_beat for x in voiced)
    if not p.matched and p.stop_beat - drums_from > UNMATCHED_BEATS + 1e-6:
        raise IllegalPlan("unmatched_overlap", f"{overlap_beats:.1f} beats at two tempos")
    if overlap_beats * beat > MAX_OVERLAP_S:
        raise IllegalPlan("overlap_too_long", f"{overlap_beats * beat:.0f} s")

    rate = p.rate
    if abs(rate - 1.0) * max(abs(p.launch_beat), p.stop_beat) * beat <= DRIFT_OK_S:
        rate = 1.0
    if rate != 1.0 and p.ramp_beat < p.stop_beat - 1e-6:
        raise IllegalPlan("conflict", "B leaves A's tempo while A still plays")
    a_map = SourceMap(p.reveal_a.time_s)
    b_map = SourceMap(
        p.reveal_b.time_s, rate, p.ramp_beat * beat, p.ramp_beats * p.beat_b_s if rate != 1 else 0.0
    )

    echo = next((x for x in p.actions if x.kind == "echo"), None)
    for x in p.actions:
        if x.kind != "echo":
            continue
        if x.start_beat >= p.stop_beat:
            raise IllegalPlan("effect_after_stop", "the echo starts after A has stopped")
        fed = np.arange(x.start_beat, p.stop_beat, 0.125)
        if float(np.mean(envelope(p.actions, "A", "gain", fed))) < 2 * AUDIBLE:
            raise IllegalPlan("effect_on_silence", "the echo is fed by a muted A")
        if x.end_beat - p.stop_beat > TAIL_BEATS:
            raise IllegalPlan("endless_tail", f"{x.end_beat - p.stop_beat:.0f} beats of echo")

    launch_s = p.launch_beat * beat
    if p.pickup_s > 0 and b_map.to_src(launch_s) > p.reveal_b.time_s - p.pickup_s + 0.02:
        raise IllegalPlan("pickup_chopped", "B starts after its pickup has begun")
    _check_low(p)

    first = min([p.launch_beat, p.stop_beat, *(x.start_beat for x in p.actions)])
    tail_s = (echo.end_beat if echo else p.stop_beat) * beat
    start = round((first - PRE_BEATS) * beat * SR)
    settled = max(b_map.ramp_end_s, p.stop_beat * beat, 0.0)
    home_s = settled + SETTLE_BEATS * p.beat_b_s
    last = max([home_s, tail_s, *(x.end_beat * beat for x in p.actions)])
    end = math.ceil(last * SR) + 1
    if a_map.to_src(start / SR) < 0:
        raise IllegalPlan("before_source", "A has no audio that early")
    if b_map.to_src(launch_s) < -1e-6:
        raise IllegalPlan("before_source", "B would start before its audio does")
    if a_map.to_src(p.stop_beat * beat) > a_s or b_map.to_src(end / SR) > b_s:
        raise IllegalPlan("past_source", "a track ends before the transition does")
    return Timeline(
        plan=p,
        start=start,
        end=end,
        a_map=a_map,
        b_map=b_map,
        launch=round(launch_s * SR),
        stop=round(p.stop_beat * beat * SR),
        gain_home=round(home_s * SR),
        tail_end=round(tail_s * SR),
    )
