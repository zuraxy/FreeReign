# Changelog — Route DJ

What was done, by date, **newest first**. **Append-only:** add a dated entry at the top when work
lands; never edit or delete an earlier entry, even to correct it. Add a new entry that says
what changed instead. Each entry says who did it (person + model), what changed, why, and the
gate result. Current state is in [ProjectState.md](ProjectState.md).

Entries before 2026-11-29 were written under the old `agentsKnowledgeContextBase/` system and use
its versioned headings. They are kept as written (only their order was flipped to newest first),
so their relative links point at the old locations listed in `notes/archive/2026-07-26-knowledge-base/`.

---

## 2026-12-18 - v4 Round 2 built and handed out (collaborator + Claude Opus 5.5)

Round 2 asks which song comes next (Register 18 Dec, Q24), so it was built and delivered in one go, as asked.

- New `engine/src/rdj/song_rounds.py` and `rdj learn v4 build --round 2` (once Round 1 has no one waiting): each pair starts from one song A, and its two versions go to each selector's first song from the same pool of fresh songs, both planned by `rule-3`. Half the pairs keep A's moment and the kind of handover; half are each selector's whole best transition. 6 hold, 3 up, 3 down per half. Agreement on the same song is counted and another A drawn. 16 tests, written first.
- A pair whose versions go to different songs now says so to the page: `ends` per side, the asked direction in the task text, and the songs named in alphabetical order elsewhere, so nothing tells the versions apart. `analyze` and `verify` read any round's halves and every song a pair plays. The blind index names both next songs in alphabetical order (a test first: it had named only one, which would have given a version away).
- Web: each card shows its own next song (`Duel.ends`); a test first.
- `v4-r02`, seed 42001: 24 pairs from 28 draws, 0 problems at verification; both selectors chose the same song 4 times. A first run was killed at pair 23 for memory (7 GB in WSL): every rendered option was kept until the end. Only the one still needed is kept now; peak 3.3 GB.
- Packs: Yin `D:\DJ\Feedback-v4\r02\pack-yin` (2c438b2a6d72e0b9), Zuraxy (a0c652599738989d) on the same private Claude page, version `1797590379-33bc`, after checking it held no answer newer than the saved ones. `check_pack`: nothing wrong for both. Opened from disk in Edge: each card shows its own next song, the task says the direction, both clips play. Instructions: `r02/HOW-TO-LISTEN.md`.

Gates: engine 654 passed, ruff and format clean (the index test since: 14 of `test_learn_cli` passed); web `npm run verify` green with 118 tests.

## 2026-12-18 - Round 1 counted on the listeners' word; Round 2 is the next song (collaborator + Claude Opus 5.5)

Yin said both listeners heard every clip in full and asked that every answer count; Yin also chose the next-song round as Round 2 (Register, Q24).

- New `rdj learn v4 heard`: keeps a listener's word that they heard every pair of a set in full, in `learn/said-heard.jsonl` (added to, never rewritten). `analyze` and `report` count those answers as heard and still show the page's own count (`logged`, `heard_by_all_logged`), so neither hides the other. Tests first: 3 new tests.
- Round 1 again (E38): all 24 pairs count for both. Nobody would play `rule-4`'s version alone on any pair; Zuraxy would play `rule-3`'s alone on 2. **`rule-3`'s handover stays; `rule-4`'s changes are not adopted.**
- New round order: 2 next song, 3 moments, 4 integration, 5 recovery only if needed. Every later B is the engine's first choice. Study report and `state.json` updated; ENG-064 (build Round 2) added; WEB-19 now starts with checking that the page records what is played.

Gates: engine 638 passed, ruff and format clean. Web unchanged.

## 2026-12-18 - Round 1 answered: the songs, not the handover (collaborator + Claude Opus 5.5)

Yin and Zuraxy both answered all 24 pairs of `v4-r01`. Both answer files are saved as they came (`D:\DJ\Feedback-v4\r01\answers-yin.json`, from Yin's folder; `answers-zuraxy.json`, from the private Claude page with the feedback loop skill's `collect_answers.py`) and imported twice after a backup each (`backups/2026-12-18-before-receive-1` and `-2`); the second runs added nothing.

- `rdj learn v4 analyze` and `report`: exit 3, too few answers to act on. Only 7 of 24 pairs were heard by both through the change and B's landing (20 needed, plan §4), mostly because answers came before B's landing finished; four of Yin's answers have no playback of B. A looser reading (the changed stretch only) gives 13, still short, so the frozen rule stays.
- Of 48 answers, 29 say both versions are bad. `rule-4` was preferred 6 times and `rule-3` 6 times. In the comments, both listeners blame the song pairs most, then the part of each song used, and say 7 times they couldn't hear a difference.
- Decision for the experiment: **keep `rule-3`'s handover policy, no change to `rule-4`.** Nothing about the production default changes.
- New study report `D:\DJ\Feedback-v4\V4-to-V5-listening-and-learning-report.md`, sections 0 to 12, partial (Round 1 only), with a snapshot in `reports/v4-r01-d55e7149d342/`. Per-pair feedback report `r01/feedback/Round-1-feedback.md`: the skill's `verify_report.py` found nothing wrong.
- Records: E37, Q24 (the order of Round 2, for the owner), WEB-19 (make sure the changed part is heard before an answer is saved), `Data.md`, `ProjectState.md`.

No code changed; gates not rerun (last: engine 635 passed, ruff clean; web verify green with 117 tests).

## 2026-12-18 - Yin listens to Round 1 only (collaborator + Claude Opus 5.5)

The requester doesn't want the 42 older pairs: the engine has changed since then, so answers to them can't steer it.

