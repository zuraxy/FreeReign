"""Comparison sets for the local listening room (ENG-043): three versions of one transition, cut
to the same span, at the same loudness, ready to be played blind.

Every arm is lined up on one declared event and gets the same seconds before and after it: the
longest need of the three, plus clean music on both sides, so no clip is recognisable by its
length and nothing is padded with silence. One constant gain per clip brings the three to the
same loudness (-16 LUFS, lower for all when a peak would pass -1 dBTP); no limiter is added.
Clips are 16-bit FLAC, then decoded and measured again: what is checked is what is played.

Two kinds of set: `versions` (one arm per planner) and `contrasts` (declared changes to one
transition, `contrasts.py`). An arm that can't be made stays in the set as unavailable, with its
reason. This is an exploratory protocol, separate from the arena's battles and votes (D13).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from rdj import contrasts, lab, mixsearch, planner, replay
from rdj.buses import Buses
from rdj.diagnostics import true_peak_db
from rdj.mixplan import IllegalPlan
from rdj.mixsearch import Candidate
from rdj.render import SR, _take
from rdj.store import atomic_write_json

SCHEMA = 1
TARGET_LUFS = -16.0
CEILING_DBTP = -1.0
LU_TOLERANCE = 0.5
CLEAN_BARS = 2  # of untouched music before the first and after the last change
MIN_CLEAN_S = 4.0
FADE_S = 0.8
PLANNERS = ("rule-2", "rule-3", "rule-4")  # what a pair asked for on the page is made with
SET_NAME = re.compile(r"^[a-z0-9][a-z0-9_-]{0,40}$")


@dataclass(frozen=True)
class Arm:
    label: str  # what it is: never sent to the browser before the review is submitted
    candidate: Candidate | None
    reason: str | None = None
    log: dict[str, Any] | None = None
    b: Buses | None = None  # its own next song, when the two versions go to different ones


def lufs(audio: np.ndarray) -> float:
    import pyloudnorm

    return float(pyloudnorm.Meter(SR).integrated_loudness(audio.T.astype(np.float64)))


# --------------------------------------------------------------------------- same span, same level


def spans(arms: list[Candidate], event: str, clean_s: float) -> tuple[float, float, float, float]:
    """(left, right, needed left, needed right) in seconds around the event, for all arms."""
    at = [_event(c, event) for c in arms]
    left = max(x - c.span[0] for x, c in zip(at, arms, strict=True))
    right = max(c.span[1] - x for x, c in zip(at, arms, strict=True))
    return left + clean_s, right + clean_s, left, right


def _event(c: Candidate, event: str) -> float:
    return c.event_s if event == "low" else c.reveal_s


def window(c: Candidate, a: np.ndarray, b: np.ndarray, at: float, left: float, right: float):
    """`left` seconds before and `right` after a moment of the preview, continuing into the two
    originals where the preview ends. None when a song has no music there."""
    n, ctx = c.preview.shape[1], int(round(mixsearch.CONTEXT_S * SR))
    i0 = int(round((at - left) * SR))
    i1 = i0 + int(round((left + right) * SR))
    parts = []
    if i0 < 0:
        src = c.a_until - ctx + i0
        if src < 0:
            return None
        parts.append(_take(a, src, -i0))
    parts.append(c.preview[:, max(i0, 0) : min(i1, n)])
    if i1 > n:
        src = c.b_from + ctx
        if src + i1 - n > b.shape[1]:
            return None
        parts.append(_take(b, src, i1 - n))
    return np.concatenate(parts, axis=1)


def level(clips: list[np.ndarray]) -> tuple[list[np.ndarray], list[dict[str, float]]]:
    """Fades and one constant gain each, so that all clips end at the same loudness."""
    k = int(FADE_S * SR)
    ramp = np.linspace(0.0, 1.0, k, dtype=np.float32)
    faded = []
    for x in clips:
        y = x.copy()
        y[:, :k] *= ramp
        y[:, -k:] *= ramp[::-1]
        faded.append(y)
    loud = [lufs(x) for x in faded]
    peak = [true_peak_db(x) for x in faded]
    room = [m + (CEILING_DBTP - 0.1 - p) for m, p in zip(loud, peak, strict=True)]
    target = min([TARGET_LUFS, *room])
    out, info = [], []
    for x, m, p in zip(faded, loud, peak, strict=True):
        out.append((x * 10 ** ((target - m) / 20)).astype(np.float32))
        info.append(
            {
                "source_lufs": round(m, 2),
                "source_true_peak_db": p,
                "gain_db": round(target - m, 2),
                "target_lufs": round(target, 2),
            }
        )
    return out, info


def write_clip(folder: Path, audio: np.ndarray) -> dict[str, Any]:
    """Store one clip under the hash of its bytes; measure it as decoded."""
    import soundfile

    folder.mkdir(parents=True, exist_ok=True)
    tmp = folder / ".writing.flac"
    soundfile.write(tmp, audio.T, SR, subtype="PCM_16", format="FLAC")
    sha = lab.sha256_file(tmp)
    path = folder / f"{sha[:24]}.flac"
    tmp.replace(path)
    back, sr = soundfile.read(path, dtype="float32", always_2d=True)
    if sr != SR or back.shape[0] != audio.shape[1]:
        raise RuntimeError("the stored clip doesn't decode to what was written")
    return {
        "file": path.name,
        "sha256": sha,
        "samples": int(back.shape[0]),
        "duration_ms": int(round(1000 * back.shape[0] / SR)),
        "lufs": round(lufs(back.T), 2),
        "true_peak_db": true_peak_db(back.T),
    }


# --------------------------------------------------------------------------- one comparison


def compare(
    a: Buses, b: Buses, arms: list[Arm], clips_dir: Path, mode: str, event: str, **about: Any
) -> dict[str, Any]:
    """The manifest entry of one comparison, with its clips written."""
    bar = 240.0 / min(d.view.bpm for d in (a, b, *(x.b for x in arms if x.b is not None)))
    clean = max(CLEAN_BARS * bar, MIN_CLEAN_S)
    ready = [x for x in arms if x.candidate is not None]
    cut: dict[str, np.ndarray] = {}
    left = right = need_l = need_r = 0.0
    while ready:
        left, right, need_l, need_r = spans([x.candidate for x in ready], event, clean)
        cut = {
            x.label: window(
                x.candidate, a.full, (x.b or b).full, _event(x.candidate, event), left, right
            )
            for x in ready
        }
        short = [x for x in ready if cut[x.label] is None]
        if not short:
            break
        # drop the arm that asks for the most, and cut the others again
        worst = max(short, key=lambda x: (x.candidate.span[1] - x.candidate.span[0], x.label))
        arms = [
            Arm(x.label, None, "a song has too little music around this version", x.log, x.b)
            if x is worst
            else x
            for x in arms
        ]
        ready = [x for x in arms if x.candidate is not None]
    made: dict[str, dict[str, Any]] = {}
    if ready:
        levelled, info = level([cut[x.label] for x in ready])
        for x, y, i in zip(ready, levelled, info, strict=True):
            made[x.label] = write_clip(clips_dir, y) | i
    out_arms = []
    seen: dict[str, str] = {}
    for x in arms:
        row: dict[str, Any] = {"label": x.label, "available": x.label in made, "reason": x.reason}
        if x.candidate is not None:
            c = x.candidate
            row |= {
                "plan_id": c.plan.plan_id,
                "plan": c.plan.to_dict(),
                "diagnostics": c.diagnostics,
                "critic": c.critic,
                "render": c.render_info,
                "event_source_s": _source_times(c, event),
                "clip": made[x.label],
                # two versions can come to the same sound; then there is nothing to prefer
                "same_as": seen.get(made[x.label]["sha256"]),
            }
            seen.setdefault(made[x.label]["sha256"], x.label)
        if x.b is not None:
            row |= {"b": x.b.track_id, "b_label": x.b.view.label}
        row["search"] = x.log
        out_arms.append(row)
    loud = [m["lufs"] for m in made.values()]
    checks = {
        "loudness_spread_lu": round(max(loud) - min(loud), 2) if loud else None,
        "max_true_peak_db": max((m["true_peak_db"] for m in made.values()), default=None),
        "same_length": len({m["samples"] for m in made.values()}) <= 1,
    }
    checks["ok"] = bool(loud) and (
        checks["loudness_spread_lu"] <= LU_TOLERANCE
        and checks["max_true_peak_db"] <= CEILING_DBTP
        and checks["same_length"]
    )
    n = len(ready)
    status = "ready" if n == len(arms) and checks["ok"] else "partial" if n >= 2 else "unavailable"
    entry = {
        "mode": mode,
        **about,
        "a": a.track_id,
        "b": b.track_id,
        "a_label": a.view.label,
        "b_label": b.view.label,
        "status": status,
        "event": event,
        "event_ms": int(round(1000 * left)),
        "duration_ms": int(round(1000 * (left + right))),
        "required_ms": [int(1000 * (left - need_l)), int(np.ceil(1000 * (left + need_r + bar)))],
        "checks": checks,
        "arms": out_arms,
    }
    core = {"mode": mode, "a": a.track_id, "b": b.track_id, "name": about.get("name")}
    core["clips"] = [x.get("clip", {}).get("sha256") for x in out_arms]
    return {"comparison_id": lab.digest(core)[:16], **entry}


def _source_times(c: Candidate, event: str) -> dict[str, float]:
    p = c.plan
    a0 = p.reveal_a.time_s if hasattr(p, "reveal_a") else p.exit.time_s
    return {"a_s": round(a0 + (_event(c, event) - c.reveal_s), 3)}


# --------------------------------------------------------------------------- arms


def version_arm(version: str, a: Buses, b: Buses, tracker=None, direction: str = "hold") -> Arm:
    """A planner's own best transition for the pair."""
    if version in mixsearch.POLICIES:
        got = mixsearch.choose(a, b, direction, tracker=tracker, version=version)
        return Arm(version, got.best, got.reason, got.log)
    plans = planner.plan_pair(a.view, b.view, direction, version=version)
    if not plans:
        return Arm(version, None, "no transition for this pair")
    return Arm(version, mixsearch.measure_plan(plans[0], a, b, tracker))


