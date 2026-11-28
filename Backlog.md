# Backlog — Route DJ

All open work, in order within each section. How to work an item is in [CLAUDE.md](CLAUDE.md).

**Rules.**
- **Never delete a row.** Set its status to `done`, `dropped` or `superseded`, with a date.
- **Claim before you start.** Put `owner` or `collaborator` in *Claimed by*.
- **Add a row the moment work comes up**, with a source, so nothing lives only in someone's head.
- **A long recipe** goes in a dated note, linked from the row.

**Tiers:** `[S]` Sonnet · `[O]` Opus · `[GPU]` needs CUDA (collaborator) · `[DECIDE Qn]` blocked on an open
question in [Decisions.md](Decisions.md) · `[OWNER]` needs the owner's hands (accounts, approvals, hardware).

**Status:** `idea` · `todo` · `doing` · `done` · `dropped` · `superseded`

## Engine: now

| ID | Item | Tier | Owner | Claimed by | Status |
| --- | --- | --- | --- | --- | --- |
| ENG-010a | **GPU benchmark.** On the collaborator's laptop: `setup-wsl.sh`, `rdj ingest`, `rdj analyze --benchmark`. Record per-track time, GPU memory and projected total in `Experiments.md`; answer Q3 (Demucs model) | GPU | collaborator | — | todo — needs the handover drive (ENG-010c) |
| ENG-010b | **Full heavy run** of the 1,428-track MVP set (stems, then lyrics), resumable; return `library/` | GPU | collaborator | — | todo — after ENG-010a |
| ENG-010c | **Handover drive:** `uv run rdj handover --dest <drive>` (manifest + 1,426 MVP files, 4.8 GB) | OWNER | owner | — | todo |
| ENG-010d | **Merge results back:** `rdj ingest`, `rdj merge --from <drive>/library`; check `rdj status` | S | owner | — | todo — after ENG-010b. Needs ~10.5 GB free on the target disk |
| ENG-004 | **Light-tier analyzers:** beats/downbeats (beat_this), BPM, key (essentia), LUFS, structure, energy features, Discogs-EffNet embeddings, all stamped. Acceptance: runs on the MVP set; 20-track spot check | O | — | — | todo |
| ENG-003b | SQLite + sqlite-vec index, rebuildable from `library/` JSON | S | — | — | todo |

## Engine: M1 tracer bullet (D12)

| ID | Item | Tier | Owner | Claimed by | Status |
| --- | --- | --- | --- | --- | --- |
| ENG-005 | Plan schema (moves → primitives, D6); `echo_out` + `cut`; phrase-aligned exit/entry enumerator; rule scoring; templated "why". `rdj plan A B` | O | — | — | todo |
| ENG-006 | Segment renderer: pedalboard FX, Rubber Band stretch with tempo ramp, loudness match; `rdj mix A B` preview WAV | O | — | — | todo |
| ENG-007 | FastAPI service implementing enough of `MusicEngine`; `ApiMusicEngine` in `web/` behind a flag; gapless Web Audio playback of A → segment → B | O | — | — | todo |

## Engine: M2 reel benchmark (D3, D7)

| ID | Item | Tier | Owner | Claimed by | Status |
| --- | --- | --- | --- | --- | --- |
| ENG-008 | Reel identification: caption parsing + stem-based tempo-invariant matching → owner review UI; export the missing-songs list. OCR of on-screen text is a strong extra signal (track names, BPM, key, bar counts seen in reels) | O | — | — | todo |
| ENG-009 | Recipe extraction (align reels to library tracks → plans), recreation benchmark, per-stem residual coverage metric | O | — | — | todo |
| DATA-1 | Download the reel songs missing from the library (list from ENG-008) with the `spotify-library` skill | OWNER | owner | — | todo — after ENG-008 |

## Engine: M3–M5

