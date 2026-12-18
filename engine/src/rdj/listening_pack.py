"""A listening pack: the open duels of one invited person as a folder of files, for a private page
away from this computer (Q13 a), and the way their answers come back.

The folder holds `pack.json` (what the page may show before an answer), `media/` and `covers/`,
and `results/<duel>.json`, which the page reads only after that duel is answered. The page is
static, so this keeps the versions out of sight, not secret. Sides and order are the listener's
own, as in `duels.py`, so a pack is for that one person.

Each data file has a script copy (`pack.json.js`): a page opened from disk can load that and
nothing else, so a double click on `index.html` is enough.

`<lab>/learn/packs/<id>.json` remembers what was sent. `receive` takes only answers to a pack
from there, checks each like any other vote, and can be run again on the same answers.

Clips are renders of copyrighted recordings: only people the owner invited may get a pack.
"""

from __future__ import annotations

import json
import re
import secrets
from collections.abc import Callable
from pathlib import Path
from typing import Any

from rdj import cards, duels, evidence, lab, reviewset
from rdj.store import atomic_write_json, read_json

SCHEMA = 1
PACK_ID = re.compile(r"^[0-9a-f]{16}$")
MP3_LEVEL = 0.2  # the same for every clip, so no version sounds better for it
ANSWERED = re.compile(r"^\d{4}-\d\d-\d\dT[\d:.]{5,15}Z$")
SUFFIX = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}

About = Callable[[str], dict[str, Any] | None]
Cover = Callable[[str], tuple[bytes, str] | None]


def _path(lab_root: Path, pack_id: str) -> Path:
    return duels.root(lab_root) / "packs" / f"{pack_id}.json"


def script_copies(out: Path) -> None:
    for file in [out / "pack.json", *sorted((out / "results").glob("*.json"))]:
        name = json.dumps(file.relative_to(out).as_posix())
        body = json.dumps(json.loads(file.read_text(encoding="utf-8")))
        text = f"(globalThis.rdjFiles ??= {{}})[{name}] = {body};\n"
        file.with_name(f"{file.name}.js").write_text(text, encoding="utf-8")


def _mp3(source: Path, dest: Path) -> None:
    import soundfile as sf

    x, sr = sf.read(source, dtype="float32", always_2d=True)
    sf.write(dest, x, sr, format="MP3", compression_level=MP3_LEVEL, bitrate_mode="VARIABLE")


def _result(lab_root: Path, listener: str, d: dict[str, Any]) -> dict[str, Any]:
    """What the page adds its listener's own answer to: both techniques, and the votes so far."""
    votes = [
        v
        for v in duels.load_votes(lab_root)
        if v["duel_id"] == d["duel_id"] and evidence.tried(v) and not v["synthetic"]
    ]
    view = duels.shown(lab_root, listener, d)
    picks = [0, 0]
    for v in votes:
        if v["outcome"] in duels.SIDES:
            picks[duels.shown(lab_root, v["who"], d)[v["outcome"]]] += 1
    return {
        "duel_id": d["duel_id"],
        "listeners": len(votes),
        **{k: sum(v["outcome"] == k for v in votes) for k in ("tie", "both_bad", "both_good")},
        **{
            side: {"picks": picks[view[side]], **cards.technique(d["arms"][view[side]]["plan"])}
            for side in duels.SIDES
        },
    }


def _manifest(lab_root: Path, duel_ids: list[str]) -> str:
    """A digest of the duels as they are stored: versions, clips and what was measured."""
    index = duels._index(lab_root)
    return lab.digest([index[d][1] if d in index else None for d in duel_ids])


def _earlier(lab_root: Path, listener: str) -> list[str]:
    """This listener's packs so far. The page takes over what the browser still has from them, so
    nobody is asked again for an answer that isn't imported yet."""
    packs = [read_json(p) or {} for p in sorted(_path(lab_root, "x").parent.glob("*.json"))]
    mine = [p for p in packs if p.get("listener") == listener]
    return [p["pack"] for p in sorted(mine, key=lambda p: (p["created"], p["pack"]))]