def contrast_arm(recipe: dict[str, Any], a: Buses, b: Buses, archived, tracker=None) -> Arm:
    try:
        p = contrasts.build(recipe, a, b, archived)
        return Arm(recipe["label"], mixsearch.measure_plan(p, a, b, tracker))
    except (contrasts.BadRecipe, IllegalPlan) as e:
        return Arm(recipe["label"], None, str(e))


# --------------------------------------------------------------------------- sets


def set_path(lab_root: Path, name: str) -> Path:
    if not SET_NAME.match(name):
        raise ValueError(f"a set name is lower-case letters, digits, - and _: {name!r}")
    return Path(lab_root) / "review" / "sets" / f"{name}.json"


def clips_dir(lab_root: Path) -> Path:
    return Path(lab_root) / "review" / "clips"


def load_set(lab_root: Path, name: str) -> dict[str, Any] | None:
    path = set_path(lab_root, name)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def list_sets(lab_root: Path) -> list[str]:
    folder = Path(lab_root) / "review" / "sets"
    return sorted(p.stem for p in folder.glob("*.json")) if folder.is_dir() else []


def add(lab_root: Path, name: str, comparisons: list[dict[str, Any]], **about: Any) -> Path:
    """Put comparisons into a set (created if new). Entries are never changed: a comparison made
    again with other sound has another ID and is added next to the old one."""
    old = load_set(lab_root, name) or {
        "schema": SCHEMA,
        "set": name,
        "created": lab.now(),
        "source": lab.source_state(),
        "comparisons": [],
    }
    have = {c["comparison_id"] for c in old["comparisons"]}
    new = [c for c in comparisons if c["comparison_id"] not in have]
    out = {**old, **about, "updated": lab.now(), "comparisons": [*old["comparisons"], *new]}
    path = set_path(lab_root, name)
    atomic_write_json(path, out)
    return path


