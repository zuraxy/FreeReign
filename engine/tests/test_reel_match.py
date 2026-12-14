"""Reel identification by lyrics (ENG-008, rdj/reel_match.py).

A reel's timed words are matched against the library's timed lyrics: runs of shared 3-word
phrases whose timings line up give the song, where it sits in the reel and in the song, and the
playback speed. All text here is invented (real lyrics never go into the repository).
"""

from __future__ import annotations

import pytest

from rdj import reel_match as rm


def _track(prefix: str, n: int = 120, step: float = 0.5, start: float = 0.0):
    """A song of n unique invented words, one every `step` seconds."""
    return [(f"{prefix}{i}", start + i * step, start + i * step + 0.3) for i in range(n)]


def _excerpt(track, first: int, count: int, at: float, speed: float = 1.0):
    """Words first..first+count of a track as heard in a reel starting at `at` seconds, with the
    song played `speed` times faster."""
    t0 = track[first][1]
    return [
        (w, at + (s - t0) / speed, at + (e - t0) / speed)
        for w, s, e in track[first : first + count]
    ]


def _library(**tracks):
    return rm.LyricsIndex.build(tracks)


def test_tokens_normalize_and_drop_untimed_words():
    words = [
        {"word": "Don't", "start": 1.0, "end": 1.2},
        {"word": "STOP,", "start": 1.3, "end": 1.5},
        {"word": "rock-and", "start": 1.6, "end": 2.0},
        {"word": "lost", "start": None, "end": None},
        {"word": "...", "start": 2.1, "end": 2.2},
    ]
    toks = rm.tokens(words)
    assert [t[0] for t in toks] == ["dont", "stop", "rock", "and"]
    assert toks[2][1:] == (1.6, 2.0) and toks[3][1:] == (1.6, 2.0)


def test_finds_one_song_with_its_position_and_speed():
    a = _track("a")
    index = _library(A=a, B=_track("b"))
    reel = _excerpt(a, first=40, count=20, at=3.0)
    segs = rm.find_segments(reel, index)
    assert len(segs) == 1
    s = segs[0]
    assert s.track_id == "A"
    assert s.reel_start == pytest.approx(3.0, abs=0.01)
    assert s.track_start == pytest.approx(a[40][1], abs=0.01)
    assert s.speed == pytest.approx(1.0, abs=0.02)
    assert s.anchors >= 3


def test_finds_a_transition_between_two_songs_and_the_second_ones_speed():
    a, b = _track("a"), _track("b")
    index = _library(A=a, B=b, C=_track("c"))
    reel = _excerpt(a, 10, 16, at=0.0) + _excerpt(b, 50, 16, at=9.0, speed=1.1)
    segs = rm.find_segments(reel, index)
    assert [s.track_id for s in segs] == ["A", "B"]
    assert segs[1].reel_start == pytest.approx(9.0, abs=0.01)
    assert segs[1].track_start == pytest.approx(b[50][1], abs=0.01)
    assert segs[1].speed == pytest.approx(1.1, abs=0.03)
    assert segs[0].reel_end <= segs[1].reel_start


def test_a_phrase_every_song_shares_is_not_a_match():
    common = ["love", "you", "baby", "tonight"]
    tracks = {}
    for name in "ABCDEFGH":
        words = _track(name.lower())
        words[20:24] = [(w, words[20 + k][1], words[20 + k][2]) for k, w in enumerate(common)]
        tracks[name] = words
    index = _library(**tracks)
    reel = [(w, 1.0 + 0.5 * k, 1.3 + 0.5 * k) for k, w in enumerate(common)]
    reel += [(f"noise{k}", 4.0 + 0.5 * k, 4.3 + 0.5 * k) for k in range(10)]
    assert rm.find_segments(reel, index) == []


def test_a_few_matched_words_are_not_enough():
    a = _track("a")
    index = _library(A=a, B=_track("b"))
    reel = _excerpt(a, 30, 4, at=0.0)  # 4 words -> only 2 three-word phrases
    assert rm.find_segments(reel, index) == []


def test_a_duplicate_copy_of_the_song_is_kept_as_an_alternate():
    a = _track("a")
    index = _library(A=a, A_remaster=list(a), B=_track("b"))
    segs = rm.find_segments(_excerpt(a, 20, 20, at=0.0), index)
    assert len(segs) == 1
    assert {segs[0].track_id, *segs[0].alternates} == {"A", "A_remaster"}


def test_a_repeated_chorus_still_gives_one_consistent_position():
    chorus = [f"ch{k}" for k in range(8)]
    a = _track("a")
    for first in (20, 60):  # the chorus appears twice in the song
        a[first : first + 8] = [(w, a[first + k][1], a[first + k][2]) for k, w in enumerate(chorus)]
    index = _library(A=a, B=_track("b"))
    reel = _excerpt(a, 54, 14, at=0.0)  # verse words 54-59 lead into the second chorus
    segs = rm.find_segments(reel, index)
    assert len(segs) == 1
    assert segs[0].track_start == pytest.approx(a[54][1], abs=0.01)
    assert segs[0].speed == pytest.approx(1.0, abs=0.02)
