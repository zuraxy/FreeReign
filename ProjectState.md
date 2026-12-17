# Project state — Route DJ

What is implemented and where it runs. **Last updated: 2026-12-17.** History is in
[CHANGELOG.md](CHANGELOG.md); open work in [Backlog.md](Backlog.md); data locations in
[Data.md](Data.md); run results in [Experiments.md](Experiments.md). Update this file whenever a
feature lands, a gate count changes or a run finishes.

## Where it stands

| | |
| --- | --- |
| Phase | Engine phase. The UI prototype is done (mock data). **The heavy tier has run on the full MVP set** (1 Dec): stems and lyrics for all 1,428 tracks, in the collaborator's WSL library. All processing runs on that laptop (owner, 14 Dec), and whether results come to the owner's laptop at all is Q13 (ENG-010d). **Lyrics finalized (6 Dec):** official text on 1,379 of 1,419 tracks with a reference (E12) |
| Code | `main` at `00059c3` (restructure, `web/` + `engine/` split, committed and pushed). `collab/official-lyrics` adds `b155159` (6 Dec: the watchdog, language survey, lyrics overrides, official lyrics (Q7) and merge changes, with their tests and docs), and a pull request to `main` was opened for it. `collab/reel-identify` adds `62968b5` on top (14 Dec: reel identification by lyrics, ENG-008, and the write-ups of Q8 to Q12). `owner/pickup` starts from `collab/reel-identify` and adds the owner's decisions of 14 Dec: D13 and the work order. `rdj status` in the collaborator's WSL clone showed stems and lyrics 1,428/1,428 fresh (6 Dec) |
| Next | **Work order (owner, 14 Dec):** there is no timeline (Q11). The work runs one item at a time on the collaborator's laptop, in the order in [Backlog.md](Backlog.md), "Work order": the light tier on the party set (ENG-004), the plan schema and OPM route rules (ENG-005, ENG-025), the renderer (ENG-006, the first transitions to listen to), playback in the app (WEB-4, ENG-007), then Arena v0, where blind A/B votes start (WEB-8, ENG-026, ENG-027, D13). Reel identification (ENG-008) is paused at stems 141/141 and lyrics 29/141 (E13) and resumes after the arena, for the baseline. The dated timeline of 6 Dec is withdrawn. Why: `notes/research/2026-12-14-owner-pickup.md` |
| Quality | `web`: `npm run verify` green (17 Dec; 26 tests, 11 of them the song ranker's, run on a Linux copy). `engine`: 90 tests, ruff clean (14 Dec, run in WSL). **GPU benchmark passed** on the RTX 4060 (29 Nov, E3); **full run complete** (1 Dec, E4/E5) |
| Machines | All processing runs on the collaborator's laptop, one item at a time (owner, 14 Dec). Its GPU is recorded as an RTX 4060 8 GB (E3, D2 amendment). The owner called the laptop "4090 and all that" on 14 Dec, so the collaborator confirms the spec and amends D2 if it changed. The owner's laptop runs no processing. How the owner and listeners hear the output is Q13 |

## Architecture

```
web/ (Next.js UI) → Route DJ app state (reducer/selectors) → MusicEngine contract
                                                            → MockMusicEngine (today)
                                                            → ApiMusicEngine → FastAPI in engine/ (planned, ENG-007)
engine/ (Python, WSL2): manifest → ingest → library/ store → analyzers (stamped) → planner → renderer (planned)
```

Decisions behind it: [Decisions.md](Decisions.md) D1–D13.

## Implemented

**Web UI (`web/`, July 2026).** Next.js 16 App Router, strict TypeScript, Tailwind, Framer Motion.
- **Layout:** desktop compass with route strip, current track and candidate cards A–H, axes, routing guide, wildcard, player bar. Mobile gets a scroll-snap candidate rail.
- **State:** a typed `MusicEngine` contract, a deterministic `MockMusicEngine`, and a pure reducer with selectors.
- **Interactions:** selection and queueing, Add Next search, simulated playback, route advancement, export, keyboard help, plus loading, empty, failure and preparation states.
- **Not real yet:** 18 fictional tracks and simulated playback. No audio is played and no real recommendation is made.

**Engine (`engine/`, 26 Nov).** Python 3.11, `uv`, runs in WSL2. CLI `rdj`:
- **`ingest`:** `songs/manifest.csv` → `library/<spotify_id>/track.json`. It dedupes, picks a primary file and hashes it with sha256. It resolves sanitized file names through the ID3 `WOAS` Spotify tag.
- **`analyze`** (heavy tier):
  - Demucs stems (vocals + instrumental, ~124 kbps Opus), then WhisperX word-timestamped lyrics on the vocal stem.
  - Runs as sequential passes and is resumable.
  - Each result is stamped, a failing track doesn't stop the batch, runs are logged, and `--benchmark` projects the total time.
- **`handover` / `merge`:** move audio to the GPU machine and bring results back, with a sha256 check.
- **`doctor`, `status`.** Plus `engine/scripts/setup-wsl.sh` and a GPU-machine guide in `engine/README.md`.
- **`scripts/heavy_watchdog.py`** (29 Nov): supervises a long `rdj analyze` run. It restarts the run on a stall (10 min), a failure streak (5) or a crash, pins `--device cuda`, and exits 75 when WSL needs `wsl --shutdown`. A PowerShell one-liner in the README handles that reset.
- **`scripts/reel_identify.py`** (14 Dec, ENG-008, paused): registers the 141 reels as tracks in `library/_reels/`, runs stems and lyrics on them (`prepare`, `analyze`, resumable), and finds the library songs in each reel by their lyrics (`match`). Run so far: stems 141/141, lyrics 29/141, `match` not run (E13).

**Song ranking library (`web/lib/song-ranking/`, 17 Dec, POLL-0).** The ranker for the planned song poller: Bradley-Terry with a prior, a party bar, a left-bias term, intervals, rank ranges and pair choice. Pure TypeScript with tests and a simulation (E14); Lean 4 proofs in `proofs/song-ranking/`. There is no page, vote store or song list yet (POLL-1 to POLL-5, waiting on Q14 and Q15). Method and build guide: `notes/research/2026-12-17-song-poller.md`.

## Not started

- Light-tier analyzers (beats, key, structure, energy, embeddings), the SQLite index, the planner, the renderer, the API, the reel metric (ENG-009), the arena (D13), feedback capture, mashups, the reward model and the bandit. See [Backlog.md](Backlog.md).
- A frontend usability study, automated accessibility checks, visual regression tests.

## Known limitations

- **Web:**
  - Playback is simulated.
  - The overlay doesn't fully trap focus.
  - Next.js pulls in vulnerable transitive PostCSS and Sharp releases, with no non-breaking fix available.
- **Engine:**
  - Lyrics alignment was believed to be English-centric, with Tagalog falling back to segment-level timing (a reason OPM is phase 2, D8). **Correction (1 Dec):** WhisperX 3.8.6 does word-align Tagalog: all 20 tracks detected as `tl` in E4 are `aligned: true`. Timing quality is unchecked.
  - Language is detected once per song from the first 30 s and applies to the whole song. Mixed-language songs and mid-song switches aren't handled, and ~46 MVP tracks got a wrong language (ENG-020). Near-instrumental tracks get invented lyrics (ENG-021).
  - **Word accuracy (E8, 2 Dec, 50 songs vs LRCLIB):** median word error rate 0.30, so about 70% of words right on a typical song. Mostly missed lines and wrong words; timing is fine (E7). Fix proposed in Q7 (b).
  - **Official lyrics (Q7 b, E9, 2 Dec):** where a cached LRCLIB reference fits, the lyrics pass keeps the official words, timed on the audio. **Rolled out (E10/E11, 3 Dec): official text on 1,260 of 1,428 tracks (88%)**; Whisper's words on 164 (131 turned down by the score check, 24 other versions, 4 too few words, 5 with no reference); 4 instrumental. Whisper alone got a median WER of 0.24. The score check looks too strict on the hardest songs (ENG-024). **Update (6 Dec, E12):** after a listen the limit went to 0.2; **official text is now on 1,379 of 1,419 tracks with a reference (97%)**, and the word error rate over all words fell from 0.274 (Whisper only) to 0.017, counting official text as correct. Whisper's words remain on 40 (24 other versions, 12 score, 4 too few words) plus 5 with no reference.
  - Music-video rips (453 unique tracks) can have extra intros and outros.
  - 2 MVP tracks have no audio (failed downloads).
- **Data:** `songs/manifest.csv` lists un-sanitized names for ~8% of rows. Ingest copes; a corrected `songs/manifest.rebuilt.csv` exists (open question Q1).
