"""Invented measurements and listeners, shared by the learning tests."""

import numpy as np

from rdj import diagnostics
from rdj.evidence import FEATURES, Dataset, Row


def measured(faults=None, move="cut", segment=4.0, score=0.5, version="rule-3"):
    return {
        "available": True,
        "plan": {"plan_id": "p", "planner_version": version, "move": move, "score": score},
        "diagnostics": {
            "version": diagnostics.VERSION,
            "faults": faults or {},
            "unverified": [],
            "lead": {"compete_s": 0.0},
            "low": {"hole_beats": 0},
            "pulse": {"offset_ms": 0.0},
        },
        "render": {"segment_s": segment},
    }


def world(n=160, seed=0, bias=0.0, strength=-2.0, groups=40, tie=0.1):
    """Answers of an invented listener who minds cut lines, with a lean to the left."""
    rng = np.random.default_rng(seed)
    k = FEATURES.index("cut_lines")
    rows = []
    for i in range(n):
        x = rng.normal(0, 1, len(FEATURES))
        first = float(rng.choice([1.0, -1.0]))
        p = 1 / (1 + np.exp(-(strength * x[k] + bias)))
        y = 0.5 if rng.random() < tie else float(rng.random() < p)
        rows.append(Row(f"r{i}", tuple(x), y, f"g{i % groups}", "r-1", first=first))
    return Dataset("preference", rows, {}, n)
