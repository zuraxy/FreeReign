"""OPM / international and mixed-language labels for the MVP route rules (ENG-025, Q12 (c)):
a computed default that `overrides.json` can override."""

from __future__ import annotations

import csv

from rdj import labels
from rdj.store import Library, Stamp


def _rec(tid, artists, playlists=("Bar_Club_Party_Candidates",), language=""):
    return {"track_id": tid, "artists": artists, "playlists": list(playlists), "language": language}


def test_main_artist_is_the_first_credit():
    assert labels.main_artist("Drake, Wizkid, Kyla") == "drake"
    assert labels.main_artist("  Up Dharma Down ") == "up dharma down"
    assert labels.main_artist("") == ""


def test_scene_from_direct_evidence_artist_and_default():
    records = [
        _rec("tag", "Band A", ("Roadtrip_Candidates",), language="OPM"),
        _rec("list", "Band B", ("OPM_Karaoke_Candidates",)),
        _rec("tl", "Band C"),
        _rec("same_artist", "Band A, Someone"),  # Band A has an OPM-tagged song
        _rec("featured", "Star, Band B"),  # Band B only featured: no evidence
        _rec("intl", "Star", ("Night_Drive_Candidates",), language="International"),
        _rec("plain", "Other"),
    ]
    out = labels.build_labels(
        records, lyrics_language={"tl": "tl"}, survey_mixed=set(), overrides={}
    )
    got = {t: (lab.scene, lab.scene_source) for t, lab in out.items()}
    assert got == {
        "tag": ("opm", "manifest"),
        "list": ("opm", "playlist"),
        "tl": ("opm", "lyrics"),
        "same_artist": ("opm", "artist"),
        "featured": ("international", "default"),
        "intl": ("international", "manifest"),
        "plain": ("international", "default"),
    }


def test_overrides_win_for_scene_and_mixed_language():
    records = [_rec("a", "Band A", ("OPM_Karaoke_Candidates",)), _rec("b", "Star")]
    out = labels.build_labels(
        records,
        lyrics_language={},
        survey_mixed={"b"},
        overrides={"a": {"scene": "international"}, "b": {"mixed_language": False}},
    )
    assert (out["a"].scene, out["a"].scene_source) == ("international", "override")
    assert (out["b"].mixed_language, out["b"].mixed_source) == (False, "override")


def test_mixed_language_from_the_survey():
    out = labels.build_labels(
        [_rec("m", "X"), _rec("n", "Y")], lyrics_language={}, survey_mixed={"m"}, overrides={}
    )
    assert (out["m"].mixed_language, out["m"].mixed_source) == (True, "survey")
    assert (out["n"].mixed_language, out["n"].mixed_source) == (False, "default")


def test_load_labels_reads_the_library(tmp_path):
    lib = Library(tmp_path)
    for tid, artists, pls in (("a", "Band A", ["OPM_Karaoke_Candidates"]), ("b", "Band A", [])):
        lib.save_track({**_rec(tid, artists, pls), "primary_source": {"sha256": "s"}})
    lib.save_analysis("b", "lyrics", Stamp("lyrics", "1", "m", "s"), {"language": "en"})
    (tmp_path / "b" / "overrides.json").write_text('{"lyrics_language": "tl"}', encoding="utf-8")
    reports = tmp_path / "_reports"
    reports.mkdir()
    for name, mixed in (
        ("language-survey-20261101.csv", "True"),
        ("language-survey-20261201.csv", "False"),
    ):
        with (reports / name).open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["track_id", "mixed"])
            w.writeheader()
            w.writerow({"track_id": "a", "mixed": mixed})
    out = labels.load_labels(lib)
    assert out["a"].scene_source == "playlist"
    assert out["b"].scene_source == "lyrics"  # the override's language beats the stored one
    assert out["a"].mixed_language is False  # the newest survey wins
