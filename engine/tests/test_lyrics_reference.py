"""Lyrics reference check (scripts/lyrics_reference.py): word error rate against public lyrics.

The script looks each track up in LRCLIB (artist, title, duration), caches the reply inside the
library, and measures our WhisperX transcript against it (Decisions Q7). These tests never touch
the network: the HTTP call is a fake.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "lyrics_reference.py"
_spec = importlib.util.spec_from_file_location("lyrics_reference", SCRIPT)
lr = importlib.util.module_from_spec(_spec)
sys.modules["lyrics_reference"] = lr
_spec.loader.exec_module(lr)


# --------------------------------------------------------------------------- text


def test_normalize_drops_section_tags_case_accents_and_punctuation():
    text = "[Chorus]\nDon't STOP, mi corazón!\n(oh-oh) Ya'll\n[Verse 2: Someone]"
    assert lr.normalize_words(text) == ["dont", "stop", "mi", "corazon", "oh", "oh", "yall"]


def test_normalize_empty():
    assert lr.normalize_words("") == []
    assert lr.normalize_words("[Instrumental]") == []


def test_wer_identical_is_zero():
    w = lr.word_errors(["a", "b", "c"], ["a", "b", "c"])
    assert w == {"ref_words": 3, "hyp_words": 3, "sub": 0, "ins": 0, "del": 0, "wer": 0.0}


def test_wer_counts_each_edit_kind():
    # ref: a b c d ; hyp: a x c d e  -> 1 substitution (b->x), 1 insertion (e)
    w = lr.word_errors(["a", "b", "c", "d"], ["a", "x", "c", "d", "e"])
    assert (w["sub"], w["ins"], w["del"]) == (1, 1, 0)
    assert w["wer"] == 0.5
    # ref: a b c ; hyp: a c -> 1 deletion
    w = lr.word_errors(["a", "b", "c"], ["a", "c"])
    assert (w["sub"], w["ins"], w["del"]) == (0, 0, 1)


def test_wer_with_empty_reference_is_none():
    assert lr.word_errors([], ["a"])["wer"] is None


# --------------------------------------------------------------------------- matching


def _cand(**kw):
    base = {
        "id": 1,
        "trackName": "Song",
        "artistName": "Artist",
        "duration": 200.0,
        "instrumental": False,
        "plainLyrics": "la la",
    }
    base.update(kw)
    return base


def test_pick_candidate_prefers_closest_duration_with_matching_title():
    cands = [
        _cand(id=1, duration=260.0),
        _cand(id=2, duration=203.0),
        _cand(id=3, trackName="Other", duration=200.0),
        _cand(id=4, duration=199.0, plainLyrics=None),
        _cand(id=5, duration=200.0, instrumental=True),
    ]
    assert lr.pick_candidate(cands, title="Song", duration=200.0)["id"] == 2


def test_pick_candidate_title_match_ignores_feat_and_remaster_suffixes():
    cands = [_cand(trackName="Song (feat. Someone) - 2011 Remaster")]
    assert lr.pick_candidate(cands, title="Song", duration=200.0) is not None


def test_pick_candidate_none_when_too_far_in_duration():
    assert lr.pick_candidate([_cand(duration=230.0)], title="Song", duration=200.0) is None


# --------------------------------------------------------------------------- sampling


def _rows():
    rows = []
    for i in range(10):
        rows.append({"track_id": f"en{i}", "language": "en", "instrumental": False})
    for i in range(3):
        rows.append({"track_id": f"tl{i}", "language": "tl", "instrumental": False})
    rows.append({"track_id": "inst", "language": None, "instrumental": True})
    return rows


def test_sample_respects_quotas_skips_instrumental_and_is_deterministic():
    quotas = {"en": 4, "tl": 5}
    a = lr.sample_tracks(_rows(), quotas, seed=7)
    b = lr.sample_tracks(_rows(), quotas, seed=7)
    assert [r["track_id"] for r in a] == [r["track_id"] for r in b]
    langs = [r["language"] for r in a]
    assert langs.count("en") == 4 and langs.count("tl") == 3  # only 3 tl exist
    assert all(not r["instrumental"] for r in a)


def test_select_all_skips_instrumental_and_names_its_own_report():
    picked, name = lr.select_tracks(_rows(), all_tracks=True, track_ids=None, quotas={}, seed=7)
    assert len(picked) == 13 and all(not r["instrumental"] for r in picked)
    assert name == "lyrics-reference-all"


def test_select_sample_keeps_the_pilot_report_name_and_tracks_get_their_own():
    _, name = lr.select_tracks(_rows(), all_tracks=False, track_ids=None, quotas={"en": 2}, seed=7)
    assert name == "lyrics-reference"
    picked, name = lr.select_tracks(
        _rows(), all_tracks=False, track_ids=["tl1", "en0"], quotas={}, seed=7
    )
    assert sorted(r["track_id"] for r in picked) == ["en0", "tl1"]
    assert name == "lyrics-reference-tracks"


# --------------------------------------------------------------------------- lookup + cache


class FakeHttp:
    def __init__(self, replies):
        self.replies = replies  # path -> (status, body)
        self.calls = []

    def __call__(self, path, params):
        self.calls.append((path, dict(params)))
        status, body = self.replies.get(path, (404, None))
        return status, body


TRACK = {
    "track_id": "t1",
    "title": "Song",
    "artists": "Artist, Guest",
    "album": "Album",
    "duration_s": 201.0,
    "spotify_length_s": 200.0,
}


def test_lookup_falls_back_to_search_and_caches(tmp_path):
    http = FakeHttp({"/api/get": (404, None), "/api/search": (200, [_cand(id=9)])})
    ref = lr.lookup(TRACK, tmp_path, http=http, offline=False)
    assert ref["found"] and ref["id"] == 9
    assert [c[0] for c in http.calls] == ["/api/get", "/api/search"]
    assert http.calls[0][1]["artist_name"] == "Artist"  # first credited artist
    assert http.calls[0][1]["duration"] == 200
    cached = json.loads((tmp_path / "t1.json").read_text(encoding="utf-8"))
    assert cached["id"] == 9 and cached["plainLyrics"] == "la la"

    # Second lookup is served from the cache.
    again = lr.lookup(TRACK, tmp_path, http=http, offline=False)
    assert again["id"] == 9 and len(http.calls) == 2


def test_lookup_caches_misses_too(tmp_path):
    http = FakeHttp({})
    assert lr.lookup(TRACK, tmp_path, http=http, offline=False)["found"] is False
    n = len(http.calls)
    assert lr.lookup(TRACK, tmp_path, http=http, offline=False)["found"] is False
    assert len(http.calls) == n


def test_offline_lookup_never_calls_http(tmp_path):
    def boom(path, params):
        raise AssertionError("network used in offline mode")

    assert lr.lookup(TRACK, tmp_path, http=boom, offline=True) is None


# --------------------------------------------------------------------------- measuring


def _lyrics(text):
    return {"language": "en", "segments": [{"text": t} for t in text.split("|")]}


def test_measure_row_has_numbers_but_no_lyric_text():
    # Invented text: real lyrics never go into the repository.
    ref = {"found": True, "id": 9, "duration": 200.0, "plainLyrics": "purple engines hum at noon"}
    row = lr.measure(TRACK, _lyrics("purple engines|hum at moon"), ref, source_kind="youtube")
    assert row["matched"] is True
    assert row["sub"] == 1 and row["wer"] == 0.2
    assert row["duration_diff_s"] == 1.0
    flat = json.dumps(row)
    for word in ("engines", "noon", "moon"):
        assert word not in flat


def test_measure_unmatched_row():
    row = lr.measure(TRACK, _lyrics("x"), {"found": False}, source_kind="youtube-music")
    assert row["matched"] is False and row["wer"] is None


def test_summary_medians_by_language_and_source():
    rows = [
        {"matched": True, "language": "en", "source_kind": "youtube", "wer": 0.1},
        {"matched": True, "language": "en", "source_kind": "youtube-music", "wer": 0.3},
        {"matched": True, "language": "tl", "source_kind": "youtube", "wer": 0.5},
        {"matched": False, "language": "tl", "source_kind": "youtube", "wer": None},
    ]
    s = lr.summarize(rows)
    assert s["tracks"] == 4 and s["matched"] == 3
    assert s["median_wer"] == 0.3
    assert s["by_language"]["en"] == {"tracks": 2, "matched": 2, "median_wer": 0.2}
    assert s["by_language"]["tl"] == {"tracks": 2, "matched": 1, "median_wer": 0.5}
    assert s["by_source"]["youtube"]["matched"] == 2
