"""Small models of what listeners prefer and what they would keep (ENG-015). numpy only.

`preference` and `favorites` are pairwise logistic models: P(left preferred) =
sigmoid(w · (f(left) − f(right)) + side_bias + first_play_effect). The last two terms take up a
lean towards a place on the screen or towards what was played first; they are dropped whenever
the model is used, so swapping the two versions gives exactly the opposite answer. `acceptance`
is an ordinary logistic model of ✓ against ✗ for one version.

Scaling, the L2 strength and the baselines are fitted inside each training fold, and folds keep
whole groups of songs together. With too little evidence there is no model, only a report that
says what is missing.

Everything here is a **shadow**: a saved model gives advice next to the planner's choice. Nothing
in the engine plays because of it (D13, Q8).
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from rdj import diagnostics, evidence, lab
from rdj.evidence import FEATURES, Dataset, Row
from rdj.store import atomic_write_json, read_json

KIND = "rdj-shadow-model"
SCHEMA = 1
PAIRWISE = ("preference", "favorites")
TARGETS = (*PAIRWISE, "acceptance")
L2 = (0.3, 1.0, 3.0, 10.0, 30.0, 100.0)
NUISANCE_L2 = 1.0  # side bias and first play: kept small, not free
FOLDS = 5
ENSEMBLE = 25  # group bootstraps, for how sure the model is
SURE = 0.10  # closer to 50:50 than this, the model has no advice
# The least that can be split, fitted and checked at all. Not a claim that this much is enough.
NEED = {
    "preference": {"choices": 24, "decisive": 16, "groups": 8},
    "favorites": {"choices": 24, "decisive": 16, "groups": 8},
    "acceptance": {"good": 12, "bad": 12, "groups": 8},
}


class IncompatibleModel(ValueError):
    pass


def _sigmoid(z: Any) -> Any:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -35, 35)))


def _newton(x: np.ndarray, y: np.ndarray, w: np.ndarray, ridge: np.ndarray) -> np.ndarray:
    """Weighted logistic regression with a ridge per coefficient."""
    beta = np.zeros(x.shape[1])
    for _ in range(100):
        p = _sigmoid(x @ beta)
        grad = x.T @ (w * (y - p)) - ridge * beta
        hess = (x.T * (w * p * (1 - p))) @ x + np.diag(ridge)
        step = np.linalg.solve(hess, grad)
        size = np.max(np.abs(step), initial=0.0)
        beta += step * min(1.0, 4.0 / max(size, 1e-12))
        if size < 1e-9:
            break
    return beta


def _loss(p: np.ndarray, y: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


@dataclass(frozen=True)
class Fit:
    target: str
    weights: np.ndarray  # on scaled features
    center: np.ndarray
    scale: np.ndarray  # inf where a feature never varied
    nuisance: np.ndarray  # pairwise: side bias, first play; acceptance: intercept
    l2: float

    def z(self, x: np.ndarray) -> np.ndarray:
        return ((x - self.center) / self.scale) @ self.weights

    def predict(self, x: np.ndarray) -> np.ndarray:
        """Without presentation effects. For a pair, x is left minus right."""
        shift = self.nuisance[0] if self.target == "acceptance" else 0.0
        return _sigmoid(self.z(x) + shift)


def _xyw(rows: list[Row]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    x = np.array([r.x for r in rows], dtype=float).reshape(len(rows), len(FEATURES))
    return x, np.array([r.y for r in rows]), np.array([r.weight for r in rows])


def _fit(target: str, rows: list[Row], l2: float, counts: np.ndarray | None = None) -> Fit:
    x, y, w = _xyw(rows)
    if counts is not None:
        w = w * counts
    total = max(w.sum(), 1e-9)
    if target == "acceptance":
        center = (w @ x) / total
        extra = np.ones((len(rows), 1))
        ridge = np.array([1e-3])
    else:  # differences: centering would break "swap the sides, get the opposite"
        center = np.zeros(x.shape[1])
        extra = np.array([[1.0, r.first] for r in rows])
        ridge = np.array([NUISANCE_L2] * 2)
    spread = np.sqrt((w @ (x - center) ** 2) / total)
    scale = np.where(spread > 1e-6, spread, np.inf)
    full = np.hstack([(x - center) / scale, extra])
    beta = _newton(full, y, w, np.concatenate([np.full(x.shape[1], l2), ridge]))
    k = x.shape[1]
    return Fit(target, beta[:k], center, scale, beta[k:], l2)


def _group_mean(v: np.ndarray, rows: list[Row], on: np.ndarray | None = None) -> float:
    """Every group of songs counts the same, however many answers it has."""
    by: dict[str, list[tuple[float, float]]] = {}
    for i, r in enumerate(rows):
        if on is None or on[i]:
            by.setdefault(r.group, []).append((float(v[i]), r.weight))
    if not by:
        return float("nan")
    each = [np.average([v for v, _ in g], weights=[w for _, w in g]) for g in by.values()]
    return float(np.mean(each))


def _choose_l2(target: str, rows: list[Row]) -> float:
    parts = evidence.folds(rows, FOLDS)
    if len(parts) < 2:
        return L2[-1]
    y = _xyw(rows)[1]
    best, best_loss = L2[-1], math.inf
    for l2 in reversed(L2):  # on a tie, the stronger one
        p = np.zeros(len(rows))
        for test in parts:
            hold = set(test)
            f = _fit(target, [r for i, r in enumerate(rows) if i not in hold], l2)
            p[test] = f.predict(_xyw([rows[i] for i in test])[0])
        loss = _group_mean(_loss(p, y), rows)
        if loss < best_loss - 1e-9:
            best, best_loss = l2, loss
    return best


def fit(data: Dataset) -> Fit:
    return _fit(data.target, data.rows, _choose_l2(data.target, data.rows))


# --------------------------------------------------------------------------- enough evidence?


def counts(data: Dataset) -> dict[str, Any]:
    rows = data.rows
    base: dict[str, Any] = {
        "answers_seen": data.seen,
        "rows": len(rows),
        "groups": len({r.group for r in rows}),
        "listeners": len({r.listener for r in rows}),
        "by_listener": dict(sorted(Counter(r.listener for r in rows).items())),
        "excluded": data.excluded,
        "features_that_vary": [],
    }
    if data.target == "acceptance":
        base |= {"good": sum(r.y == 1 for r in rows), "bad": sum(r.y == 0 for r in rows)}
    else:
        base |= {
            "choices": round(sum(r.weight for r in rows), 2),
            "decisive": round(sum(r.weight for r in rows if r.y != 0.5), 2),
            "left": sum(r.y == 1 for r in rows),
            "right": sum(r.y == 0 for r in rows),
            "ties": sum(r.y == 0.5 for r in rows),
            "both_bad": data.both_bad,
        }
    if rows:
        x = _xyw(rows)[0]
        vary = np.ptp(x, axis=0) > 1e-6 if data.target == "acceptance" else np.any(x != 0, axis=0)
        base["features_that_vary"] = [f for f, v in zip(FEATURES, vary, strict=True) if v]
    return base


def missing(data: Dataset) -> list[str]:
    """Why this can't be fitted, in words; empty when it can."""
    c = counts(data)
    why = [
        f"{need} {k} needed, {c[k]:g} there" for k, need in NEED[data.target].items() if c[k] < need
    ]
    if not c["features_that_vary"]:
        why.append("no measured difference varies, so there is nothing to learn from")
    if data.target != "acceptance" and data.rows and not (c["left"] and c["right"]):
        why.append("every decisive answer was for the same side")
    return why


