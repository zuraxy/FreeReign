# The engine on 15 Dec 2026: what was built, how it works, what's unproven, where it could go

Collaborator + Claude Opus 5.5. Written so that whoever picks up the engine next, a person or an
AI, can carry on without the chat history. It covers the work of 14–15 Dec on `collab/light-tier`,
committed together. Like every note, it is a record and not an authority. If it disagrees with
[ProjectState.md](../../ProjectState.md), [Backlog.md](../../Backlog.md),
[Decisions.md](../../Decisions.md) or [Experiments.md](../../Experiments.md), they win. The run
numbers are in Experiments E14–E22, and the agent's design choices are in the Decisions Register
(15 Dec rows), marked "for the owner to confirm".

## In short

- The engine goes from the music library to rendered transitions without anyone checking it by
  hand. It analyzes songs (beats, key, loudness, structure, style), picks the next song and a
  transition (`rule-2`), renders it, judges the render with an automatic critic, and measures
  itself against DJ reels.
- `rule-2` is the default planner. `rule-1` is kept as the baseline. On 40 songs, rule-2 scores
  0.894 on the critic (74% of transitions with no fault found) against rule-1's 0.869 (69%). On
  the reels, its exits land within 8 bars of the DJ's cut 42% of the time, up from 11% before
  tuning (E22).
- No person has judged rule-2's output yet. A closed-beta listening set of 16 full previews waits
  in `library/_listening/20261215/` for the owner (Zuraxy) and the collaborator. They decide
  whether it is ready for the arena.
- Song choice is the weakest part. The song a reel played next sits around rank 80–90 out of
  1,109 candidates, and no feature the engine has predicts it well.

## Where things are and how they run

- **Machine.** Everything runs on the collaborator's laptop (RTX 4060 Laptop, 8 GB), one job at
  a time (owner, 14 Dec), in WSL2 Ubuntu.
  - Songs: `~/freereign/songs`.
  - Analysis store: `~/freereign/library`.
  - Python environment: `~/freereign/engine/.venv`.
  - Code: this repository's checkout on the Windows side (`D:\DJ\FreeReign`, seen in WSL as
    `/mnt/d/DJ/FreeReign`), run with `PYTHONPATH=/mnt/d/DJ/FreeReign/engine/src` and
    `RDJ_LIBRARY_ROOT` / `RDJ_SONGS_ROOT` pointing at the folders above.
  - The commands are listed in [engine/CLAUDE.md](../../engine/CLAUDE.md) and
    [engine/README.md](../../engine/README.md).
- **Model files.** Discogs-EffNet and its six heads are in `~/.cache/rdj/models/discogs-effnet/`
  in WSL (21 MB, CC BY-NC-SA 4.0, personal use, never committed). Downloading them from inside WSL
  timed out, while the same URLs worked from Windows. The files were downloaded on Windows and
  copied in. Names and the source URL are in `engine/README.md`.
- **Reports** live in `~/freereign/library/_reports/` and hold numbers and song names only:
  - `transition-eval-20261215*.json/.csv`, where `-run2` and `-run3` are the earlier runs;
  - `reel-metric-20261215*.json`;
  - `labels-*`, `planner-survey-*`.

  Renders live in `library/_mixes/`, `library/_arena/sets/` and `library/_listening/`. They are
  private renders of copyrighted songs. [Data.md](../../Data.md) lists every dataset.

## What was built, in the order it was built

### 1. Light tier (ENG-004, E14–E15)

`rdj analyze --tier light --selection party` runs four stamped analyzers over all 1,111 party
tracks: `beats`, `key`, `energy` and `structure`.

- **`beats`** uses beat_this on the GPU and gives beats, downbeats, BPM and `ibi_spread`, a
  measure of how steady the grid is. In version 2 the BPM is fitted over the beat grid. Version 1
  took the median interval on beat_this's 20 ms grid, which left only 42 distinct BPMs across the
  library.
- **`key`** uses librosa chroma on the instrumental stem with Krumhansl-Kessler templates, and
  gives a Camelot code and a confidence.
- **`energy`** gives integrated loudness (LUFS) and peak, plus per-bar levels for the full mix,
  the low end (under 150 Hz), the vocals and the instrumental.
