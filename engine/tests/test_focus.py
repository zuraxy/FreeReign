"""The focused set: close songs, nothing asked twice, and one question per duel."""

from types import SimpleNamespace

import numpy as np
from test_duels import duel
from test_rule3 import STEMS, track

from rdj import cues, focus


def about(year=2012, bpm=120.0, style=(1.0, 0.0), **moods):
    base = {"party": 0.9, "sad": 0.1}
    return focus.About(bpm, year, base | moods, list(style))


def test_close_songs_share_tempo_years_mood_and_style():
    a = about()
    assert focus.close(a, about(2014, 121.0))
    assert not focus.close(a, about(2020))
    assert not focus.close(a, about(None))  # an unknown year can't be called close
    assert not focus.close(a, about(bpm=126.0))
    assert not focus.close(a, about(sad=0.6))
    assert not focus.close(a, about(style=(0.0, 1.0)))


def test_pairs_that_were_asked_or_share_a_song_are_not_drawn():
    pairs = [("a", "b"), ("b", "c"), ("d", "e"), ("f", "g"), ("g", "f"), ("h", "h")]
    rng = np.random.default_rng(1)
    got = focus.fresh(pairs, rated={("e", "d")}, used={"a"}, rng=rng)
    songs = [t for p in got for t in p]
    assert len(songs) == len(set(songs))
    assert not {"a", "d", "e", "h"} & set(songs)
    assert ("b", "c") in got and len(got) == 2


def plan(a, b, launch, stop, score, technique="bridge", matched=True):
    at = lambda bar: SimpleNamespace(bar=bar)  # noqa: E731
    return SimpleNamespace(
        reveal_a=at(a), reveal_b=at(b), launch_beat=launch, stop_beat=stop,
        technique=technique, matched=matched, score=score,
    )  # fmt: skip


def test_the_length_question_changes_the_length_at_one_moment_only():
    short, long = plan(80, 8, -8, 8, 0.8), plan(80, 8, -32, 16, 0.7)
    middling = plan(80, 8, -16, 8, 0.9)
    elsewhere = plan(60, 8, -32, 16, 0.95)
    cut = plan(80, 8, 0, 0, 0.99, technique="cut", matched=False)
    assert focus.lengths([cut, elsewhere, middling, short, long]) == [(short, long)]
    assert focus.lengths([short, cut, elsewhere]) == []


def test_moments_are_ordered_by_their_weaker_version():
    one = [plan(80, 8, -8, 8, 0.9), plan(80, 8, -32, 16, 0.2)]
    two = [plan(60, 8, -8, 8, 0.6), plan(60, 8, -32, 16, 0.5)]
    assert focus.lengths(one + two) == [tuple(two), tuple(one)]


def make(reel=4, matched=8, count=6, options=None):
    reels = [(f"r{i}", f"q{i}") for i in range(reel)]
    others = iter([(f"m{i}", f"n{i}") for i in range(matched)])
    both = options or (lambda a, b, question: (["x", "y"], {}))

    def render(a, b, chosen, question):
        return duel(f"{a}-{b}", a=a, b=b)

    return focus.build(
        "f1", count, 3, reels, lambda taken: next(others, None), both, render,
        lambda a, b: {"years": 1},
    )  # fmt: skip


def test_a_set_crosses_where_songs_come_from_with_what_is_asked():
    got = make()
    ds = got["duels"]
    assert len(ds) == 6 and got["cohort"] == "discovery" and got["policy"] == focus.POLICY
    assert [d["song_source"] for d in ds].count("reel") == 3
    for source in ("reel", "matched"):
        asked = {d["stratum"] for d in ds if d["song_source"] == source}
        assert asked == {"length", "planner"}
    assert all(d["repeat_of"] is None and d["match"] == {"years": 1} for d in ds)
    assert len({(d["a"], d["b"]) for d in ds}) == 6
    assert {(c["a"], c["b"]) for c in got["contexts"]} >= {(d["a"], d["b"]) for d in ds}


def test_a_pair_without_one_question_is_asked_the_other_and_misses_are_logged():
    def options(a, b, question):
        if a == "m0":
            return [], {"blocked": 1}
        return (["x", "y"], {}) if question == "planner" else ([], {"no_length": 1})

    got = make(options=options)
    assert {d["stratum"] for d in got["duels"]} == {"planner"}
    assert any(c["a"] == "m0" and "left_out" in c for c in got["contexts"])


def test_too_few_dj_pairs_are_filled_with_matched_ones():
    got = make(reel=1, count=6)
    assert [d["song_source"] for d in got["duels"]].count("reel") == 1
    assert len(got["duels"]) == 6


def cut(a, b, a_window=(40.0, 44.0), b_window=(20.0, 24.0), gap=4.0, speeds=(1.0, 1.0), **kw):
    row = {"a": a, "b": b, "a_window": a_window, "b_window": b_window, "gap_s": gap}
    return row | {"speeds": speeds, "trusted": True, "reel": f"reel-{a}{b}"} | kw


def test_the_djs_moments_keep_both_songs_at_the_same_point_of_the_reel():
    a, b = cues.Side(*track("A")), cues.Side(*track("B"))  # 2 s bars
    got = focus.dj_windows(a, b, cut("A", "B"))
    assert got
    for w in got:
        x, y = w.exit.anchor.time_s, w.entry.anchor.time_s
        assert 38.0 <= x <= 46.0
        assert abs((y - 20.0) - (x - 40.0)) <= 2.0
    assert len({w.exit.bar for w in got}) >= 3


def test_a_dj_may_leave_earlier_than_our_planner_ever_would():
    a, b = track("A"), track("B")
    early = cut("A", "B", a_window=(10.0, 10.0), b_window=(4.0, 4.0), gap=0.0)
    plans = focus.dj_plans(*a, *b, STEMS, early)
    assert plans and all(8.0 <= p.reveal_a.time_s <= 12.0 for p in plans)
    assert [p.score for p in plans] == sorted((p.score for p in plans), reverse=True)


def test_the_best_known_cut_of_a_pair_is_asked_and_no_song_fills_the_set():
    rows = [
        cut("a", "b", gap=9.0),
        cut("a", "b", gap=1.0, reel="tight"),
        cut("c", "d", gap=0.5),
        cut("e", "f", gap=0.1, trusted=False),
        cut("s", "g", gap=2.0),
        cut("s", "h", gap=3.0),
        cut("s", "i", gap=4.0),
        cut("s", "l", gap=5.0),
        cut("m", "n", gap=15.0),
        cut("j", "k", gap=0.0),
    ]
    got = focus.dj_cuts(rows, first={("a", "b")}, asked={("j", "k")})
    assert [(r["a"], r["b"]) for r in got] == [
        ("a", "b"),
        ("c", "d"),
        ("s", "g"),
        ("s", "h"),
        ("s", "i"),
    ]
    assert got[0]["reel"] == "tight"


def test_a_set_can_ask_one_question_about_dj_pairs_only():
    reels = [(f"r{i}", f"q{i}") for i in range(5)]
    got = focus.build(
        "m1", 4, 3, reels, lambda taken: None, lambda a, b, q: (["x", "y"], {}),
        lambda a, b, chosen, q: duel(f"{a}-{b}", a=a, b=b), lambda a, b: {},
        questions=("moment",), from_reels=4,
    )  # fmt: skip
    assert [d["stratum"] for d in got["duels"]] == ["moment"] * 4
    assert {d["song_source"] for d in got["duels"]} == {"reel"}
