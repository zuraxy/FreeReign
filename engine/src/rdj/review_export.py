"""Private export and analysis of three-way reviews (WEB-12, ENG-047).

The evidence of a review is its first submission, made before the versions were shown. It counts
only if all three versions were heard through their required part. Marks stay three separate
facts: ✗ and ✓ say whether a listener would keep a version, ♡ only how the three compare, so a
favorite can still be rejected and three bad versions can still have one.

The export has no audio, names, paths, song titles or free text (notes only on request). It can
be read back into an empty database. Nothing here is an arena vote (D13).
"""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any

from rdj import lab
from rdj.reviewdb import MARKS, NAMES, Store

SCHEMA = 1
KIND = "three-way-review-export"
NOTICE = "Exploratory three-way reviews. They are not arena votes and can't pass the release gate."


def track_key(text: str) -> str:
    return lab.digest({"key": text})[:12]


def _numbers(d: dict[str, Any] | None) -> dict[str, Any]:
    """Measurements only: numbers and flags. Text in a plan may name songs or words."""
    return {k: v for k, v in (d or {}).items() if isinstance(v, bool | int | float)}


def compact(detail: dict[str, Any]) -> dict[str, Any]:
    """A version's measurements, without songs, hashes or reasons in words."""
    if not detail.get("available"):
        return {"available": False, "reason": "unavailable"}
    plan, dx, critic = detail["plan"], detail["diagnostics"], detail["critic"]
    return {
        "available": True,
        "plan": {
            **{k: plan.get(k) for k in ("plan_id", "planner_version", "move", "steps", "score")},
            "features": _numbers(plan.get("features")),
            "components": _numbers(plan.get("components")),
        },
        "diagnostics": {
            **{k: dx.get(k) for k in ("version", "faults", "unverified", "penalty")},
            **{k: _numbers(dx.get(k)) for k in ("lead", "low", "harmony", "pulse")},
        },
        "critic": {k: critic.get(k) for k in ("version", "score", "faults")},
        "render": {"segment_s": (detail.get("render") or {}).get("segment_s")},
    }


# --------------------------------------------------------------------------- reviews


def reviews(records: list[dict[str, Any]], include_notes: bool = False) -> list[dict[str, Any]]:
    """One row per session, oldest first, judged on its first submission."""
    alias: dict[str, str] = {}
    for r in records:  # random, the same in every export, and not made from the name
        alias.setdefault(r["session"]["reviewer"], "r-" + track_key(r["session"]["session_id"])[:8])
    return [_review(r, alias[r["session"]["reviewer"]], include_notes) for r in records]


def _excluded(r: dict[str, Any], state: dict[str, Any]) -> list[str]:
    why = []
    if not r["submission"]:
        why.append("skipped" if r["state"]["status"] == "skipped" else "draft")
    if not state["complete"] and why != ["draft"]:
        why.append("partial")
    if r["session"]["synthetic"]:
        why.append("synthetic")
    if r["session"]["take"] > 1:  # the listener may know the versions by now
        why.append("repeat")
    return why


def _arm(a: dict[str, Any], x: dict[str, Any], include_notes: bool) -> dict[str, Any]:
    out = {
        "name": NAMES[a["position"]],
        "slot": a["slot"],
        "label": a["label"],
        "available": bool(a["available"]),
        "plan_id": a["plan_id"],
        "clip": (a["clip_id"] or "")[:16] or None,
        "same_as": a["same_as"],
        **{k: x[k] for k in ("marks", "reasons", "played", "plays", "coverage", "heard")},
        "note_chars": len(x["note"]),
        "measured": compact(json.loads(a["detail"])),
    }
    return out | ({"note": x["note"]} if include_notes else {})


