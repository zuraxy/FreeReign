# Decisions — Route DJ

The single record of what has been decided and by whom. If a question about what *should* happen
is not answered here, it is not decided: ask the person who owns that area (see Roles in
[CLAUDE.md](CLAUDE.md)), then write the answer here. Agents never make a product or architecture
decision by reading what the code happens to do.

Three parts: **architecture decisions** (D1–D12, from the 2026-11-26 grilling session), the
**register** (every later dated decision), and **open questions**.

**Rules.** Never rewrite an entry. To change one, add a dated **Amendment** beneath it, or a
register row that supersedes it. Every entry names who decided it.

---

# Architecture decisions (D1–D12)

Decided by the owner on 2026-11-26, in an architecture interview with Claude (Opus 5.5).

## Context at decision time

- **Library (`songs/`)**: 2,688 MP3 rows / **2,384 unique tracks** (dedupe by `spotify_url`), ~152 hours, 128 kbps / 48 kHz, from spotdl. 453 unique tracks are music-video rips (`source = youtube`) with possible extra intros/outros. No BPM/key/energy tags. `manifest.csv` is the canonical inventory; each MP3 carries its Spotify URL in the ID3 `WOAS` tag.
- **Reference reels (`reels/`)**: 141 Instagram DJ reels (mp4 + mp3, median ~40 s) with `collection.json` and `metadata.csv`. Content is predominantly mashups and short transitions (wordplay, toneplay, "X x Y"). Roughly half of the captions name songs that exist in the library.
- **Dev machine**: Windows 11, Intel Core 7 150U, 16 GB RAM, no NVIDIA GPU, ~14 GB free on C:, WSL2 Ubuntu installed, `uv` installed, no ffmpeg/Docker.

## D1 — Ambition order: mashups → transitions → selection

The aspirational goal is reel-quality mashups. Transitions are the core. Selection is the base layer. Everything must run from local **FLAC or MP3** files. There are no streaming-service APIs for audio.

## D2 — Two-tier analysis; heavy tier on rented or borrowed GPU

- **Light tier** runs locally on all tracks: beats/downbeats, BPM, key, loudness, energy features, structure, embeddings. Output is small JSON.
- **Heavy tier** (Demucs stems + WhisperX word-timestamped lyrics) runs as a cloud GPU burst (RunPod/Modal-class, est. $5–10 for the MVP set) or on a collaborator's hardware.
- Stems are stored compressed (Opus/MP3), off the system drive. Vocals + instrumental are mandatory; 4-stem output is optional.

**Amendment (2026-11-26):** The primary heavy-tier machine is now a collaborator's laptop: i7-13700HX, **RTX 4060 8 GB**, 16 GB RAM, 512 GB SSD. Cloud GPU is only the fallback. Constraints:
- Run Demucs and WhisperX as separate sequential passes, because 8 GB VRAM won't hold both models at once.
- Use WhisperX large-v3 in fp16/int8 with a modest batch size.
- Use WSL2 + CUDA built from the same lockfile.
- The job must be portable: copy the MVP audio over, run it, copy `library/` back. Merging is safe because the store is keyed by track ID + `source_hash` (D10).
- Benchmark a 10-track run before the full batch.

## D3 — Reels are recipes, not an audio reward

- Reels are **reverse-engineered into structured mix plans** (sections, cut points, technique, stretch, shift, and the reason it works). They serve as (1) the recreation benchmark, (2) few-shot exemplars, and (3) seed positives for a learned ranker.
- **The user's 👍/👎 and skips on generated transitions are the long-term, scalable reward.**
- Rejected: training any model to generate audio that "sounds like the reels". There is too little data, and different songs give no comparable target.
- Consequence: **no model ever generates audio.** Models output plans. A deterministic renderer executes them.

## D4 — Planner: algorithmic funnel; LLM optional and benchmark-gated

- MVP pipeline: **retrieve → enumerate + score → render**. It is fully deterministic and costs $0 in inference.
- "Why" explanations are **templated from score components** (shared word, keys, stretch %, energy delta).
- An LLM judge/refiner is a pluggable stage that is **off by default**. It may only pick among enumerated plans and never invents timestamps. It ships only if it beats the pure algorithmic planner on the reel benchmark. Allowed backends for experiments: local Qwen/Llama via Ollama, or the Groq free tier. Paid inference is deferred.

