"""Reference-lyrics text handling (rdj.lyrics_text) for Decisions Q7 (b).

The lyrics pass can replace Whisper's words with the official text (LRCLIB) and time those words
with WhisperX alignment. These pure parts decide whether a reference fits the recording and give
each official line a time window to align in, using Whisper's own timed words as anchors.
"""

from __future__ import annotations

from rdj import lyrics_text as lt


def test_reference_lines_drop_tags_and_blank_lines():
    plain = "[Verse 1]\nHello there\n\n(oh) General Kenobi!\n[Chorus]\n"
    assert lt.reference_lines(plain) == ["Hello there", "(oh) General Kenobi!"]


def test_align_pairs_marks_matches_substitutions_and_gaps():
    pairs = lt.align_pairs(["a", "b", "c", "d"], ["a", "x", "d", "e"])
    assert pairs == [(0, 0), (1, 1), (2, None), (3, 2), (None, 3)]


def test_word_errors_from_pairs():
    w = lt.word_errors(["a", "b", "c", "d"], ["a", "x", "c", "d", "e"])
    assert (w["sub"], w["ins"], w["del"], w["wer"]) == (1, 1, 0, 0.5)


def test_plan_segments_uses_whisper_times_for_matched_lines():
    # Invented text: real lyrics never go into the repository.
    lines = ["purple engines hum at noon", "were walking past the river once again"]
    hyp = [
        ("purple", 10.0, 10.4),
        ("engines", 10.5, 11.0),
        ("hum", 11.1, 11.2),
        ("at", 11.3, 11.5),
        ("moon", 11.6, 12.0),  # a substitution still anchors the line
        ("we're", 14.0, 14.2),
        ("walking", 14.3, 14.5),
        ("past", 14.6, 14.7),
        ("the", 14.8, 15.0),
        ("river", 15.1, 15.2),
        ("once", 15.3, 15.4),
        ("again", 15.5, 16.0),
    ]
    segs = lt.plan_segments(lines, hyp, song_end=60.0, pad=0.5)
    assert [s["text"] for s in segs] == lines
    assert (segs[0]["start"], segs[0]["end"]) == (9.5, 12.5)
    assert (segs[1]["start"], segs[1]["end"]) == (13.5, 16.5)


def test_plan_segments_spreads_lines_whisper_skipped_over_the_gap():
    # Whisper heard lines 1 and 4 only; lines 2-3 (2 and 6 words) fall between them.
    lines = ["one two", "three four", "five six seven eight nine ten", "eleven twelve"]
    hyp = [("one", 0.0, 1.0), ("two", 1.0, 2.0), ("eleven", 10.0, 11.0), ("twelve", 11.0, 12.0)]
    segs = lt.plan_segments(lines, hyp, song_end=20.0, pad=0.0)
    # The 8 s gap (2 -> 10) is split by word count: 2 words -> 2 s, 6 words -> 6 s.
    assert (segs[1]["start"], segs[1]["end"]) == (2.0, 4.0)
    assert (segs[2]["start"], segs[2]["end"]) == (4.0, 10.0)
    assert (segs[3]["start"], segs[3]["end"]) == (10.0, 12.0)


def test_plan_segments_ignores_untimed_whisper_words():
    lines = ["alpha beta"]
    segs = lt.plan_segments(lines, [("alpha", None, None), ("beta", 5.0, 6.0)], 30.0, pad=0.0)
    assert (segs[0]["start"], segs[0]["end"]) == (5.0, 6.0)


def test_plan_segments_clips_to_the_song_and_keeps_a_minimum_window():
    lines = ["start", "tail line"]
    segs = lt.plan_segments(lines, [("start", 0.1, 0.2)], song_end=3.0, pad=0.5)
    assert segs[0]["start"] == 0.0
    assert segs[1]["end"] == 3.0  # the unheard last line runs to the end of the song
    assert all(s["end"] - s["start"] >= lt.MIN_SEGMENT_S for s in segs)


def test_gate_accepts_a_close_reference():
    ref = "a b c d e f g h i j".split() * 3
    hyp = list(ref)
    hyp[3] = "x"
    ok, stats, reason = lt.reference_gate(ref, hyp)
    assert ok and reason is None
    assert stats["insertion_rate"] == 0.0 and stats["wer_vs_whisper"] == 0.033


def test_gate_accepts_a_transcript_that_skipped_lines():
    # Whisper missing half the song is exactly what the reference is meant to fix.
    ref = [f"w{i}" for i in range(100)]
    ok, _, _ = lt.reference_gate(ref, ref[:50])
    assert ok


def test_gate_rejects_a_different_version():
    # A remix with an extra verse: many heard words aren't in the reference at all. In E8 the two
    # likely mismatches had 31-32% of heard words unmatched; the other 47 songs had 8% or less.
    ref = [f"w{i}" for i in range(70)]
    hyp = ref + [f"extra{i}" for i in range(30)]
    ok, stats, reason = lt.reference_gate(ref, hyp)
    assert not ok and "version" in reason
    assert stats["insertion_rate"] == 0.3
    assert stats["confirmed_share"] == 0.7


def test_gate_rejects_too_short_a_transcript():
    ok, _, reason = lt.reference_gate([f"w{i}" for i in range(100)], ["w1", "w2"])
    assert not ok and "too few" in reason
