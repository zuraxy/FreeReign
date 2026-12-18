"""The next song (ENG-059): the same pool for everyone, fit and execution apart, waiting as a
choice. Songs are built in memory; nothing is rendered except in the clip test."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from test_planner import INTL, OPM, view

from rdj import duel_sampler, focus, next_song
from rdj.next_song import Song


def song(tid, year=2012, moods=None, artist=None, **kw):
    return Song(view(tid, **kw), tid, year, moods or {}, artist or tid)


def choice(verified=None, music=0.8, technique="bridge", reason=None, moments=((8, 8), (16, 8))):
    """What `mixsearch.choose` gives back, as far as the selector reads it."""

    def cand(x, y, rejected):
        cut = lambda bar: SimpleNamespace(bar=bar, time_s=0.5 + 2.0 * bar)  # noqa: E731
        plan = SimpleNamespace(
            plan_id=f"p{x}-{y}", technique=technique, reveal_a=cut(x), reveal_b=cut(y),
            features={"music": music},
        )  # fmt: skip
        return SimpleNamespace(
            plan=plan, verified=verified or 0.1, rejected=rejected, diagnostics={"faults": {}}
        )

    rows = [cand(x, y, verified is None) for x, y in moments]
    return SimpleNamespace(
        best=None if verified is None else rows[0], candidates=rows, log={}, reason=reason
    )


def decide(a, pool, results, **kw):
    asked = []

    def evaluate(tid, playhead):
        asked.append(tid)
        return results[tid] if isinstance(results, dict) else results

    return next_song.decide(a, pool, evaluate, **kw), asked


# --------------------------------------------------------------------------- the pool


def test_the_pool_says_why_songs_are_out():
    a = song("a", labels=INTL)
    pool = [
        a,
        song("a2"),
        song("opm", labels=OPM),
        song("heard"),
        song("short", n_bars=12, sections=[0]),
        song("ok"),
    ]
    family = {"a": "f1", "a2": "f1", "opm": "f2", "heard": "f3", "short": "f4", "ok": "f5"}
    pool = [Song(s.view, family[s.id], s.year, s.moods, s.artist) for s in pool]
    left, out = next_song.allowed(pool[0], pool, ["f3"])
    assert [s.id for s in left] == ["ok"]
    assert out == {"same_song": 2, "blocked_route": 1, "already_played": 1, "too_short": 1}


# --------------------------------------------------------------------------- retrieval


def test_retrieval_keeps_a_lane_for_the_old_planner_and_spreads_artists():
    a = song("a")
    pool = [song(f"s{i:02}", artist="same", lufs=-8.0) for i in range(20)]
    pool += [song(f"t{i:02}", bpm=128.0) for i in range(10)] + [song("old", bpm=170.0)]
    got = next_song.retrieve(a, pool, "hold", k=12, legacy=["old"])
    assert len(got) == 12 and len({r["b"] for r in got}) == 12
    assert next(r for r in got if r["b"] == "old")["lane"] == "legacy"
    assert sum(r["b"].startswith("s") for r in got) <= next_song.PER_ARTIST


def test_what_is_not_known_is_said_and_counts_for_nothing():
    a, b = song("a", year=None), song("b")
    parts, missing = next_song.likeness(a, b, "hold")
    assert {"era", "style", "mood"} <= set(missing)
    assert parts["era"] == parts["style"] == parts["mood"] == 0.5


def test_direction_changes_what_fits():
    a = song("a", rms=[-12.0] * 64)
    loud = song("loud", rms=[-8.0] * 64)
    soft = song("soft", rms=[-16.0] * 64)
    up = {s.id: next_song.fit(a, s, "up")["fit"] for s in (loud, soft)}
    down = {s.id: next_song.fit(a, s, "down")["fit"] for s in (loud, soft)}
    assert up["loud"] > up["soft"] and down["soft"] > down["loud"]


def test_fit_is_about_the_phrase_that_follows():
    a = song("a")
    stays = song("stays")
    drops = song("drops", rms=[-12.0 if i % 16 < 2 else -30.0 for i in range(64)])
    assert next_song.fit(a, stays, "hold")["fit"] > next_song.fit(a, drops, "hold")["fit"]


# --------------------------------------------------------------------------- the decision


def test_only_three_songs_are_rendered_and_ranks_are_kept_apart():
    a, pool = song("a"), [song(f"s{i}", bpm=120.0 + i / 2) for i in range(8)]
    got, asked = decide(a, pool, choice(1.0))
    assert len(asked) == next_song.FINALISTS == len(got["options"])
    assert got["action"] == "play" and got["b"] in asked
    assert set(got["ranks"]) == {"combined", "execution_only", "fit_only", "legacy"}
    first = got["options"][0]
    assert first["combined"] == pytest.approx(
        0.5 * first["fit"] + 0.5 * first["execution"], abs=1e-3
    )


def test_a_song_without_a_safe_handover_is_out_whatever_its_fit():
    a, pool = song("a"), [song("near"), song("other", bpm=123.0)]
    got, _ = decide(
        a, pool, {"near": choice(None, reason="every render broke"), "other": choice(1.0)}
    )
    assert got["b"] == "other"
    lost = next(x for x in got["options"] if x["b"] == "near")
    assert lost["combined"] is None and lost["why_not"] == "every render broke"


def test_a_song_knows_its_main_artist_and_not_a_first_letter(tmp_path, monkeypatch):
    monkeypatch.setattr(focus, "year", lambda file: 2012)
    (tmp_path / "x.mp3").touch()
    rec = {"artists": "Beyoncé, JAŸ-Z", "primary_source": {"path": "x.mp3"}}
    studio = SimpleNamespace(
        families=lambda: {"t": "f"},
        views={"t": SimpleNamespace(label="Beyoncé, JAŸ-Z - Song")},
        records={"t": rec},
        songs_root=tmp_path,
        library=SimpleNamespace(load_analysis=lambda tid, kind: None),
    )
    (song,) = duel_sampler.Studio.songs(studio)
    assert song.artist == "beyoncé"


def test_the_reason_a_song_lost_is_where_it_lost_most():
    top = {"fit": 0.77, "execution": 0.76}
    better_fit = {
        "fit": 0.79,
        "execution": 0.73,
        "phrase": {"stays": 0.9},
        "likeness": {"era": 0.1},
    }
    assert "handover is weaker" in next_song._lost(top, better_fit)
    worse_fit = better_fit | {"fit": 0.5, "execution": 0.75}
    assert "mostly in era" in next_song._lost(top, worse_fit)


def test_a_weak_best_option_waits_once_for_the_next_phrase():
    a, pool = song("a"), [song("b")]
    weak = choice(0.05)
    got, _ = decide(a, pool, weak, playhead_s=20.0)
    assert got["action"] == "wait" and got["wait_for"]["a_s"] > 20.0
    assert got["wait_for"]["bar"] in a.view.phrase_starts
    again, _ = decide(a, pool, weak, playhead_s=20.0, waited=True)
    assert again["action"] == "play" and again["warning"]


def test_near_the_end_the_safest_exit_comes_with_a_warning():
    a, pool = song("a"), [song("b")]
    broken = choice(None, reason="every render broke")
    late = a.view.downbeats[50]
    got, _ = decide(a, pool, broken, playhead_s=late)
    assert got["action"] == "play" and got["forced"] and "safest" in got["warning"]
    early, _ = decide(a, pool, broken, playhead_s=10.0, waited=True)
    assert early["action"] == "continue"  # A has music left: nothing broken is played


def test_the_same_inputs_give_the_same_answer():
    a, pool = song("a"), [song(f"s{i}") for i in range(6)]
    one, _ = decide(a, pool, choice(1.0))
    two, _ = decide(a, list(reversed(pool)), choice(1.0))
    drop = {"latency_s"}
    assert {k: v for k, v in one.items() if k not in drop} == {
        k: v for k, v in two.items() if k not in drop
    }


# --------------------------------------------------------------------------- two songs, one listen


def test_each_version_goes_on_in_its_own_song(tmp_path):
    """A wrong continuation can't pass: B1 and B2 end in different tones."""
    pytest.importorskip("pedalboard")
    pytest.importorskip("pyloudnorm")
    import numpy as np
    import soundfile as sf
    from test_mixsearch import deck

    from rdj import mixsearch, reviewset

    a = deck("A", lines=[(i, i + 3) for i in range(0, 36, 4)])
    b1 = deck("B1", lines=[(8, 11), (12, 15)], freq=2500.0)
    b2 = deck("B2", lines=[(8, 11), (12, 15)], freq=900.0)
    arms = []
    for b in (b1, b2):
        best = mixsearch.choose(a, b, renders=1).candidates[0]
        arms.append(reviewset.Arm(b.track_id, best, b=b))
    got = reviewset.compare(a, b1, arms, reviewset.clips_dir(tmp_path), "duel", "reveal", name="s")
    assert [x["b"] for x in got["arms"]] == ["B1", "B2"]

    def tone(row):
        x, sr = sf.read(reviewset.clips_dir(tmp_path) / row["clip"]["file"])
        tail = x[-2 * sr :, 0] * np.hanning(2 * sr)
        power = np.abs(np.fft.rfft(tail))
        near = lambda f: power[int(2 * f) - 20 : int(2 * f) + 20].max()  # noqa: E731
        return near(2500.0) / near(900.0)

    assert tone(got["arms"][0]) > 3 > 1 / 3 > tone(got["arms"][1])
