# Changelog — Route DJ

What was done, by date, **newest first**. **Append-only:** add a dated entry at the top when work
lands; never edit or delete an earlier entry, even to correct it. Add a new entry that says
what changed instead. Each entry says who did it (person + model), what changed, why, and the
gate result. Current state is in [ProjectState.md](ProjectState.md).

Entries before 2026-11-29 were written under the old `agentsKnowledgeContextBase/` system and use
its versioned headings. They are kept as written (only their order was flipped to newest first),
so their relative links point at the old locations listed in `notes/archive/2026-07-26-knowledge-base/`.

---

## 2026-12-17 — Song poller: ranking library, simulation, proofs and build guide (owner (Zuraxy) + Claude Opus 5.5)

- **Why:** the owner plans a poller that asks which of two party songs people prefer. He asked for a sound ranking method (checked against arena.ai and other systems), proofs, the code in this repository, and documentation on how to build it. His first idea, ranking by win rate with ties, puts every 1–0 song at rank 1 and ignores who a song beat.
- **New:** `web/lib/song-ranking/` (`ranker.ts`: Bradley-Terry with a Gaussian prior, a party bar for Both good / Both bad, a left-bias term, Laplace intervals, best and worst rank, pair choice by information; `simulation.ts`), `web/tests/song-ranking.test.ts` (10 tests, each tied to a theorem or a design rule) and `web/tests/song-ranking-simulation.test.ts` (a quick check in every verify, the full run with `SONG_RANK_SIM=full`). `proofs/song-ranking/` holds 15 Lean 4 theorems: rank ranges never understate or overstate a song when the intervals hold, Bradley-Terry ignores vote order and online Elo doesn't, an unbeaten song has no finite fit without a prior, the prior bounds it, and a coin-flip pair teaches the most. `notes/research/2026-12-17-song-poller.md` has the method, the evidence, what Scrandle's data showed on 17 Dec (an `elo` field per dish plus a displayed rating that behaves like a win rate), and a 9-step build guide.
- **Decided (Decisions.md):** Register row, the song poller and its ranking method (owner). New open questions Q14 (what voters hear, where the poller runs), Q15 (place in the work order) and Q16 (whether ENG-027 reuses the ranker), each with a recommendation.
- **Backlog:** new "Song poller" section, POLL-0 (done) to POLL-7. ENG-027 points at Q16.
- **Experiments:** E14, the simulation (60 songs, 20 seeds). With chosen pairs the ranker finds 8.6 of the true top 10 after 2,400 votes; win rate finds 8.0 with random pairs and 6.3 with the same chosen pairs; the intervals cover 95–97%.
- **Also:** ProjectState.md, notes/README.md (the note indexed), CLAUDE.md (`proofs/` in the layout), `.gitignore` (Lean's `.lake/` build folders).
- **Gates:** `web`: `npm run verify` green, 26 tests (15 before). Run on a Linux copy of `web/` after a fresh `npm ci`, because the checkout's `node_modules` holds Windows-only binaries; not run on Windows. `engine`: not run, no engine code changed. Lean: `SongRank.lean` checked with Lean 4.37.0 built from source (exit 0, no `sorry`); not part of the gates.

## 2026-12-14 — Owner pickup: decisions Q2, Q4 and Q8 to Q12, the arena (D13), a work order without dates, one machine (owner (Zuraxy) + Claude Opus 5.5)

- **Why:** the owner stopped the collaborator's work on 14 Dec to make the open decisions, and asked for a benchmark in the style of scrandle.com and arena.ai that feeds the learning. Two corrections followed: all processing runs on the collaborator's laptop with no parallel work, and there is no timeline. The aim is usable output soon, so that listening and feedback can start.
- **Decided (Decisions.md):**
  - D13, the arena: blind A/B votes on rendered transitions are the benchmark and the main reward. Amendments to D3 (votes are the main reward, 👍/👎 secondary), D4 (the gate: an arena win rate above 50% with a 95% interval that excludes 50%, and a reel metric that doesn't drop), D7 (lyrics first, then captions, Q9) and D8 (the MVP set is party music, Q4).
  - Register, 11 rows: the owner takes the decisions back, Q2 (no Kaggle), Q4, Q8 (the learning loop), Q9 (a), Q10 (a), Q11 (no timeline, which supersedes the 6 Dec timeline), Q12 (c), D13, one machine, and the reels inventories in git.
  - New open question Q13, for the owner: how the owner and invited listeners hear the clips. Recommended: clip packs.
- **Backlog:** a "Work order" section of 8 steps, which starts with ENG-004 on the party set, reaches the first transitions to listen to at ENG-006, and starts votes at step 5. New rows ENG-026 (battle clips and the vote store), ENG-027 (leaderboard and gate), ENG-028 (bandit) and WEB-9 (idea, a daily game). Re-scoped: ENG-015 (a reward model learned from votes), WEB-8 (Arena v0, now the collaborator's) and ENG-013 (secondary to votes). ENG-008 is paused until step 6. INF-1 is dropped (Q2), ENG-010c is superseded, and ENG-010d and INF-4 wait on Q13. The Owner column names the collaborator along the work order.
- **Notes:** `notes/research/2026-12-14-arena-and-scrandle.md` describes both sites as tried on 14 Dec and the design for Route DJ: the vote record, the leaderboard math, the learning loop and its pitfalls. `notes/research/2026-12-14-owner-pickup.md` gives the collaborator's Claude what was decided, the work order and why.
- **Reels inventories:** `.gitignore` now lets `reels/collection.json` and `reels/metadata.csv` through (owner: "add them to the repository"), and the reel media stay ignored. The repository is public, so committing the two files publishes the list of saved reels with their links, creators and captions.
- **Also:** ProjectState.md (Phase, Code, Next, a Machines row, `reel_identify.py`, the arena under Not started), Data.md (Rights, the songs and reels rows, results staying on the collaborator's laptop), CLAUDE.md (D13 in the memory table, the collaborator runs all processing, the reels inventories), AboutProjectContext.md (the same role change, D13 as the main reward and in the scope, the terms "party set" and "arena"), notes/README.md (the new notes and the two experiment notes indexed), engine/CLAUDE.md (a duplicated line about `reel_identify.py` removed) and `.claude/lessons.md` (new, two lessons from the owner's corrections).
- **Gates:** not run. Only docs and `.gitignore` changed, no code.

## 2026-12-14 — Reel identification by lyrics, step 1 of the reel benchmark (ENG-008, in progress) (collaborator + Claude Opus 5.5)

- **Why:** the owner's timeline asks for an evaluation metric from the reels and training started. Step 1 is knowing which library songs each reel uses, and where.
- **New:**
  - `engine/src/rdj/reel_match.py` (pure) matches a reel's timed words against the library's timed lyrics. Runs of rare 3-word phrases whose times advance together give the song, the position in the reel and the song, and the playback speed.
  - `engine/scripts/reel_identify.py` (`prepare` / `analyze` / `match`) runs reels through the normal stems + lyrics passes in their own store `library/_reels/` and writes a report with song names and times, never lyric text.
  - Tests: 7 matcher, 2 script.
- **Run (E13):** stems 141/141, lyrics 29/141, then stopped on request so the owner can pick up the progress; no identification results yet.
- **Plan + open questions:** `notes/research/2026-12-14-reel-benchmark-plan.md` covers steps 2 (hit@10 + cut accuracy metric) and 3 (ranker). The owner is asked for the reel captions and what "start training" means. Backlog: ENG-008 claimed, ENG-009 and ENG-015 annotated. Data.md: the WSL reel copy and `library/_reels/`.
- **Gates (WSL):** `pytest` 90 passed; `ruff check` and `ruff format --check` clean.
- **Decisions for the owner** (the owner wants to make them before work continues): new open questions Q8 (what "start training" means), Q9 (reel identification by lyrics + captions), Q10 (first reel metric), Q11 (re-plan the timeline), Q12 (where OPM / mixed-language labels live), each with options and a recommendation. Notes on Q2 and Q4 that they're probably moot.

## 2026-12-06 — Owner's timeline recorded; test text cleaned before commit (collaborator + Claude Opus 5.5)

- **Timeline** (relayed from the owner) recorded in the `Decisions.md` Register and `ProjectState.md` → Next: Mon 7 Dec evaluation metric from reels + training started, Wed 9 Dec MVP engine, Fri 11 Dec wordplay or blend, weekend 12–13 Dec a pairwise A/B page for transitions (new row WEB-8).
- **Before the commit:** two test files used two lines of a real song as sample text. They're replaced with invented words, so no lyrics go into git. The tests check the same behavior. `library/`, `songs/` and `reels/` (official lyrics, reports, stems, audio) are confirmed gitignored.
- **Gates (WSL):** `pytest` 81 passed; `ruff check` and `ruff format --check` clean.

## 2026-12-06 — Owner decisions: MVP route rules and re-downloading cut-short songs (collaborator + Claude Opus 5.5)

- **Recorded** (relayed from the owner): "for mvp, we do not mix OPM and non-OPM. If a song has mixed languages, we focus more on beat instead of doing risky wordplays." Also, cut-short songs "should be redownloaded." Both are in the `Decisions.md` Register; Q6 is marked partly answered (option 4 isn't needed for the MVP).
- **New backlog rows:** DATA-2 (re-download cut-short songs, then re-analyze only those) and ENG-025 (OPM / non-OPM separation and no wordplay on mixed-language tracks, feeding the planner items).
- **No code changed.**

## 2026-12-06 — Lyrics score check loosened after a listen, ENG-024 (collaborator + Claude Opus 5.5)

- **Listen (collaborator):** 6 of the 131 songs the score check turned down, each checked for whether the recording is complete against the official lyrics. "Shake It Off", "Lollipop", "Gasolina", "Rompe": complete. "Don't Stop Me Now": complete except the last ~13 s. "Stayin' Alive" (the control): a 1:32 edit, so it doesn't fit, as expected. Both cut files are noted in `Data.md`.
- **Decision:** the user chose the recommended limit: "let's go with your recommendation" (0.20; recorded in Q7).
- **Changed:** `REF_MAX_SCORE_DROP` 0.1 → 0.2 in `analyzers/lyrics.py`, with a new test (failing first) that a 0.15 drop is accepted. No stamp or `version` change: a looser limit only accepts more, so the 1,288 other results stay valid. Re-ran only the 131 score-rejected tracks with `--force --track` (E12): 0 failed, 119 switched to official text.
- **Result:** official lyrics on 1,379 of 1,419 tracks with a reference (97%). Word error rate over all official words: 0.274 (Whisper only) → 0.061 (first rollout) → 0.017 now, counting official text as correct.
- **Gates (WSL):** `pytest` 81 passed; `ruff check` and `ruff format --check` clean. Nothing committed.

## 2026-12-03 — Official lyrics rolled out to the whole library, Q7 (collaborator + Claude Opus 5.5)

- **Why:** the user relayed the owner's instruction, "zuraxy wants you to finalize the lyrics, which means you should look up the official lyrics and fix it", which replaced the earlier "Wait and bundle with Q6" (Q7 amended).
- **Lookups (E10):** `scripts/lyrics_reference.py` gained `--all` (every non-instrumental MVP track, own report name `lyrics-reference-all-<date>`) and `--track` (own report name), with 2 new tests. LRCLIB matched 1,419/1,424 (1,410 exact, 9 by search, 0 errors). Library-wide baseline for Whisper's words: median WER 0.24.
- **Re-run (E11):** lyrics on the 1,369 stale tracks under the watchdog, 6 h 18 m, 0 failed, 3 aborts (exit 134) recovered automatically. **Official text is now used on 1,260 of 1,428 tracks (88%).** Whisper's words stay on 164: 131 turned down by the score check, 24 likely another version, 4 too few words, 5 with no reference. 4 are instrumental.
- **Finding:** the score check (official mean alignment score no more than 0.1 below Whisper's) turns down the songs Whisper got most wrong (their baseline WER median is 0.47, vs 0.21 for accepted songs), 95 of them by less than 0.05. New backlog row ENG-024: listen first, then loosen.
- **Gates:** no engine code changed after the `--all` change. Last run in WSL: `pytest` 80 passed, `ruff check` and `ruff format --check` clean. Nothing committed; the WSL clone is untouched (code ran from the Windows checkout via `PYTHONPATH`).

## 2026-12-02 — Official lyrics in the lyrics pass, Q7 (b) (collaborator + Claude Opus 5.5)

- **Decision:** the user answered "Yes, build (b)" (recorded in Q7).
- **What changed:**
  - New `engine/src/rdj/lyrics_text.py` (pure): normalizing, word alignment and WER, the reference gate (insertion rate ≤ 0.2, at least 20 transcribed words), and line windows placed from Whisper's timed words, with skipped lines spread over the gaps.
  - The lyrics analyzer aligns the official lines when a cached reference fits. It keeps Whisper's words when the gate fails, under 80% of official words get timed, or their mean alignment score is more than 0.1 below Whisper's. Results record `text_source`, `reference` (stats) and `reference_rejected`, and keep Whisper's words in `whisper_segments`.
  - New override `"lyrics_reference": false`.
  - **No `version` bump:** the reference enters the stamp only when present, so only tracks with one go stale (checked: `rdj status` showed 1,378/1,428 after adding the 50).
  - `rdj merge` now carries `_lyrics_ref/` files where missing (never overwrites), because stamps depend on them.
  - `scripts/lyrics_reference.py` uses the shared text functions.
- **Validation (E9):** lyrics re-run on the 50 pilot tracks: 50/50 done, 0 failed. Official text was used on 42, and Whisper's words were kept on 8: 3 by the gate (the two E8 version mismatches and "Mamushi"), 5 by the score check (including "Rompe" and "La Mamá de la Mamá", which may be too strict; see ENG-023).
- **Tests:** 21 new (11 text, 8 analyzer, 2 merge). Gates in WSL: `pytest` 78 passed, `ruff check` and `ruff format --check` clean. Run from the Windows checkout via `PYTHONPATH`; the WSL clone's copy is not updated.
- **Mistake:** a backup command lost its shell variable inside `wsl.exe`, so an offline re-measure overwrote the E8 report (`lyrics-reference-20261202.*`). It was regenerated from the same cache and lyrics: identical WER per track and the same medians. A few per-track sub/ins/del splits moved slightly because the shared aligner breaks ties differently (e.g. "Rompe" deletions 333 → 335), so the table in the E8 note is approximate at that level.
- **Not done:** references and re-runs for the other ~1,374 tracks.

## 2026-12-02 — Lyrics accuracy measured against LRCLIB: 50-song pilot (E8) (collaborator + Claude Opus 5.5)

- **Approval:** after the entry below, the user answered "Owner confirmed, run it" (Q7 (a)).
- **Ran:** `engine/scripts/lyrics_reference.py`, default 50-song sample, ~2 min on the CPU. 50 references cached in the gitignored `library/_lyrics_ref/lrclib/`; report `library/_reports/lyrics-reference-20261202.*` (numbers only). No code changed since the entry below.
- **Result:** 50/50 matched by exact lookup. **Median word error rate 0.30.** Per reference word, substitutions are 14%, deletions 12% and insertions 1%, so the gap is mostly lines Whisper skipped, not shortened references. The worst tracks are missed lines, mixed or wrong language (Q6), and 2 likely version mismatches. Numbers in E8; write-up `notes/experiments/2026-12-02-lyrics-reference-pilot.md`; Q7 amended with a recommendation for (b).
- **Gates:** unchanged from the entry below (57 passed, ruff clean).

## 2026-12-02 — Lyrics reference check built, waiting on Q7 (collaborator + Claude Opus 5.5)

- **Why:** E7 showed timing and confidence are good, but word accuracy can't be measured without reference lyrics. The user asked to compare against public databases.
- **New:** read-only `engine/scripts/lyrics_reference.py` (ENG-023). It looks each track up in LRCLIB by first artist, title, album and Spotify length, with a search fallback and a ±10 s length match so other versions aren't used. It caches the reply in the gitignored `library/_lyrics_ref/lrclib/` and reports word error rate (sub/ins/del) per track, language and source, with numbers only and never lyric text. `--offline` makes no network calls. The default sample is 50 songs (en 30, tl 8, es 6, ko 4, ja 1, pt 1; seed 7).
- **Decision:** new open question **Q7** (measure only / align official text / no), with a recommendation. In the collaborator's session the user wrote "im the owner, approve."; the roles name the owner as `Zuraxy`, so the pilot waits for the owner to confirm. No lookups have been made.
- **Tests:** 15 new. Gates in WSL: `pytest` 57 passed; `ruff check` and `ruff format --check` clean on the new files. An offline dry run on the real library picked 50 tracks with the quotas met; its empty report was deleted.

## 2026-12-02 — Correction: the override count is 58, not 61 (collaborator + Claude Opus 5.5)

A count of the `overrides.json` files in the collaborator's library gives **58** (en 38, tl 13,
es 3, instrumental 4): **48** after 1 Dec, plus 10 on 2 Dec. The "51" in the 1 Dec entries, in
Experiments E5 and in the Decisions register entry for ENG-022, and the "61" in the entry below,
were miscounted by Claude. Backlog and Data.md are corrected; the owner's merge should report
`overrides.json: copied 58`.

## 2026-12-02 — 10 more lyrics corrections from the language survey (collaborator + Claude Opus 5.5)

The E6 survey found 10 tracks whose stored lyrics language was plausible but wrong. Each got a
`lyrics_language` override, using the survey's sung-window language, matched by name in the survey
CSV. Then their lyrics were re-run: 10/10 done, 0 failed, 11.9 s/track, GPU ≤ 5.8 GB.

- **Tagalog** (were en, or pt for "Pagsamo"): Up Dharma Down "Unti-Unti", Arthur Nery "Pagsamo", I Belong to the Zoo "Sana", December Avenue "Huling Sandali", IV OF SPADES "Mundo". All now have real Tagalog lyrics.
- **Spanish** (were en): "Despacito (Remix)", Daddy Yankee "Limbo" and "Rompe". The Spanish is right; the "Despacito" English intro comes out as Spanish-sounding filler (a per-segment case, Q6), and "Rompe" has invented intro text ("¡Suscríbete al canal!", ENG-021).
- **English**: Sabrina Carpenter "Tears" (was ja), Tyga "Ayy Macarena" (was es).
- The genuinely mixed tracks ("Calle Ocho", "I Like It", "APT.", …) were left alone; forcing one language would lose the other's words.
- **61 tracks now carry overrides.** Lyrics are still 1,428/1,428. No code changed.

## 2026-12-01 — `rdj merge` carries overrides (ENG-022); language survey (E6) (collaborator + Claude Opus 5.5)

- **Merge fix:** `rdj merge` used to drop `overrides.json`, so the 51 lyrics corrections would never have reached the owner, and the owner's next run would have redone those lyrics with auto-detection. It now copies an incoming `overrides.json` only where none exists, never edits or overwrites one (a differing one is reported), and skips tracks analyzed from different audio. The CLI prints the counts. Engine invariant 4 gets this transport exception (`engine/CLAUDE.md`; Decisions register, for the owner to confirm).
- **Survey:** new read-only `engine/scripts/language_survey.py`, ~55 min on the MVP set. Q6 options 1+2 got 43/44 override labels right. 24 tracks (1.7%) mix languages. ~10 more stored languages are plausible but wrong (OPM as en, Spanish as en, "Tears" as ja). Write-up: `notes/experiments/2026-12-01-language-survey.md`; numbers in E6; evidence added to Q6.
- **Tests:** 11 new (4 merge, 7 survey). Gates in WSL: `pytest` 42 passed, `ruff check` and `ruff format --check` clean. Changed files copied into the WSL clone with LF endings.
- **Not done:** the ~10 newly found wrong languages are not corrected yet.

## 2026-12-01 — Heavy run complete; override round 2 (collaborator + Claude Opus 5.5)

- **Done:** stems and lyrics for all 1,428 MVP tracks (`rdj status`: 1428/1428 both). ENG-010b is done; the results are in the collaborator's WSL `library/`, and ENG-010d (merge to the owner) is next. Numbers in Experiments E5.
- **Override re-run:** 47 tracks, 0 failed. Drake "Passionfruit", The Weeknd "The Knowing" / "The Morning", Up Dharma Down "Indak" and Calein "Umaasa" now have real lyrics (they were Russian or Arabic-script). Lana Del Rey, The 1975, Travis Scott and others now have word timings (they had 0).
- **Round 2:** forced English still gave filler, so Martin Garrix "Animals" ×2 and Calvin Harris "My Way" are now `instrumental`. Karencitta "BamBamBam" gives filler in en and tl and is left for a human to listen to (ENG-021). One late misdetection, Calvin Harris "Slide" (`mi`, 0 timed words), is now `en` with 414 timed words. That makes 51 overrides in all. Final languages: en 1,342, es 33, tl 29, ko 14, pt 3, ja 2, fr 1, instrumental 4.
- **Still open:** Whisper filler at the start of some tracks and 🎵 tokens (ENG-021). The detection design is ENG-020, the owner's call.

## 2026-12-01 — Lyrics overrides; 47 misdetected tracks corrected (collaborator + Claude Opus 5.5)

The full run's lyrics pass finished for every track except the corrected ones. With the per-track
GPU release in place, it crashed only twice in ~900 tracks. 47 tracks had detected languages that
can't be right (nn, ar, la, jw, yo, ms, cy, ru, tr). Checked by name, all are English or Filipino
songs.

- **Engine:** `LyricsAnalyzer` reads two `overrides.json` keys (D10; Decisions register). `lyrics_language` forces the language for that track, beating auto-detect and `--language`, and the result carries `language_from: "override"`. `instrumental: true` stores an empty result without running Whisper. Overrides enter the stamp only when set, so the other 1,381 results stay fresh.
- **Data:** wrote `overrides.json` for 47 tracks in the collaborator's WSL library: 38 `en`, 8 `tl` (Up Dharma Down ×3, Calein, Lola Amour, December Avenue, Callalily, Join The Club), 1 `instrumental` (The Weeknd, "Out of Time - Instrumental"). Each has a `lyrics_note` saying what was detected. Then re-ran lyrics for those 47.
- **Tests:** `tests/test_lyrics_overrides.py` (6). Gates in WSL: `pytest` 31 passed, `ruff check` and `ruff format --check` clean. `lyrics.py` copied into the WSL clone with LF endings.
- **Correction:** earlier today I said the run had stopped at 14:14 UTC. It hadn't; my process check was wrong. It finished on its own.
- **Still open:** the detection design (ENG-020, owner) and automatic near-instrumental handling (ENG-021).

## 2026-12-01 — Lyrics pass: release GPU memory after every track (collaborator + Claude Opus 5.5)

The bounded alignment cache (entry below) didn't stop the crashes: 5 more followed, each after
24–52 tracks. Then the run slowed to ~130 s/track (GPU 24% busy, 7.7 of 8 GB used). From 8:02 local,
a training job from another project (`D:\DJ\DataDiggers`, `finetune_e5.py base`) held 6.5 GB of the
GPU. The run was stopped at 505/1,428 lyrics so the GPU could be freed.

- **Fix:** `LyricsAnalyzer.run()` now wraps the work (moved unchanged into `_run()`) and always calls `_release_gpu()` afterwards, even when the track fails, so torch's cached blocks don't pile up between tracks. Output is unchanged; no version bump.
- **Tests:** 2 new in `tests/test_lyrics_align_cache.py`. Gates in WSL: `pytest` 25 passed, `ruff check` and `ruff format --check` clean.
- **Deployed:** copied into the WSL clone with LF line endings (the earlier copy had CRLF, which showed as a whole-file diff).
- **Recommended setting:** NVIDIA Control Panel → CUDA - Sysmem Fallback Policy → Prefer No Sysmem Fallback, so a full GPU crashes (and the watchdog restarts) instead of crawling.
- **Not verified yet:** that the lyrics pass now runs without crashes.

## 2026-12-01 — Lyrics pass: bounded alignment-model cache, ENG-019 (collaborator + Claude Opus 5.5)

The full run's lyrics pass (E4) crashed every 24–75 tracks. The watchdog kept restarting it, but
the windows were closed on 30 Nov with lyrics at 343/1,428. Cause: `LyricsAnalyzer` kept one
wav2vec2 alignment model on the GPU for every detected language until the pass ended. 8 languages
were loaded after 353 tracks, and GPU use reached 7.9 of 8 GB.

- **Fix:** `lyrics.py` keeps at most `ALIGN_CACHE_SIZE = 2` alignment models (least recently used dropped, GPU memory released), and remembers languages with no model so they're tried once. Output is unchanged, so no version bump and no stale results.
- **Tests:** `tests/test_lyrics_align_cache.py` (4, fake `whisperx`). Gates in WSL: `pytest` 23 passed, `ruff check` and `ruff format --check` clean.
- **Deployed:** copied into the collaborator's WSL clone (`~/freereign`, now an uncommitted change identical to this one) and picked up by a watchdog restart at 23:20 UTC 30 Nov. Lyrics at 360/1,428 and progressing.
- **Found:** 13 of 353 lyrics have implausible detected languages (nn, la, yo, jw) → ENG-020, owner's call.
- **Not verified yet:** that the crashes are gone for the rest of the pass.

## 2026-11-29 — Heavy-run watchdog, ENG-018 (collaborator + Claude Opus 5.5)

The first full run hung about 5 minutes in. A Windows NVIDIA driver reset (`nvlddmkm` event 153 at
12:04:59) left the process spinning in `cuMemcpyHtoDAsync` inside Demucs: 0% GPU, 129% CPU, no
error, with no end in sight. It was diagnosed with `py-spy dump --native`.

- **New:** `engine/scripts/heavy_watchdog.py`, stdlib only. It runs `uv run rdj analyze --device cuda` and tails the run log. It kills and restarts the run when no track finishes for 10 min, when 5 tracks fail in a row (a lost GPU makes every track fail fast), or when the run exits without its summary. A clean finish, a finish with some failed tracks, and Ctrl+C all stop it. Two attempts in a row with no progress → exit 75, and a PowerShell loop in the README then runs `wsl --shutdown` and relaunches (3 times at most). `--device cuda` is pinned so a broken GPU can't fall back to the CPU silently.
- **Docs:** `engine/README.md` step 4 (watchdog launch), step 3 (`source ~/.local/bin/env` after setup, INF-7), and two troubleshooting rows. `engine/CLAUDE.md` file map.
- **Gates:** `pytest` 19 passed (8 new in `tests/test_heavy_watchdog.py`, skipped on Windows), `ruff check` and `ruff format --check` clean. Run in WSL against the collaborator's venv.
- **Not verified:** recovery from a real driver reset. The tests use fake runs.

## 2026-11-29 — GPU benchmark (E3) done; Q3 resolved as `htdemucs_ft` (collaborator + Claude Opus 5.5)

- **Setup:** NVIDIA driver updated to 621.40, WSL2 Ubuntu installed, `setup-wsl.sh` run, MVP audio copied into the WSL home with `rdj handover` (1,428 files), then `rdj ingest`.
- **Benchmark:** `rdj analyze --benchmark` passed 10/10 in both passes. Stems 31.9 s/track (~12.7 h for the MVP set), lyrics ~8.9 s/track without one-off downloads (~3.5 h). Peak GPU memory 5.5 of 8 GB. Full numbers in `Experiments.md` E3.
- **Decision:** Q3 resolved as `htdemucs_ft` (Decisions register). ENG-010a done; ENG-010b is ready to run.
- **Found:** INF-7 (after setup the shell has no `uv` on PATH; the README needs a line). The `torchcodec` warning during lyrics is harmless, because the engine passes in-memory samples.
- **Gates:** not run, because no code changed.

## 2026-11-29 — Collaborator laptop: audio in place for the heavy run (collaborator + Claude Opus 5.5)

The ENG-010a GPU benchmark is claimed. The audio came as a Google Drive export of the owner's whole
"DJ Project" folder (6 zips, 11 GB in `D:\DJ\`) rather than the handover drive.

- **Audio:** extracted to `D:\DJ\FreeReign\songs\`: 2,688 MP3s, the original `manifest.csv`, 9.6 GB. The engine's own `read_manifest` + `SourceResolver` find audio for **all 1,428 MVP tracks**, including the 2 that `Data.md` lists as failed downloads. The export's `Reels/` is left in `D:\DJ\_export\`.
- **Machine check:** RTX 4060 Laptop, 8 GB VRAM, 16 GB RAM. NVIDIA driver 551.76 (older than CUDA 12.8 needs). WSL 2.3.24, but no Ubuntu distro yet. C: is 95% full (28 GB free), so Ubuntu should live on D:.
- **Still to do (collaborator's hands):** update the driver, install Ubuntu on D:, run `setup-wsl.sh`, copy the MVP set into the WSL home with `rdj handover`, then `rdj analyze --benchmark`.
- **Gates:** not run, because no code changed. `rdj ingest` and `rdj doctor` not run yet, since there is no WSL environment.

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
