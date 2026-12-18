"""`rdj learn …`: shadow models, the next duels and the release report (ENG-015/028/044).

Exit codes: 0 done, 3 not enough evidence (a report was written, no model), 1 an error. Every run
writes an immutable folder under `<lab>/runs/`. Models go to `<lab>/models/` and only ever advise.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

INSUFFICIENT = 3
REEL_METRIC = Path(__file__).resolve().parents[2] / "scripts" / "reel_metric.py"
PARTITION = {"discovery": "development", "validation": "validation", "confirmation": "confirmation"}


def _root(args) -> Path:
    from rdj.review_cli import _need_lab, lab_root

    root = lab_root(args)
    _need_lab(root)
    return root


def family_map(root: Path) -> dict[str, str]:
    """Family by track ID, and the same by the keys that an export uses instead of IDs."""
    from rdj import cohorts
    from rdj.review_export import track_key

    got = cohorts.freeze(root)["family"]
    return got | {track_key(t): track_key(f) for t, f in got.items()}


def reviews(root: Path, set_name: str | None) -> list[dict[str, Any]]:
    from rdj import review_export
    from rdj.reviewdb import DB_NAME, Store

    if not (root / DB_NAME).is_file():
        return []
    rows = review_export.reviews(Store(root).records())
    return [r for r in rows if set_name in (None, r["set"])]


def legacy_votes(root: Path) -> int:
    """Votes in the library's own arena file. They have no measurements, so they can't train."""
    from rdj import arena, lab
    from rdj.store import read_json

    source = Path((read_json(root / lab.SNAPSHOT) or {}).get("source_library", root / "library"))
    return len(arena.load_votes(source))


def dataset(root: Path, target: str, source: str, set_name: str | None, cohort: str):
    from rdj import duels, evidence

    family = family_map(root)
    votes = duels.load_votes(root, cohort) if source in ("arena", "all") else []
    rows = reviews(root, set_name) if source in ("review", "all") else []
    preference, bad = evidence.from_duels(votes, family)
    if target == "preference":
        if source == "review":
            raise SystemExit("hearts in three-way reviews are --target favorites, not preference")
        return preference
    if target == "favorites":
        if source != "review":
            raise SystemExit("--target favorites comes from --source review")
        return evidence.favorites(rows, family)
    return evidence.acceptance(rows, family, bad)


def _shadow(args) -> None:
    if not args.shadow:
        raise SystemExit(
            "only shadow models exist: add --shadow. A model changes what plays only after the "
            "release check, which the owner hasn't settled yet (Q17, Q18)"
        )


def _write(root: Path, kind: str, inputs: dict[str, Any], name: str, obj: Any) -> Path:
    from rdj import lab

    run = lab.Run(root, kind, inputs | {"source": lab.source_state()})
    run.put_json(name, obj)
    run.finish({k: obj[k] for k in ("status",) if k in obj})
    return run.dir / name


def _say(report: dict[str, Any]) -> None:
    c = report["counts"]
    print(f"{report['target']}: {report['status']}")
    print(f"  {c['answers_seen']} answers seen, {c['rows']} usable rows, {c['groups']} song groups")
    if c["excluded"]:
        print("  left out: " + ", ".join(f"{k} {v}" for k, v in c["excluded"].items()))
    for why in report.get("missing", []):
        print(f"  missing: {why}")
    for ask in report.get("ask_next", []):
        print(f"  ask next: {ask}")
    if "held_out" in report:
        h = report["held_out"]
        print(f"  held out: {h['model']}")
        for k, g in h["gain_in_log_loss"].items():
            print(f"    better than {k} by {g['gain']} ({g['lo']} to {g['hi']})")
        print(f"  beats every baseline: {h['beats_every_baseline']}")


def cmd_fit(args) -> int:
    from rdj import preference

    _shadow(args)
    root = _root(args)
    data = dataset(root, args.target, args.source, args.set, args.cohort)
    about = {"evidence": {"source": args.source, "set": args.set, "cohort": args.cohort}}
    report, model = preference.train(data, args.seed, about)
    report["legacy_arena_votes_without_measurements"] = legacy_votes(root)
    if model:
        report["model_file"] = preference.save(root / "models", model).name
    inputs = {"dataset": data.digest, "target": args.target, "seed": args.seed, **about}
    inputs["counts"] = report["counts"]
    path = _write(root, "learn-fit", inputs, "report.json", report)
    _say(report)
    print(path)
    return 0 if model else INSUFFICIENT


def advisory(root: Path, preference_model, acceptance_model) -> list[dict[str, Any]]:
    """What the models would say about every stored comparison, next to what its planner chose."""
    from rdj import preference, review_export, reviewset

    out = []
    for name in reviewset.list_sets(root):
        for c in reviewset.load_set(root, name)["comparisons"]:
            on = [a for a in c["arms"] if a["available"]]
            labels = [a["label"] for a in on]
            chosen = labels.index("rule-2") if "rule-2" in labels else 0
            got = {"advice": "none", "why": "fewer than two versions"}
            if len(on) >= 2:
                measured = [review_export.compact(a) for a in on]
                got = preference.advise(measured, chosen, preference_model, acceptance_model)
            row = {"set": name, "comparison_id": c["comparison_id"], "versions": labels}
            out.append(row | {"chosen": labels[chosen] if labels else None, **got})
    return out


def cmd_evaluate(args) -> int:
    """The shadow models on today's evidence: held-out scores, advice and how it was asked."""
    from collections import Counter

    from rdj import duel_sampler, duels, preference

    _shadow(args)
    root, t0 = _root(args), time.perf_counter()
    data = dataset(root, "preference", "arena", None, args.cohort)
    accept = dataset(root, "acceptance", "all", None, args.cohort)
    models = {t: preference.newest(root / "models", t) for t in ("preference", "acceptance")}
    votes = duels.load_votes(root, args.cohort)
    sets = duels.load_sets(root, args.cohort)
    report: dict[str, Any] = {
        "status": "evaluated",
        "cohort": args.cohort,
        "targets": {},
        "models": {k: m["model_id"] if m else None for k, m in models.items()},
        "outcomes": dict(sorted(Counter(v["outcome"] for v in votes).items())),
        "heard": sum(v["heard"] for v in votes),  # both transitions whole
        "suggested_first_was_first": sum(v["first_play"] == v["suggested_first"] for v in votes),
        "sampling": {s["set"]: s.get("support") for s in sets},
        "advice": advisory(root, models["preference"], models["acceptance"]),
    }
    for d in (data, accept):
        why = preference.missing(d)
        report["targets"][d.target] = {"counts": preference.counts(d), "missing": why} | (
            {} if why else {"held_out": preference.evaluate(d, args.seed)}
        )
        model = models[d.target]
        report["targets"][d.target]["fresh"] = preference.on_fresh(model, d) if model else None
    scored = [k for k, t in report["targets"].items() if "held_out" in t]
    report["status"] = "evaluated" if "preference" in scored else "insufficient_data"
    helps = "preference" in scored and report["targets"]["preference"]["held_out"]
    report["advice_is_worth_reading"] = bool(helps and helps["beats_every_baseline"])
    report["seconds"] = round(time.perf_counter() - t0, 2)
    inputs = {"cohort": args.cohort, "seed": args.seed, "models": report["models"]}
    inputs |= {"datasets": [data.digest, accept.digest], "votes": len(votes)}
    path = _write(root, "learn-evaluate", inputs, "report.json", report)
    print(f"{report['status']}: {len(votes)} duel votes in {args.cohort}")
    for name, t in report["targets"].items():
        for why in t["missing"]:
            print(f"  {name}: {why}")
        if "held_out" in t:
            h = t["held_out"]
            print(f"  {name}: {h['model']}, beats every baseline: {h['beats_every_baseline']}")
    said = Counter(a["advice"] for a in report["advice"])
    print(f"  advice on stored comparisons: {dict(said)}; rule-2 stays in control")
    print(f"  sampler: {duel_sampler.POLICY}, {len(sets)} batch(es)")
    print(path)
    return 0 if report["status"] == "evaluated" else INSUFFICIENT


