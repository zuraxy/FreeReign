"""rule-4 against rule-3 on the transitions listeners complained about (ENG-057).

These pairs were judged already, so they are for development only: they show whether a known
complaint is still there, and can't say that a planner is better. For the first pair it also
renders the 2 x 2 that the earlier sets never had: B's preparation (old, new) times A's way out
(stop, fade), all on one clock.

    uv run python scripts/handover_fixtures.py --lab DIR --songs-root DIR [--clips]

Writes a run of kind `v4-fixtures` to the experiment root; `--clips` adds listenable FLACs to it.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rdj import cues, lab, mixplan, mixrender, mixsearch, reviewset, rule2, rule3  # noqa: E402
from rdj import musical_handover as hand  # noqa: E402
from rdj.duel_sampler import Studio  # noqa: E402

PAIRS = {
    "We Found Love -> Outside": ("6qn9YLKt13AGvpq9jfO8py", "7MmG8p0F9N3C4AXdK6o6Eb"),
    "S&M -> Boom Boom Pow": ("7ySUcLPVX7KudhnmNcgY2D", "3oDFtOhcN08qeDPAK6MEQG"),
    "Kiss Me Thru The Phone -> Lollipop": ("2q4rjDy9WhaN3o9MvDbO21", "4P7VFiaZb3xrXoqGwZXC3J"),
    "DJ Got Us -> Dangerous": ("4356Typ82hUiFAynbLYbPn", "4NOZ35Dhucr6UlVyLOtktd"),
    "Without You -> Without You": ("1tAutlhI9FwnKn7fVgmd5P", "6Pgkp4qUoTmJIPn7ReaGxL"),
    "Low -> Last Friday Night": ("0CAfXk7DXMnon4gLudAp7J", "455AfCsOhhLPRc68sE01D8"),
}


def usable(da, db) -> dict[str, bool]:
    return {"A": da.stem_check["usable"], "B": db.stem_check["usable"]}


def buses(p, da, db) -> mixrender.MixRender:
    src = [mixrender.Source(x.full, x.vocals, x.instrumental) for x in (da, db)]
    t = mixplan.compile_plan(p, da.duration_s, db.duration_s, usable(da, db))
    return mixrender.render(t, *src)


def row(c, da, db) -> dict:
    p = c.plan
    r = buses(p, da, db)
    out = {
        "plan_id": p.plan_id,
        "steps": list(p.steps),
        "a_s": round(p.reveal_a.time_s, 2),
        "b_s": round(p.reveal_b.time_s, 2),
        "pickup_s": p.pickup_s,
        "launch_beat": p.launch_beat,
        "stop_beat": p.stop_beat,
        "faults": c.diagnostics["faults"],
        "critic": c.critic["faults"],
        "rejected": c.rejected,
        "verified": c.verified,
        "heard": hand.heard(r.a_bus, r.b_bus, r.start_s, p.beat_a_s),
    }
    return out | {k: v for k, v in p.features.items() if k.startswith("music")}


def grid(da, db, tracker) -> dict:
    """The 2 x 2 at rule-3's best blend: each half changed alone, and both together."""
    found = rule3.plan(da.view, da.events, db.view, db.events, usable(da, db))
    p = next(p for p in found.plans if p.technique == "bridge" and p.launch_beat <= -16)
    sa, sb = cues.Side(da.view, da.events), cues.Side(db.view, db.events)
    w = next(
        w
        for w in cues.find(sa, sb).windows
        if (w.exit.bar, w.entry.bar) == (p.reveal_a.bar, p.reveal_b.bar)
    )
    m = rule3.moment(sa, sb, w, usable(da, db))
    kind = (hand.situations(m) or ["vocal_pickup"])[0]
    prep = lambda q: hand.with_prep(  # noqa: E731
        q, hand.DEFAULT.middle[kind], hand.DEFAULT.before_pickup
    )
    stop, fade = hand.with_release(m, p, 0), hand.with_release(m, p, 2)
    plans = hand.same_clock(stop, fade, prep(stop), prep(fade))
    vibe = rule2._vibe(da.view, db.view)
    names = ("old prep, stop", "old prep, fade", "new prep, stop", "new prep, fade")
    made = {
        n: rule3.finish(m, replace(q, planner_version="rule-4"), vibe)
        for n, q in zip(names, plans, strict=True)
    }
    r = {n: buses(q, da, db) for n, q in made.items()}
    proof = {
        "A changes, old prep": hand.contrast(r[names[0]], r[names[1]], "A"),
        "A changes, new prep": hand.contrast(r[names[2]], r[names[3]], "A"),
        "B changes, stop": hand.contrast(r[names[0]], r[names[2]], "B"),
        "B changes, fade": hand.contrast(r[names[1]], r[names[3]], "B"),
    }
    cells = {n: mixsearch.measure_plan(q, da, db, tracker) for n, q in made.items()}
    return {"situation": kind, "proof": proof, "cells": cells}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--lab", required=True)
    ap.add_argument("--songs-root", required=True)
    ap.add_argument("--device", default="auto")
    ap.add_argument("--clips", action="store_true", help="also write the versions as FLAC")
    args = ap.parse_args()
    root = Path(args.lab).expanduser()
    studio = Studio(root, Path(args.songs_root).expanduser(), args.device)
    inputs = {"policy": hand.DEFAULT.digest, "pairs": PAIRS, "source": lab.source_state()}
    run = lab.Run(root, "v4-fixtures", inputs | {"clips": args.clips})
    rows = []
    for n, (name, (a, b)) in enumerate(PAIRS.items()):
        da, db = studio.decks(a, b)
        got = {"pair": name, "a": a, "b": b}
        arms = [reviewset.version_arm(v, da, db, studio.tracker) for v in ("rule-3", "rule-4")]
        for x in arms:
            made = row(x.candidate, da, db) if x.candidate else {"reason": x.reason}
            got[x.label] = made | {"search": x.log}
        if n == 0:
            g = grid(da, db, studio.tracker)
            got["grid"] = {k: g[k] for k in ("situation", "proof")} | {
                "cells": {k: row(c, da, db) for k, c in g["cells"].items()}
            }
            arms += [reviewset.Arm(k, c) for k, c in g["cells"].items()]
        if args.clips:
            e = reviewset.compare(da, db, arms, run.dir / "clips", "fixture", "reveal", name=name)
            got["clips"] = {x["label"]: x["clip"]["file"] for x in e["arms"] if x["available"]}
        rows.append(got)
        for v in ("rule-3", "rule-4"):
            x = got[v]
            print(f"{name} | {v} | {x.get('a_s')} -> {x.get('b_s')} | {x.get('steps')}")
            print(f"    faults {x.get('faults')} | heard {x.get('heard')} | music {x.get('music')}")
        sys.stdout.flush()
    run.put_json("rows.json", rows)
    run.finish({"pairs": len(rows)})
    print(run.dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