def archived_plans(lab_root: Path, date: str) -> dict[str, Any]:
    """{file number: plan} of a listening set in the snapshot."""
    folder = Path(lab_root) / "library" / "_listening" / date
    out = {}
    for path in sorted(folder.glob("[0-9][0-9]-*.json")):
        d = json.loads(path.read_text(encoding="utf-8"))
        if "plan" in d:
            out[path.name[:2]] = replay.plan_from_dict(d["plan"])
    return out


def verify(lab_root: Path, name: str) -> list[str]:
    """Every problem found in a stored set: missing or changed clips, levels, lengths."""
    data = load_set(lab_root, name)
    if data is None:
        return [f"no set {name!r}"]
    bad = []
    for c in data["comparisons"]:
        who = f"{c['comparison_id']} ({c['name']})"
        made = [x for x in c["arms"] if x["available"]]
        for x in made:
            path = clips_dir(lab_root) / x["clip"]["file"]
            if not path.is_file() or lab.sha256_file(path) != x["clip"]["sha256"]:
                bad.append(f"{who}: a clip is missing or changed")
        if made and not c["checks"]["ok"]:
            bad.append(f"{who}: levels or lengths are out of tolerance: {c['checks']}")
        if len(c["arms"]) != 3:
            bad.append(f"{who}: {len(c['arms'])} versions instead of 3")
    return bad
