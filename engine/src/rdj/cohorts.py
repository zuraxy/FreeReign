"""Which songs belong together, which partition they are in, and which are used up (ENG-060).

A family map made from the party list alone misses the songs outside it that join two of its
songs: an album version of a party edit, or a reel song between two party songs. E34 found 21
party songs whose family differed between the two maps in use, nine of them in another partition.
So there is **one map, made from the whole library**, and every question is filtered from it.

- `freeze` keeps the map in `<lab>/learn/families/<digest>.json`. The digest goes into every set
  drawn with it. New songs may join, but a song that would change families stops everything:
  what was learned from it can't be moved to another partition afterwards.
- `quarantined` families had another name or other members in the old map. They are never fresh.
- `touched` is the union of every record that names a song: reels, listening sets, review and
  duel sets with each version's own destination, contexts that gave no question, rendered runs,
  mixes, arena sets, and `expose`, the ledger for anything else (fixtures, trial renders).
"""

from __future__ import annotations

import json
import os
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from rdj import evidence, lab
from rdj.config import PARTY_PLAYLISTS
from rdj.store import Library, atomic_write_json, read_json

VERSION = "families-1"


class ConflictingFamilies(RuntimeError):
    """A song would change families after its family was used."""


def reel_links(library_root: Path) -> list[tuple[str, str]]:
    """Neighboring songs of each identified reel: they may have been used for tuning together."""
    found = sorted((Path(library_root) / "_reels" / "_reports").glob("reel-matches-*.json"))
    out = []
    for reel in (read_json(found[-1]) or {}).get("reels", []) if found else []:
        ids = [s["track_id"] for s in reel.get("segments", [])]
        out += [(x, y) for x, y in zip(ids, ids[1:], strict=False) if x != y]
    return out


def build(library: Library) -> dict[str, Any]:
    """The family of every available song, and the party songs the old party-only map got wrong."""
    tracks = [t for t in library.iter_tracks() if t.get("available")]
    links = reel_links(library.root)
    family = evidence.families(tracks, links)
    party = [t for t in tracks if PARTY_PLAYLISTS.intersection(t.get("playlists") or [])]
    old = evidence.families(party, links)
    moved = sorted(t for t in old if old[t] != family[t])
    changed = sorted(
        t for t in moved if evidence.partition(old[t]) != evidence.partition(family[t])
    )
    body = {
        "version": VERSION,
        "family": dict(sorted(family.items())),
        "party": sorted(old),
        "moved": moved,
        "changed_partition": changed,
        "quarantined": sorted({family[t] for t in moved}),
    }
    return {"digest": lab.digest(body), **body}


def _folder(lab_root: Path) -> Path:
    return Path(lab_root) / "learn" / "families"


def freeze(lab_root: Path) -> dict[str, Any]:
    """The map for this experiment root, checked against every map that was frozen before."""
    now = build(Library(Path(lab_root) / "library"))
    for path in sorted(_folder(lab_root).glob("*.json")):
        was = read_json(path)["family"]
        bad = [t for t, f in was.items() if now["family"].get(t, f) != f]
        if bad:
            raise ConflictingFamilies(
                f"{len(bad)} songs would change families since {path.stem[:12]}: "
                f"{', '.join(bad[:5])}. Their old partition is already in use"
            )
    path = _folder(lab_root) / f"{now['digest']}.json"
    if not path.exists():
        atomic_write_json(path, now)
    return now


# --------------------------------------------------------------------------- used songs


def _ledger(lab_root: Path) -> Path:
    return Path(lab_root) / "learn" / "exposure.jsonl"


def expose(lab_root: Path, songs: Iterable[tuple[str, ...]], why: str) -> None:
    """Note songs that were rendered or heard outside any set, so they are never fresh."""
    path = _ledger(lab_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        for ids in songs:
            f.write(json.dumps({"time": lab.now(), "why": why, "songs": list(ids)}) + "\n")
        f.flush()
        os.fsync(f.fileno())


def _pairs(rows: Any) -> list[str]:
    """Every song that a list of records names as `a`, `b` or a version's own `b`."""
    out = []
    for r in rows if isinstance(rows, list) else []:
        if isinstance(r, dict):
            out += [r[k] for k in ("a", "b") if isinstance(r.get(k), str)]
            out += [x["b"] for x in r.get("arms") or [] if isinstance(x, dict) and x.get("b")]
            out += [x for x in r.get("songs") or [] if isinstance(x, str)]
            out += _pairs([r.get("context"), r.get("plan")]) + _pairs(r.get("plans"))
    return out


def _records(lab_root: Path) -> Iterable[tuple[str, list[str]]]:
    from rdj import duels, reviewset

    root = Path(lab_root)
    for pair in reel_links(root / "library"):
        yield "reels", list(pair)
    for name in reviewset.list_sets(root):
        yield f"review:{name}", _pairs(reviewset.load_set(root, name)["comparisons"])
    for s in duels.load_sets(root):
        yield f"duels:{s['set']}", _pairs(s.get("contexts")) + _pairs(s.get("duels"))
    for path in sorted((root / "runs").glob("*/*/rows.json")):
        yield f"runs:{path.parent.parent.name}", _pairs(read_json(path))
    source = (read_json(root / lab.SNAPSHOT) or {}).get("source_library")
    for lib in [root / "library", *([Path(source)] if source else [])]:
        for path in sorted((lib / "_listening").glob("*/*.json")):
            yield "listening", _pairs([read_json(path)])
        for path in sorted((lib / "_mixes").glob("*__*")):
            yield "mixes", path.name.split("__")[:2]
        for path in sorted((lib / "_arena" / "sets").glob("**/*.json")):
            yield "arena", _pairs((read_json(path) or {}).get("battles"))
        for path in sorted((lib / "_reports").glob("transition-eval-*.json")):
            yield "transition-eval", _pairs((read_json(path) or {}).get("rows"))
    if _ledger(root).exists():
        lines = _ledger(root).read_text(encoding="utf-8").splitlines()
        yield "fixture", _pairs([json.loads(x) for x in lines if x.strip()])


def touched(lab_root: Path, family: dict[str, str]) -> dict[str, list[str]]:
    """Family → the kinds of records that used it. The oldest reports name songs by label."""
    out: dict[str, set[str]] = defaultdict(set)
    by_label: dict[str, list[str]] = defaultdict(list)
    for t in Library(Path(lab_root) / "library").iter_tracks():
        by_label[f"{t.get('artists', '?')} - {t.get('title', '?')}"].append(t["track_id"])
    for kind, ids in _records(lab_root):
        for x in ids:
            for t in [x] if x in family else by_label.get(x, []):
                if t in family:
                    out[family[t]].add(kind)
    return {f: sorted(k) for f, k in sorted(out.items())}


def fresh(lab_root: Path, fmap: dict[str, Any], partition: str) -> dict[str, str]:
    """Party songs nobody has used, with their families, in one partition."""
    used = set(touched(lab_root, fmap["family"])) | set(fmap["quarantined"])
    got = {t: fmap["family"][t] for t in fmap["party"]}
    return {t: f for t, f in got.items() if f not in used and evidence.partition(f) == partition}


def capacity(lab_root: Path, fmap: dict[str, Any]) -> dict[str, dict[str, int]]:
    """Upper limits on disjoint questions. Routing, tempo and renders lower them further."""
    out = {}
    for name, _ in evidence.PARTITIONS:
        songs = fresh(lab_root, fmap, name)
        n = len(set(songs.values()))
        out[name] = {"songs": len(songs), "families": n, "pairs": n // 2, "triplets": n // 3}
    return out