# --------------------------------------------------------------------------- new duels


def touched(root: Path, family: dict[str, str]) -> set[str]:
    """Families that anybody tuned on, rendered or judged already, and those whose partition was
    ever in doubt: they can't be fresh or confirm."""
    from rdj import cohorts

    return set(cohorts.touched(root, family)) | set(cohorts.freeze(root)["quarantined"])


def _starts(studio, root: Path, cohort: str) -> tuple[dict[str, str], set[str]]:
    from rdj import evidence

    family = studio.families()
    used = touched(root, family)
    want = PARTITION[cohort]
    starts = {t: family[t] for t in studio.views if evidence.partition(family[t]) == want}
    return starts, used


def _studio(args, root: Path):
    from rdj.duel_sampler import Studio
    from rdj.review_cli import _songs

    return Studio(root, _songs(args), args.device, getattr(args, "planner", "rule-3"))


def cmd_sample(args) -> int:
    from rdj import duel_sampler, duels, preference

    root = _root(args)
    name = args.name or f"{args.cohort}-{args.seed}"
    if duels.set_path(root, name).exists():
        raise SystemExit(f"{name} is already there, and sets never change: use another --seed")
    model = preference.newest(root / "models", "preference")
    studio = _studio(args, root)
    starts, used = _starts(studio, root, args.cohort)
    print(f"{len(starts)} songs in {PARTITION[args.cohort]}, {len(used)} families already used")
    data = duel_sampler.build(
        name, args.cohort, args.count, args.seed, starts, studio.followers, studio.options,
        studio.render, model, frozenset(used), lambda s: print(s, flush=True),
    )  # fmt: skip
    path = duels.save_set(root, data)
    print(
        f"{len(data['duels'])} duels, {data['support']}, not filled: {data['unfilled'] or 'none'}"
    )
    print(f"model: {data['model'] or 'none yet, so every option was as likely'}")
    print(path)
    return 0 if data["duels"] else 1


