"""From plans to a verified choice (ENG-045): render a few finalists, measure each, keep the best.

`rule3.plan` ranks sequences by predicted cost. This module renders at most four of them, one of
which may be a repair aimed at what was measured to be wrong with the leader, and ranks them again
with the measurements in place of the matching predictions. A render with a technical defect is
never chosen; if nothing is left, the answer is a reason to continue A.

`measure_plan` takes plans of either schema, so `rule-2` and `rule-3` are judged by the same
diagnostics and the same critic (version 3) on the same kind of preview.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import numpy as np

from rdj import critic, diagnostics, mixrender, render, rule3, rule4
from rdj.buses import Buses
from rdj.mixplan import MixPlan, compile_plan
from rdj.plan import Plan

SR = render.SR
CONTEXT_S = 15.0  # of each original around the segment, as the critic has always had
MAX_RENDERS = 4
POLICIES = {"rule-3": rule3, "rule-4": rule4}  # each brings its own `plan` and `finalists`
STRONG = 0.4  # attacks this strong in the song are expected to be heard in the mix
REJECT = ("silence_s", "clipping", "seam")  # defects of the file, not matters of taste


@dataclass(frozen=True)
class Candidate:
    plan: Plan | MixPlan
    preview: np.ndarray  # A's original, the segment, B's original
    render_info: dict[str, Any]
    diagnostics: dict[str, Any]
    critic: dict[str, Any]
    reveal_s: float  # in the preview
    event_s: float  # in the preview: where B takes the low end
    span: tuple[float, float]  # first and last moment the plan touches, in the preview
    verified: float  # on the planner's own scale: never compare it between planners
    a_until: int  # sample of A where the segment takes over
    b_from: int  # sample of B that follows it
    role: str = "finalist"

    @property
    def rejected(self) -> bool:
        return any(k in self.diagnostics["faults"] for k in REJECT)


@dataclass(frozen=True)
class Choice:
    best: Candidate | None
    candidates: list[Candidate]
    log: dict[str, Any]
    reason: str | None = None


# --------------------------------------------------------------------------- one plan, measured


@dataclass(frozen=True)
class _Rendered:
    """A render of either schema in common terms; times in seconds from beat 0."""

    preview: np.ndarray
    segment: np.ndarray
    a_bus: np.ndarray
    b_bus: np.ndarray
    voice_a: np.ndarray | None
    voice_b: np.ndarray | None
    start_s: float
    stop_s: float  # A's dry sound ends
    launch_s: float  # B's starts
    event_s: float
    home_s: float  # B plays as recorded from here
    a_out: Any  # A's own seconds (array) -> output seconds
    b_out: Any
    b_src: Any
    gaps: tuple[tuple[float, float], ...]
    info: dict[str, Any]
    a_until: int  # sample of A where the segment takes over
    b_from: int  # sample of B that follows it


def _silent(x: np.ndarray) -> np.ndarray:
    return np.zeros_like(x)


def _render_mix(p: MixPlan, a: Buses, b: Buses) -> _Rendered:
    usable = {"A": a.stem_check["usable"], "B": b.stem_check["usable"]}
    t = compile_plan(p, a.duration_s, b.duration_s, usable)
    sa, sb = (mixrender.Source(x.full, x.vocals, x.instrumental) for x in (a, b))
    r = mixrender.render(t, sa, sb)
    voice: tuple[Any, Any] = (None, None)
    if all(usable.values()):
        va, vb = (mixrender.Source(x.vocals, x.vocals, _silent(x.full)) for x in (a, b))
        v = mixrender.render(t, va, vb)
        voice = (v.a_bus, v.b_bus)
    beat = p.beat_a_s
    return _Rendered(
        preview=r.preview(sa, sb, CONTEXT_S),
        segment=r.segment,
        a_bus=r.a_bus,
        b_bus=r.b_bus,
        voice_a=voice[0],
        voice_b=voice[1],
        start_s=r.start_s,
        stop_s=p.stop_beat * beat,
        launch_s=p.launch_beat * beat,
        event_s=p.low[1][0] * beat,
        home_s=max(t.b_map.ramp_end_s, p.stop_beat * beat, 0.0),
        a_out=lambda s: np.asarray(s, dtype=float) - p.reveal_a.time_s,
        b_out=lambda s: np.array([t.b_map.to_out(x) for x in np.atleast_1d(s)]),
        b_src=t.b_map.to_src,
        gaps=tuple((x * beat, y * beat) for x, y, what, _ in p.intent if what == "gap"),
        info=r.info(),
        a_until=render._idx(r.a_until_s),
        b_from=r.b_next,
    )


def _legacy_map(p: Plan, a: Buses, b: Buses) -> tuple[np.ndarray, np.ndarray]:
    """Matching (B seconds, output seconds) of a schema 1 plan, as its renderer asks for them."""
    beat_a, beat_b = 60.0 / a.view.bpm, 60.0 / b.view.bpm
    start = next(x for x in p.primitives if x.deck == "B" and x.kind == "start")
    src, out = [float(start.params["from_s"])], [start.start_beat * beat_a]
    for s in sorted((x for x in p.primitives if x.kind == "stretch"), key=lambda x: x.start_beat):
        n = (s.end_beat - s.start_beat) * beat_b
        speed = np.linspace(s.params["from_ratio"], s.params["to_ratio"], 65)
        each = n / 64 / ((speed[1:] + speed[:-1]) / 2)
        src += list(src[-1] + n / 64 * np.arange(1, 65))
        out += list(out[-1] + np.cumsum(each))
    return np.array(src), np.array(out)


def _render_legacy(p: Plan, a: Buses, b: Buses) -> _Rendered:
    from dataclasses import replace

    da, db = a.deck(), b.deck()
    r = render.render(p, da, db)
    only_a = render.render(p, da, replace(db, audio=_silent(db.audio))).segment
    only_b = render.render(p, replace(da, audio=_silent(da.audio)), db).segment
    voice: tuple[Any, Any] = (None, None)
    if a.stem_check["usable"] and b.stem_check["usable"]:
        va, vb = replace(da, audio=a.vocals), replace(db, audio=b.vocals)
        voice = (
            render.render(p, va, replace(vb, audio=_silent(vb.audio))).segment,
            render.render(p, replace(va, audio=_silent(va.audio)), vb).segment,
        )
    beat = 60.0 / a.view.bpm
    src, out = _legacy_map(p, a, b)
    swap = [x.start_beat for x in p.primitives if x.deck == "B" and x.kind == "eq"]
    stop = next(x for x in p.primitives if x.deck == "A" and x.kind == "stop")

    def b_out(s):
        s = np.atleast_1d(np.asarray(s, dtype=float))
        y = np.interp(s, src, out)
        y = np.where(s > src[-1], out[-1] + s - src[-1], y)
        return np.where(s < src[0], out[0] + s - src[0], y)

    return _Rendered(
        preview=r.preview(da, db, CONTEXT_S),
        segment=r.segment,
        a_bus=only_a,
        b_bus=only_b,
        voice_a=voice[0],
        voice_b=voice[1],
        start_s=r.start_s,
        stop_s=stop.start_beat * beat,
        launch_s=float(out[0]),
        event_s=(swap[0] if swap else 0.0) * beat,
        home_s=max(float(out[-1]), 0.0),
        a_out=lambda s: np.asarray(s, dtype=float) - p.exit.time_s,
        b_out=b_out,
        b_src=lambda x: float(np.interp(x, out, src) if x <= out[-1] else src[-1] + x - out[-1]),
        gaps=(),
        info=r.info(),
        a_until=render._idx(r.a_until_s),
        b_from=render._idx(r.b_from_s),
    )


def _pad(x: np.ndarray, before: np.ndarray, after: np.ndarray) -> np.ndarray:
    return np.concatenate([before, x, after], axis=1)


def _voice_ref(x: Buses) -> float:
    """The voice's usual level while this song is sung."""
    db = np.asarray(x.events.voice_db or [], dtype=float)
    parts = [db[int(s.start / 0.02) : int(s.end / 0.02)] for s in x.events.voice.lines]
    sung = np.concatenate(parts) if parts else np.zeros(0)
    return float(np.median(sung)) if sung.size else -25.0


