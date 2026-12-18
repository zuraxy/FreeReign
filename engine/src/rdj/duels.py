"""Blind two-version duels: the sets, what a listener is shown, and the votes (ENG-028/043, D13).

A duel set is an immutable JSON file in `<lab>/learn/duels/`. Votes are append-only lines in
`<lab>/learn/votes.jsonl`: D13's four outcomes, and `both_good`, which the page offers instead of
`tie` (a tie with two acceptances). They are kept apart from the three-way
reviews and from the arena's own vote file, and each names its **cohort**: `discovery` and
`validation` votes teach and test the shadow models, only `confirmation` votes can speak for a
release (`release.py`).

Notes are lines in `<lab>/learn/notes.jsonl`, apart from the votes: a vote is final, a note isn't.
The last line per listener and duel counts. They are private, like the votes.

Before a vote, a listener gets two clips, times and the question. No planner, move, score,
stratum, or hint that a duel is a repeat. Sides and the suggested first clip are drawn per
listener and duel from a local secret. After the vote, which is final, `result` tells what the two
versions did and how others chose; never for a release duel.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
from datetime import datetime
from pathlib import Path
from typing import Any

from rdj import cards, evidence, lab, reviewset
from rdj.reviewdb import HEARD_SHARE, covered, merge_spans
from rdj.store import atomic_write_json, read_json

SCHEMA = 1
COHORTS = ("discovery", "validation", "confirmation")
OUTCOMES = ("left", "right", "tie", "both_bad", "both_good")
SIDES = ("left", "right")
SET_NAME = re.compile(r"^[a-z0-9][a-z0-9_-]{0,60}$")
NAME = re.compile(r"^[a-z0-9][a-z0-9_-]{0,23}$")
VOTE_ID = re.compile(r"^[A-Za-z0-9_-]{8,64}$")
TEST_PREFIX = "test-"
NOTE_PARTS = (*SIDES, "both")  # on one version, or on the two together
NOTE_LENGTH = 2000
# The v4 study asks a second question, and offers reasons, before anything is revealed
KEEPS = (*SIDES, "both", "neither", "unsure")
SURE = ("sure", "unsure")
TAGS = (
    "wrong_song", "lost_momentum", "a_early", "a_late", "a_fragment", "b_early", "b_late",
    "b_weak", "two_leads", "harmony", "pulse", "bass", "level", "echo", "other",
)  # fmt: skip
ASK = {
    "direction": "hold",
    "task": "Listen to how the first song leaves and how the next one arrives. "
    "The energy should stay about the same.",
}


class BadVote(ValueError):
    pass


def root(lab_root: Path) -> Path:
    return Path(lab_root) / "learn"


def set_path(lab_root: Path, name: str) -> Path:
    if not SET_NAME.match(name):
        raise ValueError(f"bad set name {name!r}")
    return root(lab_root) / "duels" / f"{name}.json"


def save_set(lab_root: Path, data: dict[str, Any]) -> Path:
    if data["cohort"] not in COHORTS:
        raise ValueError(f"unknown cohort {data['cohort']!r}")
    path = set_path(lab_root, data["set"])
    if path.exists():
        raise FileExistsError(f"{path.name} is already there, and sets never change")
    atomic_write_json(path, {"schema": SCHEMA, **data})
    return path


def load_sets(lab_root: Path, cohort: str | None = None) -> list[dict[str, Any]]:
    found = [read_json(p) for p in sorted((root(lab_root) / "duels").glob("*.json"))]
    return sorted(
        (s for s in found if s and cohort in (None, s["cohort"])),
        key=lambda s: (s["created"], s["set"]),
    )


def asked(lab_root: Path, only: str | None = None) -> list[dict[str, Any]]:
    """The sets a listener is asked about: the one that is named, or all of them in one run. The
    study's come first and whole, so that its questions aren't mixed with older ones."""
    sets = load_sets(lab_root)
    if only is None:
        return sorted(sets, key=lambda s: not s.get("study"))
    return [s for s in sets if s["set"] == only]


def _index(lab_root: Path) -> dict[str, tuple[dict[str, Any], dict[str, Any]]]:
    return {d["duel_id"]: (s, d) for s in load_sets(lab_root) for d in s["duels"]}


# --------------------------------------------------------------------------- what is shown


def _secret(lab_root: Path) -> bytes:
    path = root(lab_root) / "secret"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:  # another process was first
            pass
        else:
            with os.fdopen(fd, "wb") as f:
                f.write(secrets.token_bytes(32))
    return path.read_bytes()


def _mac(lab_root: Path, *parts: str) -> str:
    return hmac.new(_secret(lab_root), ":".join(parts).encode(), hashlib.sha256).hexdigest()


def alias(lab_root: Path, listener: str) -> str:
    return "r-" + _mac(lab_root, "listener", listener)[:8]


def shown(lab_root: Path, listener: str, duel: dict[str, Any]) -> dict[str, Any]:
    """Which version is left, and which is suggested first, for this listener. A repeat has its
    sides the other way around than the first time."""
    first_time = duel.get("repeat_of") or duel["duel_id"]
    swap = int(_mac(lab_root, "side", listener, first_time)[:2], 16) % 2 == 1
    swap ^= bool(duel.get("repeat_of"))
    start = SIDES[int(_mac(lab_root, "first", listener, duel["duel_id"])[:2], 16) % 2]
    order = (1, 0) if swap else (0, 1)
    return {"left": order[0], "right": order[1], "suggested_first": start, "swapped": swap}


ENERGY = {
    "hold": "The energy should stay about the same.",
    "up": "The energy should go up.",
    "down": "The energy should come down.",
}


def ends(d: dict[str, Any]) -> list[tuple[str, str]] | None:
    """Each version's own next song as (track, name), when the versions go to different songs."""
    own = [(x.get("b"), x.get("b_label") or "") for x in d["arms"]]
    if not all(t for t, _ in own) or len({t for t, _ in own}) < 2:
        return None
    return own  # type: ignore[return-value]