def cmd_focus(args) -> int:
    """A set of the engine's best on songs that fit, without anything that was asked before."""
    import importlib.util

    import numpy as np

    from rdj import duels, focus, planner, reviewset

    root = _root(args)
    if args.ask == "moment" and args.planner != "rule-3":
        raise SystemExit("--ask moment is a question about rule-3")
    name = args.name or f"{'moment' if args.ask == 'moment' else 'focus'}-{args.seed}"
    if duels.set_path(root, name).exists():
        raise SystemExit(f"{name} is already there, and sets never change: use another --seed")
    studio = _studio(args, root)
    starts, used = _starts(studio, root, "discovery")
    rng = np.random.default_rng(args.seed)
    about: dict[str, focus.About] = {}
    for tid, v in studio.views.items():
        file = studio.songs_root / studio.records[tid]["primary_source"]["path"]
        moods = (studio.library.load_analysis(tid, "style") or {}).get("moods") or {}
        about[tid] = focus.About(v.bpm, focus.year(file), moods, v.style)
    old = duels.load_sets(root)
    rated = {(d["a"], d["b"]) for s in old for d in s["duels"]}
    heard = {t for p in rated for t in p}
    for n in reviewset.list_sets(root):
        rated |= {(c["a"], c["b"]) for c in reviewset.load_set(root, n)["comparisons"]}

    spec = importlib.util.spec_from_file_location("reel_metric", REEL_METRIC)
    metric = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(metric)
    found = sorted((root / "library" / "_reels" / "_reports").glob("reel-matches-*.json"))
    report = json.loads(found[-1].read_text(encoding="utf-8")) if found else {"reels": []}
    if args.ask == "moment":
        return _ask_moments(args, root, studio, name, metric.transitions(report), old, about)
    pairs = [
        (t["a"], t["b"])
        for t in metric.transitions(report)
        if t["trusted"]
        and t["a"] in about
        and t["b"] in about
        and focus.distance(about[t["a"]], about[t["b"]])["tempo"] <= focus.MAX_TEMPO
        and not planner.block_reason(studio.views[t["a"]].labels, studio.views[t["b"]].labels)
    ]
    reels = focus.fresh(pairs, rated, heard, rng)
    print(f"{len(reels)} pairs of real DJs with fresh songs, {len(starts)} songs to match")

    def matched(taken: set[str]):
        families = used | {starts[t] for t in taken if t in starts}
        free = [t for t, f in sorted(starts.items()) if f not in families and t not in tried]
        for i in rng.permutation(len(free)):
            a = free[int(i)]
            tried.add(a)
            near = [t for t in free if t != a and starts[t] != starts[a]]
            near = [t for t in near if focus.close(about[a], about[t])]
            best = planner.next_tracks(studio.views[a], [studio.views[t] for t in near], 1)
            if best:
                return a, best[0].b
        return None

    tried: set[str] = set()
    data = focus.build(
        name, args.count, args.seed, reels, matched,
        lambda a, b, q: focus.options(studio, a, b, q), studio.render,
        lambda a, b: focus.distance(about[a], about[b]), lambda s: print(s, flush=True),
    )  # fmt: skip
    path = duels.save_set(root, data)
    print(f"{len(data['duels'])} duels")
    print(path)
    return 0 if len(data["duels"]) == args.count else 1


def _ask_moments(args, root: Path, studio, name: str, rows, old, about) -> int:
    """The DJ's moment against rule-3's own, on every reel pair whose tempos can meet."""
    from rdj import duel_sampler, duels, focus

    rows = [r for r in rows if r["a"] in about and r["b"] in about]
    rows = [
        r for r in rows
        if focus.distance(about[r["a"]], about[r["b"]])["tempo"] <= focus.DJ_TEMPO
    ]  # fmt: skip
    seen = [(d["stratum"], (d["a"], d["b"])) for s in old for d in s["duels"]]
    asked = {p for q, p in seen if q == "moment"}
    cuts = {(c["a"], c["b"]): c for c in focus.dj_cuts(rows, {p for _, p in seen}, asked)}
    print(f"{len(cuts)} pairs with a DJ's cut to ask about", flush=True)
    data = focus.build(
        name, min(args.count, len(cuts)), args.seed, list(cuts), lambda taken: None,
        lambda a, b, q: focus.moment_options(studio, cuts[a, b]),
        lambda a, b, found, q: duel_sampler.matched(
            root, *studio.decks(a, b), found, q, [focus.DJ, focus.OWN]
        ),
        lambda a, b: focus.distance(about[a], about[b])
        | {k: cuts[a, b][k] for k in ("reel", "a_window", "b_window", "gap_s", "speeds")},
        lambda s: print(s, flush=True), ("moment",), args.count,
    )  # fmt: skip
    for c in data["contexts"]:
        if "left_out" in c:
            print(f"left out {c['a']} -> {c['b']}: {c['left_out']}")
    if not data["duels"]:
        raise SystemExit("no pair gave two versions, so nothing was saved")
    print(f"{len(data['duels'])} duels")
    print(duels.save_set(root, data))
    return 0


def cmd_feedback(args) -> int:
    """One listener's answers to one or more sets, next to their clips, for a reviewer."""
    from rdj import feedback
    from rdj.review_cli import _songs
    from rdj.store import Library

    root, songs = _root(args), _songs(args)
    library = Library(root / "library")
    base = args.songs_shown_as or str(songs)
    join = "\\" if "\\" in base else "/"

    def song_file(tid: str) -> str | None:
        rec = library.load_track(tid)
        return rec and join.join([base, *rec["primary_source"]["path"].split("/")])

    remarks = Path(args.remarks).read_text(encoding="utf-8") if args.remarks else ""
    out = Path(args.out).expanduser()
    try:
        got = feedback.build(
            root, args.set, args.listener, out, song_file, remarks, args.shown_as, args.name
        )
    except ValueError as e:
        raise SystemExit(str(e)) from e
    print(f"{len(got['rounds'])} rounds, {got['counts']}, {len(got['unanswered'])} unanswered")
    print(out / args.name)
    return 0


def cmd_pack(args) -> int:
    """The open duels of one invited person as a folder, for a private page (Q13 a)."""
    from rdj import cards, listening_pack
    from rdj.api import Catalog
    from rdj.review_cli import _songs

    root, songs = _root(args), _songs(args)
    cat = Catalog(root / "library", songs, "all")
    out = Path(args.out).expanduser()

    def about(tid: str):
        return cards.song(tid, cat.track(tid), root / "library") if tid in cat.views else None

    def cover(tid: str):
        return cards.cover(songs, cat.records[tid]) if tid in cat.records else None

    try:
        pack = listening_pack.build(root, args.listener, out, about, cover, args.set)
    except (ValueError, FileExistsError) as e:
        raise SystemExit(str(e)) from e
    size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
    print(f"pack {pack['pack']} for {pack['listener']}: {len(pack['duels'])} duels")
    print(f"  {size / 1e6:.0f} MB in {out}")
    print("  renders of copyrighted songs: only for people the owner invited, never a public page")
    return 0