## D5 — Offline segment rendering in Python; Next.js stays the UI

- A Python FastAPI service owns analysis, planning, and rendering, and implements the existing `MusicEngine` contract. The frontend swaps `MockMusicEngine` for an `ApiMusicEngine`.
- Only the **transition segment** (the overlap/mashup region) is rendered: Rubber Band R3 for stretch/shift, pedalboard for EQ/filter/FX, and loudness matching. Tempo ramps back to B's native BPM inside the segment.
- The browser plays `A original → rendered segment → B original` gaplessly with sample-accurate Web Audio scheduling.
- One renderer serves the app, the benchmark, and route export.

## D6 — Two-layer mix vocabulary: primitives + closed move templates

- **Primitives** (the renderer executes only these, as automation curves): per deck/stem gain, 3-band EQ, HPF/LPF, echo/delay, reverb, loop (incl. rolls), tempo stretch/ramp, pitch shift, playhead jump, stem mute, brake/spinback.
- **Moves** (what the planner searches over and recipes are labeled with) are named templates that expand into primitives. A plan chains 1–3 moves.
- Build order: `echo_out` + `cut` (beats only; universal fallback) → `wordplay_cut` + `toneplay_cut` → `blend` (always with bass swap) + `loop_extend` → `vocal_over` (mashup) → `stem_swap`.
- Known future templates: `loop_roll`, `double_drop`, `teaser`, `halftime_switch`, `energy_key_jump`, `filter_fade`.
- **Coverage is measured**, not assumed. The **reel recreation residual** (beat-synced spectral distance between a rendered recipe and the reel, per stem) flags reels the vocabulary cannot explain. A high residual is the trigger to add a template. Ranker failure on feedback flags missing scoring features. Occasional expert listening fills the gaps.
- Initial scoring features: phrase alignment, Camelot distance (incl. ±1 energy jumps), BPM ratio (incl. half/double), vocal-on-vocal clash, low-end collision, LUFS match, energy delta vs. requested direction.

## D7 — Hybrid reel identification

Caption parsing + stem-based, tempo-invariant matching (beat-synced chroma/MFCC, subsequence DTW) proposes `(reel → library tracks)` with confidence. The user confirms or corrects these in a small review UI. Auto-alignment then extracts timestamps, stretch, and shift. The pipeline also outputs a **missing-songs list** for reel tracks not in the library, which the user downloads with the existing spotdl flow.

## D8 — MVP library scope: ~900 tracks

- MVP set = Bar/Club Party (both lists) ∪ Night Drive ∪ reel-referenced songs. The heavy tier runs on this set first.
- The light tier runs on all tracks. Tracks outside the MVP set still appear but are limited to `echo_out`/`cut` and labeled "basic transition only".
- **Amendment (2026-11-26):** The measured MVP set is **1,428 unique tracks / 4.8 GB** (the ~900 estimate under-counted). 1,426 have audio; 2 failed to download. Stems at ~124 kbps Opus are ~7.4 MB per track, so ~10.5 GB of results come back. Narrowing the set (e.g. dropping `Bar_Club_Party_Candidates` in favor of the filtered list) remains an option if disk or GPU time is short.
- **OPM is a deliberate phase-2 genre**. Rubato/live tempo, Tagalog lyric ASR quality, and the karaoke listening context may need different moves.

## D9 — Engine runtime: WSL2 + uv + Python 3.11, in this repo

- The engine lives in `engine/` in this repository as a `uv` project pinned to Python 3.11 with a lockfile. It runs in WSL2 Ubuntu because the MIR stack (essentia, madmom, allin1/NATTEN) is Linux-first.
- It reads audio in place via `/mnt/c/...`. FastAPI is reachable from Windows on `localhost`.
- Cloud jobs build a container from the same lockfile. Rejected: native Windows (build pain, divergent environments) and Docker-only locally (RAM overhead).