def ask(d: dict[str, Any]) -> dict[str, str]:
    """What a study pair asks. The same words for every pair of its kind: it can't hint."""
    direction = d.get("direction") or "hold"
    if not ends(d) and direction == "hold":
        return ASK
    first = (
        "Listen to how the first song leaves and to the song that comes next. "
        if ends(d)
        else "Listen to how the first song leaves and how the next one arrives. "
    )
    return {"direction": direction, "task": first + ENERGY[direction]}


def _payload(lab_root: Path, listener: str, s: dict[str, Any], d: dict[str, Any]) -> dict[str, Any]:
    view = shown(lab_root, listener, d)
    own = ends(d)
    if own:  # neutral: the names in alphabetical order, never by side or by selector
        names, tracks = sorted(n for _, n in own), sorted(t for t, _ in own)
        pair, both = {"a": d["a_label"], "b": " or ".join(names)}, {"a": d["a"], "b": tracks[0]}
    else:
        pair, both = {"a": d["a_label"], "b": d["b_label"]}, {"a": d["a"], "b": d["b"]}
    return {
        "duel_id": d["duel_id"],
        "pair": pair,
        "tracks": both,
        **(
            {
                "ends": {
                    side: {"track": own[view[side]][0], "b": own[view[side]][1]} for side in SIDES
                }
            }
            if own
            else {}
        ),
        "duration_ms": d["duration_ms"],
        "event_ms": d["event_ms"],
        "required_ms": d["required_ms"],
        "suggested_first": view["suggested_first"],
        **({"ask": ask(d)} if s.get("study") else {}),
        "media": {
            side: "/api/review/duel-media/" + _mac(lab_root, "clip", listener, d["duel_id"], side)
            for side in SIDES
        },
        "waves": {
            side: cards.wave(reviewset.clips_dir(lab_root) / d["arms"][view[side]]["clip"]["file"])
            for side in SIDES
        },
    }


