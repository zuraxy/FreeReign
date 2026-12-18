"""Arena battle clips and the vote store (ENG-026, D13).

A battle puts two plans for the same A → B pair side by side (`same_pair`; `same_a` comes with
the ranker). Each plan is rendered (ENG-006) into a clip of exactly `CLIP_S` seconds: A's
original, the transition segment, then B's original. Invariants that keep a vote about the
transition and nothing else (the arena note, "Pitfalls"):

1. Both clips of a battle have the same length, and the transition point (A's exit) sits
   `LEAD_IN_S` into each.
2. Every clip is normalized to `TARGET_LUFS`; its measured loudness after normalization is
   recorded with the vote, in case the ceiling held one back.
3. The battle list names the plans in a fixed order; the player shows them in random order and
   records `swapped`. Moves and planner versions are for after the vote.
4. Votes are append-only JSON lines in `<library>/_arena/votes.jsonl`. A submitted vote names
   only the battle, the two plan IDs, the outcome and the listening times; everything else
   (stamps, moves, loudness, context) is filled in here from the battle list, so a vote can't
   claim a plan that wasn't in its battle. `vote_id` comes from the player, so merging vote
   files returned by listeners never counts a vote twice.

The audio stays private (Data.md, Rights): sets live in the gitignored library.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from rdj import planner, render
from rdj.ingest import select_tracks
from rdj.labels import load_labels
from rdj.plan import Plan
from rdj.store import Library, atomic_write_json

SCHEMA = 1
CLIP_S = 30.0
LEAD_IN_S = 12.0  # A's exit point, this far into every clip
FADE_IN_S = 0.25
FADE_OUT_S = 1.5
TARGET_LUFS = -16.0
CEILING = render.CEILING  # the renderer's limiter ceiling
MIN_HEARD_MS = 5000  # both clips heard at least this long, or the vote is flagged
NEXT_POOL = 5  # song B is drawn from A's best few next songs
OUTCOMES = ("left", "right", "tie", "both_bad")
LISTENER = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
VOTE_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
SET_ID = re.compile(r"^[A-Za-z0-9_-]{1,40}$")


class BadVote(ValueError):
    pass


def arena_root(library_root: Path) -> Path:
    return Path(library_root) / "_arena"


def set_dir(library_root: Path, set_id: str) -> Path:
    if not SET_ID.match(set_id):
        raise ValueError(f"bad set id {set_id!r}")
    return arena_root(library_root) / "sets" / set_id


# --------------------------------------------------------------------------- clips


def pick_battle_plans(plans: list[Plan]) -> tuple[Plan, Plan] | None:
    """The best plan of each of the two best moves; with one move, its two best cut points."""
    best: dict[str, Plan] = {}
    for p in plans:  # plans come best first
        best.setdefault(p.move, p)
    if len(best) >= 2:
        first, second = sorted(best.values(), key=lambda p: -p.score)[:2]
        return first, second
    if not plans:
        return None
    first = plans[0]
    for p in plans[1:]:
        if (p.exit.bar, p.entry.bar) != (first.exit.bar, first.entry.bar):
            return first, p
    return None


def _fade(n: int, up: bool) -> np.ndarray:
    ramp = np.sin(np.linspace(0.0, np.pi / 2, n, dtype=np.float32)) ** 2
    return ramp if up else ramp[::-1]


def clip(r: render.Render, a: render.Deck, b: render.Deck) -> np.ndarray:
    """`CLIP_S` seconds: A's original, the segment, B's original, with A's exit at `LEAD_IN_S`."""
    sr = render.SR
    pre = max(0.0, LEAD_IN_S + r.start_s)  # A's original before the segment starts
    n_pre = int(round(pre * sr))
    a_until = int(round(r.a_until_s * sr))
    n = int(round(CLIP_S * sr))
    n_b = max(0, n - n_pre - r.segment.shape[1])
    out = np.concatenate(
        [
            render._take(a.audio, a_until - n_pre, n_pre),
            r.segment,
            render._take(b.audio, int(round(r.b_from_s * sr)), n_b),
        ],
        axis=1,
    )[:, :n].astype(np.float32)
    fi, fo = int(FADE_IN_S * sr), int(FADE_OUT_S * sr)
    out[:, :fi] *= _fade(fi, up=True)
    out[:, n - fo :] *= _fade(fo, up=False)
    return out


def _lufs(audio: np.ndarray) -> float:
    import pyloudnorm

    return float(pyloudnorm.Meter(render.SR).integrated_loudness(audio.T.astype(np.float64)))