def cmd_receive(args) -> int:
    """Answers that came back from a listening pack."""
    from rdj import duels, evidence, listening_pack

    root = _root(args)
    try:
        sent = json.loads(Path(args.file).expanduser().read_text(encoding="utf-8-sig"))
        got = listening_pack.receive(root, sent)
    except (ValueError, OSError) as e:  # BadVote and bad JSON are ValueErrors
        raise SystemExit(f"nothing was added: {e}") from e
    mine = [v for v in duels.load_votes(root) if v["who"] == sent["listener"]]
    count = sum(not evidence.duel_problems(v) for v in mine)
    print(
        f"{got['added']} new answers, {got['already']} already here, {got['notes']} new notes; "
        f"{count} of {len(mine)} answers count for learning"
    )
    for why in got["refused"]:
        print(f"  not used, {why}")
    return 1 if got["refused"] else 0


def cmd_release_build(args) -> int:
    """Two planners, one frozen best transition each, on songs nobody has touched."""
    import numpy as np

    from rdj import duel_sampler, duels, lab, release, reviewset

    if not args.opt_in:
        raise SystemExit(
            "this opens songs that are sealed for the release decision, and they can be used "
            "once. The owner hasn't settled how to run it (Q17, Q18). Add --opt-in if they did"
        )
    root = _root(args)
    panel = [x.strip() for x in args.panel.split(",") if x.strip()]
    plan = release.protocol(args.incumbent, args.challenger, panel, args.pairs)
    studio = _studio(args, root)
    starts, used = _starts(studio, root, "confirmation")
    rng = np.random.default_rng(args.seed)
    ds, ledger = [], []
    while len(ds) < args.pairs:
        first = sorted(t for t, f in starts.items() if f not in used)
        if not first:
            break
        a = first[int(rng.integers(len(first)))]
        used.add(starts[a])
        after = [t for t in studio.followers(a) if t in starts and starts[t] not in used]
        if not after:
            ledger.append({"a": a, "left_out": "nothing fresh can follow it"})
            continue
        b = after[int(rng.integers(len(after)))]
        used.add(starts[b])
        decks = studio.decks(a, b)
        versions = [args.challenger, args.incumbent]
        arms = [reviewset.version_arm(v, *decks, studio.tracker) for v in versions]
        row = {"a": a, "b": b, "versions": {x.label: x.reason or "ok" for x in arms}}
        ledger.append(row)
        if any(x.candidate is None for x in arms):
            continue  # stays in the ledger: how often a planner has no answer counts too
        order = rng.permutation(2)
        e = duel_sampler.matched(
            root, *decks, [arms[i].candidate for i in order], "release",
            [versions[i] for i in order],
        )  # fmt: skip
        ds.append(e | {"stratum": "release", "repeat_of": None})
        print(f"{len(ds)}: {e['a_label']} -> {e['b_label']}", flush=True)
    data = {"set": args.name, "cohort": "confirmation", "created": lab.now(), "seed": args.seed}
    data |= {"source": lab.source_state(), "protocol": plan, "contexts": ledger, "duels": ds}
    data["support"] = {"duels": len(ds)}
    print(duels.save_set(root, data))
    return 0 if len(ds) == args.pairs else 1


def cmd_release_report(args) -> int:
    from rdj import duels, release
    from rdj.store import read_json

    root = _root(args)
    sets = duels.load_sets(root, "confirmation")
    found = [s for s in sets if args.name in (None, s["set"])]
    data = found[-1] if found else None
    reel = read_json(Path(args.reel)) if args.reel else None
    votes = [v for v in duels.load_votes(root) if data and v["set"] == data["set"]]
    got = release.report(data, votes, family_map(root), reel, args.benchmark, args.approved_by)
    inputs = {"set": data["set"] if data else None, "votes": [v["vote_id"] for v in votes]}
    inputs |= {"reel": reel, "benchmark": args.benchmark, "approved_by": args.approved_by}
    path = _write(root, "release-report", inputs, "report.json", got)
    print(f"status: {got['status']} (open: {', '.join(got['open_questions'])})")
    for k, c in got["checks"].items():
        print(f"  {'ok ' if c['ok'] else 'no '} {k}: {c['why']}")
    print(got["playing"])
    print(path)
    return INSUFFICIENT


def cmd_release_power(args) -> int:
    from rdj import release

    got = release.power(args.share, args.ties, args.listeners, args.agreement)
    print(f"true win share {args.share:.0%}, {args.ties:.0%} ties, {args.listeners} listeners")
    for n, p in got.items():
        print(f"  {n:>4} pairs: {p:.0%} chance of a clear result")
    print(json.dumps(got))
    return 0


# --------------------------------------------------------------------------- the v4 study


def _study(args) -> Path:
    return Path(args.study).expanduser()


def _state(study: Path) -> dict[str, Any]:
    from rdj.store import read_json

    return read_json(study / "state.json") or {"schema": 1, "rounds": {}}