ASK = {
    "pulse_faults": "steady beats against a missed or doubled beat",
    "cut_lines": "a finished vocal line against a cut one",
    "voices_compete": "one voice at a time against two together",
    "low_faults": "an early against a late bass handover",
    "bass_gap": "bass carried through against a gap in the bass",
    "harmony": "the same moment with and without overlapping chords",
    "length": "a short against a long preparation, same moment",
    "overlap": "a cut against a blend at the same moment",
    "effect": "an echo-out against a plain cut",
}


def next_contrasts(data: Dataset) -> list[str]:
    """What to ask next: the features that the evidence says least about."""
    x = np.abs(_xyw(data.rows)[0])
    seen = (x > 1e-6).sum(axis=0)
    order = sorted(range(len(FEATURES)), key=lambda i: (seen[i], i))
    return [f"{ASK[FEATURES[i]]} ({seen[i]} so far)" for i in order if FEATURES[i] in ASK][:4]


# --------------------------------------------------------------------------- held-out evaluation


def _few_faults(rows: list[Row]) -> np.ndarray:
    cols = [i for i, f in enumerate(FEATURES) if f in evidence.FAULTS]
    return -_xyw(rows)[0][:, cols].sum(axis=1)


def _move_sides(rows: list[Row], moves: list[str]) -> np.ndarray:
    z = [[float(r.move[0] == m) - float(r.move[1] == m) for m in moves] for r in rows]
    return np.array(z, dtype=float).reshape(len(rows), len(moves))


