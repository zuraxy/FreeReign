# Project state — Route DJ

What is implemented and where it runs. **Last updated: 2026-12-18.** History is in
[CHANGELOG.md](CHANGELOG.md); open work in [Backlog.md](Backlog.md); data locations in
[Data.md](Data.md); run results in [Experiments.md](Experiments.md). Update this file whenever a
feature lands, a gate count changes or a run finishes.

## Where it stands

| | |
| --- | --- |
| Phase | Engine phase. The UI prototype is done (mock data). **The heavy tier has run on the full MVP set** (1 Dec): stems and lyrics for all 1,428 tracks, in the collaborator's WSL library. All processing runs on that laptop (owner, 14 Dec), and whether results come to the owner's laptop at all is Q13 (ENG-010d). **Lyrics finalized (6 Dec):** official text on 1,379 of 1,419 tracks with a reference (E12). **Light tier on the party set (15 Dec, E14):** beats, key, energy and structure for all 1,111 party tracks, not yet checked by ear (ENG-004c); `beats` v2 (exact BPM) re-run the same day (E15). **The rule planner (15 Dec, ENG-005 + ENG-025, E15):** `rdj plan A B` and best-next-song ranking over the party set, with the OPM route rules. The renderer, local listening room and three private listening sets have since been used (E26–33) |
| Code | `main` at `00059c3` (restructure, `web/` + `engine/` split, committed and pushed). `collab/official-lyrics` adds `b155159` (6 Dec: the watchdog, language survey, lyrics overrides, official lyrics (Q7) and merge changes, with their tests and docs), and a pull request to `main` was opened for it. `collab/reel-identify` adds `62968b5` on top (14 Dec: reel identification by lyrics, ENG-008, and the write-ups of Q8 to Q12). `owner/pickup` starts from `collab/reel-identify` and adds the owner's decisions of 14 Dec: D13 and the work order. `rdj status` in the collaborator's WSL clone showed stems and lyrics 1,428/1,428 fresh (6 Dec). **Uncommitted (15 Dec):** `collab/light-tier`, from `owner/pickup`, holds the ENG-004 light tier and the ENG-005 / ENG-025 planner and labels, with their tests (156) and docs; `rdj status --selection party` shows all six analyzers 1,111/1,111 |
| Next | **Yin and Zuraxy answer v4 Round 2, the next-song round** (`D:\DJ\Feedback-v4\r02\HOW-TO-LISTEN.md`, E39). Round 3 (moments) is designed from their answers. Round 1 is done (E38): `rule-3`'s handover stays. `rule-4` and the next-song selector stay experimental; `rule-2` stays default. Q17–23 remain open. Release and community listening remain on hold. See [Backlog.md](Backlog.md) |
| Quality | `web`: `npm run verify` green (18 Dec; 118 tests). `engine`: 655 tests, ruff clean (18 Dec, Windows checkout run in WSL). **GPU benchmark passed** on the RTX 4060 (29 Nov, E3); **full run complete** (1 Dec, E4/E5) |
| Machines | All processing runs on the collaborator's laptop, one item at a time (owner, 14 Dec). Its GPU is an RTX 4060 Laptop GPU with 8 GB (E3, D2 amendment; **confirmed with `nvidia-smi` on 15 Dec**, so the "4090" of 14 Dec was a slip and D2 stands). The owner's laptop runs no processing. How the owner and listeners hear the output is Q13 |

## Architecture