def _take(p: Plan | MixPlan, r: _Rendered, a: Buses, b: Buses, beat_a: float) -> diagnostics.Take:
    n = int(round(CONTEXT_S * SR))
    i = int(round((CONTEXT_S - r.start_s) * SR))  # sample of beat 0 in the preview
    zero = np.zeros((2, n), dtype=np.float32)
    seg_n = r.segment.shape[1]
    a_at = lambda t: (t - r.start_s) + CONTEXT_S  # noqa: E731  (output seconds -> preview)

    def original(x: np.ndarray, start: int) -> np.ndarray:
        return render._take(x, start, n)

    a_lead, b_from = r.a_until - n, r.b_from
    voice_a = voice_b = None
    if r.voice_a is not None:
        voice_a = _pad(r.voice_a, original(a.vocals, a_lead), zero)
        voice_b = _pad(r.voice_b, zero, original(b.vocals, b_from))

    def hits(x: Buses, out, keep) -> tuple[np.ndarray, np.ndarray]:
        # the song's own feel: each beat moved by the usual offset of the attacks around it
        off = np.array([np.nan if o is None else o for o in x.events.offset_s], dtype=float)
        strength = np.asarray(x.events.strength, dtype=float)
        strong = (strength >= STRONG) & np.isfinite(off)
        feel = diagnostics._smooth(np.nan_to_num(off), strong, reach=4)
        y = out((np.asarray(x.events.beats) + feel)[strong])
        ok = keep(y)
        return a_at(y[ok]), strength[strong][ok]

    def lines(x: Buses, out, keep):
        if not x.events.voice.known:
            return None
        sure = [z for z in x.events.voice.lines if z.confidence >= 0.5]
        ends = [(float(out(z.start).squeeze()), float(out(z.end).squeeze())) for z in sure]
        return [(a_at(s), a_at(e)) for s, e in ends if keep(s, e)]

    def native_low(at: np.ndarray) -> np.ndarray:
        t = np.atleast_1d(at) - CONTEXT_S + r.start_s
        out = np.full(t.size, -120.0)
        for k, x in enumerate(t):
            if x < r.stop_s:
                out[k] = a.events.low_db[a.events.beat_index(x + _a_zero(p))]
            if x >= r.launch_s:
                low = b.events.low_db[b.events.beat_index(float(r.b_src(x)))]
                out[k] = max(out[k], low)
        return out

    lo = min(r.launch_s, r.stop_s, *(g[0] for g in r.gaps)) if r.gaps else min(r.launch_s, r.stop_s)
    hi = max(r.home_s, r.stop_s)
    end = (2 * n + seg_n) / SR
    reveal = i / SR
    m = diagnostics._mono(r.preview)

    def level(x0: float, x1: float) -> float:
        seg = m[max(int(x0 * SR), 0) : int(x1 * SR)]
        return 20 * float(np.log10(np.sqrt(np.mean(np.square(seg, dtype=float))) + 1e-7))

    before, after = a_at(lo), a_at(hi)
    a_hits, a_strength = hits(a, r.a_out, lambda y: y < r.stop_s - 0.02)
    b_hits, b_strength = hits(b, r.b_out, lambda y: y >= r.launch_s - 0.02)
    return diagnostics.Take(
        mix=r.preview,
        a=_pad(r.a_bus, original(a.full, a_lead), zero),
        b=_pad(r.b_bus, zero, original(b.full, b_from)),
        a_hits=a_hits,
        b_hits=b_hits,
        a_strength=a_strength,
        b_strength=b_strength,
        period_s=beat_a,
        reveal_s=reveal,
        window=(max(before - 8 * beat_a, 0.0), min(after + 16 * beat_a, end)),
        low_ref_db=min(a.events.low_full, b.events.low_full),
        seams=(CONTEXT_S, CONTEXT_S + seg_n / SR),
        gaps=tuple((a_at(x), a_at(y)) for x, y in r.gaps),
        voice_a=voice_a,
        voice_b=voice_b,
        lines_a=lines(a, r.a_out, lambda s, _e: s < r.stop_s),
        lines_b=lines(b, r.b_out, lambda _s, e: e > r.launch_s),
        voice_ref_db=(_voice_ref(a), _voice_ref(b)),
        native_low=native_low,
        level_step_db=round(
            level(after, after + 16 * beat_a) - level(before - 16 * beat_a, before), 1
        ),
    )


