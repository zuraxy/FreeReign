#!/usr/bin/env python3
"""Language survey for Decisions Q6 (ENG-020). Read-only: never changes analysis results.

Today the lyrics pass picks one language per song from the first 30 s of the vocal stem. This
survey instead checks up to `--windows` sung windows per song (the loudest 30 s of vocals in each
part of the song) and asks Whisper large-v3 for its language probabilities in each. Per track it
reports the language under the current rule (any of ~99 languages) and under Q6 option 1 (best of
an allowed set), and whether the song confidently uses a second language.

It also scores Q6 options 1+2 against the 1 Dec `overrides.json` corrections, which serve as
labels (D10).

Run on the GPU machine, from `engine/`:

    uv run python scripts/language_survey.py              # ~10-15 min for the MVP set
    uv run python scripts/language_survey.py --limit 20   # quick check

Writes `<library>/_reports/language-survey-<YYYYMMDD>.csv` and `.json`.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import time
from collections import Counter
from pathlib import Path

DEFAULT_ALLOWED = ("en", "tl", "es", "ko", "ja", "pt", "fr")
WIN_S = 30  # Whisper's language detection looks at 30 s
SR = 16_000
CONFIDENT = 0.6  # a window counts as a second language only above this probability
SILENT_DB = -45.0  # vocal windows quieter than this (mean power) are treated as no singing


def _mean_db(frame_db: list[float]) -> float:
    power = sum(10 ** (v / 10) for v in frame_db) / len(frame_db)
    return 10 * math.log10(power) if power > 0 else -200.0


def pick_windows(
    frame_db: list[float], n: int = 5, win: int = WIN_S, floor_db: float = SILENT_DB
) -> list[int]:
    """Start seconds of up to `n` windows: the loudest `win` seconds of vocals in each of `n`
    equal parts of the song. `frame_db` is the vocal stem's level per second. Parts with no
    singing (mean level below `floor_db`) get no window."""
    total = len(frame_db)
    if total == 0:
        return []
    if total < win:
        return [0] if _mean_db(frame_db) >= floor_db else []
    n = max(1, min(n, total // win))
    prefix = [0.0]
    for v in frame_db:
        prefix.append(prefix[-1] + 10 ** (v / 10))
    starts: list[int] = []
    for k in range(n):
        lo = round(k * total / n)
        hi = round((k + 1) * total / n)
        last = max(lo, min(hi - win, total - win))
        best, best_power = lo, -1.0
        for s in range(lo, last + 1):
            p = prefix[s + win] - prefix[s]
            if p > best_power:
                best, best_power = s, p
        if best_power <= 0 or 10 * math.log10(best_power / win) < floor_db:
            continue
        if best not in starts:
            starts.append(best)
    return starts


def summarize(
    windows: list[dict[str, float]], allowed: set[str], confident: float = CONFIDENT
) -> dict:
    """Combine per-window language probabilities into a per-track verdict.

    `track_any` follows today's rule (any language); `track_allowed` is Q6 option 1+2 (best
    allowed language per window, then a probability-weighted vote). `mixed` means at least one
    window is confidently in an allowed language other than the track's.
    """
    window_any = [max(w, key=w.get) for w in windows]
    picks: list[tuple[str | None, float]] = []
    for w in windows:
        cand = {lang: p for lang, p in w.items() if lang in allowed}
        if cand:
            lang = max(cand, key=cand.get)
            picks.append((lang, cand[lang]))
        else:
            picks.append((None, 0.0))

    def vote(pairs: list[tuple[str | None, float]]) -> str | None:
        score: Counter[str] = Counter()
        for lang, p in pairs:
            if lang:
                score[lang] += p
        return max(score, key=score.get) if score else None

    track_allowed = vote(picks)
    track_any = vote([(lang, w[lang]) for lang, w in zip(window_any, windows, strict=True)])
    mixed = track_allowed is not None and any(
        lang and lang != track_allowed and p >= confident for lang, p in picks
    )
    langs = {lang for lang, p in picks if lang and p >= confident}
    if track_allowed:
        langs.add(track_allowed)
    return {
        "window_any": window_any,
        "window_allowed": [lang for lang, _ in picks],
        "window_prob": [round(p, 3) for _, p in picks],
        "track_any": track_any,
        "track_allowed": track_allowed,
        "mixed": mixed,
        "languages": sorted(langs) if mixed else ([track_allowed] if track_allowed else []),
        "agreement": (
            sum(1 for lang, _ in picks if lang == track_allowed) / len(picks) if picks else None
        ),
    }


class _Detector:
    """Whisper language probabilities for one 30 s window, exactly as WhisperX computes them."""

    def __init__(self, device: str, compute_type: str):
        import whisperx
        from whisperx.audio import N_SAMPLES, log_mel_spectrogram

        self._n_samples = N_SAMPLES
        self._mel = log_mel_spectrogram
        self._pipe = whisperx.load_model("large-v3", device, compute_type=compute_type)

    def probs(self, window) -> dict[str, float]:
        seg = window[: self._n_samples]
        n_mels = self._pipe.model.feat_kwargs.get("feature_size") or 80
        mel = self._mel(seg, n_mels=n_mels, padding=max(0, self._n_samples - seg.shape[0]))
        enc = self._pipe.model.encode(mel)
        results = self._pipe.model.model.detect_language(enc)[0]
        return {token[2:-2]: float(p) for token, p in results}


def _frame_db(samples) -> list[float]:
    import numpy as np

    n = len(samples) // SR
    if n == 0:
        return []
    frames = samples[: n * SR].reshape(n, SR)
    rms = np.sqrt(np.mean(np.square(frames), axis=1))
    return [float(v) for v in 20 * np.log10(rms + 1e-10)]


def _label(rec: dict) -> str:
    return f"{rec.get('artists', '?')} - {rec.get('title', '?')}"


def main(argv: list[str] | None = None) -> int:
    from rdj import audio
    from rdj.store import Library

    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    default_root = os.environ.get("RDJ_LIBRARY_ROOT") or str(
        Path(__file__).resolve().parents[2] / "library"
    )
    p.add_argument("--library-root", default=default_root)
    p.add_argument("--windows", type=int, default=5)
    p.add_argument("--allowed", default=",".join(DEFAULT_ALLOWED))
    p.add_argument("--limit", type=int)
    p.add_argument("--device", default="cuda")
    p.add_argument("--compute-type", default="float16")
    args = p.parse_args(argv)

    lib = Library(Path(args.library_root).expanduser())
    allowed = set(args.allowed.split(","))
    tracks = []
    for rec in lib.iter_tracks():
        stems = lib.load_analysis(rec["track_id"], "stems")
        rel = (stems or {}).get("artifacts", {}).get("vocals")
        if rel and (lib.track_dir(rec["track_id"]) / rel).is_file():
            tracks.append((rec, rel))
    if args.limit:
        tracks = tracks[: args.limit]
    print(
        f"survey: {len(tracks)} tracks, up to {args.windows} windows each, allowed={sorted(allowed)}"
    )

    det = _Detector(args.device, args.compute_type)
    rows, t0 = [], time.monotonic()
    for i, (rec, rel) in enumerate(tracks, 1):
        tid = rec["track_id"]
        samples = audio.load(lib.track_dir(tid) / rel, sample_rate=SR, mono=True)[0][0]
        starts = pick_windows(_frame_db(samples), n=args.windows)
        probs = [det.probs(samples[s * SR : (s + WIN_S) * SR]) for s in starts]
        s = summarize(probs, allowed)
        lyrics = lib.load_analysis(tid, "lyrics") or {}
        ov = lib.load_overrides(tid)
        rows.append(
            {
                "track_id": tid,
                "track": _label(rec),
                "stored_language": lyrics.get("language"),
                "override_language": ov.get("lyrics_language") or "",
                "override_instrumental": bool(ov.get("instrumental")),
                "windows": len(starts),
                "window_starts_s": " ".join(map(str, starts)),
                "window_any": " ".join(s["window_any"]),
                "window_allowed": " ".join(x or "-" for x in s["window_allowed"]),
                "window_prob": " ".join(map(str, s["window_prob"])),
                "track_any": s["track_any"] or "",
                "track_allowed": s["track_allowed"] or "",
                "mixed": s["mixed"],
                "languages": " ".join(s["languages"]),
                "agreement": "" if s["agreement"] is None else round(s["agreement"], 2),
            }
        )
        if i % 50 == 0 or i == len(tracks):
            rate = (time.monotonic() - t0) / i
            print(
                f"  {i}/{len(tracks)}  {rate:.1f}s/track  ETA {(len(tracks) - i) * rate / 60:.0f} min"
            )

    out_dir = lib.root / "_reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = out_dir / f"language-survey-{time.strftime('%Y%m%d')}"
    with stem.with_suffix(".csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]) if rows else ["track_id"])
        w.writeheader()
        w.writerows(rows)

    labelled = [r for r in rows if r["override_language"]]
    instr = [r for r in rows if r["override_instrumental"]]
    plain = [r for r in rows if not r["override_language"] and not r["override_instrumental"]]
    summary = {
        "tracks": len(rows),
        "allowed": sorted(allowed),
        "no_sung_window": sum(1 for r in rows if r["windows"] == 0),
        "mixed": sum(1 for r in rows if r["mixed"]),
        "mixed_tracks": [f"{r['track']} [{r['languages']}]" for r in rows if r["mixed"]],
        "track_allowed": Counter(r["track_allowed"] or "none" for r in rows).most_common(),
        "track_any_outside_allowed": sum(
            1 for r in rows if r["track_any"] and r["track_any"] not in allowed
        ),
        "overrides_language_labels": len(labelled),
        "q6_correct_on_language_labels": sum(
            1 for r in labelled if r["track_allowed"] == r["override_language"]
        ),
        "q6_wrong_on_language_labels": [
            f"{r['track']}: label {r['override_language']}, survey {r['track_allowed'] or 'none'}"
            for r in labelled
            if r["track_allowed"] != r["override_language"]
        ],
        "instrumental_labels": len(instr),
        "instrumental_with_no_sung_window": sum(1 for r in instr if r["windows"] == 0),
        "unlabelled_where_q6_differs_from_stored": [
            f"{r['track']}: stored {r['stored_language']}, survey {r['track_allowed'] or 'none'}"
            for r in plain
            if r["track_allowed"] and r["track_allowed"] != r["stored_language"]
        ],
    }
    stem.with_suffix(".json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(
        f"done: {summary['mixed']} mixed of {len(rows)}; Q6 rule right on "
        f"{summary['q6_correct_on_language_labels']}/{len(labelled)} labelled tracks; "
        f"report {stem}.csv / .json"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