```
web/ (Next.js UI) → Route DJ app state (reducer/selectors) → MusicEngine contract
                                                            → MockMusicEngine (today)
                                                            → ApiMusicEngine → `rdj serve` (FastAPI in engine/, behind NEXT_PUBLIC_RDJ_ENGINE=api)
engine/ (Python, WSL2): manifest → ingest → library/ store → analyzers (stamped) → planner → renderer → API, arena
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

**Light tier (`engine/`, 15 Dec, ENG-004).** `rdj analyze --tier light`, after the heavy tier, four stamped passes:
- **`beats`:** beat_this on the GPU (~0.7 s/track): beat and downbeat times, BPM, beats per bar and how consistent it is.
- **`key`:** CQT chroma of the instrumental stem (the full mix without stems), Krumhansl-Kessler templates: key, Camelot code, confidence, top 3.
- **`energy`:** integrated LUFS and peak; per bar, levels of the mix, the low end (< 150 Hz), the vocals and the instrumental.
- **`structure`:** section boundaries from bar-level novelty, and an 8-bar phrase grid.
- `--selection party` (both Bar/Club Party lists, Q4); `scripts/light_spotcheck.py` writes a listening sheet. Run on all 1,111 party tracks (E14); `beats` v2 fits the BPM over the beat grid (E15).

**Rule planner (`engine/`, 15 Dec, ENG-005 + ENG-025).** Plans are computed on demand, never stored:
- **Schema 1** (`rdj/plan.py`): one move from A to B, exit and entry at analyzed downbeats, primitives (`stop`, `start`, `echo`, `filter`) on a beat timeline, `plan_id`, the D10 stamps read, features, scoring components and a templated "why".
- **`rule-1`** (`rdj/planner.py`): `cut` and `echo_out` at phrase and section starts, scored on tempo (half/double time folded), key (weighted by confidence), phrase alignment, vocal lines cut through, energy against the direction, and placement. `overrides.json` `bpm` and `key` win.
- **Route labels** (`rdj/labels.py`, Q12 c): OPM from the manifest, `OPM_*` playlists, Tagalog lyrics or the same main artist; mixed language from the E6 survey; `overrides.json` `scene` / `mixed_language` win. OPM ↔ non-OPM pairs get no plans; mixed-language tracks get no wordplay moves.
- `rdj plan A [B]`, `rdj labels`, `scripts/planner_survey.py`. Survey on 50 songs (E15): top plans are tempo-matched, mostly key-compatible, but 23 of 50 cut through A's vocal line (ENG-030).

**Planner `rule-2`, style, critic and benchmarks (`engine/`, 15 Dec, ENG-030/034/004b/033/035/009).**
- **`rule-2`** (`rdj/rule2.py`, the default; `--planner rule-1` keeps the baseline): moves `cut`, `drop_mix`, `echo_out`, `wash_out`, `brake`, `blend` (8/16 bars, bass swap halfway) and `filter_fade`; faults from what plays on both sides multiply the score; components tempo, key, phrase, energy, groove (low end), vocals, vibe, fit and timing (leave A by its middle, as reels do).
- **Renderer additions:** gain curves, a low-band EQ (zero-phase crossover), low-pass, reverb, brake, B starting before A's exit, back-to-back stretch ramps.
- **`style`** (`analyzers/style.py`, `style` extra): Discogs-EffNet ONNX on the CPU; genre, top styles, moods, a 1,280-d embedding; all 1,111 party tracks (E20). Model files in `~/.cache/rdj/models/`, not in the repo.
- **Critic** (`rdj/critic.py`) and `scripts/transition_eval.py`: render a song's best next transition and measure silence, level dips and jumps, bass dropout, beat breaks, trainwrecks (A and B tracked alone) and clipping. `scripts/reel_metric.py`: trusted reel transitions (39 of 81) → B's rank and cut error. `scripts/listening_set.py`: the closed-beta set.

**Renderer, API and arena (`engine/` + `web/`, 15 Dec, ENG-006/007/026/027, WEB-4).**
- **Renderer** (`rdj/render.py`, `render` extra): renders only the transition segment; A's original → segment → B's original splice sample-exact at unity gain; loudness match, echo, ladder HPF sweep, Rubber Band stretch. `rdj mix A B` writes a preview WAV (E16).
- **API** (`rdj/api.py`, `api` extra): `rdj serve` on 127.0.0.1:8765, stateless; tracks, plan-gated next songs, transitions rendered on request, audio with Range requests, arena sets and votes.
- **In the app:** `ApiMusicEngine` behind `NEXT_PUBLIC_RDJ_ENGINE=api` plays real songs with gapless transitions on the Web Audio clock; the mock stays the default. Route commands are serialized (WEB-4). The compass mapping is interim (ENG-012); the route flips to B 1–2 s late (WEB-10).
- **Arena** (`rdj/arena.py`, `rdj/leaderboard.py`): `rdj arena build` renders battle sets (30 s clips, exit at 12 s, −16 LUFS, Opus), a vote store completed from the battle list, `rdj arena merge`, `board` (Bradley-Terry with bootstrap intervals) and `gate`. First set: 12 battles (E17). No arena page yet (design A picked, Q14; Q16 decides when).

### The listening room and the Transition Arena

Added 16 Dec 2026 (ENG-040 to 047, WEB-12, E26), uncommitted on `collab/light-tier`. How to listen
and what was measured: [E26 note](notes/experiments/2026-12-16-rule3-and-listening-room.md).

- **`/review`**, on this computer only, in the design of the requester's mockups (WEB-13). **Arena:**
  blind duels of two versions; the vote share, technique, length and cut points show only after the
  answer. The waveform is the seek bar, every round has notes, and a vote is possible at any time
  (16 Dec). **Library:** three versions of one transition with independent ✗ ✓ ♡. It saves as you go and survives refreshes and restarts. 17 three-way
  comparisons and 24 duels are ready; a listener can also render any two songs.
- **Listening packs** (ENG-052, WEB-14): `rdj learn pack` makes a listener's open duels into a page
  that needs no engine, and `rdj learn receive` adds the answers that come back. The first one, for
  the owner (24 duels), was tried on this computer and is uploaded as a private Claude artifact. The
  clips play there. **The owner answered all 24 rounds, with notes** (E28): 11 of 22 pairs are bad
  both ways, mostly for the choice of songs. They also answered the second set (E29): 10 of 24 are bad both
  ways, now mostly for the moment of the cut. A third set put the reel DJs'
  cut points against rule-3's: 3 wins to 6, and 7 both bad (E31). So the moment alone isn't the
  problem, and the lead is now how the handover is made (ENG-057).
- **v4 Round 1 is waiting for answers** (18 Dec, E35): `v4-r01`, 24 pairs, one private pack each for Yin and
  Zuraxy. The page also asks which version you would play. [What was made and checked](notes/experiments/2026-12-18-v4-round-1.md)
  (listeners read it after answering).
- **For a reviewer** (ENG-054): `rdj learn feedback` puts a listener's answers next to their clips.
  One report for GPT Astra 6.3 holds all three sets and both listeners:
  `D:\DJ\Feedback-zuraxy-20261216\Listening-report-Yin-and-Zuraxy.md`. The collaborator answered 23 rounds of the
  first set and is stricter than the owner: 17 of 21 shared pairs rejected, against 10 (E32).
- **The Arena's clips are not the engine's best** (E27): 28 of 44 are its second or third choice, on
  random songs. The Library has each planner's final pick for 8 chosen pairs. The second set,
  `rdj learn focus`, has only best versions, on pairs from DJ reels or closely matched songs.
- **`rule-3`**, experimental: many transition windows, 2 to 16 bars of preparation, bass, voice and
  rhythm handed over separately, optional stems, finalists measured before one is picked.
  **`rule-2` stays the default everywhere.**
- **`rule-4`**, experimental (v4): B stays under A until its turn, and A finishes its line and leaves by
  the kind of moment it is in. It doesn't reach the reel DJs' moments more often than `rule-3` (E36).
- **Next song first**, an offline prototype (`rdj learn v4 next`): songs that fit, then the best transition
  among three, or wait. One choice takes 1 to 2 minutes. It isn't in the app.
- **Learning** (`rdj learn`): export, shadow models, the duel sampler and a release check that stays
  on hold. The report marks 59 of 65 owner votes and 17 of 23 collaborator votes eligible.
  Only 15 comparisons qualify for both. Two partial three-way reviews stay diagnostic.
  The shadow evaluation reports 0.43 decisive accuracy and 10 of 12 required positive acceptance
  examples (E32). No learned model controls playback. E33 found that all 13 length duels also
  changed how A ended.

Start the engine (first terminal), then the web app (second), then open <http://127.0.0.1:3000/review>:

```powershell
wsl -d Ubuntu -- bash -lc "cd ~/freereign/engine && PYTHONPATH=/mnt/d/DJ/FreeReign/engine/src RDJ_SONGS_ROOT=~/freereign/songs RDJ_LIBRARY_ROOT=~/freereign-local-review/library .venv/bin/python -m rdj.cli serve --host 127.0.0.1 --port 8765 --origin http://127.0.0.1:3000"
```

```powershell
npm --prefix D:\DJ\FreeReign\web run dev -- --hostname 127.0.0.1 --port 3000
```

## Not started

- v4 Rounds 2 to 5 (ENG-061), community polling, learned playback decisions and mashups. See [Backlog.md](Backlog.md).
- A frontend usability study, automated accessibility checks, visual regression tests.

## DJ subject-matter reference

Added on 15 Dec 2026 (RES-001):
[the comprehensive DJ technique handbook](notes/research/2026-12-15-dj-technique-handbook.md),
with 177 foundation/technique cards, 12 hypothetical worked recipes and 76 source references.
It distinguishes current capabilities from documented DJ practice and proposed automation,
and covers musical timing, ownership, genre/context, annotation and evaluation. This research
was extended on 16 Dec (RES-003) with safe-versus-bold song-selection lanes, an evidence-derived
overlap/role-handover procedure, multi-hypothesis beatmatching and a staged method for learning
technique selection and action sequences. Neither session listened to project audio, ran
processing, validated the renderer or changed code.
`AGENTS.md` now states the same startup/closeout memory checklist as the canonical `CLAUDE.md`.

## Known limitations

- **Rule-3 is unheard (16 Dec, E26).** On 40 fresh pairs it has far fewer faults by the diagnostics it is tuned with, and no improvement by critic v3 (25 clean against 29). It takes 26 s per transition, against 3 s. Nothing shows yet that it sounds better.
- **Listening update (16 Dec, E25).** Seven previews rechecked by ear and reproduced exactly at PCM16. The requester sets original 07 as the smoothness reference. 05 has a disputed landing. The [RES-006 implementation plan](notes/research/2026-12-16-engine-and-local-listening-plan.md) covers engine changes, a local three-way feedback app and training. All remain pending. No Arena clearance or hosting authorization.
- **Research update (16 Dec, [RES-005](notes/research/2026-12-16-musical-judgment-and-arena.md), E24).** Current rule-2 reached both lyric windows within one bar on 1/38 top plans and 18/38 full menus. Three of six archived overlap segments exceed the Arena crop. The builder compares plans from one planner, and a synthetic one-win sample passed the gate. These are diagnostic findings. Q17–18 are open and the human beta decision is unchanged.
- **Listening audit (16 Dec, [E23](notes/audits/2026-12-16-listening-audit.md)).** An independent model review heard clipped words in 10, an early bass swap in 07 and competing leads in demo 16 despite clean technical scores. Local tests isolated those issues. No engine changes or human votes. The closed-beta decision stays with the owner and collaborator.
- **Web:**
  - Playback is simulated with the mock (the default); real with `NEXT_PUBLIC_RDJ_ENGINE=api` and `rdj serve` running.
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
