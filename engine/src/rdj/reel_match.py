"""Find library songs in a reel by its lyrics (ENG-008, step 1). Pure: no audio, no models.

A reel's timed words (from the lyrics pass on its vocal stem) are matched against every library
track's timed words. Shared 3-word phrases are anchors; a chain of anchors whose reel and song
times advance together (within a plausible playback speed) is one segment of that song in the
reel. The chain gives where the song plays in the reel, where that is in the song, and the speed.

Why lyrics: reels change tempo and key, which breaks exact audio fingerprints, but the words stay
the same. Limits: instrumental-only parts of a reel are invisible here, and a phrase that many
songs share counts little (or not at all).
"""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from typing import Any

from rdj.lyrics_text import normalize_words

Word = tuple[str, float, float]  # normalized token, start s, end s

N_GRAM = 3
MIN_ANCHORS = 3  # >= 5 consecutive matching words
MIN_DISTINCT = 2  # anchors whose phrase is in at most DISTINCT_DF songs
DISTINCT_DF = 3
MAX_DF_SHARE = 0.02  # phrases in more than 2% of songs (and > DISTINCT_DF) are ignored
SPEED_RANGE = (0.7, 1.45)  # reels rarely stretch a song beyond this
TIME_TOL_S = 0.6  # word-timing noise allowed between two anchors
MAX_GAP_S = 8.0  # anchors further apart than this aren't chained
OVERLAP_SHARE = 0.5  # segments overlapping more than this are the same stretch of reel
ALTERNATE_SCORE = 0.9  # an overlapping song scoring this close is kept as an alternate


def tokens(words: list[dict[str, Any]]) -> list[Word]:
    """Stored lyrics words ({word, start, end}) → normalized tokens with times. Words without a
    timing are dropped; a word that normalizes to several tokens gives each the same times."""
    out: list[Word] = []
    for w in words:
        start, end = w.get("start"), w.get("end")
        if start is None or end is None:
            continue
        for tok in normalize_words(str(w.get("word", ""))):
            out.append((tok, float(start), float(end)))
    return out


@dataclass
class LyricsIndex:
    tracks: dict[str, list[Word]]
    grams: dict[tuple[str, ...], list[tuple[str, int]]]
    doc_freq: dict[tuple[str, ...], int]
    n: int = N_GRAM

    @classmethod
    def build(cls, tracks: dict[str, list[Word]], n: int = N_GRAM) -> LyricsIndex:
        grams: dict[tuple[str, ...], list[tuple[str, int]]] = defaultdict(list)
        for tid, toks in tracks.items():
            for j in range(len(toks) - n + 1):
                grams[tuple(t[0] for t in toks[j : j + n])].append((tid, j))
        doc_freq = {g: len({tid for tid, _ in hits}) for g, hits in grams.items()}
        return cls(dict(tracks), dict(grams), doc_freq, n)


@dataclass
class Segment:
    track_id: str
    reel_start: float
    reel_end: float
    track_start: float
    track_end: float
    speed: float  # song seconds per reel second (1.1 = played 10% faster)
    anchors: int
    score: float
    alternates: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        for k in ("reel_start", "reel_end", "track_start", "track_end", "score"):
            d[k] = round(d[k], 3)
        d["speed"] = round(d["speed"], 3)
        return d


@dataclass
class _Anchor:
    i: int  # reel token index
    j: int  # track token index
    rt: float  # reel time
    tt: float  # track time
    weight: float
    distinct: bool


def _compatible(a: _Anchor, b: _Anchor) -> bool:
    if b.i <= a.i or b.j <= a.j:
        return False
    dr, dt = b.rt - a.rt, b.tt - a.tt
    if dr < 0 or dt < 0 or dr > MAX_GAP_S:
        return False
    lo, hi = SPEED_RANGE
    return dr * lo - TIME_TOL_S <= dt <= dr * hi + TIME_TOL_S


def _best_chain(anchors: list[_Anchor]) -> list[_Anchor]:
    anchors = sorted(anchors, key=lambda a: (a.rt, a.i, a.j))
    best = [a.weight for a in anchors]
    prev = [-1] * len(anchors)
    for b in range(len(anchors)):
        for a in range(b):
            if best[a] + anchors[b].weight > best[b] and _compatible(anchors[a], anchors[b]):
                best[b] = best[a] + anchors[b].weight
                prev[b] = a
    if not anchors:
        return []
    k = max(range(len(anchors)), key=lambda x: best[x])
    chain = []
    while k != -1:
        chain.append(anchors[k])
        k = prev[k]
    return chain[::-1]


def _slope(chain: list[_Anchor]) -> float:
    xs, ys = [a.rt for a in chain], [a.tt for a in chain]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    var = sum((x - mx) ** 2 for x in xs)
    if var < 1e-6:
        return 1.0
    s = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / var
    lo, hi = SPEED_RANGE
    return min(max(s, lo), hi)


def _overlap(a: Segment, b: Segment) -> float:
    inter = min(a.reel_end, b.reel_end) - max(a.reel_start, b.reel_start)
    shorter = min(a.reel_end - a.reel_start, b.reel_end - b.reel_start)
    return max(inter, 0.0) / shorter if shorter > 0 else 0.0


def find_segments(reel: list[Word], index: LyricsIndex) -> list[Segment]:
    """The library songs heard in a reel, ordered by where they start in the reel."""
    n = index.n
    n_tracks = max(len(index.tracks), 1)
    max_df = max(DISTINCT_DF, int(MAX_DF_SHARE * n_tracks))
    by_track: dict[str, list[_Anchor]] = defaultdict(list)
    for i in range(len(reel) - n + 1):
        gram = tuple(t[0] for t in reel[i : i + n])
        df = index.doc_freq.get(gram, 0)
        if df == 0 or df > max_df:
            continue
        weight = math.log((n_tracks + 1) / df)
        for tid, j in index.grams[gram]:
            by_track[tid].append(
                _Anchor(i, j, reel[i][1], index.tracks[tid][j][1], weight, df <= DISTINCT_DF)
            )

    candidates: list[Segment] = []
    for tid, anchors in by_track.items():
        chain = _best_chain(anchors)
        if len(chain) < MIN_ANCHORS or sum(a.distinct for a in chain) < MIN_DISTINCT:
            continue
        first, last = chain[0], chain[-1]
        toks = index.tracks[tid]
        candidates.append(
            Segment(
                track_id=tid,
                reel_start=reel[first.i][1],
                reel_end=reel[last.i + n - 1][2],
                track_start=toks[first.j][1],
                track_end=toks[last.j + n - 1][2],
                speed=_slope(chain),
                anchors=len(chain),
                score=sum(a.weight for a in chain),
            )
        )

    chosen: list[Segment] = []
    for cand in sorted(candidates, key=lambda s: (-s.score, s.track_id)):
        clash = next((s for s in chosen if _overlap(s, cand) > OVERLAP_SHARE), None)
        if clash is None:
            chosen.append(cand)
        elif cand.score >= ALTERNATE_SCORE * clash.score:
            clash.alternates.append(cand.track_id)
    return sorted(chosen, key=lambda s: s.reel_start)
