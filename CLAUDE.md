# CLAUDE.md — Route DJ (freereign)

Route DJ is an AI-assisted DJ: a listener steers a continuous session on a compass of next-track
options, and the system plans and renders the transitions (wordplay cuts, blends, mashups)
between songs from a local MP3/FLAC library. Two stacks in one repo: a **Next.js UI** (`web/`)
and a **Python engine** (`engine/`) that analyzes audio, plans mixes and renders them.

This file is the working agreement for every agent and both people in this repository.
[AGENTS.md](AGENTS.md) points here and repeats the startup/closeout memory checklist for discovery.
It does not create a second working agreement. Stack-specific rules are in [web/CLAUDE.md](web/CLAUDE.md)
and [engine/CLAUDE.md](engine/CLAUDE.md), which load when you work in those folders.

## The repository is the memory

Agents do not remember between sessions, context gets compacted, and two people with two
machines work here. Anything worth knowing tomorrow is written into one of these files today.
Never rely on chat history or an agent's own memory for project facts.

| File | Holds | You update it when |
| --- | --- | --- |
| [AboutProjectContext.md](AboutProjectContext.md) | What Route DJ is, goals, principles, vocabulary | Goals change (rare; owner only) |
| [ProjectState.md](ProjectState.md) | What works today, on which machine, gate results | A feature lands, a count changes, a run finishes |
| [CHANGELOG.md](CHANGELOG.md) | What was done, by date. **Append-only**, newest first | You finish a piece of work |
| [Backlog.md](Backlog.md) | All open work, in order, with tier, owner and who claimed it | You start, finish or discover work |
| [Decisions.md](Decisions.md) | D1–D13 architecture, dated register, open questions | Someone with the right role decides something |
| [Experiments.md](Experiments.md) | Every benchmark, analysis or training run and its numbers | You run anything you would quote later |
| [Data.md](Data.md) | What data exists, where each copy lives, size, how it was made | Data is created, moved, regenerated or deleted |
| [notes/](notes/README.md) | Research, audits, experiment write-ups, archive | You do a study or an audit |

**Start of a session.** Read this file, then `ProjectState.md`, then the `Backlog.md` item you
are taking. Read `AboutProjectContext.md` if the project is new to you, `Decisions.md` before any
design choice, `Data.md` before touching data, and a note only when a task points at it.

**Claim before you start.** Put your name in the item's `Claimed by` column in `Backlog.md`
(`owner` or `collaborator`). Never work an item someone else has claimed.

**End of a piece of work.** Before reporting back:
1. `Backlog.md`: status updated; anything you noticed and didn't do is added as a row.
2. `CHANGELOG.md`: a dated entry at the top, saying what changed, why, the gate result, and who
   did it (person + model). Never edit an earlier entry.
3. `ProjectState.md`, `Data.md`, `Experiments.md`: only the ones whose facts changed.
4. `Decisions.md`: only if someone decided something this session; record it with date and name.

If a person tells you a fact, preference or decision in chat, it goes in the matching file in the
same turn. A decision that exists only in a conversation is lost.

## Roles

- **Owner** (`Zuraxy`): product, architecture, UI, anything user-facing, scope, and data rights.
  Makes the final call on every open question in `Decisions.md`.
- **Collaborator** (the friend whose laptop runs everything): all of the project's processing
  runs on their laptop, one job at a time (owner, 14 Dec 2026), and they work the backlog in its
  work order. Decides hardware, batch sizes and model variants *within* D2/D4, and records each
  choice in `Decisions.md`. Anything else goes to the owner as an open question.
- **Agents** do the engineering. They never choose a product or architecture question; they
  write it into `Decisions.md` → Open questions with options and a recommendation, then ask.

## Git

**Agents never commit, push, merge, rebase, cherry-pick or revert.** The humans make every
commit. A hook (`.claude/hooks/block-git-writes.sh`) blocks these commands. Leave changes in the
working tree, list them, and offer a commit message.

- One branch per person (`owner/<topic>`, `collab/<topic>`); merge to `main` by pull request.
- Run `git status` before relying on a worktree: uncommitted work is not in one.
- Never commit audio, stems, model weights or the `library/` store (all gitignored). Data moves
  with `rdj handover` / `rdj merge`, described in [Data.md](Data.md).
- `CHANGELOG.md` conflicts: keep both entries, newest first. That is the whole fix.