def normalize(audio: np.ndarray) -> tuple[np.ndarray, float]:
    """Gain to `TARGET_LUFS`, then the renderer's limiter (which leaves audio below the ceiling
    alone). Returns the audio and its loudness as measured afterwards."""
    measured = _lufs(audio)
    if np.isfinite(measured):
        audio = audio * np.float32(10 ** ((TARGET_LUFS - measured) / 20.0))
    audio, _ = render._limit(audio)
    return audio.astype(np.float32), round(_lufs(audio), 2)


def _write_clip(path: Path, audio: np.ndarray) -> Path:
    from rdj import audio as audio_io

    if audio_io.opus_supported():
        path = path.with_suffix(".opus")
        audio_io.write_opus(path, audio, render.SR, level=0.9)
    else:  # pragma: no cover - libsndfile without Opus
        import soundfile as sf

        path = path.with_suffix(".wav")
        path.parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(path), audio.T, render.SR, subtype="PCM_16")
    return path


# --------------------------------------------------------------------------- battle sets


def _context(p: Plan) -> dict[str, Any]:
    la, lb = p.labels.get("a", {}), p.labels.get("b", {})
    return {
        "a": p.a,
        "b": p.b,
        "scene": la.get("scene", "international"),
        "mixed_language": bool(la.get("mixed_language") or lb.get("mixed_language")),
        "bpm_gap_pct": p.features.get("bpm_gap_pct", 0.0),
    }


def _side(p: Plan, clip_path: str, lufs: float) -> dict[str, Any]:
    return {
        "plan_id": p.plan_id,
        "planner_version": p.planner_version,
        "move": p.move,
        "why": p.why,
        "score": p.score,
        "stamps": p.inputs,
        "clip": clip_path,
        "clip_ms": int(round(CLIP_S * 1000)),
        "lufs": lufs,
    }


def build_set(
    library_root: Path,
    songs_root: Path,
    selection: str = "party",
    n: int = 20,
    seed: int = 0,
    set_id: str | None = None,
    log=None,
) -> Path:
    """Render `n` same-pair battles (different songs A, drawn with `seed`) into a set folder:
    `battles.json` plus `clips/`. Returns the path of `battles.json`."""
    library = Library(Path(library_root))
    set_id = set_id or f"{datetime.now(UTC):%Y%m%d}-s{seed}"
    out = set_dir(library.root, set_id)
    labels = load_labels(library)
    records: dict[str, dict[str, Any]] = {}
    views: dict[str, planner.TrackView] = {}
    for rec in select_tracks(library, selection):
        try:
            views[rec["track_id"]] = planner.load_view(library, rec["track_id"], labels)
            records[rec["track_id"]] = rec
        except planner.MissingAnalysis:
            continue
    rng = random.Random(seed)
    order = sorted(views)
    rng.shuffle(order)
    pool = list(views.values())
    battles: list[dict[str, Any]] = []
    for a in order:
        if len(battles) >= n:
            break
        nexts = planner.next_tracks(views[a], pool, NEXT_POOL, "hold")
        if not nexts:
            continue
        b = rng.choice(nexts).b
        pair = pick_battle_plans(planner.plan_pair(views[a], views[b]))
        if pair is None:
            continue
        va, vb = views[a], views[b]
        try:
            da = render.load_deck(songs_root, records[a], va.bpm, va.lufs, va.stamps)
            db = render.load_deck(songs_root, records[b], vb.bpm, vb.lufs, vb.stamps)
        except (render.StaleAnalysis, OSError) as exc:
            if log:
                log(f"skip {a} → {b}: {exc}")
            continue
        battle_id = hashlib.sha1(
            f"{set_id}:{pair[0].plan_id}:{pair[1].plan_id}".encode()
        ).hexdigest()[:12]
        sides = []
        for p in pair:
            audio, lufs = normalize(clip(render.render(p, da, db), da, db))
            path = _write_clip(out / "clips" / f"{battle_id}-{p.plan_id}", audio)
            sides.append(_side(p, path.relative_to(out).as_posix(), lufs))
        battles.append(
            {
                "battle_id": battle_id,
                "battle_type": "same_pair",
                "context": _context(pair[0]),
                "titles": {
                    "a": va.label,
                    "b": vb.label,
                },
                "plans": sides,
            }
        )
        if log:
            log(
                f"{len(battles)}/{n}  {va.label}  →  {vb.label}  ({pair[0].move} vs {pair[1].move})"
            )
    data = {
        "schema": SCHEMA,
        "set_id": set_id,
        "created": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "selection": selection,
        "seed": seed,
        "clip_s": CLIP_S,
        "lead_in_s": LEAD_IN_S,
        "target_lufs": TARGET_LUFS,
        "battles": battles,
    }
    path = out / "battles.json"
    atomic_write_json(path, data)
    return path