- **`structure`** gives section starts from bar-level novelty and an 8-bar phrase grid.

A 20-track listening spot-check (ENG-004c) was skipped: the collaborator declined per-file checks.

### 2. Plans, `rule-1`, route labels (ENG-005, ENG-025, E15)

- **The plan schema** (`rdj/plan.py`, schema 1) holds:
  - one move from A to B;
  - the exit and entry at analyzed downbeats;
  - primitives on a beat timeline, where beat 0 is A's exit downbeat;
  - the features, the score's components, a templated "why", and a `plan_id`.
- **`rule-1`** (`planner.py`) has two moves, `cut` and `echo_out`. Its score is a weighted sum
  of tempo, key, phrase, energy and placement.
- **Route labels** (`labels.py`): OPM and non-OPM songs never mix (owner rule, 6 Dec). Mixed
  language is labelled too. Both labels are computed, and `overrides.json` wins.

### 3. Renderer, API, the web player, the arena's engine side (ENG-006, ENG-007, WEB-4, ENG-026, ENG-027, E16–E17)

- **The renderer** (`render.py`) renders only the transition segment. A's original, the segment
  and B's original splice together exactly at unity gain.
- **`rdj serve`** (`api.py`) feeds `ApiMusicEngine` in the web app. The app plays real songs with
  gapless transitions behind `NEXT_PUBLIC_RDJ_ENGINE=api`; the mock stays the default.
- **The arena** (`arena.py`, `leaderboard.py`) renders battle clips and stores votes, with a
  Bradley-Terry leaderboard and a gate. The page (WEB-8) is not built. The owner picked design A
  (side by side) on 15 Dec.

### 4. Reel identification (ENG-008, E18)

Lyrics were run on all 141 reels, then `match` found library songs in 100 reels and a transition
in 50. That gives 81 adjacent A → B pairs. The report is in
`library/_reels/_reports/reel-matches-20261215.json`.

### 5. The first listening check, and the owner's amended order (E19)

The collaborator listened to 14 rule-1 renders and found them rough. The numbers behind that:
- B entered at its intro (bar 0) in 12 of 14, often thin or without drums.
- A was cut mid-vocal into an instrumental B 3 times.
- Exits came late or in quiet outros.
- A 160 → 81 BPM half-time pair counted as matched.
- There were too few moves.

The owner then set the order (Decisions, 15 Dec):
- the engine first;
- Q15 (b): blends with a bass swap, filter fades, drop mixes, wash-outs, brakes;
- Q16 (b): fix the scoring and add vibe before any arena votes;
- the two of them act as a closed beta and veto when it is ready.

### 6. `rule-2` (ENG-030 + ENG-034), `engine/src/rdj/rule2.py`

- **Candidates.** Exits are A's phrase or section starts after its first quarter. Entries are
  B's start, sections and phrases, and only its first 40% for overlaps.
