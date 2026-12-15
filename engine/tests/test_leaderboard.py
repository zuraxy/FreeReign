"""Arena leaderboard and gate (ENG-027, D13). Checked against the arena note's worked examples
(notes/research/2026-12-14-arena-and-scrandle.md)."""

from __future__ import annotations

import math

import pytest

from rdj import leaderboard as lb


def vote(left, right, outcome, *, by="move", scene="international", gap=1.0, i=0):
    side = lambda m: {  # noqa: E731
        "plan_id": f"{m}{i}",
        "planner_version": m if by == "planner" else "rule-1",
        "move": m if by == "move" else "cut",
    }
    return {
        "vote_id": f"v{i}",
        "left": side(left),
        "right": side(right),
        "outcome": outcome,
        "context": {"scene": scene, "mixed_language": False, "bpm_gap_pct": gap},
    }


def votes(a, b, wins, losses, ties=0, both_bad=0, **kw):
    out, i = [], 0
    for outcome, n in (("left", wins), ("right", losses), ("tie", ties), ("both_bad", both_bad)):
        for _ in range(n):
            # Alternate sides so position can't explain the result.
            left, right, o = (a, b, outcome) if i % 2 else (b, a, lb.FLIP.get(outcome, outcome))
            out.append(vote(left, right, o, i=i, **kw))
            i += 1
    return out


def elo_gap(p):
    return 400 * math.log10(p / (1 - p))


def test_two_items_64_of_100_is_a_100_point_gap():
    scores = lb.fit(lb.duels(votes("echo_out", "cut", 64, 36)))
    assert scores["echo_out"] - scores["cut"] == pytest.approx(elo_gap(0.64), abs=0.5)
    assert elo_gap(0.64) == pytest.approx(100, abs=0.5)  # the note's "about 100 points"


def test_ties_count_as_half_a_win_and_both_bad_as_a_tie():
    vs = votes("echo_out", "cut", 50, 30, ties=10, both_bad=10)
    scores = lb.fit(lb.duels(vs))
    assert scores["echo_out"] - scores["cut"] == pytest.approx(elo_gap(0.6), abs=0.5)
    no_ties = lb.fit(lb.duels(vs, exclude_ties=True))
    assert no_ties["echo_out"] - no_ties["cut"] == pytest.approx(elo_gap(50 / 80), abs=0.5)


def test_board_has_intervals_counts_and_rank_ub():
    vs = (
        votes("a", "b", 80, 20)
        + votes("b", "c", 80, 20)
        + votes("a", "c", 90, 10)
        + votes("c", "d", 52, 48)
    )
    rows = {r.item: r for r in lb.board(vs, by="move", n_boot=200, seed=1)}
    assert [r.item for r in lb.board(vs, by="move", n_boot=200, seed=1)][:2] == ["a", "b"]
    a, b, c, d = rows["a"], rows["b"], rows["c"], rows["d"]
    assert a.lo <= a.score <= a.hi and a.battles == 200
    assert a.rank_ub == 1 and b.rank_ub == 2
    # c and d are too close to separate: they share a rank.
    assert c.rank_ub == d.rank_ub == 3
    assert b.wins == pytest.approx(20 + 80)


def test_bootstrap_is_reproducible():
    vs = votes("echo_out", "cut", 30, 20)
    one = lb.board(vs, by="move", n_boot=100, seed=7)
    two = lb.board(vs, by="move", n_boot=100, seed=7)
    assert [(r.lo, r.hi) for r in one] == [(r.lo, r.hi) for r in two]


def test_slices_filter_the_votes():
    vs = votes("echo_out", "cut", 30, 10, scene="opm") + votes("echo_out", "cut", 10, 30)
    opm = {r.item: r for r in lb.board(vs, by="move", where={"scene": "opm"}, n_boot=50)}
    intl = {r.item: r for r in lb.board(vs, by="move", where={"scene": "international"}, n_boot=50)}
    assert opm["echo_out"].score > opm["cut"].score
    assert intl["echo_out"].score < intl["cut"].score
    assert lb.tempo_bucket(1.5) == "< 3%" and lb.tempo_bucket(-5) == "3-8%"
    assert lb.tempo_bucket(12) == "> 8%"


def test_same_item_on_both_sides_teaches_nothing():
    vs = [vote("cut", "cut", "left")] + votes("echo_out", "cut", 3, 1)
    assert len(lb.duels(vs)) == 4


def test_gate_worked_example_passes():
    g = lb.gate(votes("v2", "v1", 74, 40, ties=6, by="planner"), new="v2", baseline="v1")
    assert (g.wins, g.losses, g.ties, g.n) == (74, 40, 6, 120)
    assert g.rate == pytest.approx(0.642, abs=0.001)
    assert g.lo == pytest.approx(0.556, abs=0.001) and g.hi == pytest.approx(0.728, abs=0.001)
    assert g.passes


def test_gate_fails_with_too_few_battles():
    g = lb.gate(votes("v2", "v1", 13, 7, by="planner"), new="v2", baseline="v1")  # 65% of 20
    assert g.lo < 0.5 and not g.passes
    empty = lb.gate([], new="v2", baseline="v1")
    assert empty.n == 0 and not empty.passes
