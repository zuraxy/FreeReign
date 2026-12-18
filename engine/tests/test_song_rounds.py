"""The v4 study's second round: which song comes next (ENG-064)."""

from __future__ import annotations

import json
from collections import Counter
from types import SimpleNamespace

import numpy as np
import pytest

pytest.importorskip("pedalboard")

from test_mixsearch import deck  # noqa: E402

from rdj import duels, rounds, song_rounds  # noqa: E402

LISTENER = "test-ann"


@pytest.fixture(scope="module")
def songs():
    return {
        "A": deck("A", lines=[(i, i + 3) for i in range(0, 36, 4)]),
        "B": deck("B", lines=[(7.75, 11), (15.75, 19), (23.75, 27)], freq=2500.0),
        "C": deck("C", lines=[(3.75, 7), (11.75, 15), (19.75, 23)], freq=1800.0),
    }


@pytest.fixture(scope="module")
def studio(songs, tmp_path_factory):
    return SimpleNamespace(
        load=lambda *ids: [songs[t] for t in ids],
        tracker=None,
        lab_root=tmp_path_factory.mktemp("lab"),
    )


@pytest.fixture(scope="module", params=song_rounds.HALVES)
def duel(request, studio):
    d, why = song_rounds.options(studio, "A", {"legacy": "B", "v4": "C"}, (request.param, "hold"))
    assert d is not None, why
    return d


# --------------------------------------------------------------------------- one pair


def test_each_version_goes_to_its_own_selectors_song(duel):
    legacy, new = duel["arms"]
    assert (legacy["label"], new["label"]) == ("legacy", "v4")
    assert (legacy["b"], new["b"]) == ("B", "C")
    assert all(x["plan"]["planner_version"] == song_rounds.PLANNER for x in duel["arms"])
    assert duel["status"] == "ready" and not duel["same_sound"]
    assert duel["checks"]["same_length"] and duel["checks"]["loudness_spread_lu"] <= 0.5


def test_the_song_half_keeps_the_moment_of_a_and_the_kind_of_handover(duel):
    if duel["half"] != "select":
        pytest.skip("only the song half holds A's moment")
    p, q = (x["plan"] for x in duel["arms"])
    assert p["reveal_a"]["bar"] == q["reveal_a"]["bar"] and p["technique"] == q["technique"]


def test_the_change_starts_where_the_clips_part(duel):
    lo, hi = duel["changed_ms"]
    assert 0 <= lo < hi == duel["duration_ms"]
    assert duel["windows_ms"] == {}


def test_the_page_gets_each_sides_song_and_the_direction_but_no_selector(duel, studio):
    d = duel | {"direction": "up"}
    data = {"set": "v4-r02", "cohort": "discovery", "study": "v4", "duels": [d]}
    page = duels._payload(studio.lab_root, LISTENER, data, d)
    assert page["ask"]["direction"] == "up" and "go up" in page["ask"]["task"]
    assert {page["ends"][s]["track"] for s in duels.SIDES} == {"B", "C"}
    text = json.dumps(page)
    for secret in ('"legacy', '"v4', '"rule-', d["arms"][0]["plan_id"], d["arms"][1]["plan_id"]):
        assert secret not in text


def test_a_round_one_pair_still_asks_as_before(duel, studio):
    d = {k: v for k, v in duel.items() if k != "direction"}
    d["arms"] = [{k: v for k, v in x.items() if k not in ("b", "b_label")} for x in d["arms"]]
    data = {"set": "v4-r01", "cohort": "discovery", "study": "v4", "duels": [d]}
    page = duels._payload(studio.lab_root, LISTENER, data, d)
    assert page["ask"] == duels.ASK and "ends" not in page