def _review(r: dict[str, Any], who: str, include_notes: bool) -> dict[str, Any]:
    s, c, sub = r["session"], r["comparison"], r["submission"]
    state = sub["state"] if sub else r["state"]
    token = {a["token"]: NAMES[a["position"]] for a in r["arms"]}
    why = _excluded(r, state)
    row = {
        "review_id": s["session_id"],
        "reviewer": who,
        "take": s["take"],
        "synthetic": bool(s["synthetic"]),
        "set": r["run"]["set_name"],
        "cohort": r["run"]["cohort"],
        "mode": c["mode"],
        "contrast": c["name"],
        "question": c["question"],
        "comparison_id": c["comparison_id"],
        "pair_id": c["pair_id"],
        "tracks": [track_key(r["pair"]["a"]), track_key(r["pair"]["b"])],
        "created": s["created"],
        "submitted": sub["submitted"] if sub else None,
        "status": sub["status"] if sub else r["state"]["status"],
        "revision": s["revision"],
        "blind": bool(sub) and not state["revealed"],
        "edited_unblinded": r["state"]["edited_unblinded"],
        "eligible": not why,
        "excluded": why,
        "suggested_first": next(NAMES[a["position"]] for a in r["arms"] if a["suggested_first"]),
        "first_play": token.get(state["first_play"]),
        "event_ms": c["event_ms"],
        "duration_ms": c["duration_ms"],
        "required_ms": [c["required_from_ms"], c["required_to_ms"]],
        "pair_fit": state["pair_fit"],
        "note_chars": len(state["note"]),
        "bookmarks": [
            {
                "name": token[b["arm"]],
                "at_ms": b["at_ms"],
                "from_event_ms": b["at_ms"] - c["event_ms"],
                "reason": b["reason"],
            }
            for b in state["bookmarks"]
        ],
        "arms": [_arm(a, state["arms"][a["token"]], include_notes) for a in r["arms"]],
    }
    return row | ({"note": state["note"]} if include_notes else {})


def edges(review: dict[str, Any]) -> list[dict[str, Any]]:
    """What the hearts say: each favorite over each other version, one unit per review. Nothing
    when no version or every version has a heart, or between two that sound the same."""
    arms = [a for a in review["arms"] if a["available"]]
    if not review["eligible"] or len(arms) != 3:
        return []
    best = [a for a in arms if a["marks"]["best"]]
    rest = [a for a in arms if not a["marks"]["best"]]
    pairs = [(w, x) for w in best for x in rest if not _same(w, x)]
    return [
        {
            "winner": w["label"],
            "loser": x["label"],
            "winner_name": w["name"],
            "loser_name": x["name"],
            "weight": round(1 / len(pairs), 4),
        }
        for w, x in pairs
    ]


def _same(a: dict[str, Any], b: dict[str, Any]) -> bool:
    return a["clip"] == b["clip"] or a["label"] == b["same_as"] or b["label"] == a["same_as"]


# --------------------------------------------------------------------------- analysis


def _tally(rows: list[tuple[dict[str, Any], dict[str, Any]]]) -> dict[str, Any]:
    """Counts for one version over (review, arm); rates need not add up to 100%."""
    m = [a["marks"] for _, a in rows]
    wins = sum(e["weight"] for r, a in rows for e in edges(r) if e["winner"] == a["label"])
    losses = sum(e["weight"] for r, a in rows for e in edges(r) if e["loser"] == a["label"])
    return {
        "shown": len(rows),
        "good": sum(x["good"] and not x["bad"] for x in m),
        "bad": sum(x["bad"] and not x["good"] for x in m),
        "mixed": sum(x["bad"] and x["good"] for x in m),
        "no_verdict": sum(not x["bad"] and not x["good"] for x in m),
        "best": sum(x["best"] for x in m),
        "rejected_favorite": sum(x["best"] and x["bad"] for x in m),
        "hearts_over_others": round(wins, 2),
        "others_over_it": round(losses, 2),
        "reasons": dict(sorted(Counter(x for _, a in rows for x in a["reasons"]).items())),
    }


