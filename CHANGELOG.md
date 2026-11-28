# Changelog — Route DJ

What was done, by date, **newest first**. **Append-only:** add a dated entry at the top when work
lands; never edit or delete an earlier entry, even to correct it. Add a new entry that says
what changed instead. Each entry says who did it (person + model), what changed, why, and the
gate result. Current state is in [ProjectState.md](ProjectState.md).

Entries before 2026-11-29 were written under the old `agentsKnowledgeContextBase/` system and use
its versioned headings. They are kept as written (only their order was flipped to newest first),
so their relative links point at the old locations listed in `notes/archive/2026-07-26-knowledge-base/`.

---

## 2026-11-29 — Repository restructure: the repository is the memory (owner + Claude Opus 5.5)

Owner decisions (29 Nov, Decisions.md register): adopt the ChessMayhem convention, move the UI
into `web/`, and both people use Claude Code.

- **Layout:** the Next.js app moved to `web/` with `git mv` (history kept), plus a `web/package.json` `verify` script.
- **Memory files:** root `CLAUDE.md` is now the working agreement (memory table, session start and end, roles, git rules, agent tiers, done, gates). `AGENTS.md` only points to it.
- **Moved and renamed:** `AboutProject.md` → `AboutProjectContext.md` (trimmed from 489 to ~115 lines; original archived). `ArchitectureDecisions.md` → `Decisions.md` (plus a register of dated decisions with names, and open questions Q1–Q5). `Changelog.md` → `CHANGELOG.md` (newest first).
- **New files:** `Backlog.md` (replaces the task lists of `ImplementationPlan.md`), `Experiments.md` and `Data.md`.
- **Notes:** `notes/` holds research, audits, experiments and archive (dated, immutable). The old knowledge base, `ImplementationPlan.md`, `Catalog.md` and `Prompts/` are archived in `notes/archive/2026-07-26-knowledge-base/`.
- **Nested `CLAUDE.md` files:** `web/CLAUDE.md` and `engine/CLAUDE.md`, which load only when working in that stack.
- **Shared Claude Code config:**
  - `.claude/settings.json` runs a PreToolUse hook (`.claude/hooks/block-git-writes.sh`) that blocks agent commits, pushes, merges, rebases, cherry-picks and reverts.
  - Read is denied on audio files.
  - `.claude/launch.json` holds the web dev server.
- **`.gitignore`:** adds `CLAUDE.local.md`.
- `songs/manifest.rebuilt.csv` copied next to the original (open question Q1).

Gates: `web` `npm run verify` green from `web/` (lint, typecheck, 15 tests, build). Engine
unchanged (11 tests, 26 Nov). Hook tested with sample tool inputs.

## 0.6.0-engine-heavy-tier — 2026-11-26

### Logical commit: feat(engine): scaffold engine and portable heavy-tier batch job

#### Added

- `engine/` uv project (Python 3.11; universal lock for Linux and Windows; `cu128` and `cpu` PyTorch extras) with the `rdj` CLI: `doctor`, `ingest`, `status`, `analyze`, `handover`, `merge`.
- Store with per-analyzer stamps, staleness checks, atomic writes, and sha256-guarded cross-machine merge.
- Demucs stems analyzer and WhisperX word-timestamped lyrics analyzer, run as resumable sequential passes with run logs and benchmark projection.
- `engine/scripts/setup-wsl.sh` and a GPU-machine guide in `engine/README.md`.

#### Changed

- MVP scope measured at 1,428 tracks (D8 amendment).

#### Fixed

- ~8% of manifest paths don't match sanitized on-disk names; these are now resolved through the ID3 `WOAS` Spotify tag.

#### Validation performed

- `pytest`: 11 passed. `ruff check` and `ruff format`: clean.
- End-to-end CPU run on one real track: stems + aligned lyrics, resume, and staleness verified.
- Real-library handover dry-run on Windows: 1,428 tracks, 4.8 GB.
- Not yet run on an NVIDIA GPU.

## 0.5.0-engine-architecture — 2026-11-26

### Logical commit: docs: record engine architecture decisions

#### Added

- `ArchitectureDecisions.md` with twelve engine decisions: two-tier analysis, reels as recipes, algorithmic planner with a benchmark-gated optional LLM, Python segment renderer, primitive and move vocabulary, hybrid reel ID, the ~900-track MVP scope, WSL2 runtime, track store, lens-based Move-first compass, and tracer-bullet-first ordering.
- Phase 2 engine milestones (ENG-001 to ENG-016) in `ImplementationPlan.md`.