def build(
    lab_root: Path, listener: str, out: Path, about: About, cover: Cover, only: str | None = None
) -> dict[str, Any]:
    """Write the pack to an empty folder: one named set, or everything this listener still has
    open, the study's sets first. Release duels never leave this computer."""
    if not duels.NAME.match(listener):
        raise duels.BadVote("a listener needs a short name")
    if out.exists() and any(out.iterdir()):
        raise FileExistsError(f"{out} is not empty")
    done = {v["duel_id"] for v in duels.load_votes(lab_root) if v["who"] == listener}
    queue = [
        (s, d)
        for s in duels.asked(lab_root, only)
        if s["cohort"] != "confirmation"
        for d in duels._order(lab_root, listener, s)
        if d["duel_id"] not in done
    ]
    if not queue:
        raise ValueError(f"no duels{f' of {only}' if only else ''} are waiting for {listener}")
    for name in ("media", "covers", "results"):
        (out / name).mkdir(parents=True, exist_ok=True)
    rows, covers = [], {}
    for s, d in queue:
        row = duels._payload(lab_root, listener, s, d)
        view = duels.shown(lab_root, listener, d)
        for side in duels.SIDES:
            name = f"media/{row['media'][side].rsplit('/', 1)[-1][:32]}.mp3"
            clip = d["arms"][view[side]]["clip"]["file"]
            _mp3(reviewset.clips_dir(lab_root) / clip, out / name)
            row["media"][side] = name
        own = [e["track"] for e in (row.get("ends") or {}).values()]
        for tid in [*row["tracks"].values(), *own]:
            picture = None if tid in covers else cover(tid)
            if picture:
                covers[tid] = f"covers/{len(covers) + 1}{SUFFIX[picture[1]]}"
                (out / covers[tid]).write_bytes(picture[0])
        row["songs"] = {k: about(t) for k, t in row["tracks"].items()}
        for end in (row.get("ends") or {}).values():
            end["song"] = about(end["track"])
        rows.append(row)
        atomic_write_json(out / "results" / f"{d['duel_id']}.json", _result(lab_root, listener, d))
    ids = [r["duel_id"] for r in rows]
    pack = {
        "schema": SCHEMA,
        "manifest": _manifest(lab_root, ids),
        "pack": secrets.token_hex(8),
        "listener": listener,
        "created": lab.now(),
        "earlier": _earlier(lab_root, listener),
        "duels": rows,
        "covers": covers,
    }
    atomic_write_json(out / "pack.json", pack)
    script_copies(out)
    kept = {k: pack[k] for k in ("schema", "manifest", "pack", "listener", "created")}
    kept |= {"duels": ids, "set": only}
    kept["sides"] = {  # which version each side was, for this listener
        d["duel_id"]: {
            side: d["arms"][duels.shown(lab_root, listener, d)[side]]["plan_id"]
            for side in duels.SIDES
        }
        for _, d in queue
    }
    atomic_write_json(_path(lab_root, pack["pack"]), kept)
    duels.register(lab_root, listener)
    return pack


def receive(lab_root: Path, sent: Any) -> dict[str, Any]:
    """Add the answers and notes of a pack. What can't be used is reported, not fatal."""
    if not isinstance(sent, dict) or not isinstance(sent.get("votes"), list):
        raise duels.BadVote("these aren't answers from a listening pack")
    pack_id = sent.get("pack")
    known = isinstance(pack_id, str) and PACK_ID.match(pack_id)
    pack = read_json(_path(lab_root, pack_id)) if known else None
    if not pack:
        raise duels.BadVote("this pack wasn't made here")
    if sent.get("listener") != pack["listener"]:
        raise duels.BadVote("these answers are from someone else than the pack was made for")
    if "manifest" in pack:  # packs made before 18 Dec 2026 don't have one
        if sent.get("manifest", pack["manifest"]) != pack["manifest"]:
            raise duels.BadVote("these answers belong to another version of this pack")
        if _manifest(lab_root, pack["duels"]) != pack["manifest"]:
            raise duels.BadVote("the stored duels changed after this pack was made")
        index = duels._index(lab_root)
        for did, sides in pack["sides"].items():
            d = index[did][1]
            view = duels.shown(lab_root, pack["listener"], d)
            if any(d["arms"][view[s]]["plan_id"] != sides[s] for s in duels.SIDES):
                raise duels.BadVote("the sides of this pack can't be told any more")
    have = {v["vote_id"] for v in duels.load_votes(lab_root) if v["who"] == pack["listener"]}
    got: dict[str, Any] = {"added": 0, "already": 0, "notes": 0, "refused": []}
    for n, v in enumerate(sent["votes"], 1):
        try:
            if not isinstance(v, dict) or v.get("duel_id") not in pack["duels"]:
                raise duels.BadVote("this duel isn't in the pack")
            at = v.get("answered")
            ok = isinstance(at, str) and ANSWERED.match(at)
            came = {"id": pack_id, "answered": at if ok else None}
            vote = duels.record(lab_root, {**v, "reviewer": pack["listener"]}, came)
        except duels.BadVote as e:
            got["refused"].append(f"answer {n}: {e}")
            continue
        got["already" if vote["vote_id"] in have else "added"] += 1
        have.add(vote["vote_id"])
    notes = sent.get("notes")
    for n, x in enumerate(notes if isinstance(notes, list) else [], 1):
        try:
            if not isinstance(x, dict) or x.get("duel_id") not in pack["duels"]:
                raise duels.BadVote("this duel isn't in the pack")
            at = x.get("written")
            if not isinstance(at, str) or not ANSWERED.match(at):
                raise duels.BadVote("it doesn't say when it was written")
            before = len(duels.load_notes(lab_root))
            duels.write_note(
                lab_root, {**x, "reviewer": pack["listener"]}, {"id": pack_id, "written": at}
            )
            got["notes"] += len(duels.load_notes(lab_root)) - before
        except duels.BadVote as e:
            got["refused"].append(f"note {n}: {e}")
    return got