## Agent tiers

Backlog items carry a tier. The split is by how far a mistake would spread.

- **`[S]` Sonnet**: one module, the recipe is written in the item, the tests are obvious. If the
  code doesn't match the recipe, stop and write down what differs; don't improvise a design.
- **`[O]` Opus**: cross-cutting work, such as the plan schema, store/stamp format, the
  `MusicEngine` contract, the renderer, or anything spanning `web/` and `engine/`. State the
  invariants and list every caller before writing code.
- **`[GPU]`**: needs a CUDA machine; the collaborator runs it and records it in `Experiments.md`.
- **`[DECIDE Qn]`**: blocked on an open question in `Decisions.md`.
- **Audits**: a stronger model, occasionally. An audit writes a note and backlog rows; it doesn't fix.

## Definition of done

1. **Test first** where behavior changes: a failing test, then the minimal fix.
2. **Gates green** for every stack you touched (below). Never leave the tree red; a known bug you
   aren't fixing becomes an expected-failure test plus a backlog row.
3. **Memory files updated** (end-of-work list above).
4. **Report plainly**: what changed, what you ran, and what you didn't verify (e.g. "not run on GPU").

## Gates

```
cd web && npm run verify          # lint + typecheck + vitest + next build
cd engine && uv run pytest -q && uv run ruff check . && uv run ruff format --check .
cd engine && uv run rdj doctor    # machine setup, GPU, codecs, paths
```

The engine runs in WSL2/Linux (D9). The light commands (`rdj handover`, `rdj merge`, tests) also
work from Windows PowerShell.

## Rules

- **Boundaries.** UI → Route DJ app state → `MusicEngine` contract → engine implementation
  (`MockMusicEngine` today, API-backed later). Visual components never import fixtures or the
  engine's internals.
- **Models output plans, never audio** (D3). Only the deterministic renderer produces sound.
- **Analysis results are stamped** `{analyzer, version, model, source_hash, params}` (D10). Change
  an analyzer's output → bump its `version`. Never hand-edit `library/` JSON; corrections go in
  that track's `overrides.json`.
- **Never read audio into context.** Inspect metadata, JSON and CSVs; use scripts for audio.
- **Notes go in `notes/`**, one per piece of work, dated and short. No prompt files, handoff
  files or progress logs: tasks live in `Backlog.md`, decisions in `Decisions.md`.
- **Match the file you are in; don't reformat** unrelated code. Reformat-only diffs hide real changes.

## Things that look editable and are not

- **Earlier `CHANGELOG.md` entries, existing notes, `Decisions.md` entries.** Records: add a new
  entry or an amendment instead.
- **`notes/archive/`.** Frozen history of the July 2026 knowledge base.
- **`songs/manifest.csv`, `reels/collection.json`, `reels/metadata.csv`.** Source inventories
  produced by earlier exports; regenerate them with the scripts named in `Data.md`, never by hand.
- **`library/**` analysis JSON and stems.** Produced by `rdj analyze`; see the stamp rule above.

## Layout

```
web/       Next.js 16 UI (compass, route strip, player), MockMusicEngine    → web/CLAUDE.md
engine/    Python 3.11 `rdj` CLI: ingest, store, analyzers, handover/merge  → engine/CLAUDE.md
notes/     research/, audits/, experiments/, archive/ (non-authoritative)   → notes/README.md
songs/     local music library + manifest.csv        (gitignored, see Data.md)
reels/     reference Instagram DJ reels              (gitignored except 2 inventories, see Data.md)
library/   engine analysis store                     (gitignored, see Data.md)
.claude/   shared settings, hooks, launch config     (settings.local.json is personal)
```

Personal preferences go in `CLAUDE.local.md` or `.claude/settings.local.json`, both gitignored.
Never put shared rules there.

## DJ subject-matter reference

For DJ technique research, planner reasoning, recipe annotation and listening rubrics, start
with [the comprehensive DJ technique handbook](notes/research/2026-12-15-dj-technique-handbook.md)
(requested 15 Dec 2026). It is a single long-form research reference, an explicit exception to
the usual short-note convention. Keep its source evidence, original synthesis, suggested
parameters and project snapshot distinct. It does not approve architecture or change D1-D13.
Do not treat an eight-bar grid, a key tag, a tempo fold or a clean critic score as proof that a
transition works musically. Research does not establish that this session listened to or
validated the project's audio.
