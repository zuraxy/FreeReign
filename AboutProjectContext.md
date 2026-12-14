# About Route DJ

The stable brief: what this project is and why. It changes rarely, and only by the owner. For
what is built today see [ProjectState.md](ProjectState.md); for how to work here see
[CLAUDE.md](CLAUDE.md); for every decision see [Decisions.md](Decisions.md). The original
long-form brief (July 2026) is archived in
`notes/archive/2026-07-26-knowledge-base/AboutProject.md`.

## What it is

Route DJ is an AI-assisted DJ for a personal music library. The current song sits at the
center of a **compass** of next-track options. The listener picks a direction, and the system
plans and renders the transition into the next song: a phrase-aligned blend, a **wordplay** or
**toneplay** cut on a shared word or note, or eventually a **mashup** (one song's vocals over
another's instrumental). The session becomes a visible route through music.

The reference for quality is a saved collection of Instagram DJ reels (`reels/`): short,
convincing transitions and mashups of mostly 2010s pop/EDM, hip-hop/R&B and some OPM.

## North star

> Let a listener steer the musical direction of a continuous session without needing to know
> DJ tools, while the system quietly does the technical work.

The human chooses direction and the next destination. The system proposes viable options,
prepares the transition and explains why it works. Route DJ is **AI-assisted, not AI-controlled**.

## What it has to be

- **Convincing transitions first.** The biggest risk is not the UI; it's transitions that sound
  wrong. Prefer a simple transition done well over a clever one done unreliably.
- **Honest.** Every recommendation can explain itself (shared word, key, BPM change, energy).
  Low confidence and failure are shown, with a safe fallback (`echo_out`).
- **Local and personal.** It runs on the owner's own files (MP3/FLAC), with no streaming APIs
  for audio. The recordings are copyrighted and for personal use only.
- **Learnable.** The reels are turned into structured "recipes" that serve as the benchmark, and
  the listener's 👍/👎 is the long-term reward. Models output plans, never audio.
  **Since 14 Dec 2026 (owner, D13):** blind A/B votes on rendered transitions, collected in an
  arena, are the main benchmark and the main reward. The 👍/👎 is a second signal, and the reels
  are the cold-start check.

## Ambition order (D1)

1. **Mashups**: the aspiration, built last.
2. **Transitions**: the core.
3. **Selection**: the compass, the base layer.

## Core loop

1. A song plays at the center of the compass.
2. Candidates appear around it, each reachable by at least one viable transition plan.
3. Each card says how it differs and which move gets there.
4. The listener picks one; it is queued and its transition is prepared (rendered ahead of time).
5. Playback stitches A → rendered transition → B; B becomes the new center.

## Compass (D11)

Each axis is a pluggable **lens**; the "AI Route Mode" picks a preset.

- **Move-first** (default): N = mashup, E = wordplay/toneplay, W = smooth blend, S = cut/echo-out.
- **Time Machine**: throwback ↔ current × anthem ↔ deep cut.
- The original **energy × exploration** model (N higher energy, S lower, W safer, E more
  exploratory) remains a valid preset.

## Design principles

1. **Direction before detail.** Show where a choice takes the session; metrics support it.
2. **Continuous context.** Past, current and queued songs read as one route.
3. **Explainable recommendations.** No unexplained score presented as truth.
4. **Human direction, machine assistance.** The system proposes and prepares; the listener decides.
5. **Calm motion.** Motion explains selection, queueing and recentering, never spectacle.
6. **Honest states.** Loading, analysis, preparing, ready, low confidence, failure, fallback.
7. **Progressive complexity.** Usable without knowing Camelot keys, phrasing or beat grids.

Personality: calm, premium, intelligent, exploratory, musical. Not a cockpit, not a nightclub
poster, not a DAW.

## Scope

In scope, by phase: the compass UI (built, mock data), the engine's analysis (stems and lyrics
built), planner, renderer, API, the arena (D13), reel benchmark, feedback capture, then mashups
and a learned ranker. OPM is a deliberate phase-2 genre (D8).

Out of scope unless the owner changes it: a DAW, pro-deck replacement, music production, social
features, a streaming service, public distribution of audio, renders or trained models.

## Who works on it

- **Owner** (`Zuraxy`): product and architecture decisions, the UI, every commit to `main`.
- **Collaborator**: a friend with an RTX 4060 laptop who runs the GPU analysis and, later,
  training. **Since 14 Dec 2026 (owner):** all of the project's processing runs on that laptop,
  one job at a time.
- **AI agents** (Claude Code for both people) do most of the engineering. They do not remember
  between sessions, so **the repository is the memory** (see [CLAUDE.md](CLAUDE.md)).

## Vocabulary

| Term | Meaning |
| --- | --- |
| Track, song | One unique recording, keyed by its Spotify track ID. A song in several playlists is one track |
| MVP set | The 1,428 tracks of Bar/Club Party + Night Drive (+ reel songs) that get full analysis (D8) |
| Party set | The MVP route since 14 Dec 2026 (Q4, D8 amendment): both Bar/Club Party lists and the reel songs. Night Drive stays analyzed but leaves the route |
| Arena, battle | A page where a listener hears two rendered transitions blind and votes for one. Each pair is a battle. The votes rank the planners and train the reward model (D13) |
| Light tier / heavy tier | Cheap per-track analysis (beats, key, energy…) vs GPU analysis (stems, lyrics) (D2) |
| Stems | Separated vocals and instrumental (Demucs), stored as Opus |
| Stamp | `{analyzer, version, model, source_hash, params}` on every analysis result; decides freshness (D10) |
| Move | A named transition technique (`echo_out`, `cut`, `wordplay_cut`, `toneplay_cut`, `blend`, `vocal_over`, `stem_swap`) built from mixer **primitives** (D6) |
| Plan | A chain of 1–3 moves with parameters; what the planner outputs and the renderer executes |
| Recipe | A plan reverse-engineered from a reel; the benchmark's ground truth (D3) |
| Lens, preset | A compass axis scoring function; a mapping of lenses to N/S/E/W (D11) |
| Handover / merge | Moving audio to the GPU machine and bringing analysis back (`rdj handover`, `rdj merge`) |
