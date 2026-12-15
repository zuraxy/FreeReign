"""Route labels for the MVP rules (ENG-025): is a track OPM, and does it mix languages?

Owner, 6 Dec 2026: "for mvp, we do not mix OPM and non-OPM. If a song has mixed languages, we
focus more on beat instead of doing risky wordplays." Q12 (c): the labels are a computed default
that a track's `overrides.json` can override (`"scene": "opm" | "international"`,
`"mixed_language": true | false`), the same way the lyrics language works.

Scene, first rule that applies:
1. `overrides.json` `scene`.
2. Direct evidence on the track: the manifest `language` column says OPM (`manifest`), it is on
   an `OPM_*` playlist (`playlist`), or its lyrics language is Tagalog, with a `lyrics_language`
   override beating the stored one (`lyrics`).
3. Its main artist (first credit) has direct evidence on another track (`artist`), for Filipino
   artists singing in English. Featured artists don't count: names collide (the "Kyla" on Drake's
   "One Dance" is not the OPM singer).
4. Otherwise international (`manifest` if the column says International, else `default`).

Mixed language: `overrides.json` `mixed_language`, else the newest language survey's `mixed`
column (E6, `<library>/_reports/language-survey-*.csv`), else false.

Labels are computed on demand from track records, lyrics results, overrides and the survey, and
never stored, so they can't go stale. The `source` fields say why each label was given.
"""

from __future__ import annotations

import csv
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from rdj.store import Library

OPM = "opm"
INTERNATIONAL = "international"
SCENES = (OPM, INTERNATIONAL)
OPM_PLAYLIST_PREFIX = "OPM_"
OPM_LYRICS_LANGUAGES = frozenset({"tl"})
SURVEY_GLOB = "language-survey-*.csv"


@dataclass(frozen=True)
class TrackLabels:
    scene: str
    scene_source: str  # override | manifest | playlist | lyrics | artist | default
    mixed_language: bool
    mixed_source: str  # override | survey | default


def main_artist(artists: str) -> str:
    return (artists or "").split(",")[0].strip().lower()


def _direct_opm(rec: dict[str, Any], lyrics_language: str | None) -> str | None:
    if (rec.get("language") or "").rstrip("?").upper() == "OPM":
        return "manifest"
    if any(p.startswith(OPM_PLAYLIST_PREFIX) for p in rec.get("playlists") or []):
        return "playlist"
    if lyrics_language in OPM_LYRICS_LANGUAGES:
        return "lyrics"
    return None


def build_labels(
    records: Iterable[dict[str, Any]],
    lyrics_language: dict[str, str | None],
    survey_mixed: set[str],
    overrides: dict[str, dict[str, Any]],
) -> dict[str, TrackLabels]:
    """Pure: labels for every record. `lyrics_language` holds each track's effective lyrics
    language (override first); `survey_mixed` the track IDs the survey found mixed."""
    records = list(records)
    direct = {r["track_id"]: _direct_opm(r, lyrics_language.get(r["track_id"])) for r in records}
    opm_artists = {main_artist(r.get("artists", "")) for r in records if direct[r["track_id"]]}
    opm_artists.discard("")

    out: dict[str, TrackLabels] = {}
    for r in records:
        tid = r["track_id"]
        o = overrides.get(tid) or {}
        if o.get("scene") in SCENES:
            scene, scene_source = o["scene"], "override"
        elif direct[tid]:
            scene, scene_source = OPM, direct[tid]
        elif main_artist(r.get("artists", "")) in opm_artists:
            scene, scene_source = OPM, "artist"
        elif (r.get("language") or "") == "International":
            scene, scene_source = INTERNATIONAL, "manifest"
        else:
            scene, scene_source = INTERNATIONAL, "default"

        if isinstance(o.get("mixed_language"), bool):
            mixed, mixed_source = o["mixed_language"], "override"
        elif tid in survey_mixed:
            mixed, mixed_source = True, "survey"
        else:
            mixed, mixed_source = False, "default"
        out[tid] = TrackLabels(scene, scene_source, mixed, mixed_source)
    return out


def survey_mixed_ids(library: Library) -> set[str]:
    """Track IDs the newest language survey marks mixed (empty without a survey)."""
    reports = sorted((library.root / "_reports").glob(SURVEY_GLOB))
    if not reports:
        return set()
    with reports[-1].open(encoding="utf-8", newline="") as fh:
        return {row["track_id"] for row in csv.DictReader(fh) if row.get("mixed") == "True"}


def load_labels(library: Library) -> dict[str, TrackLabels]:
    """Labels for every track in the library (all of it: the artist rule looks across lists)."""
    records = list(library.iter_tracks())
    overrides = {r["track_id"]: library.load_overrides(r["track_id"]) for r in records}
    languages: dict[str, str | None] = {}
    for r in records:
        tid = r["track_id"]
        forced = overrides[tid].get("lyrics_language")
        stored = (library.load_analysis(tid, "lyrics") or {}).get("language")
        languages[tid] = forced or stored
    return build_labels(records, languages, survey_mixed_ids(library), overrides)