## D10 — Track identity and analysis store

- **Track ID = Spotify track ID**, with an audio content hash as fallback. One track ID may have multiple audio sources (MP3 now, FLAC later), and analysis records which source it came from.
- Per-track folder `library/<track_id>/` holds one JSON per analyzer plus `stems/`. Each output is stamped `{analyzer, version, model_checksum, source_hash}`. A refresh command re-runs only stale outputs.
- A **SQLite + sqlite-vec index** handles retrieval and is fully rebuildable from the JSON.
- `overrides.json` holds manual corrections (beat grid, downbeat, BPM, key). It always wins and is never overwritten. Overrides double as analyzer-error labels.
- The store root is configurable and gitignored, so it can live on an external drive or cloud storage.

## D11 — Compass axes are pluggable lenses; Move-first by default

- Each compass axis is a **lens**: a scoring function over `(current, candidate, plan)`. A **preset** maps lenses to N/S/E/W, and the UI's "AI Route Mode" dropdown selects the preset.
- **Default preset: Move-first.** N = mashup (`vocal_over`), E = wordplay/toneplay, W = smooth `blend`, S = `cut`/`echo_out`. Each slot shows the best song *for that move*.
- **Second preset: Time Machine.** Throwback ↔ current × anthem ↔ deep cut, from release year and familiarity.
- Other lenses considered for later: mood circumplex (valence × arousal), story/theme (lyric semantics), prompt-steered (CLAP text directions), learned axes.
- **Every compass slot is plan-gated**: a candidate appears only if at least one viable plan exists.
- Move-first requires precomputed stems/lyrics for the MVP set, plus two indexes: a **lyric/phoneme index** (word → track, timestamp) and a **mashability pair table** (BPM/key-filtered pairs, pre-scored).

## D12 — Build order: tracer bullet first

After M0, build a thin end-to-end slice (one pair → light analysis → `echo_out` plan → render → plays in the existing UI via a minimal API) before the reel benchmark. The benchmark follows immediately and must land before any "clever" move ships. Milestones are in [Backlog.md](Backlog.md) (the original plan is archived in `notes/archive/2026-07-26-knowledge-base/ImplementationPlan.md`).

## Standing constraints

- Library and reel audio are copyrighted recordings for **personal use only**. Public playback, streaming, or redistribution of renders, or of models trained on the audio, requires licenses.
- Audio media (`songs/`, `reels/`, `library/`) is never committed.

---

# Register

Every decision after D1–D12, newest last. "Owner" is the repository owner (`Zuraxy`); "collaborator" is the friend who runs the GPU work.