def _baselines(target: str, train: list[Row], test: list[Row]) -> dict[str, np.ndarray]:
    n = len(test)
    _, y, w = _xyw(train)
    if target == "acceptance":
        share = (float(w @ y) + 1) / (w.sum() + 2)
        tr = _few_faults(train)
        z = np.column_stack([tr - tr.mean(), np.ones(len(train))])
        b = _newton(z, y, w, np.array([1.0, 1e-3]))
        return {
            "same_for_all": np.full(n, share),
            "fewest_faults": _sigmoid((_few_faults(test) - tr.mean()) * b[0] + b[1]),
        }
    score = np.full(n, 0.5)
    scored = [r for r in train if r.rule is not None]
    if scored:
        s = np.array([[r.rule] for r in scored])
        size = max(float(np.sqrt(np.mean(s**2))), 1e-9)
        b = _newton(s / size, _xyw(scored)[1], _xyw(scored)[2], np.array([1.0]))
        score = np.array(
            [0.5 if r.rule is None else float(_sigmoid(b[0] * r.rule / size)) for r in test]
        )
    moves = sorted({m for r in train for m in r.move})
    b = _newton(_move_sides(train, moves), y, w, np.ones(len(moves)))
    return {
        "coin": np.full(n, 0.5),
        "planner_score": score,
        "move_only": _sigmoid(_move_sides(test, moves) @ b),
    }


def _calibration(p: np.ndarray, y: np.ndarray) -> list[dict[str, float]]:
    out = []
    for lo in (0.0, 0.2, 0.4, 0.6, 0.8):
        on = (p >= lo) & ((p < lo + 0.2) | (lo == 0.8))
        if on.any():
            said, was = round(float(p[on].mean()), 3), round(float(y[on].mean()), 3)
            out.append({"from": lo, "n": int(on.sum()), "said": said, "was": was})
    return out


def _scores(q: np.ndarray, y: np.ndarray, rows: list[Row]) -> dict[str, float]:
    decided = y != 0.5
    right = np.where(q == 0.5, 0.5, (q > 0.5) == (y > 0.5)).astype(float)
    return {
        "log_loss": round(_group_mean(_loss(q, y), rows), 4),
        "brier": round(_group_mean((q - y) ** 2, rows), 4),
        "decisive_accuracy": round(_group_mean(right, rows, decided), 4),
        "log_loss_decisive_only": round(_group_mean(_loss(q, y), rows, decided), 4),
    }