| ID | Item | Tier | Owner | Claimed by | Status |
| --- | --- | --- | --- | --- | --- |
| ENG-011 | Lyric/phoneme index; `wordplay_cut` + `toneplay_cut`; measured on the benchmark | O | — | — | todo |
| ENG-012 | Lenses + presets (Move-first, Time Machine); plan-gated compass; mashability pair table (D11) | O | — | — | todo |
| ENG-013 | Feedback capture (👍/👎, skips, picks) stored against the plans that produced them | S | — | — | todo |
| ENG-014 | `blend` + `loop_extend`, then `vocal_over` (mashups) | O | — | — | todo |
| ENG-015 | Ranker v1 (recipes + near-miss negatives + feedback); replaces rule scoring only if it wins the benchmark | O, GPU | collaborator | — | todo |
| ENG-016 | LLM judge experiment (local Qwen/Llama or Groq free tier); ships only if it beats ENG-015 (D4) | O, GPU | collaborator | — | idea |
| ENG-017 | OPM phase 2: Tagalog lyrics alignment, rubato-safe moves, karaoke context (D8) | O | — | — | idea |

## Infrastructure and collaboration

| ID | Item | Tier | Owner | Claimed by | Status |
| --- | --- | --- | --- | --- | --- |
| INF-1 | Kaggle runner: `rdj analyze --shard k/n`, a notebook (install, one process per T4, save `library/` as output, resume from the previous output) | O | — | — | todo — [DECIDE Q2] |
| INF-2 | `.github/CODEOWNERS`: `engine/` and `Experiments.md` → collaborator, rest → owner; branch protection on `main` | OWNER | owner | — | todo — [DECIDE Q5] |
| INF-3 | Replace `songs/manifest.csv` with `songs/manifest.rebuilt.csv` | OWNER | owner | — | todo — [DECIDE Q1] |
| INF-4 | Free the owner's WSL test environment (~5 GB: `~/.venvs/rdj`, `~/.cache/uv`, `~/rdjtest`, `~/rdjmini`, model caches) and compact the WSL disk, before merging results back | OWNER | owner | — | todo |
| INF-5 | Root `verify` that runs both stacks' gates in one command | S | — | — | idea |
| INF-6 | Optional Stop hook that reminds the agent to update the memory files before finishing | S | — | — | idea |

## Web UI

| ID | Item | Tier | Owner | Claimed by | Status |
| --- | --- | --- | --- | --- | --- |
| WEB-1 | Usability study: directional comprehension, comparison, select-to-queue, route advancement | OWNER | owner | — | todo — from July ProjectState |
| WEB-2 | Automated axe checks and a manual screen-reader pass | S | — | — | todo — from July audit |
| WEB-3 | Full focus trap in overlays | S | — | — | todo — from July audit |
| WEB-4 | Serialize or tag overlapping async engine commands before `ApiMusicEngine` lands | O | — | — | todo — before ENG-007 |
| WEB-5 | Visual regression coverage once the layout stabilizes | S | — | — | idea |
| WEB-6 | Watch Next.js releases for patched PostCSS/Sharp transitive dependencies | S | — | — | todo |
| WEB-7 | Compass copy and cards for the Move-first preset (move badge, "why" text) | O | — | — | todo — with ENG-012 |

## Done

| ID | Item | Done |
| --- | --- | --- |
| UI-001…014 | Frontend prototype (see `notes/archive/2026-07-26-knowledge-base/ImplementationPlan.md`) | 26 Jul 2026 |
| ENG-001 | `engine/` uv project, `rdj` CLI, doctor, WSL setup script | 26 Nov |
| ENG-002 | Ingest + track identity, ID3 `WOAS` fallback for sanitized names | 26 Nov |
| ENG-003a | Store, stamps, staleness, atomic writes, overrides read path, merge | 26 Nov |
| ENG-010 (code) | Portable heavy-tier batch job, verified end to end on CPU with one real track | 26 Nov |
| REPO-1 | Restructure: the repository is the memory, `web/` move, shared `.claude/` config | 29 Nov |
