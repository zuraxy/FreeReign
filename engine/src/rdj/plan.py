"""The transition plan (ENG-005, D6): what the planner outputs and the renderer executes.

Models output plans, never audio (D3). A plan names one move between song A and song B, where it
leaves A and enters B (always at analyzed downbeats: the planner never invents timestamps, D4),
and the primitives the renderer runs (D6). It also keeps what it was built from (the D10 stamps
of every analysis it read) and why it scored as it did, because arena votes are stored against
plans and must stay usable after the planner changes (D13, ENG-026).

**Timeline.** Primitive times are in beats relative to the transition point: beat 0 is A's exit
downbeat, negative beats come before it. A's beats are A's tempo; once B starts, B's tempo.

**Primitives, schema 1** (ENG-006 implements them):
- `stop` (deck A): A's dry signal ends at `start_beat`.
- `start` (deck B): B starts playing from `params.from_s` (its entry downbeat) at `start_beat`.
- `echo` (deck A): a tempo-synced delay on A from `start_beat`; the dry signal stops at the
  `stop`, the echo tail runs until `end_beat`. Params: `delay_beats`, `feedback`, `wet`.
- `filter` (deck A): a filter sweep over [`start_beat`, `end_beat`]. Params: `type` (`hpf`),
  `from_hz`, `to_hz`.
Loudness matching and de-click fades are the renderer's job, not the plan's.

`plan_id` hashes what the renderer would play (version, songs, move, points, primitives), so two
plans with the same id sound the same.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from typing import Any

SCHEMA = 1


@dataclass(frozen=True)
class CutPoint:
    bar: int  # counted from the track's first downbeat (as in `structure`)
    time_s: float  # that bar's downbeat in the track's own audio
    kind: str  # start | section | phrase


@dataclass(frozen=True)
class Primitive:
    deck: str  # A | B
    kind: str  # stop | start | echo | filter
    start_beat: float
    end_beat: float | None = None
    params: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Plan:
    planner_version: str
    a: str
    b: str
    move: str
    exit: CutPoint
    entry: CutPoint
    primitives: tuple[Primitive, ...]
    features: dict[str, Any]  # raw measurements (BPM gap %, Camelot distance, dB, flags)
    components: dict[str, float]  # each scoring term in 0..1, before weights
    score: float
    why: str
    inputs: dict[str, dict[str, Any]]  # {"a": {analyzer: stamp}, "b": {...}}
    labels: dict[str, dict[str, Any]]  # {"a": {"scene": ..., "mixed_language": ...}, "b": ...}
    schema: int = SCHEMA

    @property
    def plan_id(self) -> str:
        core = {
            "schema": self.schema,
            "planner_version": self.planner_version,
            "a": self.a,
            "b": self.b,
            "move": self.move,
            "exit": asdict(self.exit),
            "entry": asdict(self.entry),
            "primitives": [asdict(p) for p in self.primitives],
        }
        blob = json.dumps(core, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(blob).hexdigest()[:16]

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["primitives"] = [asdict(p) for p in self.primitives]
        return {"plan_id": self.plan_id, **d}