- **Yin's pack** is now the same 24 pairs as Zuraxy's (pack `cfcfe00f97d6d9be`), at the same path. It takes over answers the browser still has from Yin's two earlier packs, now in `pack-yin-24-replaced` and `pack-yin-66-replaced`.
- **Unchanged:** one run with no groups, and only open pairs shown. The older sets stay unanswered by Yin.
- **Checked:** the skill's pack check found nothing wrong. No code changed, so no gates run.

## 2026-12-18 - Zuraxy's 24 new pairs are on the private page (WEB-14, collaborator + Claude Opus 5.5)

The requester agreed, if the set on the page was fully answered.

- **Checked first:** all 17 answers and 17 notes of the old set are in the store, and the raw copy was made after the last of them.
- **Replaced:** same page, same access. It now holds pack `5decdbc20375213c` (122 files). The earlier answers stay in its database.
- **Not checked:** the page wasn't opened on claude.ai, because the browser here isn't signed in. No code changed, so no gates run.

## 2026-12-18 - Everything a listener still has open, in one run (WEB-18, collaborator + Claude Opus 5.5)

The requester asked for no more groups while we test and tune, and to see only what isn't answered yet.

- **The page:** "Pair 1 of 66" counts only open pairs. Before, it cut the list into groups of 10 (8 for v4) and counted answered pairs in them, so Yin started at "Round 4 of 10". All open pairs can be listed, and any of them opened. The Library folds finished comparisons away.
- **One queue:** without `?set=` or `--set`, every open pair of every set comes in one run, the v4 study first and whole.
- **No answer twice:** a new pack takes over answers that the browser still has from the same listener's earlier packs.
- **Yin's pack** now holds all 66 open pairs (24 of v4, then 42 older), at the same path. The 24-pair one is beside it in `pack-yin-24-replaced`. Zuraxy has only the 24 of v4 open.
- **Gate:** engine 635 tests, ruff clean. Web `npm run verify` green, 117 tests. Opened from disk in Edge with a throwaway profile: carry-over, list, choosing a pair and reopening work.

## 2026-12-18 - The feedback loop skill covers the whole loop (collaborator + Claude Opus 5.5)

The requester asked for one global skill on the tuning loop, from choosing songs to import and export, by updating the existing one.