def _order(lab_root: Path, listener: str, s: dict[str, Any]) -> list[dict[str, Any]]:
    """The listener's own order; repeats come in the last third, away from the original."""
    draw = lambda d: _mac(lab_root, "order", listener, d["duel_id"])  # noqa: E731
    new = sorted((d for d in s["duels"] if not d.get("repeat_of")), key=draw)
    for d in sorted((d for d in s["duels"] if d.get("repeat_of")), key=draw):
        lo = 2 * len(new) // 3
        seen = [i for i, x in enumerate(new) if x["duel_id"] == d["repeat_of"]]
        if seen and seen[0] >= lo:  # hear the original early
            new.insert(0, new.pop(seen[0]))
        at = lo + int(draw(d)[:4], 16) % (len(new) - lo + 1)
        new.insert(at, d)
    return new


def next_duel(
    lab_root: Path,
    listener: str,
    skipped: list[str] | None = None,
    only: str | None = None,
    first: str | None = None,
) -> dict[str, Any]:
    """The next unanswered duel, how far this listener is, and everything still open. What they
    skipped comes last, the one they chose (`first`) now."""
    if not NAME.match(listener):
        raise BadVote("a listener needs a short name")
    mine = [v for v in load_votes(lab_root) if v["who"] == listener]
    done = {v["duel_id"] for v in mine}
    now = datetime.now().astimezone().date()
    queue = [(s, d) for s in asked(lab_root, only) for d in _order(lab_root, listener, s)]
    left = [(s, d) for s, d in queue if d["duel_id"] not in done]
    late = {x: i for i, x in enumerate(skipped or [], 1)}
    late |= {first: -1} if first else {}
    left.sort(key=lambda x: late.get(x[1]["duel_id"], 0))
    return {
        "total": len(queue),
        "answered": len(queue) - len(left),
        "today": sum(datetime.fromisoformat(v["time"]).astimezone().date() == now for v in mine),
        "duel": _payload(lab_root, listener, *left[0]) if left else None,
        "notes": notes_on(lab_root, listener, left[0][1]["duel_id"]) if left else None,
        "left": [
            {"duel_id": d["duel_id"], "pair": {"a": d["a_label"], "b": d["b_label"]}}
            for _, d in left
        ],
    }


def result(lab_root: Path, listener: str, duel_id: str) -> dict[str, Any] | None:
    """What the two versions of an answered duel did, and how everyone chose. None before the
    listener's own answer, and for a release duel."""
    s, d = _index(lab_root).get(duel_id, (None, None))
    votes = [v for v in load_votes(lab_root) if v["duel_id"] == duel_id]
    own = next((v for v in votes if v["who"] == listener), None)
    if own is None or s["cohort"] == "confirmation":
        return None
    count = [v for v in votes if v is own or (evidence.tried(v) and not v["synthetic"])]
    picks = [0, 0]
    for v in count:
        if v["outcome"] in SIDES:
            picks[shown(lab_root, v["who"], d)[v["outcome"]]] += 1
    view = shown(lab_root, listener, d)
    return {
        "duel_id": duel_id,
        "outcome": own["outcome"],
        "listeners": len(count),
        **{k: sum(v["outcome"] == k for v in count) for k in ("tie", "both_bad", "both_good")},
        **{
            side: {
                "picks": picks[view[side]],
                **cards.technique(d["arms"][view[side]]["plan"]),
            }
            for side in SIDES
        },
    }


def clip_for(lab_root: Path, token: str) -> str | None:
    """The clip file behind a media address, for the listeners that could have been given it."""
    if not re.fullmatch(r"[0-9a-f]{64}", token):
        return None
    for who in _listeners(lab_root):
        for _, d in _index(lab_root).values():
            for side in SIDES:
                if hmac.compare_digest(_mac(lab_root, "clip", who, d["duel_id"], side), token):
                    return d["arms"][shown(lab_root, who, d)[side]]["clip"]["file"]
    return None


def _listeners(lab_root: Path) -> list[str]:
    return read_json(root(lab_root) / "listeners.json") or []