def cmd_v4_preflight(args) -> int:
    """Freeze the one family map and say how many questions are left to ask."""
    from rdj import cohorts, lab, rule4
    from rdj import musical_handover as hand
    from rdj.store import atomic_write_json

    root, study = _root(args), _study(args)
    fmap = cohorts.freeze(root)
    audit = {
        "created": lab.now(),
        "families": fmap["digest"],
        "songs": len(fmap["family"]),
        "party": len(fmap["party"]),
        "moved": fmap["moved"],
        "changed_partition": fmap["changed_partition"],
        "quarantined": fmap["quarantined"],
        "touched": cohorts.touched(root, fmap["family"]),
        "capacity": cohorts.capacity(root, fmap),
        "source": lab.source_state(),
        "versions": lab.dependency_versions(),
        "planner": {"version": rule4.VERSION, "handover": hand.DEFAULT.digest},
    }
    atomic_write_json(study / "m0" / "audit.json", audit)
    print(f"families {fmap['digest'][:16]}: {audit['songs']} songs, {audit['party']} for parties")
    print(
        f"{len(fmap['moved'])} songs had another family before, {len(fmap['changed_partition'])} "
        f"another partition; {len(fmap['quarantined'])} families are kept out for that"
    )
    for name, c in audit["capacity"].items():
        print(f"  {name}: {c['families']} fresh families, at most {c['pairs']} pairs")
    print(study / "m0" / "audit.json")
    return 0


def cmd_v4_build(args) -> int:
    """The next round of controlled pairs. Run again, it goes on from what is there."""
    from rdj import cohorts, duels, rounds
    from rdj.store import atomic_write_json

    root, study = _root(args), _study(args)
    before = _state(study)["rounds"].get(str(args.round - 1))
    if args.round not in (1, 2) or (args.round == 2 and (not before or before["waiting_for"])):
        raise SystemExit(
            f"round {args.round} is designed from the answers to the one before it, "
            "so it can't be built ahead of them"
        )
    path = duels.set_path(root, args.name)
    if path.exists():
        print(f"{args.name} is already built, and sets never change: {path}")
        return 0
    fmap = cohorts.freeze(root)
    starts = cohorts.fresh(root, fmap, "development")
    studio = _studio(args, root)
    starts = {t: f for t, f in starts.items() if t in studio.views}
    print(f"{len(set(starts.values()))} fresh development families", flush=True)
    if args.round == 2:
        data = _song_round(args, studio, starts, fmap)
    else:
        data = rounds.build(
            args.name, args.count, args.seed, starts, studio.followers,
            lambda a, b, need: rounds.options(studio, a, b, need), {"families": fmap["digest"]},
            lambda s: print(s, flush=True),
        )  # fmt: skip
    duels.save_set(root, data)
    state = _state(study)
    state["rounds"][str(args.round)] = {
        "set": args.name, "seed": args.seed, "families": fmap["digest"],
        "handover": data.get("handover"), "planner": data.get("planner"),
        "agreement": data.get("agreement"),
        "pairs": len(data["duels"]), "unfilled": data["unfilled"],
        "waiting_for": ["yin", "zuraxy"], "next": "verify, pack, then wait for both answers",
    }  # fmt: skip
    atomic_write_json(study / "state.json", state)
    print(f"{len(data['duels'])} pairs from {len(data['contexts'])} tried, "
          f"not filled: {data['unfilled'] or 'none'}")  # fmt: skip
    print(path)
    return 0 if not data["unfilled"] else 1


def _song_round(args, studio, starts: dict[str, str], fmap: dict[str, Any]) -> dict[str, Any]:
    """Round 2: each selector's first song from the same pool, both planned by rule-3."""
    from rdj import mixsearch, next_song, planner, song_rounds

    songs = {s.id: s for s in studio.songs()}
    views = studio.views
    choices: dict[tuple[str, str, str], Any] = {}

    def choose(a: str, pool: list[str], direction: str) -> dict[str, Any]:
        choices.clear()  # each holds rendered audio: keep only the one still needed
        here = [t for t in pool if t in views and t in songs]
        legacy = [
            p.b for p in planner.next_tracks(views[a], [views[t] for t in here], 20, direction)
        ]

        def evaluate(b: str, playhead_s: float):
            da, db = studio.decks(a, b)
            got = mixsearch.choose(
                da, db, direction, playhead_s, tracker=studio.tracker, version=song_rounds.PLANNER
            )
            choices[a, b, direction] = got
            return got

        got = next_song.decide(
            songs[a], [songs[t] for t in here], evaluate, direction, 0.0, legacy=legacy, waited=True
        )
        v4 = got["b"] if got["action"] == "play" and not got["forced"] else None
        for k in [k for k in choices if k != (a, v4, direction)]:
            del choices[k]
        log = {
            "legacy_first": legacy[:5],
            "v4_action": got["action"],
            "v4_warning": got["warning"],
            "v4_ranks": got["ranks"]["combined"],
            "v4_seconds": got["latency_s"]["total"],
            "pool": len(here),
        }
        return {"legacy": legacy[0] if legacy else None, "v4": v4, "log": log}

    def make(a: str, picks: dict[str, Any], cell: tuple[str, str]):
        known = choices.pop((a, picks["v4"], cell[1]), None)
        return song_rounds.options(studio, a, picks | {"choice": known}, cell)

    return song_rounds.build(
        args.name, args.count, args.seed, starts, choose, make,
        {"families": fmap["digest"], "selector": next_song.VERSION},
        lambda s: print(s, flush=True),
    )  # fmt: skip