def evaluate(data: Dataset, seed: int = 0, n_boot: int = 1000) -> dict[str, Any]:
    """Grouped cross-validation, with everything fitted again inside each fold."""
    rows = data.rows
    _, y, w = _xyw(rows)
    parts = evidence.folds(rows, FOLDS)
    p = np.full(len(rows), np.nan)
    base: dict[str, np.ndarray] = {}
    for test in parts:
        hold = set(test)
        train = [r for i, r in enumerate(rows) if i not in hold]
        held = [rows[i] for i in test]
        p[test] = _fit(data.target, train, _choose_l2(data.target, train)).predict(_xyw(held)[0])
        for k, v in _baselines(data.target, train, held).items():
            base.setdefault(k, np.full(len(rows), np.nan))[test] = v

    # Is the gain over each baseline more than the luck of which songs were asked about?
    rng = np.random.default_rng(seed)
    names = sorted({r.group for r in rows})
    of = {g: np.array([i for i, r in enumerate(rows) if r.group == g]) for g in names}
    gains = {}
    for k, q in base.items():
        d = _loss(q, y) - _loss(p, y)
        per = np.array([np.average(d[of[g]], weights=w[of[g]]) for g in names])
        boot = per[rng.integers(0, len(per), (n_boot, len(per)))].mean(axis=1)
        lo, hi = np.percentile(boot, [2.5, 97.5])
        values = {"gain": per.mean(), "lo": lo, "hi": hi}
        gains[k] = {name: round(float(v), 4) for name, v in values.items()}
    sure = np.abs(p - 0.5) >= SURE
    per_listener = {}
    for who in sorted({r.listener for r in rows}):
        on = np.array([r.listener == who for r in rows]) & (y != 0.5)
        agrees = round(float(((p > 0.5) == (y > 0.5))[on].mean()), 3) if on.any() else None
        per_listener[who] = {"decisive": int(on.sum()), "agrees": agrees}
    return {
        "folds": len(parts),
        "groups": len(names),
        "model": _scores(p, y, rows),
        "baselines": {k: _scores(v, y, rows) for k, v in base.items()},
        "gain_in_log_loss": gains,
        "calibration": _calibration(p, y),
        "coverage": round(float(sure.mean()), 3),
        "abstained": int((~sure).sum()),
        "per_listener": per_listener,
        "beats_every_baseline": all(g["lo"] > 0 for g in gains.values()),
    }


# --------------------------------------------------------------------------- saved models


def _part(f: Fit) -> dict[str, Any]:
    return {
        "weights": f.weights.tolist(),
        "center": f.center.tolist(),
        "scale": [None if math.isinf(s) else float(s) for s in f.scale],
        "nuisance": f.nuisance.tolist(),
    }


def _ensemble(data: Dataset, l2: float, seed: int) -> list[Fit]:
    """The same fit on groups drawn with replacement: where these differ, the model is unsure."""
    rng = np.random.default_rng(seed)
    names = sorted({r.group for r in data.rows})
    out = []
    for _ in range(ENSEMBLE):
        n = Counter(names[i] for i in rng.integers(0, len(names), len(names)))
        out.append(_fit(data.target, data.rows, l2, np.array([n[r.group] for r in data.rows])))
    return out


def _id(model: dict[str, Any]) -> str:
    return lab.digest({k: v for k, v in model.items() if k not in ("created", "model_id")})[:16]