#### Changed

- `ProjectState.md` next step now points to engine milestone M0.
- Catalog reading order includes the decision log.
- `.gitignore` excludes `songs/` and the future `library/` store.

#### Validation performed

- Documentation review only; no code changed.

## 0.4.0-validation — 2026-07-26

### Logical commit: test: validate and refine Route DJ prototype

#### Added

- Focused tests for initial session, candidate selection, queueing, duplicate prevention, wildcard selection, play/pause, route advancement, Add Next search and empty state, reset, export, and reducer transitions.
- Initial formal frontend audit with categorized severity and disposition.
- Complete README with scope, setup, commands, architecture, keyboard controls, documentation system, limitations, deferred work, and next phase.

#### Changed

- Refined candidate prominence so the initial canvas preserves the reference’s cardinal/diagonal hierarchy.
- Tightened laptop/tablet axis placement, player density, and route-strip scrolling.
- Adapted mobile header placement, default-collapsed routing guide, player grid, scroll padding, and overflow behavior.
- Improved modal focus entry/return, keyboard queueing, mock failure feedback, search race handling, and no-queue playback completion.

#### Fixed

- Removed desktop route-strip scrollbar chrome while retaining horizontal access.
- Removed accidental mobile page overflow.
- Prevented the mobile guide from covering the central artwork on initial load.
- Prevented a completed unqueued track from repeatedly attempting advancement.

#### Validation performed

- `npm run lint`: passed.
- `npm run typecheck`: passed.
- `npm run test`: passed, 15 tests across 4 files.
- `npm run build`: passed with static prerendering.
- Production browser console: no warnings or errors on cold load.
- Rendered inspection completed at 1440, 1024, 768, and 390 pixel widths.
- Candidate selection, queue insertion, transition preparation, and route promotion verified in the browser.

## 0.3.0-behavior — 2026-07-26

### Logical commit: feat: add interactive mock music journey

#### Added

- Typed `MusicEngine` interface and replaceable deterministic `MockMusicEngine`.
- Centralized reducer state for sessions, candidates, queue, playback, transition preparation, feedback, errors, and debug state.
- Candidate selection and relationship explanation, duplicate-safe queueing, route removal/reordering, wildcard selection, Add Next search, player simulation, advancement/recentering, reset, keyboard help, and JSON export.
- Loading, empty, controlled failure, preparation, ready, disabled, and confirmation states.
- Calm Framer Motion entrance, selection, queue, promotion, connector, and pan/recenter behavior with reduced-motion support.

#### Changed

- Route updates now flow through the engine boundary rather than fixture imports in UI components.

#### Fixed

- Distinguished the centered current-track accessible name from the route-strip current item.

#### Validation performed

- Strict typecheck passed.
- ESLint passed.
- Vitest passed: 15 tests across 4 files.

## 0.2.0-interface — 2026-07-26

### Logical commit: feat: implement Route DJ visual interface

#### Added

- Responsive Next.js App Router experience with branding, route strip, spatial recommendation constellation, current/candidate cards, axes, guide, wildcard, and persistent player.
- CSS design tokens for warm surfaces, borders, type, directional colors, compatibility scale, shadows, spacing, radii, and motion.
- Eighteen fictional tracks with locally rendered abstract artwork.
- Desktop, laptop, tablet, and mobile layout foundations.

#### Changed

- Replaced the empty repository shell with a product-specific music-navigation interface.

#### Fixed

- Pinned TypeScript 6.0.3 and ESLint 9.x after identifying incompatibility in the newest major releases.

#### Validation performed

- Strict typecheck passed.
- ESLint passed.

## 0.1.0-foundation — 2026-07-26

### Logical commit: chore: establish project foundation and agent knowledge base

#### Added

- Canonical agent knowledge-base structure and operational root entry points.
- Stable Route DJ product north star in the required location.
- Three-slice implementation plan with task-level acceptance criteria.
- Audit and prompt-retention conventions.

#### Changed

- Project status now identifies the frontend-only prototype as the active phase.

#### Fixed

- Corrected the knowledge-base directory name to the required `agentsKnowledgeContextBase`.

#### Validation performed

- Verified repository contents and reviewed the supplied visual reference.
- Confirmed required knowledge files and reading-order links.