def list_sets(library_root: Path) -> list[dict[str, Any]]:
    root = arena_root(library_root) / "sets"
    out = []
    for path in sorted(root.glob("*/battles.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        out.append({"set_id": data["set_id"], "battles": len(data["battles"])})
    return out


def load_set(library_root: Path, set_id: str) -> dict[str, Any] | None:
    try:
        path = set_dir(library_root, set_id) / "battles.json"
    except ValueError:
        return None
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


# --------------------------------------------------------------------------- votes


def votes_path(library_root: Path) -> Path:
    return arena_root(library_root) / "votes.jsonl"


def load_votes(library_root: Path) -> list[dict[str, Any]]:
    path = votes_path(library_root)
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def complete_vote(library_root: Path, sub: dict[str, Any]) -> dict[str, Any]:
    """A submitted vote, checked against its battle and completed from it."""
    outcome = sub.get("outcome")
    if outcome not in OUTCOMES:
        raise BadVote(f"outcome must be one of {', '.join(OUTCOMES)}")
    vote_id = str(sub.get("vote_id") or uuid.uuid4().hex)
    listener = str(sub.get("listener") or "anonymous")
    if not VOTE_ID.match(vote_id) or not LISTENER.match(listener):
        raise BadVote("vote_id and listener must be short anonymous IDs (letters, digits, - _)")
    data = load_set(library_root, str(sub.get("set_id", "")))
    battle = next(
        (b for b in (data or {}).get("battles", []) if b["battle_id"] == sub.get("battle_id")),
        None,
    )
    if battle is None:
        raise BadVote("no such battle")
    first, second = battle["plans"]
    shown = (sub.get("left_plan"), sub.get("right_plan"))
    if shown == (first["plan_id"], second["plan_id"]):
        left, right, swapped = first, second, False
    elif shown == (second["plan_id"], first["plan_id"]):
        left, right, swapped = second, first, True
    else:
        raise BadVote("the plans don't match the battle")
    try:
        ms_left = int(sub.get("listened_ms_left", 0))
        ms_right = int(sub.get("listened_ms_right", 0))
    except (TypeError, ValueError) as exc:
        raise BadVote("listening times must be milliseconds") from exc

    def side(p: dict[str, Any]) -> dict[str, Any]:
        keys = ("plan_id", "planner_version", "move", "stamps")
        return {k: p[k] for k in keys}

    return {
        "vote_id": vote_id,
        "time": sub.get("time") or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "app_version": str(sub.get("app_version", ""))[:40],
        "listener": listener,
        "set_id": data["set_id"],
        "battle_id": battle["battle_id"],
        "battle_type": battle["battle_type"],
        "context": battle["context"],
        "left": side(left),
        "right": side(right),
        "swapped": swapped,
        "outcome": outcome,
        "blind": True,
        "listened_ms_left": ms_left,
        "listened_ms_right": ms_right,
        "heard_both": min(ms_left, ms_right) >= MIN_HEARD_MS,
        "lufs_left": left["lufs"],
        "lufs_right": right["lufs"],
        "clip_ms_left": left["clip_ms"],
        "clip_ms_right": right["clip_ms"],
    }


def _append(library_root: Path, votes: list[dict[str, Any]]) -> None:
    path = votes_path(library_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        for v in votes:
            f.write(json.dumps(v, ensure_ascii=False, sort_keys=True) + "\n")
        f.flush()


def record_vote(library_root: Path, sub: dict[str, Any]) -> dict[str, Any]:
    vote = complete_vote(library_root, sub)
    if any(v["vote_id"] == vote["vote_id"] for v in load_votes(library_root)):
        raise BadVote("this vote is already recorded")
    _append(library_root, [vote])
    return vote


def merge_votes(library_root: Path, path: Path) -> tuple[int, int]:
    """Add the votes in a file returned by a listener (Q13 clip packs). Returns (added, skipped);
    a vote already in the store, or one that doesn't match its battle, is skipped."""
    seen = {v["vote_id"] for v in load_votes(library_root)}
    added: list[dict[str, Any]] = []
    skipped = 0
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        sub = json.loads(line)
        if sub.get("vote_id") in seen:
            skipped += 1
            continue
        if "left" in sub and "left_plan" not in sub:  # an already completed record
            sub = {
                **sub,
                "left_plan": sub["left"]["plan_id"],
                "right_plan": sub["right"]["plan_id"],
            }
        try:
            vote = complete_vote(library_root, sub)
        except BadVote:
            skipped += 1
            continue
        seen.add(vote["vote_id"])
        added.append(vote)
    _append(library_root, added)
    return len(added), skipped