def _exposed(p: Plan | MixPlan, r: _Rendered, a: Buses, b: Buses, beat: float):
    """(A's chroma, B's chroma, beats) where both decks are really heard."""
    n = int(round(beat * SR))
    k0 = int(np.ceil(r.launch_s / beat))
    rows = []
    for k in range(k0, int(np.floor(max(r.stop_s, r.launch_s) / beat))):
        i = int(round((k * beat - r.start_s) * SR))
        x, y = (np.sqrt(np.mean(z[:, i : i + n] ** 2) + 1e-12) for z in (r.a_bus, r.b_bus))
        if 0.1 < x / y < 10:
            ia = a.events.beat_index(float(k * beat) + _a_zero(p))
            ib = b.events.beat_index(float(r.b_src(k * beat)))
            rows.append((a.events.chroma[ia], b.events.chroma[ib]))
    return [x for x, _ in rows], [y for _, y in rows], float(len(rows))


def _a_zero(p: Plan | MixPlan) -> float:
    return p.reveal_a.time_s if isinstance(p, MixPlan) else p.exit.time_s


def _critique(r: _Rendered, tracker, overlap: bool) -> dict[str, Any]:
    seg_end = CONTEXT_S + r.segment.shape[1] / SR
    at = lambda s: s - r.start_s + CONTEXT_S  # noqa: E731
    beats = tracker(r.preview, SR) if tracker else None
    a_beats = b_beats = None
    if overlap and tracker:
        a_beats = [t + CONTEXT_S for t in tracker(r.a_bus, SR)]
        b_beats = [t + CONTEXT_S for t in tracker(r.b_bus, SR)]
    c = critic.critique(
        r.preview, SR, CONTEXT_S, seg_end, at(max(r.stop_s, 0.0)), beats, overlap, a_beats, b_beats
    )
    return {"version": critic.VERSION, "beats_tracked": tracker is not None} | c.to_dict()