- **Two families of moves.**
  - **Cut-like**, where A stops at beat 0 and B starts at beat 0:
    - `cut`;
    - `drop_mix`: only onto a B section where B gets ≥ 3 dB louder, with a high-pass sweep on A
      over the last 4 beats;
    - `echo_out`: echo plus a high-pass sweep;
    - `wash_out`: echo plus reverb plus a sweep to 2 kHz, with an 8-beat tail;
    - `brake`: A slows to a stop over 2 beats.
  - **Overlap**, where B starts under A:
    - `blend`, over 8 or 16 bars: equal-power fades, and the bass swaps halfway (B's low end is
      cut until then, A's after);
    - `filter_fade`: A is high-passed away under B.

    In both, B is held at A's tempo during the overlap and then eased back to its own over 8
    beats.
- **The score** is a weighted sum of components, each 0 to 1, multiplied by a factor for every
  fault found. The idea is that one bad trait can't hide behind good ones.
  - **Components:** tempo, key, phrase, energy, groove (low-end continuity), vocals, vibe, fit
    (how well the move suits the moment) and timing.
  - **Faults and their factors:**
    - thin entry, sparse entry and energy hole: 0.5 each;
    - tempo gap: 0.5;
    - quiet exit, vocal dropout, half-time fold, key clash, vocal clash and level jump: 0.6 each;
    - stretch far and loudness gap: 0.7 each;
    - chopped line: 0.8.

    Each fault is named in the plan's features and in its "why".
- **The current weights**, after the E21 tuning:

  | Component | tempo | key | phrase | energy | groove | vocals | vibe | fit | timing |
  | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
  | Cut-like | .156 | .117 | .117 | .078 | .117 | .078 | .20 | .037 | .10 |
  | Overlap | .117 | .156 | .117 | .039 | .078 | .117 | .20 | .076 | .10 |

- **Limits on overlaps.** An overlap is allowed only when all of these hold:
  - the tempo gap is 3% or less;
  - there is no half-time fold;
  - both grids are steady (`ibi_spread` ≤ 0.1);
  - the downbeats over the overlap span the right time (no missed downbeat);
  - the overlap lasts under 32 s.
- **Move priors.** `brake` scores × 0.8 and `wash_out` × 0.9, so effects season a set instead of
  dominating it. Before the priors, brakes took 16 of 39 top picks.
- **Wiring.** `planner.plan_pair` and `planner.next_tracks` take `version=`, and the CLI takes
  `--planner rule-1|rule-2`. The default is `planner.PLANNER_VERSION = "rule-2"`.
- **Not renamed.** The planner kept the name "rule-2" through the 15 Dec tuning because it had not
  been released. If it changes again after this commit, give it a new version name, as
  `rule2.py`'s docstring asks.

### 7. Renderer additions (`render.py`)

- **New primitives:**
  - `gain` (linear or equal-power curves);
  - `eq` on the low band, a zero-phase scipy crossover that sums back to the input exactly;
  - a low-pass filter;
  - `reverb` (pedalboard);
  - `brake` (a speed ramp to 0).
- **B may start before beat 0**, and stretches run back to back: hold at A's tempo, then ramp.
- **A click test showed that pedalboard's time-stretch keeps beats within about 2 ms,** so the
  stretch itself is not what put E22's blends out of step.

### 8. Style and vibe (ENG-004b, E20), `analyzers/style.py`

- **The model** is Discogs-EffNet as ONNX on the CPU (onnxruntime 1.32.0, the `style` extra),
  run with `rdj analyze --tier style`. It took 28 minutes for 1,111 tracks.
- **The input** is rebuilt with librosa to match Essentia's `TensorflowInputMusiCNN`: 16 kHz
  mono, a 512-point FFT with hop 256, 96 Slaney mel bands, log10(1 + 10000x), and 128-frame
  patches every 62 frames.
- **It stores** the mean over patches: the genre, the top 10 styles, six mood and danceability
  probabilities, and a 1,280-number embedding.
- **Vibe** is the cosine between two songs' embeddings, rescaled so that the library's 5th
  percentile (0.37) maps to 0 and its 95th (0.78) to 1.
  - It is not centered on the library's mean. Centering separates genres a little better (0.17
    vs −0.05, against raw 0.66 vs 0.55), but it would make a plan depend on the rest of the
    library.
  - Nearest neighbours look sensible: One Kiss sits next to Friday, Illusion and Drinkin'.
- **The moods are stored but not used.**

### 9. The critic (ENG-033), `rdj/critic.py` (version 3)

The critic measures the rendered preview, not the plan, so it also catches mistakes in the
renderer or the analysis. Its faults, with their weights (score = 1 minus the sum of the faults
found):

| Fault | Weight | What triggers it |
| --- | --- | --- |
| silence | .4 | a stretch under −50 dBFS lasting 0.3 s |
| trainwreck | .4 | in an overlap, A's and B's beats more than 35 ms apart at the median, or 70 ms at the 90th percentile |
| level dip | .3 | the level falls more than 8 dB under both songs |
| beat break | .3 | an interval across the change that isn't ½, 1 or 2 beats within 20% |
| bass dropout | .25 | more than 10 dB lost under 150 Hz while A had a low end |
| level jump | .15 | more than 6 dB between the songs |
| clipping | .1 | more than 0.1% of the segment at full scale |

- **How a trainwreck is measured.** For an overlap, `transition_eval.py` also renders the
  segment with only A and with only B, and tracks each one's beats separately. Beat tracking on
  the mixed audio can't tell "half a beat out of step" from double time.
