"""Replay the frozen baselines (ENG-042): do today's planner and renderer still give what the
archived listening set and the reel report (E24) recorded?

- `listening`: for every sidecar of an archived set, recompute the plan's ID from its saved
  content, look for that ID among the plans `rule-2` makes now, and, for the previews asked for,
  render the saved plan again and compare the 16-bit samples with the archived WAV. A difference
  is reported with where it starts and how large it is, never smoothed over.
- `reel_coverage`: how often a plan leaves A and enters B within one bar of a trusted reel
  transition, for the top choices, for any plan, and for larger sets of downbeats. The last is an
  opportunity (those downbeats exist), not a promise that a playable plan does.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from rdj import planner, render
from rdj.labels import TrackLabels, load_labels
from rdj.plan import CutPoint, Plan, Primitive
from rdj.store import Library

TOPS = (1, 5, 20)
NEAR_BARS = 1.0


def plan_from_dict(d: dict[str, Any]) -> Plan:
    """A schema 1 plan from its `to_dict()`."""
    if d.get("schema") != 1:
        raise ValueError(f"not a schema 1 plan: {d.get('schema')!r}")
    keep = {k: v for k, v in d.items() if k != "plan_id"}
    return Plan(
        **{
            **keep,
            "exit": CutPoint(**d["exit"]),
            "entry": CutPoint(**d["entry"]),
            "primitives": tuple(Primitive(**p) for p in d["primitives"]),
        }
    )


def decks(
    library: Library, songs_root: Path, plan: Plan, labels: dict[str, TrackLabels]
) -> tuple[planner.TrackView, planner.TrackView, render.Deck, render.Deck]:
    out: list[Any] = []
    for tid in (plan.a, plan.b):
        v = planner.load_view(library, tid, labels)
        rec = library.load_track(tid)
        out.append((v, render.load_deck(Path(songs_root), rec, v.bpm, v.lufs, v.stamps)))
    return out[0][0], out[1][0], out[0][1], out[1][1]


def compare_pcm(archived: Path, replayed: Path) -> dict[str, Any]:
    import soundfile as sf

    x, sx = sf.read(str(archived), dtype="int16", always_2d=True)
    y, sy = sf.read(str(replayed), dtype="int16", always_2d=True)
    out: dict[str, Any] = {"frames": int(x.shape[0]), "channels": int(x.shape[1])}
    if sx != sy or x.shape != y.shape:
        return out | {"pcm_identical": False, "shape": [list(x.shape), list(y.shape)]}
    d = np.abs(x.astype(np.int32) - y.astype(np.int32)).max(axis=1)
    if not d.any():
        return out | {"pcm_identical": True}
    return out | {
        "pcm_identical": False,
        "pcm_first_diff": int(np.argmax(d > 0)),
        "pcm_max_diff": int(d.max()),
        "pcm_diff_share": float(np.mean(d > 0)),
    }


def listening(
    library: Library, songs_root: Path, date: str, out_dir: Path, audio: list[str] | None = None
) -> dict[str, Any]:
    """Replay `_listening/<date>`. `audio`: the numbers whose WAVs to regenerate, e.g. ["07"]."""
    folder = library.root / "_listening" / date
    rows, want = [], set(audio or [])
    labels = load_labels(library)
    with (folder / "list.csv").open(encoding="utf-8", newline="") as fh:
        listed = list(csv.DictReader(fh))
    for item in listed:
        wav = folder / item["file"]
        side = json.loads(wav.with_suffix(".json").read_text("utf-8"))
        plan = plan_from_dict(side["plan"])
        number = item["file"].split("-")[0]
        row: dict[str, Any] = {
            "number": number,
            "file": item["file"],
            "kind": item.get("kind"),
            "a": plan.a,
            "b": plan.b,
            "move": plan.move,
            "saved_id": side["plan"]["plan_id"],
            "recomputed_id": plan.plan_id,
        }
        va = planner.load_view(library, plan.a, labels)
        vb = planner.load_view(library, plan.b, labels)
        ids = [p.plan_id for p in planner.plan_pair(va, vb, version=plan.planner_version)]
        row["plans"] = len(ids)
        row["rank"] = ids.index(plan.plan_id) + 1 if plan.plan_id in ids else None
        if number in want:
            _, _, da, db = decks(library, songs_root, plan, labels)
            r = render.render(plan, da, db)
            out = Path(out_dir) / item["file"]
            context = float(side["render"].get("context_s", 15.0))
            render.write_wav(out, plan, r, r.preview(da, db, context), {"kind": "replay"})
            row |= compare_pcm(wav, out)
        rows.append(row)
    checked = [r for r in rows if "pcm_identical" in r]
    return {
        "date": date,
        "rows": rows,
        "summary": {
            "sidecars": len(rows),
            "ids_recovered": sum(r["saved_id"] == r["recomputed_id"] for r in rows),
            "ids_replanned": sum(r["rank"] is not None for r in rows),
            "pcm_checked": len(checked),
            "pcm_identical": sum(r["pcm_identical"] for r in checked),
        },
    }


# --------------------------------------------------------------------------- reel coverage


def bars_off(t: float, window: tuple[float, float], bar_s: float) -> float:
    """Distance in bars from `t` to a window (0 inside it), as scripts/reel_metric.py has it."""
    lo, hi = window
    d = lo - t if t < lo else t - hi if t > hi else 0.0
    return round(d / bar_s, 2)


def components(pairs: list[tuple[str, str]]) -> int:
    """Connected groups of tracks joined by any pair."""
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in pairs:
        parent[find(a)] = find(b)
    return len({find(x) for x in list(parent)})


def _bars(v: planner.TrackView, lo: int, hi: int, spread: int | None) -> list[int]:
    hi = min(hi, v.n_bars - 1)
    if spread is None:
        return list(range(max(lo, 0), hi + 1))
    base = {b for b in (*v.phrase_starts, *v.sections) if lo <= b <= hi}
    return sorted(
        {b + d for b in base for d in range(-spread, spread + 1) if max(lo, 0) <= b + d <= hi}
    )


def reel_coverage(
    transitions: list[dict[str, Any]],
    views: dict[str, planner.TrackView],
    version: str = "rule-2",
    planner_fn=None,
) -> dict[str, Any]:
    """Coverage of reel cut windows by one planner. Rows with a track missing from `views` are
    left out of `usable`; a blocked pair stays in and counts as a miss. `planner_fn(a, b)` may
    replace the planner with any list of objects that have `.exit.time_s` and `.entry.time_s`."""
    usable = [t for t in transitions if t["a"] in views and t["b"] in views]
    joint: dict[str, int] = {f"top{k}": 0 for k in TOPS} | {"any": 0}
    ends = {"exit_top1": 0, "entry_top1": 0, "exit_any": 0, "entry_any": 0}
    geometry = {"0": 0, "1": 0, "2": 0, "all": 0}
    cue_pairs = dict.fromkeys(geometry, 0)
    rows = []
    for t in usable:
        a, b = views[t["a"]], views[t["b"]]
        bar_a, bar_b = 240.0 / a.bpm, 240.0 / b.bpm
        try:
            plans = planner_fn(a, b) if planner_fn else planner.plan_pair(a, b, version=version)
        except planner.RouteBlocked:
            plans = []
        off = [
            (
                bars_off(p.exit.time_s, t["a_window"], bar_a),
                bars_off(p.entry.time_s, t["b_window"], bar_b),
            )
            for p in plans
        ]
        near = [x <= NEAR_BARS and y <= NEAR_BARS for x, y in off]
        rank = near.index(True) + 1 if True in near else None
        for k in TOPS:
            joint[f"top{k}"] += rank is not None and rank <= k
        joint["any"] += rank is not None
        ends["exit_top1"] += bool(off) and off[0][0] <= NEAR_BARS
        ends["entry_top1"] += bool(off) and off[0][1] <= NEAR_BARS
        ends["exit_any"] += any(x <= NEAR_BARS for x, _ in off)
        ends["entry_any"] += any(y <= NEAR_BARS for _, y in off)
        for key in geometry:
            spread = None if key == "all" else int(key)
            xs = _bars(
                a,
                math.ceil(planner.EXIT_FROM * a.n_bars),
                a.n_bars - planner.EXIT_MIN_BARS_LEFT,
                spread,
            )
            ys = _bars(
                b,
                0,
                min(
                    int(planner.ENTRY_UNTIL * b.n_bars),
                    b.n_bars - planner.ENTRY_MIN_BARS_LEFT,
                ),
                spread,
            )
            cue_pairs[key] += len(xs) * len(ys)
            geometry[key] += any(
                bars_off(a.downbeats[x], t["a_window"], bar_a) <= NEAR_BARS for x in xs
            ) and any(bars_off(b.downbeats[y], t["b_window"], bar_b) <= NEAR_BARS for y in ys)
        rows.append({"a": t["a"], "b": t["b"], "plans": len(plans), "joint_rank": rank})
    pairs = [(t["a"], t["b"]) for t in usable]
    return {
        "planner": version,
        "usable": len(usable),
        "starts": len({a for a, _ in pairs}),
        "pairs": len(set(pairs)),
        "tracks": len({x for p in pairs for x in p}),
        "components": components(pairs),
        "joint": joint,
        "ends": ends,
        "geometry": geometry,
        "cue_pairs": cue_pairs,
        "rows": rows,
    }
