"""One listener's answers to duel sets as a folder for a reviewer: clips, words and numbers.

`README.md` is the index, `feedback.json` the same for a program (with the whole plans), and
`clips/NN-A.flac` and `NN-B.flac` are exactly what was heard, A and B as that listener saw them.
It holds a person's notes and renders of copyrighted recordings: keep it out of the repository.
"""

from __future__ import annotations

import shutil
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

from rdj import cards, duels, evidence, reviewset
from rdj.store import atomic_write_json

SIDE = {"left": "A", "right": "B"}
SAID = {
    "left": "A is better",
    "right": "B is better",
    "tie": "no difference",
    "both_bad": "both are bad",
    "both_good": "both are good",
}

KEPT = {
    "left": "only A",
    "right": "only B",
    "both": "both",
    "neither": "neither",
    "unsure": "can't tell",
}


def _clock(s: float | None) -> str:
    return "?" if s is None else f"{int(s // 60)}:{s % 60:04.1f}"


def _others(
    lab_root: Path, listener: str, d: dict[str, Any], votes: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """What other people said about the same duel, told in this listener's A and B."""
    mine = duels.shown(lab_root, listener, d)
    out = []
    for v in votes:
        who = v["who"]
        if v["duel_id"] != d["duel_id"] or who == listener or who.startswith(duels.TEST_PREFIX):
            continue
        theirs = duels.shown(lab_root, who, d)
        here = {s: next(t for t in SIDE if mine[t] == theirs[s]) for s in SIDE}
        words = duels.notes_on(lab_root, who, d["duel_id"]) or {}
        said = {SIDE[here[s]]: words.get(s) or "" for s in SIDE}
        out.append(
            {
                "listener": who,
                "outcome": here.get(v["outcome"], v["outcome"]),
                "keep": here.get(v.get("keep"), v.get("keep")),
                "confidence": v.get("confidence"),
                "tags": {SIDE[here[s]]: v[s].get("tags") or [] for s in SIDE},
                "sides_swapped": here["left"] != "left",
                "left_out_because": evidence.duel_problems(v),
                "both": words.get("both") or "",
                **said,
            }
        )
    return out


def build(
    lab_root: Path,
    set_names: list[str],
    listener: str,
    out: Path,
    song_file: Callable[[str], str | None],
    remarks: str = "",
    shown_as: str | None = None,
    file_name: str = "README.md",
) -> dict[str, Any]:
    """Write the folder: the sets in the order given, their rounds in the order they were
    answered, numbered through. So adding a set at the end keeps every earlier number.
    `shown_as` is the folder's path on the reviewer's side, when that differs from `out`, and
    `file_name` the report's own name. What others said about the same rounds is shown beside it."""
    stored = {s["set"]: s for s in duels.load_sets(lab_root)}
    votes = duels.load_votes(lab_root)
    asked: list[tuple[str, dict[str, Any], dict[str, Any]]] = []
    sets: list[dict[str, Any]] = []
    for name in set_names:
        if name not in stored:
            raise ValueError(f"no duel set {name}")
        by_id = {d["duel_id"]: d for d in stored[name]["duels"]}
        mine = [v for v in votes if v["who"] == listener and v["duel_id"] in by_id]
        mine.sort(key=lambda v: (v.get("pack") or {}).get("answered") or v["time"])  # else as filed
        answered = {v["duel_id"] for v in mine}
        sets.append(
            {
                "set": name,
                "rounds": [len(asked) + 1, len(asked) + len(mine)] if mine else [],
                "counts": dict(sorted(Counter(v["outcome"] for v in mine).items())),
                "unanswered": [i for i in by_id if i not in answered],
            }
        )
        asked += [(name, by_id[v["duel_id"]], v) for v in mine]
    (out / "clips").mkdir(parents=True, exist_ok=True)
    number = {d["duel_id"]: n for n, (_, d, _) in enumerate(asked, 1)}
    rounds = []
    for n, (name, d, v) in enumerate(asked, 1):
        view = duels.shown(lab_root, listener, d)
        written = duels.notes_on(lab_root, listener, d["duel_id"]) or {}
        versions = {}
        for side, letter in SIDE.items():
            arm = d["arms"][view[side]]
            clip = f"clips/{n:02}-{letter}.flac"
            shutil.copyfile(reviewset.clips_dir(lab_root) / arm["clip"]["file"], out / clip)
            versions[letter] = {
                "label": arm["label"],
                "clip": clip,
                "note": written.get(side) or "",
                "tags": v[side].get("tags") or [],
                "played_ms": v[side].get("played"),
                "coverage": v[side].get("coverage"),
                **cards.technique(arm["plan"]),
                "measured": arm["measured"],
                "plan": arm["plan"],
            }
        rounds.append(
            {
                "round": n,
                "set": name,
                "duel_id": d["duel_id"],
                "a": {"track_id": d["a"], "label": d["a_label"], "file": song_file(d["a"])},
                "b": {"track_id": d["b"], "label": d["b_label"], "file": song_file(d["b"])},
                "outcome": v["outcome"],
                "keep": v.get("keep"),
                "confidence": v.get("confidence"),
                "mark": v.get("mark"),
                "counts_for_learning": not evidence.duel_problems(v),
                "left_out_because": evidence.duel_problems(v),
                "note": written.get("both") or "",
                "others": _others(lab_root, listener, d, votes),
                "asked": d["stratum"],
                "song_source": d.get("song_source", "random"),
                "repeat_of_round": number.get(d.get("repeat_of")),
                "handover_ms": d["event_ms"],
                "versions": versions,
            }
        )
    songs: dict[str, dict[str, Any]] = {}
    for r in rounds:
        for x in (r["a"], r["b"]):
            songs.setdefault(x["track_id"], {**x, "rounds": []})["rounds"].append(r["round"])
    heard_too = Counter(o["listener"] for r in rounds for o in r["others"])
    got = {
        "listener": listener,
        "others": [{"listener": who, "rounds": k} for who, k in sorted(heard_too.items())],
        "counts": dict(sorted(Counter(r["outcome"] for r in rounds).items())),
        "unanswered": [i for s in sets for i in s["unanswered"]],
        "sets": sets,
        "songs": sorted(songs.values(), key=lambda x: x["label"].casefold()),
        "rounds": rounds,
    }
    atomic_write_json(out / "feedback.json", got)
    text = _page(got, shown_as or str(out), remarks)
    (out / file_name).write_text(text, encoding="utf-8", newline="\n")
    return got


def _link(n: int) -> str:
    return f"[{n}](#round-{n})"


def _quote(text: str) -> str:
    return "\n".join(f"> {line}".rstrip() for line in text.strip().splitlines())


def _page(got: dict[str, Any], folder: str, remarks: str) -> str:
    join = "\\" if "\\" in folder else "/"
    path = lambda rel: folder.rstrip("\\/") + join + rel.replace("/", join)  # noqa: E731
    others = [o["listener"] for o in got["others"]]
    out = [
        f"# Listening feedback: {' and '.join([got['listener'], *others])} on "
        + " and ".join(f"`{s['set']}`" for s in got["sets"]),
        "",
        f"{len(got['rounds'])} rounds. Each has one song pair and two versions of the transition. "
        f"A and B are the sides {got['listener']} saw, and no version's maker was shown before "
        "the vote.",
        "",
        "Private: personal notes, and clips of copyrighted recordings. Don't commit or publish.",
        "",
        "## Where things are",
        "",
        "| What | Path |",
        "| --- | --- |",
        f"| Clips as they were heard, `NN-A.flac` and `NN-B.flac` | `{path('clips')}` |",
        f"| The same rounds for a program, with whole plans and measurements | "
        f"`{path('feedback.json')}` |",
        "| Every song's own file | the [song list](#songs), and under each round |",
        "",
    ]
    if remarks:
        out += [remarks.strip(), ""]
    out += ["## Rounds", ""]
    people = [got["listener"], *others] if others else ["Verdict"]
    for part in got["sets"]:
        if not part["rounds"]:
            continue
        first, last = part["rounds"]
        out += [
            f"**`{part['set']}`, rounds {first} to {last}**",
            "",
            f"| # | Song A to song B | {' | '.join(people)} | Asked about | Songs from |",
            "| --- " * (4 + len(people)) + "|",
        ]
        for r in got["rounds"][first - 1 : last]:
            theirs = {o["listener"]: SAID[o["outcome"]] for o in r["others"]}
            said = [SAID[r["outcome"]], *(theirs.get(who, "–") for who in others)]
            again = f", repeat of round {r['repeat_of_round']}" if r["repeat_of_round"] else ""
            out.append(
                f"| {_link(r['round'])} | {r['a']['label']} → {r['b']['label']} "
                f"| {' | '.join(said)} | {r['asked']}{again} | {r['song_source']} |"
            )
        out.append("")
    out += ["## Songs", "", "| Song | Rounds | File |", "| --- | --- | --- |"]
    for x in got["songs"]:
        where = ", ".join(_link(n) for n in x["rounds"])
        out.append(f"| {x['label']} | {where} | `{x['file']}` |")
    out += ["", "## Every round"]
    for r in got["rounds"]:
        out += ["", f"### Round {r['round']}", "", f"**{r['a']['label']} → {r['b']['label']}**", ""]
        out.append(f"**Verdict: {SAID[r['outcome']]}.**")
        out += _second(r, {x: r["versions"][x]["tags"] for x in "AB"})
        if r["repeat_of_round"]:
            out.append(f"This is a repeat of round {r['repeat_of_round']} with the sides swapped.")
        if r["left_out_because"]:
            why = ", ".join(r["left_out_because"])
            out.append(f"The vote isn't used for learning ({why}).")
        for title, text in (
            ("Comment", r["note"]),
            ("On A", r["versions"]["A"]["note"]),
            ("On B", r["versions"]["B"]["note"]),
        ):
            if text:
                out += ["", f"{title}:", "", _quote(text)]
        for o in r["others"]:
            who = o["listener"]
            out += ["", f"{who} heard this round too: **{SAID[o['outcome']]}**."]
            out += _second(o, o["tags"])
            if o["left_out_because"]:
                why = ", ".join(o["left_out_because"])
                out.append(f"{who}'s vote isn't used for learning ({why}).")
            if o["sides_swapped"]:
                out.append(
                    f"{who} saw A and B the other way around. The verdict is told in this "
                    f"report's A and B, but an A or B inside {who}'s words is the other one here."
                )
            for title, text in (("Comment", o["both"]), ("On A", o["A"]), ("On B", o["B"])):
                if text:
                    out += ["", f"{title}:", "", _quote(text)]
        out += ["", "| | A | B |", "| --- | --- | --- |"]
        a, b = (r["versions"][x] for x in "AB")
        for title, show in ROWS:
            out.append(f"| {title} | {show(a)} | {show(b)} |")
        out += [
            "",
            f"- Clip A: `{path(a['clip'])}`",
            f"- Clip B: `{path(b['clip'])}`",
            f"- Song A: `{r['a']['file']}`",
            f"- Song B: `{r['b']['file']}`",
            f"- B takes over {r['handover_ms'] / 1000:.1f} s into both clips. Duel `{r['duel_id']}`.",
        ]
    return "\n".join(out) + "\n"


def _second(r: dict[str, Any], tags: dict[str, list[str]]) -> list[str]:
    """What a listener would keep and why, for the sets that ask it."""
    out = []
    if r["keep"]:
        sure = f" ({r['confidence']})" if r["confidence"] else ""
        out.append(f"Would keep: {KEPT[r['keep']]}{sure}.")
    for letter, why in tags.items():
        if why:
            out.append(f"Reasons on {letter}: {', '.join(x.replace('_', ' ') for x in why)}.")
    if r.get("mark"):
        out.append(f"Marked {_clock(r['mark']['ms'] / 1000)} in {SIDE[r['mark']['side']]}.")
    return out


def _faults(v: dict[str, Any]) -> str:
    d = v["measured"]["diagnostics"]
    return ", ".join(f"{k} {x}" for k, x in d["faults"].items()) or "none"


def _heard(v: dict[str, Any]) -> str:
    return "?" if v["coverage"] is None else f"{v['coverage']:.0%}"


ROWS: tuple[tuple[str, Callable[[dict[str, Any]], str]], ...] = (
    ("Version", lambda v: str(v["label"])),
    ("Technique", lambda v: str(v["technique"])),
    ("Length", lambda v: f"{v['bars']} bars, {v['seconds']} s"),
    ("Leaves song A at", lambda v: _clock(v["leaves_s"])),
    ("Enters song B at", lambda v: _clock(v["enters_s"])),
    ("Planner", lambda v: str(v["plan"].get("planner_version"))),
    ("Measured faults", _faults),
    ("Transition played before voting", _heard),
)