def cmd_v4_amend(args) -> int:
    """Draw again the pairs whose difference is too small to hear. Only while nobody has the set:
    the first version stays in `learn/withdrawn/`."""
    from rdj import cohorts, duels, lab, rounds
    from rdj.store import atomic_write_json, read_json

    root, study = _root(args), _study(args)
    old = _round_set(root, args.name)
    ids = {d["duel_id"] for d in old["duels"]}
    if any(v["duel_id"] in ids for v in duels.load_votes(root)):
        raise SystemExit(f"{args.name} has answers: it can't change any more")
    packs = [read_json(p) or {} for p in (duels.root(root) / "packs").glob("*.json")]
    if any(p.get("set") == args.name for p in packs):
        raise SystemExit(f"{args.name} is already in a listening pack: it can't change any more")
    drop = {}
    for d in old["duels"]:
        d["change_db"] = rounds._change_db(root, d)
        if d["change_db"] < rounds.MIN_CHANGE_DB:
            drop[d["duel_id"]] = f"the difference is too small to hear ({d['change_db']} dB)"
    if not drop:
        print(f"every difference in {args.name} is loud enough")
        return 0
    print(f"{len(drop)} pairs are drawn again", flush=True)
    fmap = cohorts.freeze(root)
    studio = _studio(args, root)
    starts = cohorts.fresh(root, fmap, "development")
    starts = {t: f for t, f in starts.items() if t in studio.views}
    new = rounds.build(
        args.name, old["asked_for"], args.seed, starts, studio.followers,
        lambda a, b, need: rounds.options(studio, a, b, need), {"families": fmap["digest"]},
        lambda s: print(s, flush=True), old=old, drop=drop,
    )  # fmt: skip
    path = duels.set_path(root, args.name)
    sha = lab.sha256_file(path)
    new["replaces"] = new["replaces"] | {"file_sha256": sha}
    away = duels.root(root) / "withdrawn" / f"{args.name}-{sha[:12]}.json"
    away.parent.mkdir(parents=True, exist_ok=True)
    path.rename(away)
    duels.save_set(root, {k: v for k, v in new.items() if k != "schema"})
    state = _state(study)
    state["rounds"][str(old["round"])] |= {
        "pairs": len(new["duels"]), "unfilled": new["unfilled"], "replaces": new["replaces"],
        "withdrawn": str(away),
    }  # fmt: skip
    atomic_write_json(study / "state.json", state)
    print(f"{len(new['duels'])} pairs, not filled: {new['unfilled'] or 'none'}")
    print(f"{path}\nthe first version: {away}")
    return 0 if not new["unfilled"] else 1


def _round_set(root: Path, name: str) -> dict[str, Any]:
    from rdj import duels

    found = next((s for s in duels.load_sets(root) if s["set"] == name), None)
    if found is None or found.get("study") != "v4":
        raise SystemExit(f"{name} isn't a set of the v4 study")
    return found


def cmd_v4_verify(args) -> int:
    from rdj import cohorts, lab, rounds
    from rdj.store import atomic_write_json

    root = _root(args)
    data = _round_set(root, args.name)
    bad = rounds.verify(root, data, cohorts.freeze(root))
    out = _study(args) / f"r{data['round']:02}" / "verification.json"
    atomic_write_json(
        out,
        {"created": lab.now(), "set": args.name, "digest": lab.digest(data), "problems": bad},
    )
    for x in bad:
        print(f"  {x}")
    print(f"{len(data['duels'])} pairs, {len(bad)} problems")
    print(out)
    return 1 if bad else 0


def cmd_v4_analyze(args) -> int:
    from rdj import duels, lab, rounds
    from rdj.store import atomic_write_json

    root = _root(args)
    data = _round_set(root, args.name)
    got = rounds.analyze(data, duels.load_votes(root), rounds.said_heard(root, args.name))
    out = _study(args) / "reports" / f"{args.name}-{lab.digest(got)[:12]}" / "analysis.json"
    atomic_write_json(out, {"created": lab.now(), **got})
    for who, halves in got["listeners"].items():
        for half, r in halves.items():
            print(f"{who}, {half}: {r}")
    print(f"heard by everyone: {got['heard_by_all']} of {got['pairs']}. Next: {got['next']}")
    print(out)
    return 0 if got["enough"] else 3


def cmd_v4_heard(args) -> int:
    from rdj import rounds

    root = _root(args)
    _round_set(root, args.name)
    rounds.say_heard(root, args.name, args.listener, args.said, args.by)
    print(f"{', '.join(sorted(args.listener))}: every answer to {args.name} counts as heard")
    return 0


def _titles(root: Path) -> Callable[[str], str]:
    from rdj.store import Library

    library = Library(root / "library")

    def title(tid: str) -> str:
        t = library.load_track(tid) or {}
        return f"{t.get('artists') or ''} - {t.get('title') or tid}".strip(" -")

    return title