def measure_plan(
    p: Plan | MixPlan, a: Buses, b: Buses, tracker=None, role: str = "finalist"
) -> Candidate:
    """Render one plan of either schema and measure it."""
    mix = isinstance(p, MixPlan)
    r = _render_mix(p, a, b) if mix else _render_legacy(p, a, b)
    beat = p.beat_a_s if mix else 60.0 / a.view.bpm
    take = _take(p, r, a, b, beat)
    d = diagnostics.measure(take, _exposed(p, r, a, b, beat))
    at = lambda s: s - r.start_s + CONTEXT_S  # noqa: E731
    lo = min([0.0, r.launch_s, r.stop_s, *(g[0] for g in r.gaps)])
    if mix:
        first = min([0.0, *(x.start_beat for x in p.actions if x.start_beat is not None)])
        lo = min(lo, first * beat)
        tail = [x.end_beat * beat for x in p.actions if x.kind == "echo"]
    else:
        first = min(x.start_beat for x in p.primitives)
        lo = min(lo, first * beat)
        tail = [x.end_beat * beat for x in p.primitives if x.deck == "A" and x.end_beat]
    return Candidate(
        plan=p,
        preview=r.preview,
        render_info=r.info,
        diagnostics=d,
        critic=_critique(r, tracker, overlap=r.stop_s - r.launch_s > 1.0),
        reveal_s=at(0.0),
        event_s=at(r.event_s),
        span=(at(lo), at(max([r.home_s, r.stop_s, *tail]))),
        verified=verified_score(p, d) if mix else round(float(p.score) - d["penalty"], 4),
        a_until=r.a_until,
        b_from=r.b_from,
        role=role,
    )


