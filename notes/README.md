# notes/

Research, audits, experiment write-ups and the archive. This is working material: useful to
read, never authoritative. If a note and a root document disagree, the root document wins
([CLAUDE.md](../CLAUDE.md), [Decisions.md](../Decisions.md), [ProjectState.md](../ProjectState.md),
[Backlog.md](../Backlog.md)).

## Rules

- **One note per piece of work**, named `YYYY-MM-DD-topic.md`, in the folder that fits.
- **A note is a record.** Once written it isn't edited. If it turns out wrong, write a newer note
  that says so.
- **A note is not a task list.** Work goes into `Backlog.md`, decisions into `Decisions.md`, run
  numbers into `Experiments.md`. A note may be linked from those as the reasoning.
- **Keep it short:** findings, evidence, sources, what was not checked. No copied command output,
  no prompt or handoff files.
- Read a note only when a task points at it.

## Index

### research/

| Note | What it is |
| --- | --- |
| [2026-12-18-v4-analysis-and-implementation-plan.md](research/2026-12-18-v4-analysis-and-implementation-plan.md) | RES-008. V3 analysis, v4 implementation design for Claude Opus 5.5, E34 split audit, 3–5 controlled tuning rounds and the expected v5 report |
| [2026-12-16-engine-and-local-listening-plan.md](research/2026-12-16-engine-and-local-listening-plan.md) | RES-006 implementation specification for Claude Opus 5.5. Engine, private three-way review, feedback analysis, training and validation |
| [2026-12-16-musical-judgment-and-arena.md](research/2026-12-16-musical-judgment-and-arena.md) | RES-005 links the full handbook and E23 to E24 and Arena validation. RES-006 adds seven fresh listening judgments and requester feedback in a dated E25 amendment |
| [2026-12-15-dj-technique-handbook.md](research/2026-12-15-dj-technique-handbook.md) | Comprehensive DJ SME reference requested on 15 Dec and extended on 16 Dec: 177 foundation/technique cards, 12 hypothetical recipes, 76 source references, musical prerequisites and failure modes, safe-versus-bold pair selection, evidence-derived overlap, metrical-hypothesis beatmatching, learnable transition grammar, genre/event contexts, Route DJ capability boundaries, annotation and evaluation guidance. A requested long-form exception to the short-note convention; research and proposals, not architecture approval or audio validation |
| [2026-11-29-repo-structure.md](research/2026-11-29-repo-structure.md) | Why the repo is organized this way: the ChessMayhem convention, official Claude Code/AGENTS.md/Kiro guidance, and the two-person additions |
| [2026-11-29-free-gpu-options.md](research/2026-11-29-free-gpu-options.md) | Kaggle T4 x2 vs Colab vs Modal for the heavy tier; TPUs don't fit; P100 unsupported by the cu128 build |
| [2026-12-14-reel-benchmark-plan.md](research/2026-12-14-reel-benchmark-plan.md) | The collaborator's plan for the reel benchmark: identify the songs in each reel by lyrics (ENG-008), the hit@10 + cut accuracy metric (ENG-009), a first ranker, and the questions that went to the owner |
| [2026-12-14-arena-and-scrandle.md](research/2026-12-14-arena-and-scrandle.md) | How arena.ai and scrandle.com work, tried on 14 Dec, and the arena designed from them for Route DJ (D13): the vote record, the leaderboard math, the learning loop, pitfalls |
| [2026-12-14-owner-pickup.md](research/2026-12-14-owner-pickup.md) | The owner's decisions of 14 Dec, the work order and why it runs in that order, one machine for everything. Written for the collaborator's Claude |
| [2026-12-15-engine-state-and-directions.md](research/2026-12-15-engine-state-and-directions.md) | The engine as of 15 Dec in detail: the light tier, `rule-1` and `rule-2`, the moves, style embeddings, the critic, the reel benchmark, the tuning and its numbers, what is unverified, and directions from the owner's guidance (as options, not orders). The place to start when picking up the engine |

### audits/

| Note | What it is |
| --- | --- |
| [2026-12-17-v3-listening-and-learning.md](audits/2026-12-17-v3-listening-and-learning.md) | ENG-055 / E33. Listening evidence, handover design, song selection and learning proposal |
| [2026-12-17-v3-first-pass.md](audits/2026-12-17-v3-first-pass.md) | RES-007. Independent first impressions before individual feedback, with limitations |
| [2026-12-16-listening-audit.md](audits/2026-12-16-listening-audit.md) | RES-004 / E23. Timed listening notes on 16 previews and 24 selected reels, three controlled changes and five same-song comparisons |
| [2026-07-26-initial-frontend-audit.md](audits/2026-07-26-initial-frontend-audit.md) | The July audit of the UI prototype (accessibility, state, dependencies) |

### experiments/

Write-ups for runs in [Experiments.md](../Experiments.md) that need more than a table row.

| Note | What it is |
| --- | --- |
| [2026-12-01-language-survey.md](experiments/2026-12-01-language-survey.md) | E6: the lyrics language of each track, window by window, as evidence for Q6 |
| [2026-12-16-rule3-and-listening-room.md](experiments/2026-12-16-rule3-and-listening-room.md) | E26: rule-3 against rule-2, the seven listening pairs, how to listen, and what learning still needs |
| [2026-12-02-lyrics-reference-pilot.md](experiments/2026-12-02-lyrics-reference-pilot.md) | E8: WhisperX transcripts against LRCLIB lyrics on 50 songs, for Q7 and ENG-023 |
| [2026-12-18-v4-round-1.md](experiments/2026-12-18-v4-round-1.md) | E35, E36: what `rule-4` changes, how Round 1 was made and checked, and what speaks against it. Listeners read it after answering |

### archive/

| Folder | What it is |
| --- | --- |
| [2026-07-26-knowledge-base/](archive/2026-07-26-knowledge-base/) | The original `agentsKnowledgeContextBase/`: the full 489-line `AboutProject.md`, `ImplementationPlan.md` (UI-001…014 and the first ENG plan), `Catalog.md`, audit template, and the initial UI build prompt. Frozen; links inside assume the old location |
