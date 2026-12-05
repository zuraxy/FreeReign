"""Lyrics text handling for official reference lyrics (Decisions Q7 (b), ENG-023). Pure Python.

The lyrics pass can replace Whisper's words with a reference (LRCLIB's plain lyrics) and time the
official words with WhisperX alignment. This module decides whether a reference fits the
recording (`reference_gate`) and gives each official line a time window to align in
(`plan_segments`), anchored on Whisper's own timed words. It also measures word error rate for
`scripts/lyrics_reference.py`.
"""

from __future__ import annotations

import re
import unicodedata

# Bump when the gate or the segment planning changes: it is part of the lyrics stamp.
REFERENCE_ALGO = "1"
# Share of Whisper's words that have no counterpart in the reference above which the reference is
# treated as another version (E8: the two likely mismatches were at 31-32%, "Mamushi" with a
# Japanese-script transcript at 65%, the other 47 songs at 8% or less).
MAX_INSERTION_RATE = 0.2
# Below this many transcribed words there are too few anchors to place the official lines.
MIN_HYP_WORDS = 20
PAD_S = 0.5  # widen each line's window so its first and last words fit
MIN_SEGMENT_S = 1.0

_TAG = re.compile(r"\[[^\]]*\]")
_NON_WORD = re.compile(r"[^\w\s]|_")

Pair = tuple[int | None, int | None]


def normalize_words(text: str) -> list[str]:
    """Lower-case words with accents, punctuation and `[Section]` tags removed. Apostrophes are
    dropped (don't -> dont) and hyphens split words, so spelling variants compare equal."""
    if not text:
        return []
    text = _TAG.sub(" ", text)
    text = unicodedata.normalize("NFKD", text.casefold())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.replace("'", "").replace("’", "")
    return _NON_WORD.sub(" ", text).split()


def reference_lines(plain: str) -> list[str]:
    """The reference's sung lines: section tags removed, blank lines dropped."""
    lines = (_TAG.sub(" ", line).strip() for line in (plain or "").splitlines())
    return [line for line in lines if normalize_words(line)]


def align_pairs(ref: list[str], hyp: list[str]) -> list[Pair]:
    """Minimum-edit alignment of two word lists, in order: (i, j) is a match or substitution,
    (i, None) a reference word missing from `hyp`, (None, j) an extra word in `hyp`. On ties a
    gap is preferred to a substitution, so only real counterparts become anchors."""
    n, m = len(ref), len(hyp)
    dist = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dist[i][0] = i
    for j in range(m + 1):
        dist[0][j] = j
    for i in range(1, n + 1):
        row, prev, r = dist[i], dist[i - 1], ref[i - 1]
        for j in range(1, m + 1):
            row[j] = min(prev[j - 1] + (r != hyp[j - 1]), prev[j] + 1, row[j - 1] + 1)
    pairs: list[Pair] = []
    i, j = n, m
    while i > 0 or j > 0:
        here = dist[i][j]
        if i > 0 and j > 0 and ref[i - 1] == hyp[j - 1] and here == dist[i - 1][j - 1]:
            pairs.append((i - 1, j - 1))
            i, j = i - 1, j - 1
        elif i > 0 and here == dist[i - 1][j] + 1:
            pairs.append((i - 1, None))
            i -= 1
        elif j > 0 and here == dist[i][j - 1] + 1:
            pairs.append((None, j - 1))
            j -= 1
        else:
            pairs.append((i - 1, j - 1))
            i, j = i - 1, j - 1
    pairs.reverse()
    return pairs


def word_errors(ref: list[str], hyp: list[str], pairs: list[Pair] | None = None) -> dict:
    """Substitutions, insertions, deletions and WER ((sub + del + ins) / reference words; None
    when the reference is empty)."""
    pairs = align_pairs(ref, hyp) if pairs is None else pairs
    sub = sum(1 for i, j in pairs if i is not None and j is not None and ref[i] != hyp[j])
    ins = sum(1 for i, _ in pairs if i is None)
    dele = sum(1 for _, j in pairs if j is None)
    n = len(ref)
    return {
        "ref_words": n,
        "hyp_words": len(hyp),
        "sub": sub,
        "ins": ins,
        "del": dele,
        "wer": round((sub + ins + dele) / n, 3) if n else None,
    }


