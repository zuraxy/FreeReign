# Owner pickup: what was decided, the work order, and one machine for everything (14 Dec 2026)

Owner (Zuraxy) + Claude Opus 5.5. For the collaborator and their Claude, who carry on from here.
The decisions are recorded in [Decisions.md](../../Decisions.md) (D13, the 14 Dec register rows
and Q13), and the work is in [Backlog.md](../../Backlog.md) under "Work order". This note says what
changed on 14 Dec, why the work runs in that order, and which parts of the
[reel benchmark plan](2026-12-14-reel-benchmark-plan.md) it replaces.

## In short

- On 14 Dec the owner asked the collaborator to stop and took over the open decisions: "I asked
  them to stop and I'll pick up the decisions aspect since I thought better of how to improve
  this". ENG-008 is paused with lyrics done on 29 of 141 reels (E13).
- The owner answered Q2, Q4 and Q8 to Q12, and decided D13: blind A/B votes on rendered
  transitions, collected the way Arena collects votes on AI models, are the benchmark and the main
  reward. How Arena and Scrandle work, and what Route DJ takes from each, is in
  [2026-12-14-arena-and-scrandle.md](2026-12-14-arena-and-scrandle.md).
- There is no timeline anymore. The work order in Backlog.md replaces the 6 Dec dates, and the
  work runs in that order at full output.
- All processing runs on the collaborator's laptop, one item at a time. The owner's laptop runs
  nothing.
- The aim is real, usable output soon, meaning transitions the owner can listen to, so that the
  owner and the listeners the owner invites can start giving feedback.

## What the owner decided

| Question | The owner's answer (14 Dec) | What it changes |
| --- | --- | --- |
| Q2, Kaggle as a second GPU worker | "I don't think we need Kaggle anymore. Scrap that." | INF-1 is dropped |
| Q4, the MVP set | "I just want things for parties": both Bar/Club Party lists and the reel songs | Night Drive leaves the route, and its stems and lyrics stay in `library/`. ENG-004 runs on the party set first (D8 amendment) |
| Q8, what "start training" means | "at least the code or reinforcement learning pipeline", built once there is a baseline | The learning loop in the arena note runs end to end on real data: the reward model (ENG-015, re-scoped), the bandit (ENG-028) and the gate (ENG-027) |
| Q9, reel identification | (a): "Seems intuitive. Sure." | Lyrics first, then captions, then audio matching for instrumental parts (D7 amendment) |
| Q10, the first reel metric | (a), to solve the cold start | hit@10 and cut accuracy within one bar (ENG-009) |
| Q11, the timeline | No timeline: "we work whenever, at maximum output, without sandbagging because there's no timeline" | The 6 Dec timeline is superseded. Work follows the work order in Backlog.md |
| Q12, where the OPM labels live | (c): "Seems intuitive. Sure." | A computed default from the manifest's `language` column and the E6 survey, which `overrides.json` can override (ENG-025) |
| The arena | "We should adopt a `scrandle.com` or an `arena.ai` benchmarking thing that feeds to the AI" | D13. WEB-8 becomes Arena v0, and ENG-026, ENG-027, ENG-028 and WEB-9 are new rows |
| Machines | "I don't want to run parallel work. Only theirs will work." | Everything runs on the collaborator's laptop. The handover drive (ENG-010c) is superseded, since that laptop has had the full library since 29 Nov. ENG-010d and INF-4, which prepare the owner's laptop for results, wait on Q13 |
| Reel captions | Add `reels/collection.json` and `reels/metadata.csv` to the repository | They are tracked in git, and the reel media stays ignored (Data.md) |

## Why the work runs in this order

The order follows D12 (tracer bullet first) and the owner's aim of usable output soon. As such,
it goes from something to listen to, to a way to vote on it, to the baseline numbers, and then to
the learning loop.

1. ENG-004, the light tier on the party set (beats, BPM, key, loudness, structure). The planner
   cannot place a cut without beats.
2. ENG-005 and ENG-025: the plan schema with `echo_out` and `cut`, and the OPM rules the planner
   must follow.
3. ENG-006: `rdj mix A B` renders a transition to a WAV file. This is the first usable output.
4. WEB-4 and ENG-007: the transitions play in the app.
5. WEB-8 (Arena v0), ENG-026 and ENG-027: votes start. They come this early because votes are the
   main reward (D13), and they take time to pile up.
6. ENG-008 resumes, then ENG-009 gives the reel metric. The rule planner's reel metric and its
   arena record together are the baseline.
7. ENG-015, ENG-028 and the gate: the learning loop, which is what Q8 calls "training started".

After that come more D6 moves (`wordplay_cut`, `blend`, `vocal_over`), WEB-9 (a Scrandle-style
game) and a neural ranker, if the reward model stops improving.

## One machine: the collaborator's laptop

Analysis, rendering, the API, the web app in development and all training run on the
collaborator's laptop. Nothing runs on the owner's laptop, and nothing runs in parallel. As such,
the reel plan's advice to run ENG-004 and ENG-005 on the owner's machine no longer holds. They are
steps 1 and 2 of the work order, on the collaborator's laptop.

The repository records that laptop as an RTX 4060 with 8 GB of video memory (D2 amendment, E3).
On 14 Dec the owner described it as "my co-dev's strong laptop (4090 and all that)". Please
confirm the GPU, and if the hardware changed, amend D2. Hardware is the collaborator's call within
D2 (Roles in [CLAUDE.md](../../CLAUDE.md)).

## Open for the owner: Q13, how the owner hears the output

The owner has to hear rendered transitions and vote on them, yet runs nothing. Q13 in
Decisions.md lists three ways: (a) clip packs, (b) a private tunnel to the collaborator's laptop,
and (c) copying the library and audio to the owner's laptop. The recommendation is (a). Until the
owner answers, Arena v0 may be built to read a folder of rendered clips plus a list of battles,
which works for (a) and (b) alike. Who may hear the clips is part of Q13 too, because the audio is
for personal use only (Data.md, Rights).

## What else changes from the reel benchmark plan

The reel plan stays as the record of how ENG-008 works and how far E13 got. That being said,
three parts of it are replaced:

- Its step 3, a ranker trained on reel transitions, is now a reward model trained on arena votes
  (ENG-015, re-scoped). The reels stay as the cold-start check.
- The captions it asked for are `reels/collection.json` and `reels/metadata.csv`, which arrive
  with this branch once the owner commits them.
- Its parallel work and its risks for the week no longer apply, since there are no dates and only
  one machine.

## For the collaborator's Claude

- Start at step 1 of the work order, ENG-004, and claim it in Backlog.md first.
- `MVP_PLAYLISTS` in `engine/src/rdj/config.py` still includes `Night_Drive_Candidates`. The party
  set from Q4 needs its own selection, and Night Drive's stems and lyrics stay where they are.
- Anything user-facing is the owner's call (Roles in CLAUDE.md). Before building a screen, Arena
  v0 first, show the owner two or three options with screenshots, and build the one the owner
  picks. The owner's design skills live on the owner's machine, so they are not available to you.
- This branch, `owner/pickup`, starts from `collab/reel-identify`, and so merging it to `main`
  brings both.
- Before pulling, move aside any untracked `reels/collection.json` or `reels/metadata.csv` in a
  checkout of yours, or git refuses to overwrite them. Data.md says your WSL reels folder has
  neither.
