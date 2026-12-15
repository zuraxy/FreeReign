"""Arena leaderboard and gate (ENG-027, D13, the D4 amendment). Pure numpy; reads vote records.

Bradley-Terry, as Chatbot Arena fits it (notes/research/2026-12-14-arena-and-scrandle.md):
each battle is a row with +1 for the left item and -1 for the right, the outcome is 1 if the left
won, and a logistic regression gives each item a strength. Strengths are shown on the Elo scale
(x 400 / ln 10) around 1000, so a 100-point gap means the higher item wins about 64% of battles.

- Ties count as half a win for each side. "Both bad" is a tie between the two plans (Arena does
  the same); the reward model (ENG-015) treats it separately, as two hard negatives.
- 95% intervals come from the bootstrap (resample battles, refit), and Rank (UB) is 1 plus the
  number of items whose lower bound is above this item's upper bound.
- An "item" is what the board compares: a move (`move`), a planner version (`planner`), or a
  single plan (`plan`).

The gate: a new planner ships only if its head-to-head win rate against the baseline is above
50% with a 95% interval (normal approximation) that excludes 50%. The reel half of the gate
(ENG-009) is checked separately.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

SCALE = 400.0 / math.log(10.0)
BASE = 1000.0
RIDGE = 1e-4  # keeps strengths finite when one item has won every battle
FLIP = {"left": "right", "right": "left"}
OUTCOME_Y = {"left": 1.0, "right": 0.0, "tie": 0.5, "both_bad": 0.5}
KEYS = {"move": "move", "planner": "planner_version", "plan": "plan_id"}


@dataclass(frozen=True)
class Duel:
    left: str
    right: str
    y: float  # 1 left won, 0 right won, 0.5 tie


@dataclass(frozen=True)
class Row:
    item: str
    score: float
    lo: float
    hi: float
    battles: int
    wins: float  # ties count half
    rank_ub: int


@dataclass(frozen=True)
class Gate:
    new: str
    baseline: str
    wins: int
    losses: int
    ties: int  # including "both bad"
    n: int
    rate: float
    lo: float
    hi: float
    passes: bool


def tempo_bucket(gap_pct: float) -> str:
    g = abs(gap_pct)
    return "< 3%" if g < 3 else "3-8%" if g <= 8 else "> 8%"


def _matches(vote: dict[str, Any], where: dict[str, Any] | None) -> bool:
    ctx = vote.get("context", {})
    for key, want in (where or {}).items():
        have = tempo_bucket(ctx.get("bpm_gap_pct", 0.0)) if key == "tempo" else ctx.get(key)
        if have != want:
            return False
    return True


def duels(
    votes: list[dict[str, Any]],
    by: str = "move",
    exclude_ties: bool = False,
    where: dict[str, Any] | None = None,
) -> list[Duel]:
    key = KEYS[by]
    out = []
    for v in votes:
        if not _matches(v, where):
            continue
        y = OUTCOME_Y[v["outcome"]]
        if exclude_ties and y == 0.5:
            continue
        left, right = str(v["left"][key]), str(v["right"][key])
        if left != right:  # the same item on both sides says nothing about it
            out.append(Duel(left, right, y))
    return out


def _fit(items: list[str], ds: list[Duel], weights: np.ndarray | None = None) -> np.ndarray:
    """Strengths (natural-log scale, mean 0) by Newton's method on the ridge-penalized
    log-likelihood. Converges in a handful of steps."""
    k = len(items)
    beta = np.zeros(k)
    if not ds or k < 2:
        return beta
    index = {item: i for i, item in enumerate(items)}
    li = np.array([index[d.left] for d in ds])
    ri = np.array([index[d.right] for d in ds])
    y = np.array([d.y for d in ds])
    w = np.ones(len(ds)) if weights is None else weights
    for _ in range(50):
        p = 1.0 / (1.0 + np.exp(-(beta[li] - beta[ri])))
        r = w * (y - p)
        grad = np.bincount(li, r, k) - np.bincount(ri, r, k) - RIDGE * beta
        s = w * p * (1 - p)
        hess = np.diag(np.bincount(li, s, k) + np.bincount(ri, s, k) + RIDGE)
        np.add.at(hess, (li, ri), -s)
        np.add.at(hess, (ri, li), -s)
        step = np.linalg.solve(hess, grad)
        beta += step
        if np.max(np.abs(step)) < 1e-9:
            break
    return beta - beta.mean()


def _items(ds: list[Duel]) -> list[str]:
    return sorted({d.left for d in ds} | {d.right for d in ds})


def fit(ds: list[Duel]) -> dict[str, float]:
    items = _items(ds)
    beta = _fit(items, ds)
    return {item: BASE + SCALE * float(b) for item, b in zip(items, beta, strict=True)}


def board(
    votes: list[dict[str, Any]],
    by: str = "move",
    exclude_ties: bool = False,
    where: dict[str, Any] | None = None,
    n_boot: int = 1000,
    seed: int = 0,
    min_battles: int = 0,
) -> list[Row]:
    ds = duels(votes, by, exclude_ties, where)
    items = _items(ds)
    if not items:
        return []
    point = _fit(items, ds)
    rng = np.random.default_rng(seed)
    boots = np.empty((n_boot, len(items)))
    for i in range(n_boot):
        counts = np.bincount(rng.integers(0, len(ds), len(ds)), minlength=len(ds))
        boots[i] = _fit(items, ds, counts.astype(float))
    lo, hi = np.percentile(boots, [2.5, 97.5], axis=0) if n_boot else (point, point)
    battles = {item: 0 for item in items}
    wins = {item: 0.0 for item in items}
    for d in ds:
        battles[d.left] += 1
        battles[d.right] += 1
        wins[d.left] += d.y
        wins[d.right] += 1 - d.y
    rows = [
        Row(
            item,
            round(BASE + SCALE * float(point[i]), 1),
            round(BASE + SCALE * float(lo[i]), 1),
            round(BASE + SCALE * float(hi[i]), 1),
            battles[item],
            wins[item],
            0,
        )
        for i, item in enumerate(items)
        if battles[item] >= min_battles
    ]
    ranked = [
        Row(**{**r.__dict__, "rank_ub": 1 + sum(o.lo > r.hi for o in rows if o is not r)})
        for r in rows
    ]
    return sorted(ranked, key=lambda r: (-r.score, r.item))


def gate(
    votes: list[dict[str, Any]], new: str, baseline: str, by: str = "planner", z: float = 1.96
) -> Gate:
    key = KEYS[by]
    wins = losses = ties = 0
    for v in votes:
        sides = (str(v["left"][key]), str(v["right"][key]))
        if set(sides) != {new, baseline}:
            continue
        y = OUTCOME_Y[v["outcome"]]
        if y == 0.5:
            ties += 1
        elif (y == 1.0) == (sides[0] == new):
            wins += 1
        else:
            losses += 1
    n = wins + losses + ties
    if n == 0:
        return Gate(new, baseline, 0, 0, 0, 0, 0.0, 0.0, 0.0, False)
    rate = (wins + ties / 2) / n
    half = z * math.sqrt(rate * (1 - rate) / n)
    lo, hi = rate - half, rate + half
    return Gate(new, baseline, wins, losses, ties, n, rate, lo, hi, lo > 0.5)