def _disagreements(ok: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Versions that one listener would keep or loves and another doesn't."""
    asked: dict[str, list] = {}
    for r in ok:
        asked.setdefault(r["comparison_id"], []).append(r)
    out = []
    for cid, group in sorted(asked.items()):
        if len({r["reviewer"] for r in group}) < 2:
            continue
        for label in sorted({a["label"] for a in group[0]["arms"]}):
            arms = [a for r in group for a in r["arms"] if a["label"] == label]
            said = [a["marks"]["good"] - a["marks"]["bad"] for a in arms]
            loved = [a["marks"]["best"] for a in arms]
            if (max(said) > 0 > min(said)) or (any(loved) and not all(loved)):
                out.append({"comparison_id": cid, "contrast": group[0]["contrast"], "label": label})
    return out


def analyze(rows: list[dict[str, Any]]) -> dict[str, Any]:
    ok = [r for r in rows if r["eligible"]]
    versions: dict[str, list] = {}
    contrasts: dict[str, dict[str, list]] = {}
    for r in ok:
        into = versions if r["mode"] == "versions" else contrasts.setdefault(r["contrast"], {})
        for a in r["arms"]:
            if a["available"]:
                into.setdefault(a["label"], []).append((r, a))
    decided = [r for r in ok if edges(r)]
    loved = {r["review_id"]: {a["name"] for a in r["arms"] if a["marks"]["best"]} for r in decided}
    return {
        "schema": SCHEMA,
        "notice": NOTICE,
        "reviews": len(rows),
        "eligible": len(ok),
        "by_status": dict(sorted(Counter(r["status"] for r in rows).items())),
        "excluded": dict(sorted(Counter(x for r in rows for x in r["excluded"]).items())),
        "reviewers": dict(sorted(Counter(r["reviewer"] for r in ok).items())),
        "pairs": len({r["pair_id"] for r in ok}),
        "versions": {k: _tally(v) for k, v in sorted(versions.items())},
        "contrasts": {
            k: {x: _tally(y) for x, y in sorted(v.items())} for k, v in sorted(contrasts.items())
        },
        "hearts_per_review": dict(
            sorted(Counter(str(sum(a["marks"]["best"] for a in r["arms"])) for r in ok).items())
        ),
        "all_rejected": sum(
            all(a["marks"]["bad"] for a in r["arms"] if a["available"]) for r in ok
        ),
        "pair_fit": dict(sorted(Counter(r["pair_fit"] or "unanswered" for r in ok).items())),
        "presentation": {
            "decided": len(decided),
            "first_played_had_a_heart": sum(
                r["first_play"] in loved[r["review_id"]] for r in decided
            ),
            "hearts_by_place": dict(sorted(Counter(x for v in loved.values() for x in v).items())),
        },
        "disagreements": _disagreements(ok),
        "moments": [
            {"contrast": r["contrast"], "label": a["label"], **b}
            for r in ok
            for b in r["bookmarks"]
            for a in r["arms"]
            if a["name"] == b["name"]
        ],
    }


def markdown(a: dict[str, Any]) -> str:
    head = "| Version | Shown | ✓ only | ✗ only | Both | Neither | ♡ | ♡ but ✗ |\n" + "| --- " * 8
    keys = ("shown", "good", "bad", "mixed", "no_verdict", "best", "rejected_favorite")

    def table(rows: dict[str, Any]) -> str:
        lines = [f"| {k} | " + " | ".join(str(v[x]) for x in keys) + " |" for k, v in rows.items()]
        return "\n".join([head + "|", *lines])

    out = [
        "# Three-way review report",
        "",
        a["notice"],
        "",
        f"{a['reviews']} reviews, {a['eligible']} count (submitted blind, all three heard), "
        f"{len(a['reviewers'])} listener(s), {a['pairs']} song pair(s).",
    ]
    if a["excluded"]:
        out.append("Left out: " + ", ".join(f"{k} {v}" for k, v in a["excluded"].items()) + ".")
    if a["versions"]:
        out += ["", "## Planner versions", "", table(a["versions"])]
    for name, rows in a["contrasts"].items():
        out += ["", f"## Contrast {name}", "", table(rows)]
    out += [
        "",
        f"All three rejected: {a['all_rejected']}. Listeners disagree on "
        f"{len(a['disagreements'])} version(s). Marked moments: {len(a['moments'])}.",
        "",
        "Counts only: with few listeners and songs, differences here can easily be chance. "
        "Planner versions differ in many ways at once, so a preference doesn't say which part "
        "caused it.",
        "",
    ]
    return "\n".join(out)


# --------------------------------------------------------------------------- files


def _cell(x: Any) -> Any:
    """A spreadsheet would run text that starts like a formula."""
    return "'" + x if isinstance(x, str) and x and x[0] in "=+-@\t\r" else x


def _clip_rows(rows: list[dict[str, Any]], notes: bool) -> list[dict[str, Any]]:
    about = ("review_id", "reviewer", "take", "set", "cohort", "mode", "contrast")
    about += ("comparison_id", "pair_id", "status", "blind", "eligible", "pair_fit")
    out = []
    for r in rows:
        for a in r["arms"]:
            m = a["measured"]
            on = m["available"]
            row = {
                **{k: r[k] for k in about},
                "excluded": " ".join(r["excluded"]),
                "place": a["name"],
                **{k: a[k] for k in ("label", "plan_id", "available", "coverage", "plays")},
                **{k: a["marks"][k] for k in MARKS},
                "reasons": " ".join(a["reasons"]),
                "first_played": r["first_play"] == a["name"],
                "move": m["plan"]["move"] if on else None,
                "planner_version": m["plan"]["planner_version"] if on else None,
                "critic_version": m["critic"]["version"] if on else None,
                "faults": " ".join(m["diagnostics"]["faults"]) if on else None,
            }
            if notes:
                row["note"] = a["note"]
            out.append({k: _cell(v) for k, v in row.items()})
    return out


def _tables(records, rows, include_notes: bool) -> tuple[list, list]:
    comparisons: dict[str, dict[str, Any]] = {}
    events = []
    for r, row in zip(records, rows, strict=True):
        c = r["comparison"]
        keep = {k: v for k, v in c.items() if k not in ("a_label", "b_label", "run_id")}
        arms = sorted(row["arms"], key=lambda a: a["slot"])
        comparisons.setdefault(
            c["comparison_id"],
            {
                **keep,
                **{k: row[k] for k in ("set", "cohort", "tracks")},
                "arms": [
                    {k: a[k] for k in ("slot", "label", "same_as", "clip", "measured")}
                    for a in arms
                ],
            },
        )
        token = {a["token"]: NAMES[a["position"]] for a in r["arms"]}
        for e in r["events"]:
            p = dict(e["payload"])
            if "arm" in p:
                p["arm"] = token[p["arm"]]
            if "text" in p and not include_notes:
                p["text"] = ""
            keys = ("seq", "event_id", "type", "revision", "received")
            about = {"review_id": row["review_id"], **{k: e[k] for k in keys}}
            events.append({**about, "payload": p})
    return list(comparisons.values()), events


def export(
    store: Store, out: Path, set_name: str | None = None, include_notes: bool = False
) -> Path:
    """Write the export folder (it must not exist yet) and return it."""
    out = Path(out)
    if out.exists():
        raise FileExistsError(f"{out.name} is already there")
    records = [r for r in store.records() if set_name in (None, r["run"]["set_name"])]
    rows = reviews(records, include_notes)
    comparisons, events = _tables(records, rows, include_notes)
    tmp = out.with_name(out.name + ".writing")
    tmp.mkdir(parents=True)

    def lines(name: str, items: list[dict[str, Any]]) -> None:
        text = "".join(json.dumps(x, sort_keys=True, ensure_ascii=False) + "\n" for x in items)
        (tmp / name).write_text(text, encoding="utf-8", newline="\n")

    lines("comparisons.jsonl", comparisons)
    lines("events.jsonl", events)
    lines("reviews.jsonl", rows)
    clips = _clip_rows(rows, include_notes)
    with (tmp / "clips.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(clips[0]) if clips else ["review_id"])
        w.writeheader()
        w.writerows(clips)
    (tmp / "report.md").write_text(markdown(analyze(rows)), encoding="utf-8", newline="\n")
    manifest = {
        "schema": SCHEMA,
        "kind": KIND,
        "notice": NOTICE,
        "created": lab.now(),
        "set": set_name,
        "notes_included": include_notes,
        "reviews": len(rows),
        "eligible": sum(r["eligible"] for r in rows),
        "files": {p.name: lab.sha256_file(p) for p in sorted(tmp.iterdir())},
    }
    (tmp / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8", newline="\n"
    )
    tmp.replace(out)
    return out


class BadExport(ValueError):
    pass


def _read(folder: Path, name: str) -> list[dict[str, Any]]:
    text = (Path(folder) / name).read_text(encoding="utf-8")
    return [json.loads(x) for x in text.split("\n") if x]


def load(folder: Path) -> list[dict[str, Any]]:
    """The reviews of an export, after checking that its files are unchanged."""
    path = Path(folder) / "manifest.json"
    if not path.is_file():
        raise BadExport(f"{folder} is not an export: it has no manifest.json")
    m = json.loads(path.read_text(encoding="utf-8"))
    if m.get("kind") != KIND or m.get("schema") != SCHEMA:
        raise BadExport("this is not a three-way review export of this version")
    for name, sha in m["files"].items():
        if lab.sha256_file(Path(folder) / name) != sha:
            raise BadExport(f"{name} was changed after the export")
    return _read(folder, "reviews.jsonl")


def reimport(folder: Path, store: Store) -> int:
    """Rebuild an export's reviews in an empty database; returns how many."""
    rows = load(folder)
    by_id: dict[str, list[dict[str, Any]]] = {}
    for e in _read(folder, "events.jsonl"):
        by_id.setdefault(e["review_id"], []).append(e)
    store.restore(_read(folder, "comparisons.jsonl"), rows, by_id)
    return len(rows)