def cmd_v4_index(args) -> int:
    """What can be listened to, without a word on what is being compared."""
    from rdj import lab, rounds
    from rdj.store import atomic_write_json

    root, study = _root(args), _study(args)
    data, title = _round_set(root, args.name), _titles(root)
    rows = [
        {
            "pair": d["duel_id"],
            "songs": [title(d["a"]), " or ".join(sorted(title(t) for t in rounds.songs_of(d)[1:]))],
            "seconds": round(d["duration_ms"] / 1000, 1),
            "clips": sorted((x["clip"]["file"], x["clip"]["sha256"]) for x in d["arms"]),
        }
        for d in sorted(data["duels"], key=lambda d: d["duel_id"])
    ]
    path = study / "blind" / "manifest.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"rounds": {}}
    old["rounds"][str(data["round"])] = {
        "set": data["set"], "manifest": lab.digest(data), "created": data["created"], "pairs": rows,
    }  # fmt: skip
    atomic_write_json(path, old)
    lines = [
        "# v4 study: blind listening index",
        "",
        "Which version is which is not in this file or in `manifest.json` next to it. "
        "Each pair's two clips are in order of their file name, which says nothing.",
    ]
    for n, r in sorted(old["rounds"].items()):
        lines += ["", f"## Round {n}: {r['set']}", "", "| # | Pair | Songs | Length | Clips |",
                  "| --- | --- | --- | --- | --- |"]  # fmt: skip
        for i, p in enumerate(r["pairs"], 1):
            clips = " ".join(f"`{f}`" for f, _ in p["clips"])
            a, b = (s.replace("|", "/") for s in p["songs"])
            lines.append(f"| {i} | `{p['pair']}` | {a} → {b} | {p['seconds']} s | {clips} |")
    out = path.with_name("index.md")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(out)
    return 0


def cmd_v4_report(args) -> int:
    """The round's counts as a page, made again from the stored answers every time."""
    from rdj import duels, lab, rounds

    root = _root(args)
    data = _round_set(root, args.name)
    got = rounds.analyze(data, duels.load_votes(root), rounds.said_heard(root, args.name))
    out = _study(args) / "reports" / f"{args.name}-{lab.digest(got)[:12]}" / "report.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# {args.name}: what the answers say",
        "",
        f"Made {lab.now()} from set `{lab.digest(data)[:16]}`, {got['pairs']} pairs.",
        "",
        "These are counts from a development round, not proof. `new` is the changed version, "
        "`old` is rule-3's.",
        "",
    ]
    if not got["listeners"]:
        lines += ["So far nobody has answered, so there is nothing to conclude.", ""]
    for who, halves in got["listeners"].items():
        lines += [f"## {who}", "", "| | " + " | ".join(halves) + " |",
                  "| --- |" + " --- |" * len(halves)]  # fmt: skip
        for k in sorted({k for r in halves.values() for k in r}):
            lines.append(f"| {k} | " + " | ".join(str(r.get(k, 0)) for r in halves.values()) + " |")
        lines.append("")
    word = got.get("on_their_word") or []
    lines += [f"Heard by everyone: {got['heard_by_all']} of {got['pairs']}. "
              f"Same answer: {got['agreement']['same_answer']} of {got['agreement']['pairs']}.",
              "", f"Heard by everyone as the page logged it: {got['heard_by_all_logged']}. "
              + (f"Counted on their word that they heard every pair in full: {', '.join(word)}."
                 if word else "Nobody's word was needed."),
              "", f"Next: {got['next']}."]  # fmt: skip
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(out)
    return 0 if got["enough"] else 3