- **Why it went from version 1 to 3:**
  - Version 1 read the beat tracker switching to double or half time as stumbles and wrecks.
    Version 2 made it octave-aware and added the separate A and B tracking.
  - Version 3 counts clipping inside the segment only, because the songs' own masters already
    clip.
- **What it doesn't judge:** taste, song choice, or a vocal line cut off into silence. Its
  thresholds are the agent's estimates, and no listener has checked them.

### 10. The reel benchmark (ENG-035 + ENG-009, E21), `scripts/reel_metric.py`

- **Which reel transitions it trusts.** A transition is two adjacent matched segments of
  different songs. It is trusted when:
  - both segments rest on at least 5 anchors;
  - neither has an alternate song scoring within 10%;
  - both speeds are within 0.8–1.3;
  - the gap between them is 20 s or less and they don't overlap.

  39 of 81 pass. A rule that the two speeds must agree was dropped, because DJs pitch each song
  separately.
- **Where the cut is.** The matcher hears lyrics, not the cut. So the reel's cut is treated as a
  window, from A's last sung anchor to the end of the gap, with the mirror window in B.
- **Metrics:**
  - B's rank among all ~1,109 candidate songs for A, and hit@10;
  - the exit and entry error of the top plan, in bars from the window;
  - the same for the best plan anywhere on the pair's menu.

### 11. Tuning (E21–E22)

- **On the reels, the menu is fine; the choice isn't.** For 82% of exits and 97% of entries, a
  plan within 8 bars of the reel's cut was already among the candidates. Only the scoring picked
  others.
- **Reels leave A early, at a median 29% of the song, and enter B at 17%.** That agrees with the
  listening check, where late exits sounded like the next song in a playlist. So `timing` was
  added (leave A by its middle, enter B in its first minute) and the "early exit" fault was
  dropped.
- **No single component ranks the reel's B better than the blend of all of them.** Vibe was
  raised to 0.20 because of the listening check. On the reels the difference was within noise
  (38 transitions).
- **Tuning was done offline, on a dump of rule-2's top 30 plans per pair** (scratch scripts, not
  in the repo). It was then confirmed on full runs.
- **Blends that sounded out of step mostly had tempo gaps over 3%,** hence the 3% limit. The
  cause is still open (ENG-037). Suspects: B's start placed with A's average BPM, or irregular
  downbeat lists. A missed downbeat in a quiet stretch makes bar numbers stop matching time.

### 12. The closed-beta listening set (E22), `scripts/listening_set.py`

- **How the songs are picked.** The seed differs from the eval's, so the songs are not the ones
  the engine was tuned on.
- **The set:**
  - files 01–12 are the engine's own picks that passed the critic (12 of 17 tried, 71%);
  - files 13–16 are move showcases: `drop_mix`, `wash_out`, `brake`, `filter_fade`.
- **One pair, four transitions.** Files 14–16 use the same pair as 01 (Chosen → Baby By Me), so
  01 and 14–16 compare four transitions on one pair, as the owner suggested for the arena.