| Date | Decision | Decided by | Affects |
| --- | --- | --- | --- |
| 2026-11-26 | Agents never create commits, push, merge or rebase. Humans make every commit. Enforced by the `.claude/hooks/block-git-writes.sh` hook | Owner | Everyone |
| 2026-11-26 | Heavy tier runs first on the collaborator's RTX 4060 laptop; cloud GPU is the fallback (D2 amendment) | Owner | ENG-010 |
| 2026-11-26 | Stems stored as 2-stem (vocals + instrumental) Ogg Opus at ~124 kbps (`opus_level` 0.78), about 7.4 MB per track | Agent (Claude Opus 5.5), within D2 | Data.md |
| 2026-11-26 | MVP set measured at 1,428 unique tracks (D8 amendment) | Measured | Data.md |
| 2026-11-29 | Repository follows the ChessMayhem convention: the repository is the memory, with root files `CLAUDE.md`, `AboutProjectContext.md`, `ProjectState.md`, `CHANGELOG.md`, `Backlog.md`, `Decisions.md`, `Experiments.md`, `Data.md`, and `notes/`. Replaces `agentsKnowledgeContextBase/` | Owner | All docs |
| 2026-11-29 | The Next.js app lives in `web/`; the Python engine in `engine/`. Each has its own `CLAUDE.md` | Owner | Layout |
| 2026-11-29 | Both people use Claude Code. `AGENTS.md` is only a pointer to `CLAUDE.md` | Owner | Agents |
| 2026-11-29 | Roles: the owner decides product, architecture and anything user-facing. The collaborator decides how GPU and training runs are executed (hardware, batch sizes, model variants within D2/D4), records each choice here, and asks the owner about anything else | Owner | Everyone |
| 2026-11-29 | **Q3 resolved:** the full heavy run uses `htdemucs_ft`, the code default. Basis: E3 measured ~12.7 h of stems + ~3.5 h of lyrics, ~16 h in all, which fits two overnight sessions on a resumable run. Stems feed every transition move (D6), and changing the model later re-runs every track. `htdemucs` (~7 h, lower quality) was not needed: no time budget is set and Q4 doesn't apply | Collaborator, on Claude Opus 5.5's recommendation | ENG-010b, Experiments E3 |
| 2026-12-01 | Two new `overrides.json` keys within D10: `lyrics_language` (forces the lyrics language for one track, beating auto-detect and `--language`) and `instrumental: true` (stores no lyrics). They enter the lyrics stamp only when set, so untouched tracks stay fresh. Used to correct 47 MVP tracks with misdetected languages (ENG-020/021). **For the owner:** this fixes those tracks only; the detection design (allowed languages, per-segment detection) is still open in ENG-020 | Collaborator, with Claude Opus 5.5, applying D10 | ENG-020, ENG-021, `lyrics.py` |
| 2026-12-01 | `overrides.json` travels with `rdj merge`, but only into a track that has none. An existing one is never edited or overwritten (a differing one is reported), and tracks analyzed from different audio are skipped. Engine invariant 4 ("never written by the engine") gains this transport exception. Without it, the 51 lyrics corrections would never reach the owner | Agent (Claude Opus 5.5), within D10; for the owner to confirm | ENG-022, ENG-010d, `handover.py` |
| 2026-12-06 | **MVP route rules:** "for mvp, we do not mix OPM and non-OPM. If a song has mixed languages, we focus more on beat instead of doing risky wordplays." So in the MVP, no transition joins an OPM track and a non-OPM track. Tracks with mixed languages get beat-led moves (cuts, blends), not wordplay. This also answers Q6 option 4 (per-segment language) for the MVP: not needed | Owner (Zuraxy), relayed by the collaborator | ENG-025, ENG-005, ENG-011, ENG-012, Q6 |
| 2026-12-06 | **Cut-short song files are re-downloaded as full versions** ("they should be redownloaded") | Owner (Zuraxy), relayed by the collaborator | DATA-2, Data.md |
| 2026-12-06 | **Timeline:** "lyrics, finalize by this weekend · by monday, have evaluation metric using reels + start training · by wed, have MVP engine · by fri, 3 days of training = have wordplay or blend · by next weekend, have smth like https://scrandle.com/ for A/B testing of transitions". Dates: lyrics by Sun 6 Dec (met), Mon 7, Wed 9, Fri 11, weekend 12–13 Dec | Owner (Zuraxy), relayed by the collaborator | ProjectState (Next), ENG-004–009, ENG-011, ENG-014, ENG-015, WEB-8 |

# Open questions

