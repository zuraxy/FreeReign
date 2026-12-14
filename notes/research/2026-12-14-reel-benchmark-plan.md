# Reel benchmark and first training: plan and progress (14 Dec 2026)

Collaborator + Claude Opus 5.5. For the owner's timeline item "evaluation metric using reels +
start training" (Decisions → Register, 6 Dec). Backlog: ENG-008 (step 1), ENG-009 (step 2),
ENG-015 (step 3).

## The plan

Built on D3 (reels are recipes, not an audio reward) and D7 (hybrid reel identification).

1. **Identify the songs in each reel (ENG-008) — in progress.** Run each reel through the
   existing stems + lyrics passes, then match its timed words against the library's timed
   lyrics. A run of shared 3-word phrases whose timings advance together gives: which song, where
   it plays in the reel, where that is in the song, and the playback speed. Lyrics survive the
   tempo and key changes that break audio fingerprints, and 97% of library songs now have
   official lyrics (E12). Two songs in one reel = one transition (A → B, cut times on both).
   **Limit:** instrumental-only parts are invisible to this; they need D7's audio matching later.
2. **Evaluation metric (ENG-009).** For each reel transition A → B, ask the planner "what follows
   A, and where do you cut?". Report **hit@10** (is the reel's B in the top 10 candidates?) and
   **cut accuracy** (is the planned exit / entry within one bar of the reel's?). Needs beats/BPM
   (ENG-004) for "one bar", and a candidate list from the planner (ENG-005).
3. **Start training (ENG-015).** A ranker over candidate (A, B, cut) plans: reel transitions are
   positives, same-A pairs the DJ didn't choose are negatives. First features: BPM ratio, key
   (Camelot) distance, shared lyric words at the cut, vocal overlap, energy delta. Scored by the
   step-2 metric against the rule-based scoring. No model generates audio (D3).

## Open questions for the owner

- **Captions:** can the owner send `reels/collection.json` and `reels/metadata.csv` (small text
  files, no audio)? Captions often name the songs. They'd confirm step 1 and cover reels it
  misses. The collaborator's laptop has only the reel audio and video.
- **"Start training":** read here as training the step-3 ranker (D3: models choose plans, never
  generate audio). If the owner meant something else, step 3 changes.

## Progress (14 Dec)

**Built (uncommitted at the time of writing; tests green):**

- `engine/src/rdj/reel_match.py`, pure: `tokens()` (normalized timed words), `LyricsIndex`
  (3-word phrase index over library lyrics, with document frequency), `find_segments()`.
  Rules: phrases in more than 2% of songs (and more than 3) are ignored. A segment needs at least
  3 chained anchors (5+ consecutive matching words), 2 of them from phrases in at most 3 songs.
  The playback speed must be 0.7–1.45×. Overlapping matches with near-equal scores are kept as
  alternates (duplicate copies of a song). Tests: `tests/test_reel_match.py` (7).
- `engine/scripts/reel_identify.py`:
  - `prepare` registers reels as tracks in `<library>/_reels/`.
  - `analyze` runs stems + lyrics on them with the normal analyzers, stamps and resumability.
  - `match` writes `_reels/_reports/reel-matches-<date>.json/.csv`: song names, times, speeds;
    no lyric text.
  - Tests: `tests/test_reel_identify.py` (2).

**Run (E13), stopped on request:** 141 reels copied into the collaborator's WSL
(`~/freereign/reels/MP3`, 168 MB) and registered. Stems 141/141, lyrics 29/141, 0 failed.
`match` has not run yet, so there are no identification results.

## How to continue (collaborator's laptop: the GPU and the reel results are there)

From `~/freereign/engine` in WSL, with `RDJ_LIBRARY_ROOT=~/freereign/library`:

```
uv run python scripts/reel_identify.py analyze --reels-dir ~/freereign/reels/MP3 --device cuda   # resumes: ~112 lyrics left, ~15 min
uv run python scripts/reel_identify.py match                                                      # CPU, minutes
```

Then:

1. Read the report: how many reels matched a song, how many show a transition.
2. Spot-check ~10 reels by ear against the matched songs and times.
3. Tune the thresholds in `reel_match.py` if needed.
4. Record the run in Experiments.

**On the owner's machine:** no GPU and no reel analysis yet. The useful parallel work there is
ENG-004 (beats/BPM/key, CPU), ENG-005 (plan schema + candidate list) and the captions above.
Steps 2–3 need all of these.

## Risks for the week

Step 2 needs ENG-004 and ENG-005, and Wednesday's MVP engine also needs the renderer (ENG-006).
None of the three had started as of 14 Dec.
