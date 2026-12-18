#!/usr/bin/env python3
"""Lyrics reference check for Decisions Q7: word error rate against public lyrics (LRCLIB).

Read-only for analysis results: it never changes `lyrics.json` or `overrides.json`. For each
sampled track it looks the song up in LRCLIB (https://lrclib.net, a free, open lyrics database)
by first credited artist, title, album and Spotify length, falling back to LRCLIB's search. It
then measures our WhisperX transcript against the official text as a word error rate.

Data handling (Data.md):
- LRCLIB replies are cached in `<library>/_lyrics_ref/lrclib/<track_id>.json` (gitignored, never
  committed or shared). Misses are cached too, so a rerun doesn't query again.
- Reports hold numbers only, never lyric text: `<library>/_reports/lyrics-reference-<date>.*`.
- Only artist, title, album and length leave the machine. `--offline` measures from the cache
  and makes no network calls.

Run from `engine/` (CPU only, no GPU needed):

    uv run python scripts/lyrics_reference.py --offline          # cache only, no network
    uv run python scripts/lyrics_reference.py                    # 50-song pilot (default quotas)
    uv run python scripts/lyrics_reference.py --track ID --track ID2
    uv run python scripts/lyrics_reference.py --all              # every MVP track (~35 min)

Caveat: lyrics sites often shorten repeated choruses and leave out ad-libs, so insertions
partly measure the reference, not our transcript. Read `sub` and `del` alongside `wer`.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
import statistics
import time
from collections.abc import Callable
from pathlib import Path

# Shared with the lyrics pass (Q7 b); also used by tests through this module.
from rdj.lyrics_text import normalize_words, word_errors

LRCLIB = "https://lrclib.net"
USER_AGENT = "FreeReign-rdj/0.1 (lyrics reference check)"
DURATION_TOL_S = 10.0
DEFAULT_QUOTAS = "en=30,tl=8,es=6,ko=4,ja=1,pt=1"  # 50 songs, roughly the library's mix

Http = Callable[[str, dict], tuple[int, object]]

# --------------------------------------------------------------------------- matching


def _title_core(title: str) -> str:
    title = re.split(r"\s+-\s+", title or "", maxsplit=1)[0]
    title = re.sub(r"[(\[][^)\]]*[)\]]", " ", title)
    return " ".join(normalize_words(title))


def _titles_match(a: str, b: str) -> bool:
    ca, cb = _title_core(a), _title_core(b)
    return bool(ca and cb) and (ca == cb or ca in cb or cb in ca)


def pick_candidate(
    cands: list, title: str, duration: float, tol: float = DURATION_TOL_S
) -> dict | None:
    """The LRCLIB entry with plain lyrics, a matching title and the closest length within `tol`
    seconds; None if there is none (a different version is worse than no reference)."""
    best, best_diff = None, None
    for c in cands or []:
        if not isinstance(c, dict) or c.get("instrumental") or not c.get("plainLyrics"):
            continue
        if not _titles_match(c.get("trackName", ""), title):
            continue
        diff = abs(float(c.get("duration") or 0) - duration)
        if diff <= tol and (best_diff is None or diff < best_diff):
            best, best_diff = c, diff
    return best


# --------------------------------------------------------------------------- sampling


def sample_tracks(rows: list[dict], quotas: dict[str, int], seed: int) -> list[dict]:
    """Deterministic per-language sample; instrumental tracks are never picked."""
    rng = random.Random(seed)
    out: list[dict] = []
    for lang, k in quotas.items():
        pool = sorted(
            (r for r in rows if r.get("language") == lang and not r.get("instrumental")),
            key=lambda r: r["track_id"],
        )
        rng.shuffle(pool)
        out.extend(pool[:k])
    return out


def select_tracks(
    rows: list[dict],
    all_tracks: bool,
    track_ids: list[str] | None,
    quotas: dict[str, int],
    seed: int,
) -> tuple[list[dict], str]:
    """The tracks to check, and the report's base name. `all_tracks` = every non-instrumental
    track; `track_ids` = just those; otherwise the per-language sample (the E8 pilot's name)."""
    if all_tracks:
        return [r for r in rows if not r.get("instrumental")], "lyrics-reference-all"
    if track_ids:
        wanted = set(track_ids)
        return [r for r in rows if r["track_id"] in wanted], "lyrics-reference-tracks"
    return sample_tracks(rows, quotas, seed), "lyrics-reference"


def parse_quotas(text: str) -> dict[str, int]:
    return {k: int(v) for k, v in (part.split("=") for part in text.split(",") if part)}


# --------------------------------------------------------------------------- lookup + cache


def _first_artist(artists: str) -> str:
    return (artists or "").split(", ")[0].strip()


def _lookup_length(track: dict) -> float:
    return float(track.get("spotify_length_s") or track.get("duration_s") or 0)


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def lookup(track: dict, cache_dir: Path, http: Http, offline: bool) -> dict | None:
    """The cached LRCLIB reference for a track, querying LRCLIB if it isn't cached (unless
    `offline`, which returns None for uncached tracks). Network errors are not cached."""
    path = cache_dir / f"{track['track_id']}.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    if offline:
        return None

    title = track.get("title", "")
    length = _lookup_length(track)
    params = {
        "artist_name": _first_artist(track.get("artists", "")),
        "track_name": title,
        "album_name": track.get("album", ""),
        "duration": round(length),
    }
    status, body = http("/api/get", params)
    if status not in (200, 404):
        return {"found": False, "error": f"get HTTP {status}"}
    hit = pick_candidate([body], title, length) if status == 200 else None
    via = "get"
    if hit is None:
        status, body = http(
            "/api/search", {"track_name": title, "artist_name": params["artist_name"]}
        )
        if status not in (200, 404):
            return {"found": False, "error": f"search HTTP {status}"}
        hit = pick_candidate(body if isinstance(body, list) else [], title, length)
        via = "search"

    record: dict = {
        "found": hit is not None,
        "source": "lrclib",
        "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "query": params,
    }
    if hit is not None:
        record["via"] = via
        for key in ("id", "trackName", "artistName", "albumName", "duration"):
            record[key] = hit.get(key)
        record["plainLyrics"] = hit.get("plainLyrics")
        record["syncedLyrics"] = hit.get("syncedLyrics")
    _write_json(path, record)
    return record


def urllib_http(path: str, params: dict) -> tuple[int, object]:
    import urllib.error
    import urllib.parse
    import urllib.request

    url = f"{LRCLIB}{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
        return 599, str(e)


# --------------------------------------------------------------------------- measuring


def _label(track: dict) -> str:
    return f"{track.get('artists', '?')} - {track.get('title', '?')}"


def measure(track: dict, lyrics: dict, ref: dict | None, source_kind: str | None) -> dict:
    """One report row: numbers only, never lyric text."""
    hyp = normalize_words(" ".join(s.get("text", "") for s in lyrics.get("segments", [])))
    row = {
        "track_id": track["track_id"],
        "track": _label(track),
        "language": lyrics.get("language"),
        "source_kind": source_kind,
        "matched": bool(ref and ref.get("found")),
        "lrclib_id": None,
        "via": None,
        "ref_duration_s": None,
        "audio_duration_s": track.get("duration_s"),
        "duration_diff_s": None,
        "ref_words": None,
        "hyp_words": len(hyp),
        "sub": None,
        "ins": None,
        "del": None,
        "wer": None,
    }
    if not row["matched"]:
        return row
    row.update(word_errors(normalize_words(ref.get("plainLyrics") or ""), hyp))
    row["lrclib_id"] = ref.get("id")
    row["via"] = ref.get("via")
    row["ref_duration_s"] = ref.get("duration")
    if ref.get("duration") is not None and track.get("duration_s") is not None:
        row["duration_diff_s"] = round(abs(float(ref["duration"]) - float(track["duration_s"])), 1)
    return row


def _group(rows: list[dict]) -> dict:
    wers = [r["wer"] for r in rows if r.get("matched") and r.get("wer") is not None]
    return {
        "tracks": len(rows),
        "matched": sum(1 for r in rows if r.get("matched")),
        "median_wer": round(statistics.median(wers), 3) if wers else None,
    }


def summarize(rows: list[dict]) -> dict:
    wers = sorted(r["wer"] for r in rows if r.get("matched") and r.get("wer") is not None)
    out = _group(rows)
    if len(wers) >= 2:
        q = statistics.quantiles(wers, n=4)
        out["wer_quartiles"] = [round(v, 3) for v in q]
    out["wer_under_0_2"] = sum(1 for w in wers if w < 0.2)
    out["wer_over_0_5"] = sum(1 for w in wers if w > 0.5)
    for key, field in (("by_language", "language"), ("by_source", "source_kind")):
        groups: dict[str, list[dict]] = {}
        for r in rows:
            groups.setdefault(r.get(field) or "none", []).append(r)
        out[key] = {k: _group(v) for k, v in sorted(groups.items())}
    return out


# --------------------------------------------------------------------------- main


def main(argv: list[str] | None = None) -> int:
    from rdj.store import Library

    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    default_root = os.environ.get("RDJ_LIBRARY_ROOT") or str(
        Path(__file__).resolve().parents[2] / "library"
    )
    p.add_argument("--library-root", default=default_root)
    p.add_argument("--quota", default=DEFAULT_QUOTAS, help="per-language sample, e.g. en=30,tl=8")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--track", action="append", help="measure these track IDs instead of a sample")
    p.add_argument("--all", action="store_true", help="every MVP track with lyrics (not a sample)")
    p.add_argument("--offline", action="store_true", help="cache only; no network calls")
    p.add_argument("--delay", type=float, default=1.0, help="seconds between LRCLIB queries")
    args = p.parse_args(argv)

    lib = Library(Path(args.library_root).expanduser())
    cache_dir = lib.root / "_lyrics_ref" / "lrclib"
    candidates = []
    for rec in lib.iter_tracks():
        if not rec.get("mvp"):
            continue
        lyrics = lib.load_analysis(rec["track_id"], "lyrics")
        if not lyrics:
            continue
        ov = lib.load_overrides(rec["track_id"])
        candidates.append(
            {
                "track_id": rec["track_id"],
                "record": rec,
                "lyrics": lyrics,
                "language": ov.get("lyrics_language") or lyrics.get("language"),
                "instrumental": bool(ov.get("instrumental") or lyrics.get("instrumental")),
            }
        )
    picked, report_name = select_tracks(
        candidates, args.all, args.track, parse_quotas(args.quota), args.seed
    )
    mode = "offline (cache only)" if args.offline else "LRCLIB lookups"
    print(f"lyrics reference: {len(picked)} tracks, {mode}")

    rows = []
    for i, c in enumerate(picked, 1):
        rec = c["record"]
        cached = (cache_dir / f"{rec['track_id']}.json").is_file()
        ref = lookup(rec, cache_dir, http=urllib_http, offline=args.offline)
        if not args.offline and not cached:
            time.sleep(args.delay)
        row = measure(rec, c["lyrics"], ref, rec.get("source_kind"))
        row["language"] = c["language"]
        row["error"] = (ref or {}).get("error", "")
        rows.append(row)
        wer = "-" if row["wer"] is None else f"{row['wer']:.2f}"
        print(f"  {i}/{len(picked)}  {c['language']}  matched={row['matched']}  wer={wer}")

    out_dir = lib.root / "_reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = out_dir / f"{report_name}-{time.strftime('%Y%m%d')}"
    with stem.with_suffix(".csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]) if rows else ["track_id"])
        w.writeheader()
        w.writerows(rows)
    summary = summarize(rows)
    summary["errors"] = sum(1 for r in rows if r.get("error"))
    stem.with_suffix(".json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(
        f"done: matched {summary['matched']}/{summary['tracks']}, median WER "
        f"{summary['median_wer']}; report {stem}.csv / .json"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