- **The files** are in `library/_listening/20261215/` with `list.csv`. From Windows they are at
  `\\wsl$\Ubuntu\home\abrelle_yin_lopez\freereign\library\_listening\20261215\`.

## Numbers across the runs (40 sampled songs; reels: 38 trusted transitions)

| Run | Planner | Critic mean | No fault | B at bar 0 | Moves (top picks) | Reel exit ≤ 8 bars | B's median rank |
| --- | --- | --- | --- | --- | --- | --- | --- |
| E21, critic v1 | rule-1 | 0.833 | 59% | 80% | cut 21, echo_out 18 | 10.5% | 201 |
| E21, critic v1 | rule-2 untuned | 0.844 | 59% | 59% | blend 30, brake 7, other 2 | 10.5% | 81 |
| E22, critic v3 | rule-1 | 0.869 | 69% | 80% | cut 21, echo_out 18 | — | — |
| E22, critic v3 | rule-2 final | 0.894 | 74% | 28% | blend 18, echo_out 9, cut 8, drop_mix 4 | 42% (before the move priors) | 91 |

Critic scores from different critic versions are not comparable to each other.

## Known problems and what was not verified

- **No human has heard rule-2.** The critic and the reels are proxies. The closed beta decides.
- **Song choice is weak** (ENG-039). Reel choices probably rest on things the engine can't see,
  such as trends, themes or lyrics.
- **Blends are limited to a 3% tempo gap** (ENG-037). DJs blend across ±6–8%.
- **The arena's `clip()` assumes the transition starts near A's exit,** but a 16-bar blend starts
  up to 32 s earlier. In the web player, B's position inside a stretched segment is approximate
  (ENG-038). Neither has been checked with overlaps.
- **Irregular downbeat lists** (missed downbeats in quiet stretches) affect bar-based features
  everywhere, not only blends. rule-2 only guards overlaps against them.
- **The critic's own faults:** `level_dip` (6 in E22) is still the most common. The thresholds
  are untested against a listener.
- **The early runs' rows are gone.** The undated report files are overwritten by each run. E21's
  first runs survive only as the summaries in Experiments.md.

## Directions from here

What follows is the owner's stated direction, quoted where possible, with options under each.
It is guidance, not a fixed instruction: the owner decides product questions, and the evidence
(listening notes, votes, the reels) should decide between engineering options. Check
Decisions.md for anything decided after this note.

1. **The closed beta first.** Owner: "reel is a good benchmark, but our taste is also important.
   Treat us as closed beta test." Then they veto or pass the engine for the arena.
   - **Options:** take their notes per file, as in E19, and turn each complaint into a measurable
     fault or component. Re-render a fresh set after each round, with a different seed, so the
     engine isn't tuned to one set of files.
   - The collaborator doesn't want to check every file ("let's make it so that the engine is too
     good that you don't need me checking every mistake you make"). So their listening is best
     kept short and occasional, with the critic and reels doing the routine checking.
2. **Then the arena (WEB-8, design A; WEB-8b, the phone game card, later).** Owner: compare
   "only the same pair, with different transitions" first.
   - **Before votes:** fix ENG-038, so clips frame overlaps correctly.
   - **Still open:** Q13, how the owner and invited listeners get the clips.
   - **Owner's ideas** (recorded as ideas, not decided): favourite transitions, and ranking songs
     by popularity (ENG-032).
3. **Wordplay after the transitions are good.** Owner on Q15: "B now. Wordplay later after
   perfecting this" (ENG-011).
   - **Option:** the lyrics with word timestamps and the stems are already in the library, so a
     `wordplay_cut` (cut on a shared word or phrase) or a `vocal_over` (B's vocal stem over A's
     instrumental) can reuse them.
   - D1's ambition order (mashups → transitions → selection) is also stems-based.
4. **The learning loop once votes exist** (Q8: "at least the code or reinforcement learning
   pipeline"):
   - a reward model on arena votes (ENG-015);
   - a bandit for which battles to show (ENG-028);
   - the gate (ENG-027: a new planner must beat the old one in votes and not drop on the reel
     metric).

   The reel metric and the critic are ready to be the gate's offline half.
5. **WEB-10 later.** Owner: "I want the engine first. If it passes our standard then that's the
   next checkpoint of deciding things."
6. **Engine options the evidence points at.** These are not the owner's instructions; pick by
   what the closed beta says:
   - **ENG-037:** find why wide-tempo blends drift, then widen the 3% limit. A first step: place
     B by A's actual downbeat times instead of its average BPM.
   - **ENG-039:** better song choice. Options: the stored moods, an energy arc across the set
     rather than pair by pair, popularity later.
   - **Vocal handoff:** a component for one singer handing over to the other, and a check for a
     line cut into silence.
   - **More bands of EQ** (mids and highs) if blends sound muddy. Only the bass swap uses EQ
     today.
   - **Re-tune the critic** once there are listener notes or votes. Its thresholds are guesses.
   - **Keep the reports of earlier runs:** give each run its own file name, so nothing is
     overwritten.

## Not in this note

- The detailed per-run settings are in [Experiments.md](../../Experiments.md), E14–E22.
- The reasons behind each design choice are in the [Decisions.md](../../Decisions.md) Register
  rows of 15 Dec.
- The open work, in order, is in [Backlog.md](../../Backlog.md) under "Work order".