def reference_gate(ref: list[str], hyp: list[str]) -> tuple[bool, dict, str | None]:
    """Whether a reference fits the recording, judged against Whisper's transcript.

    Missing words are fine (Whisper skipping lines is what the reference fixes). Many heard words
    with no counterpart in the reference mean the recording has text the reference doesn't: most
    likely another version (remix, radio edit, different arrangement)."""
    pairs = align_pairs(ref, hyp)
    e = word_errors(ref, hyp, pairs)
    n_hyp = e["hyp_words"]
    rate = round(e["ins"] / n_hyp, 3) if n_hyp else None
    confirmed = sum(1 for i, j in pairs if i is not None and j is not None and ref[i] == hyp[j])
    stats = {
        "ref_words": e["ref_words"],
        "hyp_words": n_hyp,
        "wer_vs_whisper": e["wer"],
        "insertion_rate": rate,
        # Share of Whisper's words the reference confirms (exact, in order); recorded for tuning.
        "confirmed_share": round(confirmed / n_hyp, 3) if n_hyp else None,
    }
    if not ref:
        return False, stats, "reference has no words"
    if len(hyp) < MIN_HYP_WORDS:
        return False, stats, f"too few transcribed words to place the reference ({len(hyp)})"
    if rate is not None and rate > MAX_INSERTION_RATE:
        reason = f"likely another version: {rate:.0%} of transcribed words are not in the reference"
        return False, stats, reason
    return True, stats, None


def plan_segments(
    lines: list[str],
    hyp_words: list[tuple[str, float | None, float | None]],
    song_end: float,
    pad: float = PAD_S,
) -> list[dict]:
    """A time window per reference line, for WhisperX alignment.

    Each line takes the span of the Whisper words aligned to its words (matches and
    substitutions). Runs of lines Whisper didn't hear share the gap between their neighbours in
    proportion to word count. Windows are padded by `pad`, clipped to the song and at least
    MIN_SEGMENT_S long."""
    ref_tokens: list[str] = []
    ref_line: list[int] = []
    for li, line in enumerate(lines):
        for tok in normalize_words(line):
            ref_tokens.append(tok)
            ref_line.append(li)
    hyp_tokens: list[str] = []
    hyp_times: list[tuple[float, float]] = []
    for word, start, end in hyp_words:
        if start is None or end is None:
            continue
        for tok in normalize_words(word):
            hyp_tokens.append(tok)
            hyp_times.append((float(start), float(end)))

    spans: list[tuple[float, float] | None] = [None] * len(lines)
    for i, j in align_pairs(ref_tokens, hyp_tokens):
        if i is None or j is None:
            continue
        li = ref_line[i]
        s, e = hyp_times[j]
        cur = spans[li]
        spans[li] = (s, e) if cur is None else (min(cur[0], s), max(cur[1], e))

    k = 0
    while k < len(lines):
        if spans[k] is not None:
            k += 1
            continue
        g = k
        while g < len(lines) and spans[g] is None:
            g += 1
        lo = spans[k - 1][1] if k > 0 else 0.0
        hi = spans[g][0] if g < len(lines) else song_end
        hi = max(hi, lo)
        weights = [max(1, len(normalize_words(lines[x]))) for x in range(k, g)]
        t = lo
        for x, wgt in zip(range(k, g), weights, strict=True):
            d = (hi - lo) * wgt / sum(weights)
            spans[x] = (t, t + d)
            t += d
        k = g

    out = []
    for line, span in zip(lines, spans, strict=True):
        s, e = span
        s, e = max(0.0, s - pad), min(song_end, e + pad)
        if e - s < MIN_SEGMENT_S:
            e = min(song_end, s + MIN_SEGMENT_S)
            s = max(0.0, e - MIN_SEGMENT_S)
        out.append({"start": round(s, 3), "end": round(e, 3), "text": line})
    return out