def register(lab_root: Path, listener: str) -> None:
    if not NAME.match(listener):
        raise BadVote("a listener needs a short name")
    known = _listeners(lab_root)
    if listener not in known:
        atomic_write_json(root(lab_root) / "listeners.json", sorted([*known, listener]))


# --------------------------------------------------------------------------- votes


def votes_path(lab_root: Path) -> Path:
    return root(lab_root) / "votes.jsonl"


def load_votes(lab_root: Path, cohort: str | None = None) -> list[dict[str, Any]]:
    path = votes_path(lab_root)
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    votes = [json.loads(line) for line in lines if line.strip()]
    return [v for v in votes if cohort in (None, v["cohort"])]


def _spans(played: Any, duration: int) -> list[list[int]]:
    out: list[list[int]] = []
    if not isinstance(played, list) or len(played) > 500:
        raise BadVote("bad listening times")
    for x in played:
        ok = isinstance(x, list) and len(x) == 2 and all(type(t) in (int, float) for t in x)
        if not ok or not 0 <= x[0] <= x[1] <= duration + 1000:
            raise BadVote("bad listening times")
        out = merge_spans(out, [int(x[0]), int(min(x[1], duration))])
    return out


def _more(sub: dict[str, Any], duration: int) -> tuple[dict[str, Any], dict[str, list[str]]]:
    """The study's extra answers, checked: (for the vote, reasons per side). All are optional."""
    out: dict[str, Any] = {}
    for name, allowed in (("keep", KEEPS), ("confidence", SURE)):
        if sub.get(name) is not None:
            if sub[name] not in allowed:
                raise BadVote(f"{name} must be one of {', '.join(allowed)}")
            out[name] = sub[name]
    mark = sub.get("mark")
    if mark is not None:
        ok = isinstance(mark, dict) and mark.get("side") in SIDES
        if not ok or type(mark.get("ms")) is not int or not 0 <= mark["ms"] <= duration:
            raise BadVote("a marked moment needs a side and a time in the clip")
        out["mark"] = {"side": mark["side"], "ms": mark["ms"]}
    tags = sub.get("tags")
    if tags is None:
        return out, {}
    if not isinstance(tags, dict) or not all(isinstance(v, list) for v in tags.values()):
        raise BadVote("reasons belong to a side")
    if not set(tags) <= set(SIDES) or any(t not in TAGS for v in tags.values() for t in v):
        raise BadVote("that isn't one of the reasons")
    return out, {k: sorted(set(v), key=TAGS.index) for k, v in tags.items() if v}