def verified_score(p: MixPlan, d: dict[str, Any]) -> float:
    """The predicted score, with the measured singing in place of the predicted. Thin bass that
    comes from the songs stays a prediction; the diagnostics only price bass the render lost."""
    s = p.score
    if d["lead"]["status"] == "measured":
        s += p.components.get("lead", 0.0)
    return round(s - d["penalty"], 4)


# --------------------------------------------------------------------------- choosing


def _repair(lead: Candidate, plans: list[MixPlan], done: set[str]) -> MixPlan | None:
    """The best plan at the same moment that avoids what was measured to be wrong."""
    p, faults = lead.plan, lead.diagnostics["faults"]
    here = [
        q
        for q in plans
        if q.plan_id not in done
        and (q.reveal_a.bar, q.reveal_b.bar) == (p.reveal_a.bar, p.reveal_b.bar)
    ]

    def shorter(q: MixPlan) -> bool:
        return q.features["overlap_beats"] < p.features["overlap_beats"]

    tests = []
    if {"double_beat", "drift_ms", "double_bass", "low_cancelled", "harmony"} & set(faults):
        tests.append(shorter)
    if {"a_line_clipped_s", "b_line_clipped_s", "voices_compete_s"} & set(faults):
        tests.append(lambda q: q.lead != p.lead)
    if "low_hole" in faults:
        tests.append(lambda q: q.low[1][0] != p.low[1][0] or q.technique != p.technique)
    if not tests:
        return None
    return next((q for q in here if all(t(q) for t in tests)), None)


def choose(
    a: Buses,
    b: Buses,
    direction: str = "hold",
    playhead_s: float = 0.0,
    budget: int | None = rule3.WINDOW_BUDGET,
    renders: int = MAX_RENDERS,
    tracker=None,
    version: str = "rule-3",
) -> Choice:
    """The best verified transition from A to B, or a reason to keep playing A. `version` names
    the planner; there is no silent fallback to another one."""
    policy = POLICIES[version]
    t0 = time.perf_counter()
    usable = {"A": a.stem_check["usable"], "B": b.stem_check["usable"]}
    found = policy.plan(a.view, a.events, b.view, b.events, usable, direction, playhead_s, budget)
    log: dict[str, Any] = found.log | {
        "planner": version,
        "finalists": 0,
        "rendered": 0,
        "repairs": 0,
        "rejected": 0,
    }
    log["plan_s"] = round(time.perf_counter() - t0, 3)
    if not found.plans:
        return Choice(None, [], log, found.reason)
    picks = policy.finalists(found.plans, max(renders, 1))
    log["finalists"] = len(picks)
    out = [measure_plan(p, a, b, tracker) for p in picks[: max(renders - 1, 1)]]
    if renders > 1:
        done = {c.plan.plan_id for c in out}
        lead = max(out, key=lambda c: (c.verified, c.plan.plan_id))
        fix = _repair(lead, found.plans, done) if lead.diagnostics["faults"] else None
        if fix is not None:
            out.append(measure_plan(fix, a, b, tracker, role="repair"))
            log["repairs"] = 1
        elif len(picks) == renders:
            out.append(measure_plan(picks[-1], a, b, tracker))
    out.sort(key=lambda c: (c.rejected, -c.verified, c.plan.plan_id))
    log["rendered"] = len(out)
    log["rejected"] = sum(c.rejected for c in out)
    log["total_s"] = round(time.perf_counter() - t0, 3)
    if out[0].rejected:
        return Choice(None, out, log, "every render had a technical defect: continue A")
    return Choice(out[0], out, log)