| ID | Question | Options | Owner of the answer |
| --- | --- | --- | --- |
| Q1 | Replace `songs/manifest.csv` with `songs/manifest.rebuilt.csv` (all 2,686 paths exist on disk; every other field matches)? | Replace / keep both (the engine works with either) | Owner |
| Q2 | Add Kaggle (free T4 x2) as a second heavy-tier worker? Needs `--shard` and a notebook runner, and uploading audio to a private Kaggle dataset, which is a terms-of-service gray area | Yes / friend's laptop only. **Note (14 Dec, agent):** probably moot: the heavy run finished on the collaborator's laptop (E5). Recommendation: close as "friend's laptop only" | Owner |
| Q3 | Demucs model for the full run: `htdemucs_ft` (best, ~4× slower) or `htdemucs` | Decide from the GPU benchmark (Experiments.md). **Resolved 2026-11-29: `htdemucs_ft`** (see Register) | Collaborator |
| Q4 | Narrow the MVP set if disk or GPU time is short (e.g. drop `Bar_Club_Party_Candidates` in favor of the filtered list)? | Keep 1,428 / narrow. **Note (14 Dec, agent):** probably moot: all 1,428 are analyzed (E5, E12). Recommendation: close as "keep 1,428" | Owner |
| Q5 | The collaborator's GitHub handle, for `.github/CODEOWNERS` (`engine/`, `Experiments.md`) | — | Owner |
| Q6 | Lyrics language detection design (ENG-020/021). Today: one language per song from the first 30 s of the vocal stem, chosen from all of Whisper's ~99 languages. In E4/E5 this gave 48 implausible labels out of 1,428 (nn, la, jw, yo, mi, …), now fixed by `overrides.json`. Mixed-language songs aren't handled | **(1)** Restrict detection to an allowed set (en, tl, es, ko, ja, pt, fr; the manifest's `OPM` tag leans toward tl), taking the best of those from Whisper's own language probabilities. **(2)** Detect on 3–5 voiced VAD windows and take a weighted vote, instead of the first 30 s. **(3)** A no-lyrics gate (stems `rms_db` gap + VAD speech ratio) and a filter for known hallucinations and segments with a high no-speech probability (ENG-021). **(4)** Per-segment language, transcribed and aligned per segment, with `language` stored per segment; WhisperX's batched mode uses one language per call, so it needs grouping. **(5)** Store detection confidence and flag low-confidence tracks; the 51 overrides from 1 Dec are the acceptance set. **Limit:** code-switching within a line (Taglish, Cebuano, which Whisper doesn't support) stays rough. **Recommendation (Claude Opus 5.5, 1 Dec):** do 1+2+3+5 now, one lyrics `version` bump (~3 h re-run on the RTX 4060). Run the per-track survey (detect on several voiced windows, count disagreements) to decide on 4, and if it's worth it, ship it in the same bump. **Survey done (E6, 1 Dec):** options 1+2 got 43/44 of the override labels right and would fix ~10 more wrong stored languages. 24 tracks (1.7%) mix languages, mostly Latin party and K-pop, so option 4 is worth it but less urgent. See `notes/experiments/2026-12-01-language-survey.md`. **Partly answered (6 Dec, owner, see Register):** mixed-language songs get beat-led moves instead of wordplay in the MVP, so option 4 isn't needed for the MVP. Options 1+2+3+5 are still open | Owner |
| Q7 | Use a public lyrics database (LRCLIB, free and open) to **(a)** measure lyrics accuracy and **(b)** improve it (ENG-023)? E7 can't measure word accuracy without references. Lyrics are copyrighted text (a data-rights call), and the lookups send artist, title, album and length to an outside service | **(a) Measure only:** a 50-song pilot, then possibly all 1,424, giving word error rate per song, language and source. **(b) Align official text:** where the reference matches the recording (same length, high similarity), time the official words with WhisperX alignment and keep Whisper's words elsewhere; a lyrics `version` bump. **(c) No.** Either way, references stay in the gitignored `library/_lyrics_ref/` only, never committed or shared, and reports hold numbers only. **Recommendation (Claude Opus 5.5, 2 Dec):** (a) now; decide (b) from the pilot's match rate and error rate, together with Q6, since both change how lyrics are produced. **2 Dec:** the tool is built and tested offline (`engine/scripts/lyrics_reference.py`). In the collaborator's session the user wrote "im the owner, approve."; the roles above name the owner as `Zuraxy`, so it's recorded here as stated and the pilot waits until the owner confirms. **Amendment (2 Dec):** the user then answered "Owner confirmed, run it", so (a)'s 50-song pilot ran (E8): 50/50 matched, median WER 0.30, mostly missed lines (deletions 12%) and wrong words (substitutions 14%). **Recommendation (Claude Opus 5.5, 2 Dec, after E8):** do (b) with a version-mismatch gate, in the same lyrics `version` bump as Q6 1+2+3+5. (b) is still the owner's call. **Amendment (2 Dec, later):** the user answered "Yes, build (b)". Built without a `version` bump: a reference enters the lyrics stamp only when present (like overrides), so only tracks with a reference re-run. Validated on the 50 pilot tracks (E9): official text used on 42, Whisper kept on 8. **Still open:** fetch references for the other ~1,374 tracks and re-run them (~25 min of lookups, several GPU hours), now or together with Q6. **Decided (2 Dec):** the user answered "Wait and bundle with Q6": the rollout waits for Q6 and runs with it as one lyrics re-run. **Changed (2 Dec, later):** the user relayed "zuraxy wants you to finalize the lyrics, which means you should look up the official lyrics and fix it", so the rollout runs now, ahead of Q6. Q6 stays open; when it ships, lyrics re-run again. **Rollout done (3 Dec, E10/E11):** references for 1,419/1,424 tracks; official text on 1,260 of 1,428. Loosening the score check, which kept Whisper's words on 131 hard songs, waits for a listen (ENG-024). **Amendment (6 Dec):** the collaborator listened to 6 of them (5 fit, the control didn't) and chose the recommended limit 0.20 ("let's go with your recommendation"). Now official text is on 1,379 of 1,419 tracks with a reference (E12) | Owner |
| Q8 | **What does "start training" mean** (timeline, 6 Dec)? | **(a)** Train the D3 ranker (ENG-015): it scores candidate transitions (song B + cut points + move) for a song A, learning from reel transitions as positives and unchosen same-A pairs as negatives; judged by the reel metric (Q10). **(b)** Something else, e.g. fine-tuning an analysis model (beats, structure). Generating audio is ruled out by D3. **Recommendation (Claude Opus 5.5, 14 Dec):** (a). It's the only training the architecture calls for, and the reels give its first labels | Owner |
| Q9 | **Reel identification method** (ENG-008). D7 says captions + stem-based audio matching. Built on 14 Dec, not yet run to the end: matching by **lyrics** (the reel's transcribed vocals vs the library's timed lyrics), which survives tempo and key changes | **(a)** Lyrics first, then captions to confirm and fill gaps, then audio matching later for instrumental-only parts (adds lyrics to D7). **(b)** Follow D7 as written (captions + audio matching only). **Recommendation (Claude Opus 5.5, 14 Dec):** (a), and please send `reels/collection.json` + `reels/metadata.csv` (text only) to the collaborator. Plan: `notes/research/2026-12-14-reel-benchmark-plan.md` | Owner |
| Q10 | **The first reel evaluation metric** (ENG-009) | **(a)** Per reel transition A → B: hit@10 (is B in the planner's top 10 for A?) + cut accuracy (exit / entry within one bar of the reel's). Cheap, needs no renderer. **(b)** D6's recreation residual (render the recipe, compare to the reel's audio per stem). Needs the renderer. **Recommendation (Claude Opus 5.5, 14 Dec):** (a) now, (b) once ENG-006 exists | Owner |
| Q11 | **Re-plan the timeline.** As of 14 Dec, the 7–13 Dec targets have passed: reel identification is half-run (E13); light tier (ENG-004), plan schema (ENG-005) and renderer (ENG-006) haven't started. D12 says to build the tracer bullet before the reel benchmark | **(a)** Reels first, then the engine (the 6 Dec timeline order). **(b)** D12 order: tracer bullet first (light tier → `echo_out`/`cut` plan → render → plays in the UI), then the benchmark. **(c)** Both in parallel by machine: the owner builds the tracer bullet (CPU work: ENG-004/005/006); the collaborator finishes reel identification and recipes (GPU, ENG-008/009); the metric and ranker follow once both meet. **Recommendation (Claude Opus 5.5, 14 Dec):** (c), with new dates set by the owner | Owner |
| Q12 | **Where the OPM / mixed-language labels live** (ENG-025, the 6 Dec route rules) | **(a)** Human labels in `overrides.json` (e.g. `"scene": "opm"`, `"no_wordplay": true`); they travel with `rdj merge`. **(b)** A computed per-track field from the manifest's `language` column (OPM / International) and the E6 survey, stamped like other analysis. **(c)** Computed default (b), overridable by (a), the same way lyrics language works today. **Recommendation (Claude Opus 5.5, 14 Dec):** (c) | Owner |