def test_verification_reads_every_song_of_a_pair(duel, studio):
    fmap = {"family": {"A": "A", "B": "B", "C": "C"}, "quarantined": [], "digest": "m"}
    data = {"set": "v4-r02", "families": "m", "duels": [duel]}

    def ours(m):
        return [x for x in rounds.verify(studio.lab_root, data, m) if "development" not in x]

    assert ours(fmap) == []
    same = fmap | {"family": {"A": "A", "B": "B", "C": "B"}}
    assert any("used 2 times" in x for x in ours(same))


# --------------------------------------------------------------------------- the round


def test_a_round_is_balanced_by_half_and_direction():
    got = song_rounds.cells(24)
    assert got[("select", "hold")] == 6 and got[("whole", "up")] == 3
    assert sum(got.values()) == 24
    with pytest.raises(ValueError, match="multiple"):
        song_rounds.cells(20)


def plan(bar, technique="bridge", launch=-16.0):
    return SimpleNamespace(
        reveal_a=SimpleNamespace(bar=bar), technique=technique, launch_beat=launch
    )


def test_the_song_half_pairs_plans_with_the_same_moment_and_handover():
    old = [plan(10), plan(12, "cut"), plan(14)]
    new = [plan(14), plan(10, launch=-32.0), plan(12, "cut")]
    assert song_rounds.same_exit(old, new) == [(2, 0), (1, 2)]


def test_the_first_difference_is_found():
    sr = 44100
    t = np.arange(3 * sr) / sr
    x = np.stack([0.3 * np.sin(2 * np.pi * 220 * t)] * 2, 1).astype(np.float32)
    y = x.copy()
    y[sr:] *= 0.5
    assert song_rounds.first_difference_ms(x, y) == pytest.approx(1000, abs=60)
    assert song_rounds.first_difference_ms(x, x) is None


def test_a_round_draws_each_family_once_and_counts_agreement():
    starts = {f"t{i:03d}": f"f{i:03d}" for i in range(120)}
    calls = []

    def choose(a, pool, direction):
        calls.append((a, list(pool), direction))
        if len(calls) == 1:
            return {"legacy": pool[0], "v4": pool[0], "log": {}}
        if len(calls) == 2:
            return {"legacy": pool[0], "v4": None, "log": {"v4": "keeps A going"}}
        return {"legacy": pool[0], "v4": pool[1], "log": {}}

    def make(a, picks, cell):
        arms = [{"b": picks["legacy"]}, {"b": picks["v4"]}]
        return {"duel_id": f"d-{a}", "a": a, "half": cell[0], "direction": cell[1],
                "a_label": a, "arms": arms}, {}  # fmt: skip

    got = song_rounds.build("v4-r02", 24, 5, starts, choose, make)
    assert len(got["duels"]) == 24 and not got["unfilled"]
    assert got["agreement"] == {"same_song": 1, "no_song": 1, "looked": 26}
    assert Counter((d["half"], d["direction"]) for d in got["duels"]) == song_rounds.cells(24)
    families = [starts[t] for c in got["contexts"] for t in [c["a"], *c["songs"]]]
    assert len(families) == len(set(families))
    assert all(a not in pool for a, pool, _ in calls)
    assert got["round"] == 2 and got["halves"] == list(song_rounds.HALVES)


def test_round_two_is_counted_by_its_own_halves():
    ds = [
        {"duel_id": f"d{i}", "half": song_rounds.HALVES[i % 2], "changed_ms": [5000, 15000]}
        for i in range(24)
    ]
    data = {"set": "v4-r02", "halves": list(song_rounds.HALVES), "duels": ds}
    vote = {
        "who": "ann", "duel_id": "d0", "outcome": "right", "synthetic": False, "keep": "right",
        "left": {"label": "legacy", "played": [[0, 30000]]},
        "right": {"label": "v4", "played": [[0, 30000]]},
    }  # fmt: skip
    got = rounds.analyze(data, [vote])["listeners"]["ann"]
    assert set(got) == set(song_rounds.HALVES)
    assert got["select"]["better_new"] == 1 and got["select"]["keep_new_only"] == 1