- **Skill `ab-feedback-loop`** (on the collaborator's laptop, outside the repository): now also covers choosing songs, making the versions, packs, the shared page, the v4 rounds and tuning. New rule: a listener isn't told what an open round compares.
- **Its scripts:** answers of two people on one page are no longer mixed, the report check covers the "would you play it" answer and the reasons, and answer files saved from PowerShell can be read. New `check_pack.py` checks a pack and lists the files to publish.
- **Checks:** 11 script tests. The way back was rehearsed with made-up answers on a throwaway copy of the store, since deleted. The three saved sets come out the same. It wasn't tried in a fresh session.
- **Unchanged:** engine, web, votes, packs and the shared page. No gates run, because no project code changed.

## 2026-12-18 - The v4 engine and its first blind round (ENG-057 to 061, WEB-16/17, E35, E36, collaborator + Claude Opus 5.5)

The requester asked for the v4 plan (RES-008) to be built, up to a first round that Yin and Zuraxy can answer.

- **`rule-4`**, experimental, with its own path through planning, search, rendering, duels and packs (`rule4.py`, `musical_handover.py`): B is held under A until its turn, A finishes its line and leaves by the kind of moment it is in, and the shortlist keeps different kinds of moments. `rule-2` stays the default and `rule-3` gives the same results as before.
- **Song families** (`cohorts.py`): one frozen map for the whole library replaces two that disagreed. 9 songs were in the wrong partition, and 15 families are kept out (E34, ENG-060).
- **Next song first** (`next_song.py`, `rdj learn v4 next`): an offline prototype that picks songs that fit, renders the best three, or waits for A's next phrase. It isn't in the app.
- **Round 1** (`rounds.py`, `rdj learn v4`): `v4-r01`, 24 pairs where one song's part differs and the rest is identical, with one private pack per listener. Three pairs of the first draw were too quiet a difference to hear and were replaced before anyone listened; that draw is kept.
- **The listening page:** asks which version the listener would play, how sure they are and why, before anything is revealed. Also "can't tell", skip, parts of eight, and an answer that can change until it is saved. `/review?set=NAME` shows one set. A pack now opens with a double click on `index.html`, without a server. On a plain local server, jumping in the waveform went back to the start, and about one in eight connections on this computer hung for 19 s (cause not found, also with another server). Clips from a server are loaded whole, which fixes the jumping.
- **Answers:** a pack belongs to one person and one set, and the wrong one is refused. The analysis counts only pairs where both people heard the whole change. The reviewer's report shows the new answers too.
- **Found on the way:** the selector took the first letter of an artist for the artist. Fixed, with a test.
- **What speaks against `rule-4`:** it doesn't reach the reel DJs' moments more often, and may choose the filter build too often (E36, ENG-062). Nobody has listened yet.
- **Gate:** engine 632 tests, ruff clean, doctor passes, replay of 07, 13 and 16 identical. Web `npm run verify` green, 110 tests. Both packs were checked by program. Zuraxy's was opened from disk in Edge and one pair was answered in a throwaway profile; Yin's uses the same page.
- **Not done:** nothing is uploaded, trained or promoted. No confirmation song was used. Rounds 2 to 5 wait for the answers.

## 2026-12-18 - V4 analysis and implementation plan (RES-008, E34, collaborator + Codex GPT-6)

Wrote the [engineering handover](notes/research/2026-12-18-v4-analysis-and-implementation-plan.md) for the requested v4 fundamentals,
controlled feedback rounds and v5 evidence report. A read-only WSL metadata check showed that
the two family maps assign nine party tracks to different partitions. Documented the resulting
capacity limits and proposed separate readiness tests. Checked document links, tables and
repository whitespace. No engine or web changes, stack gates, model fitting or listening sets.

## 2026-12-17 - V3 handover and learning review (RES-007, ENG-055, E33, collaborator + Codex GPT-6)

Saved [listening impressions](notes/audits/2026-12-17-v3-first-pass.md) before individual feedback.
The [audit](notes/audits/2026-12-17-v3-listening-and-learning.md) connects the listener comments to actual audio, cue and
release controls, learning eligibility and the rankingSongs approach. All 13 length comparisons
also changed the ending. Proposed a same-cue experiment and separate acceptance labels in Q21–22.
Checked exported outcomes, playback spans, plan identities and stereo signal differences.
Research and memory only. No engine or web gates run, training, new pack or promotion.

## 2026-12-17 - The collaborator's answers joined with the owner's in one report (ENG-054, E32, collaborator + Claude Opus 5.5)

The collaborator had answered the first set on the local page too, and asked for one report with both people's answers and a new file name.

- **Answers:** 23 of the 24 rounds of `discovery-20261216` and two three-version reviews. They were already in the local store; raw copies are now beside the report.
- **Result:** of 21 pairs both judged, the collaborator rejects 17 and the owner 10, and all 10 are among the 17. Both fault the randomly paired songs. The main lead, the handover, is unchanged, because only the owner has heard sets 2 and 3.
- **Report:** renamed to `Listening-report-Yin-and-Zuraxy.md`, same folder. `README.md` there is gone.
- **Engine, `rdj learn feedback`:** the overview shows every listener's verdict side by side, each round says when someone saw A and B the other way around or when their vote isn't used for learning, and `--name` sets the file name.
- **Skill `ab-feedback-loop`** (outside the repository): its check and its counts handle a second listener.
- **New row:** WEB-17 (correct a misclicked vote).
- **Gate:** engine 540 tests, ruff clean. Web code unchanged. The report's check found nothing wrong.

## 2026-12-17 - The owner's third feedback, and a stop on further sets (ENG-056, E31, collaborator + Claude Opus 5.5)

The requester asked whether more A/B testing would help, or whether it's time to re-evaluate the engine and prepare the arena.

- **Answers:** 17 of 17 rounds with notes, backed up and imported; a second import added nothing.
- **Result:** the DJ's cut point won 3, ours 6, and 7 were both bad. The moment alone isn't the problem. The comments are about how A leaves and B arrives, and most rule-3 versions share one way of doing that.
- **Report for GPT Astra 6.3:** now 65 rounds. Its questions start with the handover.
- **Decision proposed:** no fourth set until the engine changes. New rows: ENG-057 (handover), WEB-16 (several listeners on the page), and Q20 (when the arena is ready, and for whom).
- **Gate:** no code changed, so no tests were run. The report's check found nothing wrong.

## 2026-12-17 - A third set from the DJs' own cut points, and the feedback loop as a skill (ENG-056, E30, collaborator + Claude Opus 5.5)

The requester asked for a set that tests the timing complaint (E29), and for the loop as a reusable skill.

- **Engine, `rdj learn focus --ask moment`:** rule-3 at the moment where a reel's DJ changed songs, against rule-3 at its own pick, with the same search and checks. The planner itself isn't changed.
- **Set:** `moment-20261218`, 17 pairs: 11 return with a version the owner hasn't heard, 6 are new. It replaced the second set on the same private page; all earlier answers were imported first.
- **Engine, `rdj learn feedback`:** each round names its versions, so the report will show which one used the DJ's cut.
- **Skill:** `~/.claude/skills/ab-feedback-loop` on the collaborator's laptop, outside the repository: import answers, update the one report, decide whether another set would help. Its scripts give the same files and counts as the first two sets. It wasn't tried in a fresh session.
- **Gate:** engine 539 tests, ruff clean. Web code unchanged; one clip was played on this computer and all 79 files load. The set wasn't opened on claude.ai.
- **Unchanged:** every planner, and rule-2 as the default.

## 2026-12-17 - The owner's second feedback, compiled into one report for Astra (ENG-054, E29, collaborator + Claude Opus 5.5)

The owner answered the second set on the private page. The requester asked to add it to the report for GPT Astra 6.3, with where to find each song and the comments.

- **Answers:** 24 votes and 24 notes brought in with `rdj learn receive`, and all 24 votes count for learning. 10 of 24 pairs are bad both ways. With better-matched songs, the complaint moved from which songs to when the cut comes (E29).
- **Engine, `rdj learn feedback`:** takes `--set` more than once and keeps counting, so earlier round numbers stay. It also lists every song with its file and rounds, and shows what other listeners said in the same A and B.
- **Report:** `D:\DJ\Feedback-zuraxy-20261216\README.md`, outside the repository, now has 48 rounds and 92 songs, the 11 reference reels, and our cut points next to the DJs'.
- **Gate:** engine 534 tests, ruff clean. Web code unchanged.
- **Unchanged:** every planner, rule-2 as the default, and the shared page.

## 2026-12-17 - The owner's first feedback, an index for Astra, and a second set (ENG-053, ENG-054, E28, collaborator + Claude Opus 5.5)

The owner answered the whole first set on the private page, with a note on every round. The requester wants Astra to review the architecture from it, and a second set without repeats on the same page.

- **Answers:** 24 votes and 24 notes brought in with `rdj learn receive`; 18 votes count for learning. 11 of 22 pairs are bad both ways, mostly for the songs. Neither our fault measures nor `vibe` sees that (E28).
- **Engine, `rdj learn feedback`** (`feedback.py`): a folder with an index in Markdown, the clips as that listener heard them, and the same as JSON with whole plans. The first is `D:\DJ\Feedback-zuraxy-20261216`, outside the repository: notes and clips are never committed.
- **Engine, `rdj learn focus`** (`focus.py`): duels where both sides are the best of several measured renders. Pairs come from trusted DJ reels or are close in tempo, years, mood and style. Each asks for a short against a long blend, or rule-3 against rule-2. No pair or song from an earlier duel set, and no consistency repeats. `focus-20261217`: 24 pairs, 11 from reels.
- **Artifact:** the second set replaced the first on the same private page; earlier answers stay in its store.
- **Gate:** engine 532 tests, ruff clean. Web code unchanged; the pack page was built, and a round was played on this computer. The new set wasn't opened on claude.ai.
- **Unchanged:** every planner, and rule-2 as the default.

## 2026-12-16 - Arena: seek on the waveform, notes, vote any time (WEB-15, E27, collaborator + Claude Opus 5.5)

The requester and the owner listened to most of the pack, liked less than half, and asked for three changes.

- **Web** (`Wave`, `DuelStage`, `DuelRoom`, `PackReviewClient`, `shared.ts`): press or drag on the waveform to seek (arrows move 5 seconds), instead of a separate slider. Votes are open from the start. An expandable "Notes" has room for A, B and anything else, stays open between rounds, and can be changed after the vote. A note that can't be sent waits in the browser. The same in listening packs, where "Copy my answers" includes the notes.
- **Engine** (`duels.py`, `evidence.py`, `release.py`, `listening_pack.py`, `POST /api/review/duels/notes`): notes in `learn/notes.jsonl`, each with the version it is about. A vote counts for learning once some of both transitions was played; the release check still asks for both whole. `EXTRACTION` is now `pref-2`.
- **Why the Arena felt worse than the earlier page** (E27): it plays alternatives on random songs, not the engine's final picks. The change of front page from Library to Arena came with WEB-13, and that wasn't said clearly then. Proposed: ENG-053.
- **Gate:** engine 522 tests, ruff clean; web `npm run verify` green, 95 tests and the build. Seeking, notes and a vote without listening were tried in a browser, on this computer. The private artifact has the new page; it wasn't opened there.
- **Open:** no answers have reached the artifact's store or this computer yet.

## 2026-12-16 - Listening packs, to share the duels with the owner (ENG-052, WEB-14, collaborator + Claude Opus 5.5)

The requester wants the owner to vote too, with a Claude artifact for now.

- **Engine** (`listening_pack.py`, `rdj learn pack`, `rdj learn receive`): one listener's open duels as files, in their own order and sides, with the results in files that the page reads only after an answer. Release duels never go in. Answers are checked like any vote, are added once however often they are sent, and note the pack they came in.
- **Web** (`pack/`, `PackApp`, `PackReviewClient`, `shared.ts`, `npm run build:pack`): the same Arena as one page without the engine. Answers stay in the browser, go to the artifact's own store where the viewer may write, and can always be copied as text. "Just looking" keeps nothing.
- **Gate:** engine 512 tests, ruff clean; web `npm run verify` green, 87 tests and the build. One round was played and answered in a browser; its answer was imported twice into a temporary copy (added once) and named the right versions. All 48 clips match their versions.
- **Online:** https://claude.ai/artifact/1Wm9H13nxLW6uH2H7F8uKw, private to the collaborator, with all 118 files and a store in which each listener writes only their own answers. It was public for a few minutes while it held only the page, song titles and results; the clips and covers went up after it was private again.
- **Checked by the collaborator:** the clips play on claude.ai. **Not checked:** whether the owner's account may save answers there. If not, the copy button is the way back.

## 2026-12-16 - Transition Arena design for the duels (WEB-13, collaborator + Claude Opus 5.5)

The requester sent two mockups and asked to adapt to them. `/review` now opens on the Transition Arena.

- **Web** (`ArenaHeader`, `DuelRoom`, `DuelStage`, `DuelCards`, `Wave`, `Cover`, `arena.module.css`): header with Explore, Arena and Library, daily challenge, rounds of ten, starting track, two cards with waveform, own play button, time and volume, four votes, then the result. The three-way pages take the same colors. Each version starts from its own beginning; keys 1 and 2 still switch at the same moment.
- **Engine** (`cards.py`, `duels.py`, `review_api.py`): covers read from the MP3s, waveforms of the clips, BPM, key and genre, answers given today, and the result of an answered duel. Vote shares leave out tests and half-heard answers, and stay hidden with one voter.
- **"Both are good"** replaces "About the same" on the page (`both_good`, see Decisions).
- **Gate:** engine 502 tests, ruff clean; web `npm run verify` green, 73 tests and the build. Looked at in a browser at 375, 1024, 1440 and 1672 px as a `test-` listener.
- **Not done:** the main Route DJ page keeps its own header.

## 2026-12-16 - Listening room, learning pipeline and rule-3 evaluation (ENG-015/028/040 to 047, WEB-12, collaborator + Claude Opus 5.5)

Finishes the [implementation plan](notes/research/2026-12-16-engine-and-local-listening-plan.md) that the entry below started. Results and how to listen: [E26 note](notes/experiments/2026-12-16-rule3-and-listening-room.md). **Nobody has listened to rule-3 yet. Rule-2 stays the default and nothing is deployed.**

- **Listening room** (`web/app/review`, `components/review`, `lib/review`; `reviewdb.py`, `review_api.py`): three versions with independent ✗ ✓ ♡, reasons, notes, marked moments and replay, saved as events that survive refreshes, restarts and an engine that stops. Blind until the review is sent. Two songs of your choice can be rendered from the page.
- **Duels** (`duels.py`, `DuelRoom`, `DuelStage`): two versions, left / right / same / both bad, only after both handovers were heard. 24 real ones are rendered.
- **Export and learning** (`review_export.py`, `evidence.py`, `preference.py`, `duel_sampler.py`, `learn_cli.py`): labels without mixing kinds of evidence, songs split into families and partitions, small shadow models with held-out checks, a contextual dueling bandit with logged probabilities. Real data gives `insufficient_data`; no model was trained on it. Long-horizon RL is not built.
- **Release check** (`release.py`): fails closed on a lone win, one listener on one song, identical or missing versions, unheard votes, only ties, only both bad, or a stale benchmark. On hold until Q17 and Q18.
- **Evaluation** (E26): on 40 untouched pairs rule-3 is clean by the new diagnostics 29 times against 7, and by critic v3 25 against 29. The critic sees no gain.
- **Fixed on the way:** songs measured for the first time could carry numpy numbers in an ad-lib's times, and the plan couldn't be saved. The values are the same.
- **Memory:** ENG-048 to 051 and Q19 added; `engine/CLAUDE.md`, `web/CLAUDE.md`, ProjectState, Data, Experiments and Decisions updated.
- **Gate:** engine 490 tests, ruff check and format clean; web `npm run verify` green, 70 tests and the build. Checked in a real browser against the real engine as a `test-` listener, at 390 to 1440 px. No votes by people, none in `library/_arena/`.

## 2026-12-16 - Rule-3 engine and comparison sets, work in progress (ENG-040 to 046, collaborator + Claude Opus 5.5)

Implements the first part of the [implementation plan](notes/research/2026-12-16-engine-and-local-listening-plan.md). **Not finished:** there is no listening app, feedback store, export or learning code yet. Rule-2 stays the default and nothing ships.

- **Experiment root** (`lab.py`, `replay.py`): `~/freereign-local-review` in WSL, a snapshot of the library (digest `ead6c09c19d0`, 10,888 files). `rdj replay --audio 07,13,16` gives 16/16 plan IDs and 3/3 PCM-identical previews.
- **Rule-3** (`events.py`, `cues.py`, `rule3.py`, `mixplan.py`, `mixrender.py`, `buses.py`): many transition windows per pair, whole pickups, 2 to 16 bars of preparation, separately timed bass and vocal handovers, optional stems with a full-mix fallback.
- **Diagnostics and search** (`diagnostics.py`, `mixsearch.py`): measures up to four rendered finalists. Critic v3 is unchanged. Diagnostic prices are hand-set priors.
- **Comparison sets** (`reviewset.py`, `contrasts.py`, `review_cli.py`, `review_sets/pilot01.json`): `rdj review prepare|build|verify`, three versions on one span at one loudness.
- **Reel window recall** (run `42b070bbac524349`, 38 usable): within one bar on both sides, the 24-window budget gives top-1/5/20 of 1/3/5 and any 6; uncapped gives any 24, against 18 for rule-2. More moments can be reached, but ranking is no better than rule-2.
- **On the eight development pairs** rule-3's finalists measure fewer faults than rule-2's plans. The two planners' scores are on different scales. Nobody has listened to rule-3, so this says nothing about whether it sounds better.
- **Found, not fixed:** the default renderer's Rubber Band stretch drifts 15 to 34 ms over 30 s.
- **Gate:** ruff check and format clean. `test_rule3`, `test_diagnostics` and `test_reviewset` pass (60). The full pytest gate was **not** re-run after these modules were added. Web is untouched.
- **Next:** check the `pilot01` render with `rdj review verify --set pilot01`, run the full gate, then the feedback store (`reviewdb.py`, drafted but not saved in the repository), API, `/review` page, export, learning and evaluation.

## 2026-12-16 - Seven listening checks and implementation plan (RES-006, requester + Codex GPT-6)

Added a dated [E25 listening amendment](notes/research/2026-12-16-musical-judgment-and-arena.md) and [implementation plan](notes/research/2026-12-16-engine-and-local-listening-plan.md). Reproduced all seven archived previews at PCM16 and checked the incoming recordings for 02 and 05. Recorded the requester's feedback, the smoothness reference and independent three-way marks in ENG-045–047 and WEB-12. Documentation and private listening only. No engine or web changes, stack gates, votes, training or deployment.

## 2026-12-16 - Musical judgment and Arena research (RES-005, requester + Codex GPT-6)

Added the [research proposal](notes/research/2026-12-16-musical-judgment-and-arena.md) and E24. Measured the eight comparisons, checked 16 preview plans and reranked the 38 usable reel transitions. Identified missing cue choices, incomplete overlap crops and a small-sample gate failure. Added ENG-042–044 and open questions Q17–18. Verified the 25-page PDF layout and 26 external reference links in the exported file. Research only. No engine or web changes, stack gates, model training or human votes.

## 2026-12-16 - Independent transition listening audit (RES-004, requester + Codex GPT-6)

Reviewed the 16 previews and 24 selected reel passages by ear. [E23 audit](notes/audits/2026-12-16-listening-audit.md) documents cue selection, vocal overlap and bass timing. Added ENG-040 and ENG-041 for consideration. Recovered all 16 saved plan IDs and scores, reproduced three original previews sample for sample and checked eight private A/B files outside Git. No engine or web changes, stack tests or human votes.

## 2026-12-16 - Pairing, overlap, beatmatching and learnable transition planning (RES-003) (requester + Codex GPT-6)

- **Why:** the requester asked the DJ research foundation to explain when to choose safe same-style/harmonic routes versus bold cross-genre links, derive overlap and role-handover timing, determine what waveform analysis can and cannot establish for beatmatching, and show how an algorithm can learn and combine transition techniques.
- **Extended:** `notes/research/2026-12-15-dj-technique-handbook.md` from 28,902 to 36,113 words and from 68 to 76 sources. Added a conditional compatibility model; nine evidence axes; safe, controlled, bold and unsupported risk lanes; qualified genre/Camelot guidance; an overlap derivation procedure and role-transfer topologies; explicit dry/residual overlap; multi-hypothesis beat/downbeat/meter analysis; tempo-octave mathematics for instant and gradual mapping; a hierarchical generate/render/verify/preference pipeline; a stateful transition grammar; staged learning and interaction safeguards; nine additional proposed validation exercises; updated glossary, misconceptions and annotations.
- **Evidence:** added original work on DJ track selection/order, joint tempo/beat/downbeat estimation, Beat This, all-in-one metrical/functional structure, half/double-tempo errors, pop reason-and-verify planning, sequential preference and context-aware beat decoding. Every new source's scope and limitations are recorded. The decision frameworks remain proposals rather than architecture approval.
- **Memory:** RES-003 completed in `Backlog.md`; the reference count and extension summary are current in `ProjectState.md` and `notes/README.md`. No project decision changed, so `Decisions.md` was not amended.
- **Validation:** 177 continuous technique IDs, 12 recipe IDs, 76 unique/resolved HTTPS source definitions, 29 section links, Markdown table shapes, internal links, code fences, control characters, trailing whitespace and `git diff --check`. No audio was listened to or processed; no engine/web code, model, corpus or renderer was changed, so software/audio/GPU gates were not run.

## 2026-12-15 - Comprehensive DJ technique research and shared agent memory (RES-001) (requester + Codex GPT-6)

- **Why:** establish professional-DJ subject-matter context before further DJ-project research/engineering, as requested, and ensure agents share the existing repository memory workflow.
- **Added:** `notes/research/2026-12-15-dj-technique-handbook.md`: 177 numbered foundation/technique cards across 14 families; 12 original hypothetical worked recipes; 68 source references from practitioner instruction, manuals, historical testimony, technical standards and original research; musical prerequisites, execution and failure modes; genre/event contexts; current Route DJ capability boundaries; source-time, annotation, critic/listening and learning guidance. Source limitations and unvalidated proposals are explicit. No project audio was listened to, processed or approved.
- **Memory:** AGENTS.md now explicitly repeats the shared startup/closeout checklist while CLAUDE.md stays canonical. Both point to the handbook. Recorded the request/format amendment in Decisions.md, indexed the reference in notes/README.md, and added its status to ProjectState.md. Backlog RES-001 done; RES-002 records stale state-summary contradictions discovered during context gathering.
- **Validation:** documentation structure, unique/continuous card IDs, source-reference resolution, table/section counts, internal links, code-fence balance and `git diff --check`. No engine/web code changed; their test suites and audio/GPU checks were not run for this documentation-only work.

## 2026-12-15 — A write-up of the engine for whoever picks it up next (collaborator + Claude Opus 5.5)

- **Why:** the collaborator asked for the work so far, in full detail, with future directions from the owner's guidance ("not making it the absolute instruction"), so another AI can carry on.
- **Added:** `notes/research/2026-12-15-engine-state-and-directions.md`: everything built on 14–15 Dec (light tier, `rule-1`, renderer, API, arena engine side, reel identification, `rule-2` and its moves, style embeddings, the critic, the reel benchmark, the tuning and the listening set), the numbers across runs, known problems and what is unverified, and directions quoted from the owner with options under each. Linked from `notes/README.md` and ProjectState.
- **Gates:** unchanged (docs only).

## 2026-12-15 — The engine checks itself: planner `rule-2`, new moves, style embeddings, a critic and the reel benchmark (ENG-030, ENG-034, ENG-004b, ENG-033, ENG-035, ENG-009) (collaborator + Claude Opus 5.5)

- **Why:** the owner's amended work order (engine first; Q15 b, Q16 b; ENG-004b approved; "treat us as closed beta test") and the collaborator's "let's make it so that the engine is too good that you don't need me checking every mistake you make".
- **Planner `rule-2`** (`engine/src/rdj/rule2.py`, now the default; `rdj plan|mix --planner rule-1` keeps the baseline): scores what plays on both sides (drums and bass at B's entry, vocal handoffs, quiet exits, energy holes, half-time folds, tempo gaps, level and loudness jumps) as faults that multiply the score; vibe from style embeddings; a timing term that leaves A by its middle. Moves of Q15 (b): `blend` with a bass swap, `filter_fade`, `drop_mix`, `wash_out`, `brake`, plus `cut` and `echo_out`.
- **Renderer** (`render.py`): gain curves, low-band EQ (scipy crossover, added to the `render` extra), low-pass, reverb, brake, B starting under A, back-to-back stretches.
- **Style** (`analyzers/style.py`, new `style` extra with onnxruntime, `--tier style`): Discogs-EffNet as ONNX; ran on all 1,111 party tracks (E20). Model files downloaded to `~/.cache/rdj/models/` (21 MB, CC BY-NC-SA, not committed).
- **Critic** (`critic.py`, version 3) and `scripts/transition_eval.py`: rendered transitions judged for silence, level dips/jumps, bass dropout, beat breaks, trainwrecks, clipping. **Reel benchmark** (`scripts/reel_metric.py`): 39 of 81 reel transitions trusted by their own evidence; B's rank and the cut error.
- **Results (E21, E22):** on 40 songs `rule-2` 0.894 on the critic (74% clean) vs `rule-1` 0.869 (69%); B starts at its bar 0 in 28% vs 80%; no half-time folds vs 7. Exits within 8 bars of the reels' 42% (11% before tuning). Song choice on reels stays weak for both (B's median rank ~80–90 of 1,109).
- **Closed-beta listening set:** `scripts/listening_set.py` → 16 full previews in `library/_listening/20261215/` (12 engine picks that passed the critic, 4 move showcases), with `list.csv`.
- **Gates:** engine 243 passed, ruff check and format clean (WSL). `web` not touched. `uv.lock` relocked (onnxruntime 1.32.0).
- **Docs:** Backlog (ENG-004b/009/030/033/034/035 statuses; new ENG-037–039), Decisions (Register: `rule-2`, the critic, embeddings, reel trust; all agent choices for the owner to confirm), Experiments E20–E22, Data, ProjectState, `engine/CLAUDE.md`, `engine/README.md`.

## 2026-12-15 — The owner picks Arena v0's design; the first listening check (collaborator + Claude Opus 5.5)

- **Why:** the owner's answers (relayed by the collaborator) and the collaborator's notes from listening to 14 of the rendered transitions.
- **Decided (owner):** Q14 answered: design A (side by side) now, C (phone game card) later; battles compare one pair of songs with different transitions, as ENG-026 already does. Ideas recorded as rows: WEB-8b, WEB-11 (favorite a transition), ENG-032 (song popularity).
- **Listening check (E19):** the notes matched against plan scores and per-bar levels. Main finding: the planner matched tempo and loudness but not what is playing: B nearly always entered at its intro (12 of 14), often without drums, A ended mid-vocal, exits sat in A's quiet outro, and half-time pairs counted as matched. Evidence added to ENG-030 and ENG-004b.
- **New open questions:** Q15 (which moves come next: blends with bass swaps, filter fades, drop mixes, wash-outs, brakes) and Q16 (fix the planner's scoring before arena votes start), each with options and a recommendation.
- **Docs:** Decisions (Register, Q14, Q15, Q16), Backlog, Experiments E19. No code changed; gates unchanged.

## 2026-12-15 — Reel identification run to the end, work order step 6 begins (ENG-008) (collaborator + Claude Opus 5.5)

- **Why:** work order step 6, after the arena's engine side. ENG-008 resumes where E13 stopped.
- **Ran (E18):** lyrics for the 112 reels left (412 s on the RTX 4060, 0 failed), then `match`: of 141 reels, 100 matched at least one library song and 50 show a transition; 117 distinct songs, 70 A → B pairs whose songs both have the light tier. No code changed.
- **Not done:** the spot-check by ear (the plan note's step 2) and so ENG-009, which would build on unchecked matches. 13 matched songs need the light tier (ENG-029).
- **Docs:** Backlog ENG-008, ProjectState, Experiments E18. Gates unchanged (no code).

## 2026-12-15 — Transitions render, play in the app, and the arena's engine side, work order steps 3–5 (ENG-006, WEB-4, ENG-007, ENG-026, ENG-027) (collaborator + Claude Opus 5.5)

- **Why:** the owner's work order, steps 3–5, run unattended overnight at the collaborator's request. Claimed ENG-006, WEB-4, ENG-007, ENG-026, ENG-027 and WEB-8.
- **Renderer (ENG-006)** (`engine/src/rdj/render.py`, new `render` extra, pedalboard): renders only the transition segment, so A's original → segment → B's original splice sample-exact at unity gain; loudness match ramps back to 0 dB; echo, 24 dB/oct high-pass sweep, Rubber Band stretch; a limiter that only touches overs. `rdj mix A B` writes a preview WAV. 16 previews of real pairs rendered for listening (E16).
- **WEB-4** (`web/lib/music-engine/commandQueue.ts`, `RouteDJApp.tsx`): route commands run one at a time, and a route epoch drops playback results that come back after the route changed.
- **ENG-007:** `rdj serve` (`engine/src/rdj/api.py`, new `api` extra: FastAPI, uvicorn) and `ApiMusicEngine` in the web app behind `NEXT_PUBLIC_RDJ_ENGINE=api` (the mock stays the default), with gapless Web Audio playback of A → segment → B (`web/lib/music-engine/api/`). The `MusicEngine` contract is unchanged. Checked in a real browser on the party set: a transition prepared while playing, the route advanced at B's downbeat without restarting the audio, no console errors. That check found two controller bugs, fixed test first: the tick loop stopped when the engine reported the same position twice, and a tick from before a user seek could seek back to the old position. The compass mapping is interim until ENG-012, and the route flips to B 1–2 s late (new row WEB-10, a contract question for the owner).
- **Arena, engine side (ENG-026, ENG-027):** `engine/src/rdj/arena.py` (battle sets of 30 s clips, exit at 12 s, −16 LUFS, Opus; the vote store, votes completed from the battle list; merging returned vote files) and `engine/src/rdj/leaderboard.py` (Bradley-Terry with bootstrap intervals and Rank (UB), slices, the gate; tested against the arena note's worked examples). CLI `rdj arena build|board|gate|merge`, API `GET /api/arena/sets…`, `POST /api/arena/votes`. First real set `20261215-s1`: 12 battles, all clips 30 s and within 0.03 dB of −16 LUFS (E17).
- **WEB-8 not built:** the owner picks the design (Roles). Three options are drawn on a private canvas, linked from Decisions Q14 with a recommendation.
- **Decisions (Register, 15 Dec):** the renderer's design, how the app plays real transitions, the controller's playback ticks, and the arena's clip and vote design, all engineering choices within their items and flagged for the owner. New open question Q14 (the arena design).
- **Docs:** Backlog (ENG-006, WEB-4, ENG-007, ENG-026 done; ENG-027 leaderboard done; WEB-8 waits for Q14; new WEB-10), ProjectState, Experiments E16–E17, Data (`_mixes/`, `_arena/`, the listening sheet, `web/node_modules`), engine README and CLAUDE.md (commands, extras, file map), web CLAUDE.md (the real engine, the queues).
- **Gates:** engine (WSL) `pytest` 198 passed (42 new), `ruff check` and `ruff format --check` clean; web `npm run verify` green, 38 tests (23 new; lint, typecheck, build). Not verified: anything by ear (no one listened), the arena page (not built), Safari's Opus playback.

## 2026-12-15 — The rule planner and the OPM route rules, work order step 2 (ENG-005, ENG-025) (collaborator + Claude Opus 5.5)

- **Why:** the owner's work order, step 2: a rule planner that every later planner must beat (D13), with the 6 Dec route rules. Claimed ENG-005 and ENG-025.
- **Plan schema 1** (`engine/src/rdj/plan.py`): one move from A to B; exit and entry at analyzed downbeats; primitives (`stop`, `start`, `echo`, `filter`) on a timeline in beats from A's exit; a `plan_id` hashed from what would be played; the D10 stamps the plan read (arena votes need them); raw features, scoring components and a templated "why".
- **The rule planner `rule-1`** (`engine/src/rdj/planner.py`): `cut` and `echo_out` at phrase and section starts, scored on tempo (half and double time fold together), Camelot distance weighted by key confidence, phrase alignment, a vocal line running through the cut, energy against a direction (`hold`/`up`/`down`) and placement. `overrides.json` `bpm` and `key` win. Deterministic order.
- **Route labels** (`engine/src/rdj/labels.py`, Q12 c): OPM from the manifest's `language`, `OPM_*` playlists, Tagalog lyrics or the same main artist; mixed language from the newest language survey (E6); `overrides.json` `scene` and `mixed_language` win. OPM ↔ non-OPM pairs get no plans, and mixed-language tracks get no wordplay moves.
- **CLI:** `rdj plan A [B]` (plans for a pair, or A's best next songs; songs by ID or by text; `--top`, `--direction`, `--json`) and `rdj labels` (counts plus a CSV). `scripts/planner_survey.py` summarizes the planner over a selection.
- **Bug fix in ENG-004, `beats` v2:** BPM was the median of beat intervals on beat_this's 20 ms grid, so it snapped to 42 values over the party set (off by 0.8 BPM at the median). It is now fitted over the beat grid. Re-ran beats, energy and structure on the 1,111 party tracks (0 failed, ~80 min) and rewrote the empty listening sheet with the new BPMs.
- **Tried (E15):** labels on the party set: 1 OPM, 23 mixed. Ranking 1,110 songs for one A takes 3.1 s. Over 50 songs, the top plans are tempo-matched (all within 3%) and mostly key-compatible (37 of 50 within one Camelot step), but 23 of 50 cut through A's vocal line, and `echo_out` dominates. Both go to a new row, ENG-030, to tune once ENG-009 or the arena gives something to tune against. Nothing heard yet: the renderer is step 3.
- **Decisions (Register, 15 Dec):** plan schema 1 and `rule-1`, and how the labels are computed, both made within their backlog items and flagged for the owner.
- **Docs:** `engine/README.md` (planning section, commands), `engine/CLAUDE.md` (commands, file map, the override keys read), Backlog (ENG-004 fix note, ENG-005 and ENG-025 done, ENG-030), ProjectState, Experiments E15, Data.
- **Gates (WSL):** `pytest` 156 passed (37 new); `ruff check` and `ruff format --check` clean. Web not touched.

## 2026-12-15 — Light tier on the party set, work order step 1 (ENG-004) (collaborator + Claude Opus 5.5)

- **Picked up** the owner's `owner/pickup` branch (14 Dec decisions and work order) on a new branch, `collab/light-tier`, without merging or committing. Claimed ENG-004.
- **New analyzers**, each stamped (D10), in a `light` tier that runs after the heavy one: `beats` (beat_this 1.1.0 on the GPU), `key` (librosa chroma of the instrumental stem, Krumhansl-Kessler), `energy` (LUFS, peak, per-bar levels of the mix, low end, vocals and instrumental), `structure` (novelty sections, 8-bar phrase grid). Dependents carry `beats_from` / `stems_from` in their params, so a new beat grid or new stems make them stale. Pure helpers in `rdj/rhythm.py` and `rdj/keys.py`; `load_dependency` / `dependency_tag` in `analyzers/base.py`.
- **CLI:** `rdj analyze --tier light`, `--selection party` (both Bar/Club Party lists, `config.PARTY_PLAYLISTS`, Q4), and `rdj status` reports every analyzer. `scripts/light_spotcheck.py` writes a 20-track listening sheet.
- **Dependencies:** a `light` extra (beat-this, librosa, pyloudnorm; MIT/ISC) in `pyproject.toml` and `uv.lock`; `setup-wsl.sh` installs it. Installed into the WSL venv (12 packages added, nothing changed).
- **Decisions (Register, 15 Dec):** the GPU is an RTX 4060 Laptop with 8 GB (`nvidia-smi`), so D2 stands; key without Essentia (AGPL-3.0, no current Python 3.11 wheel), flagged for the owner; embeddings split to ENG-004b; `--selection party` next to `mvp`.
- **Run (E14):** all 1,111 party tracks in all four passes, 0 failed, ~2 h. Median 103 BPM, 4/4 on 1,083, median key confidence 0.08, median −8.7 LUFS, 6 sections per track. Not yet checked by ear.
- **Backlog:** ENG-004 built and run (stays `doing` until the listening check); new ENG-004b (embeddings), ENG-004c (listening check, with what to watch: half-time BPM, 217 low-consistency downbeat grids, 159 low-confidence keys, the phrase offset) and ENG-029 (reel songs in `party`); ENG-005 notes its inputs and that overrides must win.
- **Gates (WSL):** `pytest` 119 passed (29 new); `ruff check` and `ruff format --check` clean. Web not touched.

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
