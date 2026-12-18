"""Planner `rule-4` (ENG-057/058/061): its own moments, handovers and order, `rule-3` unchanged."""

from __future__ import annotations

import numpy as np
import pytest
from test_planner import OPM
from test_rule3 import STEMS, plans, track

from rdj import cues, mixplan, mixsearch, planner, rule3, rule4


def four(a, b, **kw):
    return rule4.plan(*a, *b, kw.pop("stems", STEMS), **kw)


@pytest.fixture(scope="module")
def songs():
    a = track("A", lines=[(i, i + 3.6) for i in range(3, 60, 8)])
    b = track("B", lines=[(15.75, 20), (31.75, 36)], bpm=121.0)
    return a, b


@pytest.fixture(scope="module")
def found(songs):
    return four(*songs)


def test_every_plan_is_legal_and_names_rule_4(songs, found):
    assert found.plans and found.reason is None
    assert {p.planner_version for p in found.plans} == {"rule-4"}
    assert len({p.plan_id for p in found.plans}) == len(found.plans)
    for p in found.plans[:20]:
        mixplan.compile_plan(p, songs[0][1].duration_s, songs[1][1].duration_s, STEMS)
    scores = [p.score for p in found.plans]
    assert scores == sorted(scores, reverse=True)


def test_rule_3_still_plans_what_it_did(songs, found):
    old = plans(*songs).plans
    assert {p.planner_version for p in old} == {"rule-3"}
    assert not {p.plan_id for p in old} & {p.plan_id for p in found.plans}
    assert rule3.B_UNDER == 0.75 and rule3.ECHO["wet"] == 0.6


def test_b_stays_a_backing_while_a_leads(found):
    bridges = [p for p in found.plans if p.technique == "bridge"]
    assert bridges
    for p in bridges:
        half = p.launch_beat / 2
        gain = mixplan.envelope(p.actions, "B", "gain", np.array([p.launch_beat, half]))
        assert gain[0] == 0 and gain[1] <= 0.5
        before = mixplan.envelope(p.actions, "A", "gain", np.arange(p.launch_beat, -0.5, 0.5))
        assert np.all(before == 1.0)


def test_echoes_are_restrained(found):
    echoes = [x for p in found.plans for x in p.actions if x.kind == "echo"]
    assert echoes
    assert all(x.params["wet"] <= 0.3 and x.params["feedback"] <= 0.3 for x in echoes)


def test_the_shortlist_keeps_to_its_budget_and_logs_what_it_drops(found):
    w = found.log["windows"]
    assert w["kept"] <= cues.WINDOW_BUDGET
    assert sum(found.log["reserved"].values()) == w["kept"]
    assert set(found.log["reserved"]) <= {*rule4.RESERVED, "score"}
    assert sum(found.log["not_kept"].values()) == w["ahead"] - w["kept"]


def test_a_lasting_arrival_beats_one_that_dies():
    b = track(
        "B",
        rms=[-20.0] * 8 + [-12.0] * 4 + [-24.0] * 20 + [-12.0] * 32,
        low=[-12.0] * 12 + [-40.0] * 20 + [-12.0] * 32,
    )
    sb = cues.Side(*b)
    dies = rule4.arrival(sb, cues.entry_cue(sb, 8, 8, "section"))[0]
    lasts = rule4.arrival(sb, cues.entry_cue(sb, 32, 32, "section"))[0]
    assert dies < 0.5 < lasts


def test_unknown_evidence_is_neutral_not_clean():
    assert rule4.shrink(1.0, 0.0) == 0.5
    assert rule4.shrink(0.0, 0.5) == 0.25


def test_the_weights_are_declared_and_add_up():
    assert sum(rule4.WEIGHTS.values()) == pytest.approx(1.0)
    assert set(rule4.WEIGHTS) == {
        "completion", "arrival", "trajectory", "foreground", "groove", "low_end",
    }  # fmt: skip


def test_finalists_differ_in_moment_first_then_in_handover(found):
    picks = rule4.finalists(found.plans, 4)
    assert picks[0] is found.plans[0] and len(picks) == 4
    assert len({p.plan_id for p in picks}) == 4
    moment = lambda p: (p.reveal_a.bar, p.reveal_b.bar)  # noqa: E731
    assert any(abs(x - y) > 2 for x, y in zip(moment(picks[0]), moment(picks[1]), strict=True))
    assert moment(picks[2]) == moment(picks[0])
    assert rule4.handover_kind(picks[2]) != rule4.handover_kind(picks[0])


def test_blocked_routes_stay_blocked():
    a, b = track("A"), track("B", labels=OPM)
    with pytest.raises(planner.RouteBlocked):
        four(a, b)


def test_songs_that_cannot_meet_still_get_a_cut_or_a_reason():
    got = four(track("A"), track("B", bpm=150.0))
    assert got.plans and {p.technique for p in got.plans} <= {"cut", "reset"}
    late = four(track("A"), track("B"), playhead_s=127.0)
    assert not late.plans and "playhead" in late.reason


def test_the_search_runs_the_policy_it_is_given():
    assert mixsearch.POLICIES == {"rule-3": rule3, "rule-4": rule4}
    assert "rule-4" not in planner.VERSIONS  # never served by default