def cmd_v4_next(args) -> int:
    """What the next-song selector would do after one song, with everything it looked at."""
    import resource

    from rdj import cohorts, evidence, lab, mixsearch, next_song

    root = _root(args)
    studio = _studio(args, root)
    fmap = cohorts.freeze(root)
    pool = {
        s.id: s
        for s in studio.songs()
        if evidence.partition(s.family) == "development" and s.family not in fmap["quarantined"]
    }
    if args.song not in pool:
        raise SystemExit(f"{args.song} isn't an available development song")
    a = pool[args.song]

    def evaluate(b: str, playhead_s: float):
        da, db = studio.decks(a.id, b)
        return mixsearch.choose(
            da, db, args.direction, playhead_s, tracker=studio.tracker, version="rule-4"
        )

    got = next_song.decide(
        a, pool.values(), evaluate, args.direction, args.playhead, legacy=studio.followers(a.id)
    )
    got["peak_memory_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
    inputs = {
        "selector": next_song.VERSION, "a": a.id, "direction": args.direction,
        "playhead_s": args.playhead, "families": fmap["digest"], "source": lab.source_state(),
    }  # fmt: skip
    run = lab.Run(root, "next-song", inputs)
    run.put_json("decision.json", got)
    run.finish({k: got[k] for k in ("action", "b", "plan_id", "warning", "latency_s")})
    names = {s.id: s.view.label for s in pool.values()}
    print(f"{a.view.label}: {got['action']} {names.get(got['b'], '')}  {got['warning'] or ''}")
    for x in got["options"]:
        print(f"  {x['label']}: fit {x['fit']}, execution {x['execution']}, {x.get('why_not', '')}")
    print(f"pool {got['pool']}, out {got['removed']}, {got['latency_s']}")
    print(run.dir)
    return 0


def add_parsers(sub) -> None:
    top = sub.add_parser("learn", help="learn from feedback, as advice only (ENG-015, ENG-028)")
    ls = top.add_subparsers(dest="learn_cmd", required=True)

    def command(parent, name: str, func, about: str):
        p = parent.add_parser(name, help=about)
        p.add_argument("--lab", help="experiment root (env RDJ_LAB_ROOT)")
        p.set_defaults(func=func)
        return p

    ft = command(ls, "fit", cmd_fit, "fit a shadow model, or report what evidence is missing")
    ft.add_argument("--source", choices=["review", "arena", "all"], required=True)
    ft.add_argument("--set", help="only this three-way set")
    ft.add_argument("--cohort", choices=["discovery"], default="discovery")
    ft.add_argument("--target", choices=["acceptance", "preference", "favorites"], required=True)
    ft.add_argument("--shadow", action="store_true", help="required: models only advise")
    ft.add_argument("--seed", type=int, default=0)

    ev = command(ls, "evaluate", cmd_evaluate, "held-out scores and advice of the shadow models")
    ev.add_argument("--cohort", choices=["discovery", "validation"], default="discovery")
    ev.add_argument("--shadow", action="store_true", help="required: models only advise")
    ev.add_argument("--seed", type=int, default=0)

    sm = command(ls, "sample", cmd_sample, "render the next batch of blind duels")
    sm.add_argument("--cohort", choices=["discovery", "validation"], default="discovery")
    sm.add_argument("--count", type=int, default=24)
    sm.add_argument("--seed", type=int, required=True)
    sm.add_argument("--name", help="set name (default: cohort and seed)")
    sm.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    sm.add_argument("--planner", choices=["rule-3", "rule-4"], default="rule-3")

    fc = command(ls, "focus", cmd_focus, "duels of the engine's best on songs that fit (ENG-053)")
    fc.add_argument("--count", type=int, default=24)
    fc.add_argument("--seed", type=int, required=True)
    fc.add_argument("--name", help="set name (default: focus or moment, and the seed)")
    fc.add_argument(
        "--ask",
        choices=["best", "moment"],
        default="best",
        help="best: length and planner questions; moment: the reel DJ's cut against rule-3's",
    )
    fc.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    fc.add_argument("--planner", choices=["rule-3", "rule-4"], default="rule-3")

    fb = command(ls, "feedback", cmd_feedback, "a listener's answers and clips, for a reviewer")
    fb.add_argument("--set", required=True, action="append", help="repeat for more sets, in order")
    fb.add_argument("--listener", required=True)
    fb.add_argument("--out", required=True, help="a folder outside the repository")
    fb.add_argument("--remarks", help="Markdown to put before the rounds")
    fb.add_argument("--shown-as", help="the folder's path as the reviewer will see it")
    fb.add_argument("--name", default="README.md", help="the report's file name")
    fb.add_argument("--songs-shown-as", help="the same for the songs folder")

    pk = command(ls, "pack", cmd_pack, "a private listening pack for one invited person (Q13 a)")
    pk.add_argument("--listener", required=True, help="their nickname; order and sides are theirs")
    pk.add_argument("--out", required=True, help="an empty folder, outside the repository")
    pk.add_argument(
        "--set", help="only this set (default: everything this listener still has open)"
    )

    rv = command(ls, "receive", cmd_receive, "add the answers that came back from a pack")
    rv.add_argument("file", help="the JSON the pack's page gives its listener")

    v4 = ls.add_parser("v4", help="the v4 listening study: controlled pairs, round by round")
    vs = v4.add_subparsers(dest="v4_cmd", required=True)
    steps = {
        "preflight": (cmd_v4_preflight, "freeze the song families and count what is left"),
        "build": (cmd_v4_build, "render the next round of controlled pairs"),
        "amend": (cmd_v4_amend, "draw again what is too small to hear, before anyone has the set"),
        "verify": (cmd_v4_verify, "check a round's clips, proofs and blinding"),
        "index": (cmd_v4_index, "list the pairs without saying what is compared"),
        "analyze": (cmd_v4_analyze, "what the answers say; exit 3 = too few to act on"),
        "report": (cmd_v4_report, "the same as a page"),
        "heard": (cmd_v4_heard, "keep listeners' word that they heard every pair in full"),
        "next": (cmd_v4_next, "try the next-song selector on one song (nothing is played)"),
    }
    for step, (func, about) in steps.items():
        p = command(vs, step, func, about)
        if step == "next":
            p.add_argument("--song", required=True, help="the track ID that is playing")
            p.add_argument("--direction", choices=["hold", "up", "down"], default="hold")
            p.add_argument("--playhead", type=float, default=0.0, help="seconds into the song")
            p.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
            p.set_defaults(planner="rule-4")
            continue
        p.add_argument("--study", required=True, help="the study's private folder")
        if step != "preflight":
            p.add_argument("--name", required=True, help="the set, such as v4-r01")
        if step == "build":
            p.add_argument("--round", type=int, default=1)
            p.add_argument("--count", type=int, default=24)
        if step == "heard":
            p.add_argument("--listener", action="append", required=True)
            p.add_argument("--said", required=True, help="their words, as they said them")
            p.add_argument("--by", required=True, help="who said it")
        if step in ("build", "amend"):
            p.add_argument("--seed", type=int, required=True)
            p.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")

    rl = ls.add_parser("release", help="the separate check before a planner may replace rule-2")
    rs = rl.add_subparsers(dest="release_cmd", required=True)
    rb = command(rs, "build", cmd_release_build, "make the sealed two-planner set (opt-in)")
    rb.add_argument("--name", default="confirmation-1")
    rb.add_argument("--incumbent", default="rule-2")
    rb.add_argument("--challenger", default="rule-3")
    rb.add_argument("--panel", required=True, help="listener names, comma separated")
    rb.add_argument("--pairs", type=int, required=True)
    rb.add_argument("--seed", type=int, required=True)
    rb.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    rb.add_argument("--opt-in", action="store_true")
    rr = command(rs, "report", cmd_release_report, "all release checks; on hold until Q17/Q18")
    rr.add_argument("--name")
    rr.add_argument("--reel", help="JSON with both planners' reel endpoints")
    rr.add_argument("--benchmark", help="digest the reel evidence must have")
    rr.add_argument("--approved-by")
    rp = command(rs, "power", cmd_release_power, "how many pairs a release test would need")
    rp.add_argument("--share", type=float, default=0.6)
    rp.add_argument("--ties", type=float, default=0.3)
    rp.add_argument("--listeners", type=int, default=2)
    rp.add_argument("--agreement", type=float, default=0.5)