def train(
    data: Dataset, seed: int = 0, about: dict[str, Any] | None = None
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """The report of a training run, and the model if there was enough to make one."""
    report: dict[str, Any] = {
        "target": data.target,
        "extraction": evidence.EXTRACTION,
        "dataset": data.digest,
        "counts": counts(data),
        "seed": seed,
        **(about or {}),
    }
    why = missing(data)
    if why:
        asks = next_contrasts(data)
        return {"status": "insufficient_data", **report, "missing": why, "ask_next": asks}, None
    f = fit(data)
    held_out = evaluate(data, seed)
    model = {
        "kind": KIND,
        "schema": SCHEMA,
        "shadow": True,
        "target": data.target,
        "extraction": evidence.EXTRACTION,
        "diagnostics": diagnostics.VERSION,
        "features": list(FEATURES),
        **_part(f),
        "l2": f.l2,
        "ensemble": [_part(e) for e in _ensemble(data, f.l2, seed)],
        "dataset": data.digest,
        "rows": sorted(r.id for r in data.rows),
        "counts": report["counts"],
        "held_out": held_out,
        "seed": seed,
        "dependencies": lab.dependency_versions(),
        "created": lab.now(),
        **(about or {}),
    }
    model["model_id"] = _id(model)
    order = np.argsort(-np.abs(f.weights), kind="stable")
    learned = {FEATURES[i]: round(float(f.weights[i]), 3) for i in order if f.weights[i]}
    report |= {"model_id": model["model_id"], "held_out": held_out, "weights": learned}
    return {"status": "trained_shadow", **report}, model


def save(folder: Path, model: dict[str, Any]) -> Path:
    path = Path(folder) / f"{model['target']}-{model['model_id']}.json"
    atomic_write_json(path, model)
    return path


def load(path: Path) -> dict[str, Any]:
    """A saved model, or `IncompatibleModel` if today's code would read it differently."""
    m = read_json(Path(path))
    if not m or m.get("kind") != KIND or m.get("schema") != SCHEMA:
        raise IncompatibleModel(f"{path} isn't a model of this version")
    today = {
        "extraction": evidence.EXTRACTION,
        "diagnostics": diagnostics.VERSION,
        "features": list(FEATURES),
    }
    for k, v in today.items():
        if m.get(k) != v:
            raise IncompatibleModel(f"{path} was trained with other {k}: fit it again")
    if m.get("target") not in TARGETS or m.get("shadow") is not True:
        raise IncompatibleModel(f"{path} isn't a shadow model")
    if m.get("model_id") != _id(m):
        raise IncompatibleModel(f"{path} was changed after it was trained")
    return m


def newest(folder: Path, target: str) -> dict[str, Any] | None:
    """The latest compatible model for a target, or None."""
    found = []
    for path in Path(folder).glob(f"{target}-*.json"):
        try:
            found.append(load(path))
        except IncompatibleModel:
            continue
    return max(found, key=lambda m: (m["created"], m["model_id"]), default=None)


def _unpack(model: dict[str, Any], part: dict[str, Any]) -> Fit:
    scale = np.array([np.inf if s is None else s for s in part["scale"]], dtype=float)
    arrays = [np.array(part[k], dtype=float) for k in ("weights", "center", "nuisance")]
    return Fit(model["target"], arrays[0], arrays[1], scale, arrays[2], model["l2"])


def utility(model: dict[str, Any], x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Worth of each version (rows of features), by the model and by each of its bootstraps."""
    boots = [_unpack(model, e).z(x) for e in model["ensemble"]]
    return _unpack(model, model).z(x), np.array(boots)


def on_fresh(model: dict[str, Any], data: Dataset) -> dict[str, Any] | None:
    """A saved model, as it is, on answers that it wasn't trained on. None without any."""
    known = set(model["rows"])
    rows = [r for r in data.rows if r.id not in known]
    if not rows:
        return None
    x, y, _ = _xyw(rows)
    coin = np.full(len(rows), 0.5)
    scores = {"model": _scores(_unpack(model, model).predict(x), y, rows)}
    return {"rows": len(rows), **scores, "coin": _scores(coin, y, rows)}


def advise(
    measured: list[dict[str, Any]], chosen: int, preference: dict | None, acceptance: dict | None
) -> dict[str, Any]:
    """What the shadow models would say about one pair's versions. Never a command: the caller
    keeps `chosen`, and records this next to it."""
    fs = [evidence.features(m) for m in measured]
    known = [i for i, f in enumerate(fs) if f is not None]
    if preference is None:
        return {"advice": "none", "why": "no model"}
    if chosen not in known or len(known) < 2:
        return {"advice": "none", "why": "not measured"}
    x = np.array([[fs[i][k] for k in FEATURES] for i in known])
    if acceptance is not None:
        keep = _unpack(acceptance, acceptance).predict(x)
        if np.all(keep < 0.5):
            shares = [round(float(k), 3) for k in keep]
            return {"advice": "refuse", "why": "no version is likely to be kept", "keep": shares}
    u, boot = utility(preference, x)
    here = known.index(chosen)
    best = here if u[here] >= u.max() - 1e-12 else int(np.argmax(u))
    if best == here:
        return {"advice": "same", "order": [known[i] for i in np.argsort(-u, kind="stable")]}
    p = float(_sigmoid(u[best] - u[here]))
    agree = float(np.mean(boot[:, best] > boot[:, here]))
    said = {"p": round(p, 3), "agree": round(agree, 3)}
    if p - 0.5 < SURE or agree < 0.9:
        return {"advice": "unsure", **said}
    return {"advice": "other", "version": known[best], **said}