def record(
    lab_root: Path, sub: dict[str, Any], pack: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Check a vote against its duel, fill in the rest from the stored set, and append it. `pack`
    says which listening pack it came back in."""
    who, outcome, vote_id = sub.get("reviewer"), sub.get("outcome"), sub.get("vote_id")
    if not isinstance(who, str) or not NAME.match(who):
        raise BadVote("a listener needs a short name")
    if outcome not in OUTCOMES:
        raise BadVote(f"outcome must be one of {', '.join(OUTCOMES)}")
    if not isinstance(vote_id, str) or not VOTE_ID.match(vote_id):
        raise BadVote("a vote needs its own ID")
    s, d = _index(lab_root).get(str(sub.get("duel_id")), (None, None))
    if d is None:
        raise BadVote("no such duel")
    for v in load_votes(lab_root):
        if v["vote_id"] == vote_id and v["who"] == who and v["duel_id"] == d["duel_id"]:
            return v  # sent twice: the reply was lost
        if v["vote_id"] == vote_id or (v["who"] == who and v["duel_id"] == d["duel_id"]):
            raise BadVote("this duel is already answered")
    view = shown(lab_root, who, d)
    more, tags = _more(sub, d["duration_ms"])
    played = sub.get("played") if isinstance(sub.get("played"), dict) else {}
    side = {}
    for name in SIDES:
        arm = d["arms"][view[name]]
        spans = _spans(played.get(name, []), d["duration_ms"])
        lo, hi = d["required_ms"]
        side[name] = {
            "label": arm["label"],
            "plan_id": arm["plan_id"],
            "clip": arm["clip"]["sha256"],
            "played": spans,
            "coverage": covered(spans, lo, hi),
            "measured": arm["measured"],
            **({"tags": tags.get(name, [])} if tags else {}),
        }
    first = sub.get("first_play")
    vote = {
        "schema": SCHEMA,
        "vote_id": vote_id,
        "time": lab.now(),
        "who": who,
        "listener": alias(lab_root, who),
        "synthetic": who.startswith(TEST_PREFIX),
        "set": s["set"],
        "cohort": s["cohort"],
        "duel_id": d["duel_id"],
        "stratum": d["stratum"],
        "repeat_of": d.get("repeat_of"),
        "same_sound": bool(d.get("same_sound")),
        "a": d["a"],
        "b": d["b"],
        **side,
        "outcome": outcome,
        "blind": True,
        "heard": all(side[x]["coverage"] >= HEARD_SHARE for x in SIDES),
        "first_play": first if first in SIDES else None,
        "suggested_first": view["suggested_first"],
        "swapped": view["swapped"],
        **more,
        **({"pack": pack} if pack else {}),
    }
    path = votes_path(lab_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(vote, ensure_ascii=False, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())
    return vote


# --------------------------------------------------------------------------- notes


def notes_path(lab_root: Path) -> Path:
    return root(lab_root) / "notes.jsonl"


def load_notes(lab_root: Path) -> list[dict[str, Any]]:
    path = notes_path(lab_root)
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def _last_note(lab_root: Path, who: str, duel_id: str) -> dict[str, Any] | None:
    mine = [n for n in load_notes(lab_root) if n["who"] == who and n["duel_id"] == duel_id]
    return mine[-1] if mine else None


def notes_on(lab_root: Path, listener: str, duel_id: str) -> dict[str, str] | None:
    """A listener's own notes on a duel, as they wrote them."""
    last = _last_note(lab_root, listener, duel_id)
    return {"both": last["both"], **{s: last[s]["text"] for s in SIDES}} if last else None


def write_note(
    lab_root: Path, sub: dict[str, Any], pack: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Append a listener's notes on a duel, each with the version it is about. The same text again
    adds nothing, and neither does an older copy from a listening `pack`."""
    who, texts = sub.get("reviewer"), sub.get("notes")
    if not isinstance(who, str) or not NAME.match(who):
        raise BadVote("a listener needs a short name")
    _, d = _index(lab_root).get(str(sub.get("duel_id")), (None, None))
    if d is None:
        raise BadVote("no such duel")
    if not isinstance(texts, dict):
        raise BadVote("a note is text")
    said = {k: texts.get(k, "") for k in NOTE_PARTS}
    if not all(isinstance(t, str) and len(t) <= NOTE_LENGTH for t in said.values()):
        raise BadVote(f"a note is text of up to {NOTE_LENGTH} characters")
    last = _last_note(lab_root, who, d["duel_id"])
    if last and notes_on(lab_root, who, d["duel_id"]) == said:
        return last
    if last and pack and (last.get("pack") or {}).get("written", "") >= pack["written"]:
        return last
    votes = load_votes(lab_root)
    vote = next((v for v in votes if v["who"] == who and v["duel_id"] == d["duel_id"]), None)
    answered = (vote.get("pack") or {}).get("answered") if vote else None
    after = vote is not None and not (pack and answered and pack["written"] < answered)
    view = shown(lab_root, who, d)
    arms = {s: d["arms"][view[s]] for s in SIDES}
    note = {
        "schema": SCHEMA,
        "time": lab.now(),
        "who": who,
        "duel_id": d["duel_id"],
        "after_vote": after,  # by then the listener had seen what the versions did
        **{s: {"label": arms[s]["label"], "text": said[s]} for s in SIDES},
        "both": said["both"],
        **({"pack": pack} if pack else {}),
    }
    path = notes_path(lab_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(note, ensure_ascii=False, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())
    return note
