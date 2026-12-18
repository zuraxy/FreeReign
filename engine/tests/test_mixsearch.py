"""Rendering and comparing finalists (ENG-045) on synthetic decks."""

from __future__ import annotations

import dataclasses

import numpy as np
import pytest

pytest.importorskip("pedalboard")

from test_mixrender import ticks  # noqa: E402
from test_rule3 import track  # noqa: E402

from rdj import diagnostics, mixsearch, planner, render  # noqa: E402
from rdj.buses import Buses  # noqa: E402

SR = render.SR


def deck(tid, lines=(), n_bars=40, freq=1800.0, **kw):
    v, e = track(tid, lines, n_bars=n_bars, **kw)
    beat = 60.0 / v.bpm
    music = ticks(beat, e.duration_s, first=0.5, freq=freq)
    t = np.arange(music.shape[1]) / SR
    voice = 0.15 * np.sin(2 * np.pi * 600 * t)
    on = np.zeros(t.size, dtype=bool)
    for x in e.voice.lines:
        on |= (t >= x.start) & (t < x.end)
    vocals = np.stack([voice * on] * 2).astype(np.float32)
    frames = [(-19.0 if on[min(int(i * 0.02 * SR), on.size - 1)] else -90.0) for i in range(4000)]
    low = diagnostics.beat_lows(music, np.asarray(e.beats[:-1]), beat)
    e = dataclasses.replace(e, voice_db=frames, low_db=[*low, low[-1]])
    return Buses(v, e, music + vocals, vocals, music, {"usable": True})


@pytest.fixture(scope="module")
def pair():
    a = deck("A", lines=[(i, i + 3) for i in range(0, 36, 4)])
    b = deck("B", lines=[(8, 11), (12, 15), (16, 19), (20, 23)], freq=2500.0)
    return a, b


@pytest.fixture(scope="module")
def choice(pair):
    return mixsearch.choose(*pair)


def test_the_choice_is_rendered_measured_and_explained(choice):
    best = choice.best
    assert best.plan.planner_version == "rule-3"
    assert best.preview.shape[0] == 2
    assert best.diagnostics["version"] == diagnostics.VERSION
    assert best.critic["version"] == "3"
    assert best.verified <= best.plan.score + 1e-9 + best.plan.components["lead"] + 0.5
    assert choice.reason is None


def test_at_most_four_renders_with_one_repair(choice):
    assert 1 <= choice.log["rendered"] <= mixsearch.MAX_RENDERS
    assert choice.log["repairs"] <= 1
    assert len({c.plan.plan_id for c in choice.candidates}) == choice.log["rendered"]
    assert {"windows", "legal", "finalists", "rendered", "rejected"} <= set(choice.log)


def test_candidates_are_ordered_by_the_verified_score(choice):
    scores = [c.verified for c in choice.candidates]
    assert scores == sorted(scores, reverse=True)
    assert choice.best is choice.candidates[0]


def test_the_best_choice_on_clean_decks_has_no_measured_beat_or_voice_fault(choice):
    bad = {"double_beat", "beat_hole", "a_line_clipped_s", "b_line_clipped_s", "voices_compete_s"}
    assert not bad & set(choice.best.diagnostics["faults"])


def test_the_same_inputs_give_the_same_choice(pair, choice):
    again = mixsearch.choose(*pair)
    assert [c.plan.plan_id for c in again.candidates] == [c.plan.plan_id for c in choice.candidates]
    assert np.array_equal(again.best.preview, choice.best.preview)


def test_nothing_to_render_is_a_reason_to_continue(pair):
    a, b = pair
    got = mixsearch.choose(a, b, playhead_s=a.duration_s - 1)
    assert got.best is None and "playhead" in got.reason


def test_broken_renders_are_never_chosen(pair, monkeypatch):
    real = diagnostics.measure

    def broken(*a, **kw):
        d = real(*a, **kw)
        return d | {"faults": d["faults"] | {"silence_s": 2.0}}

    monkeypatch.setattr(diagnostics, "measure", broken)
    got = mixsearch.choose(*pair)
    assert got.best is None and got.log["rejected"] == got.log["rendered"]
    assert "continue" in got.reason


def test_a_schema_1_plan_is_measured_the_same_way(pair):
    a, b = pair
    for p in planner.plan_pair(a.view, b.view)[:1]:
        c = mixsearch.measure_plan(p, a, b)
        assert c.diagnostics["pulse"]["status"] == "measured"
        assert c.critic["version"] == "3"
        want = render.render(p, a.deck(), b.deck()).preview(a.deck(), b.deck(), 15.0)
        assert np.array_equal(c.preview, want)


def test_the_comparable_event_is_where_b_takes_the_low_end(pair, choice):
    a, b = pair
    c = choice.best
    swap = c.plan.low[1][0] * c.plan.beat_a_s
    assert c.event_s == pytest.approx(c.reveal_s + swap, abs=0.01)
