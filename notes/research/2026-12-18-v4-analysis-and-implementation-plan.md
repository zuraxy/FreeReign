# FreeReign v4 · Listening analysis and implementation plan

**18 December 2026 · RES-008 · Engineering handover to Claude Opus 5.5**

Prepared for Yin and Zuraxy. Scope covers the experiment on the collaborator's laptop. The current baseline is the working tree on `collab/light-tier` at `68730ed` **plus the local changes**. The commit alone omits much of v3. Read this as one design and test specification. The numbers proposed for v4 below are starting values and acceptance targets. No v4 result has been measured.

## 1. What I would build

**Make the decision “would this room be better off hearing B now, hearing B after one more phrase of A, or hearing a different song?”** Then render the simplest convincing path to that choice. A successful transition lets the audience enjoy the anticipated part of A, know where the beat went and feel that the next few bars of B belong. A beautifully smooth fade into the wrong passage still fails.

I would ship the work as an opt-in `rule-4` challenger with three independently switchable changes. Build the first one, put its sound in front of both listeners and use the result before locking the next one.

| Change | What the listener should hear | Controlled comparison |
| --- | --- | --- |
| H · Handover | A finishes without losing the last word or leaking the next one. B becomes clear without fighting A. | Same A and B, same anchors, change one part of the automation. |
| C · Cue choice | A delivers its promised answer. B starts on a deliberate pickup, groove or impact that lasts. | Same songs and handover policy, change one source anchor at a time. |
| S · Song choice | B feels like a good next song in this particular room, including the phrase after the blend. | Same A context and direction, let two selectors propose different destinations. Measure selection and the resulting mix separately. |

**My order of investment.** Build H and the feedback instrumentation first. Next build C, then S. Run four development rounds by default, with a three-round minimum and a fifth only for a diagnosed residual problem. Each full round is **24 blind comparisons, 48 distinct playback slots, the same 24 questions for both listeners**. The two people supply up to 48 judgments on 24 musical contexts. Two independent listening orders do not double the sample of music. An untouched validation and a separately authorized release decision follow tuning.

**Definition of scope.** Use the full tracks and their existing verified vocal/instrumental routes, gain envelopes, phrase-aligned cuts, restrained EQ and bass exchange, existing high-pass cleanup and short echo sourced from A. All audible musical content comes from A and B. Preserve the ability to use no effect. Defer loops, one-shots, outside FX, samples, wordplay, toneplay, mashups, extra decks, stunts and generated audio. Lyrics may locate a line, breath or repeated hook. Never score a shared word. An accidental successful word match in v3 does not become a target.

**Authority.** Implement experimental code, tests, reports and local packs under the present request. Existing D3/D4/D6/D9/D10/D13 and data rules stand. Keep `rule-2` as default, `rule-3` frozen for attribution and learned playback disabled. Q17–22 remain owner decisions where unresolved. Treat this plan's settings as reversible experimental defaults. No public delivery, change to production, sealed run or declaration of owner approval is implied.

### Evidence to have open

1. [V3 first listening pass](../audits/2026-12-17-v3-first-pass.md) and [E33 analysis](../audits/2026-12-17-v3-listening-and-learning.md). Private inputs at `D:\DJ\Feedback-zuraxy-20261216\Listening-report-Yin-and-Zuraxy.md`, `feedback.json`, five answer files, `clips\`, `room-clips\`, `reels\`. Original report sides follow Zuraxy. Some of Yin's comments use the opposite order. Use stable arm IDs.
2. [Handbook](2026-12-15-dj-technique-handbook.md), especially §§4.3, 4.6, F03, B01, B04–05, E01–02, R01–03 and §§22–24. [Earlier audit](../audits/2026-12-16-listening-audit.md), [learning research](2026-12-16-musical-judgment-and-arena.md), [previous engineering plan](2026-12-16-engine-and-local-listening-plan.md) and [E26](../experiments/2026-12-16-rule3-and-listening-room.md).
3. [Experiments](../../Experiments.md) E23–34, [Decisions](../../Decisions.md), [Data](../../Data.md), [Backlog](../../Backlog.md), both stack agreements and live code. For song polling, inspect `8508b9b:notes/research/2026-12-17-song-poller.md` and `8508b9b:web/lib/song-ranking/ranker.ts` with `git show` if available. No checkout or branch merge needed.

## 2. What is working, what is failing and what we can infer

### Keep these parts

- **We can already make attractive joins.** In 52 both my first pass and Zuraxy favored the chorus after a build. In 60 we both preferred the rising line resolving into a lighter but rhythmically related section. Both options were liked by Zuraxy in 55. Keep these different ways of winning. A blanket ban on a high-to-high change would throw away 26.
- **The representation is worth keeping.** Source anchors, output beats, pickup handling, bass ownership, source maps, legal action checks, candidate renders and deterministic IDs make a small controlled edit possible. Preserve playhead safety and the ability to continue A. Measure each deck before summation and the actual output after limiting.
- **Search coverage improved before pruning.** E26 found both reel anchors within one bar in 24/38 uncapped rule-3 menus versus 18/38 rule-2 menus. This is useful recall. It fell to 6/38 under the v3 24-window budget, and only 1/38 at rank one. Measure where a promising candidate disappears.
- **Human data already has valuable structure.** Blind orientation, individual listeners, playback spans, both-bad, both-good, immutable sets and separation of discovery from confirmation are worth protecting. Keep comparisons in which one listener dislikes a technically clean mix. They are among the most informative.

### Correct these inferences before changing weights

| Observation | Interpretation and action |
| --- | --- |
| Zuraxy rejected both options on 28/63 comparisons after two repeats were removed. There were 52 ordered song pairs. | These are three different experiments. The changes from 11/22 to 10/24 to 7/17 cannot establish improvement. Sampling and candidates both changed, and only Zuraxy heard sets 2 and 3. |
| Yin rejected 17/21 shared unique comparisons, Zuraxy 10/21. Among the 15 eligible for learning by both, the counts were 11 and 4. | Keep per-listener outcomes and their intersection. A winner can still sound below standard to both people. Neither averaging votes nor treating every win as a positive resolves this. |
| Seven rejected duels had zero diagnostic penalty on both sides. In E26 rule-3 was clean on its own checks in 29/40 vs 7/40 for rule-2. The independent critic counted 25 vs 29. | A detector can identify a glitch. It cannot tell whether a crowd wanted the next line. Keep technical protection, isolate taste ranking and evaluate both. |
| Every one of 13 “length” duels changed the ending too. In 16 same-anchor bridge contrasts, stops won four, fades four, both lost eight. | Duration, fade, bass swap and tempo recovery can confound one another. Test the B gain trajectory and A ending separately. No universal longer fade. |
| Own moments won six and DJ-derived moments three. Seven were both bad and one both good. | A lyric match estimates a time interval. Our mixer produced both outputs. The demonstrations teach lead exposure, timing and duration, and cannot tell us the DJ's exact fader positions. |
| The shadow model achieved 43% decisive accuracy on held-out songs in E32. Only 10 positive examples reached a 12-positive floor. | No evidence yet for playback control. The floor only permits an attempted fit. The missing information includes absolute keep judgments, passage context and which part of each change was heard. |

The prior independent pass aligned with Zuraxy on 12 of 23 calls where both picked a side, including weak leans. It used mono listening copies and had seen two aggregate summaries first. Use it to generate hypotheses. Never add AI votes, report prose or critic scores to the human reward.

### Make these musical examples regression fixtures

A file side means a version on the report page. A deck means a source song. Times in the next table are source seconds unless identified as reel playback times. Keep fixtures in development. Do not hand-code these song IDs as exceptions.

| Fixture | What to preserve or repair | Render or inspect |
| --- | --- | --- |
| 33 and 65 · We Found Love → Outside | At 82.67 → 71.37, 33A used eight bars then a two-bar fade, 33B four bars then a stop, 65B eight then a stop. 65B was preferred against a different opponent. I heard continuity, Zuraxy heard alternation. | Render the missing four-bar + two-bar fade cell and rebuild all four under one clock. Compare adjacent cells. Show B's first audible sound and A's actual disappearance independently. No causal claim from the old votes. |
| 46 · S&M → Boom Boom Pow | At 107.30 → 29.89 the owner preferred less competition. Predicted voice overlap was 2.965 vs 0.607 s. Lead verification was unavailable. | Listen for an emerging male voice behind the chant. Verify actual post-route audibility. In 34 a longer overlap won, so simultaneous activity alone cannot be a veto. |
| 44/49 · Kiss Me Thru the Phone → Lollipop | 44A and 49B decode identically yet drew different assessments in context. The same 89.7 s exit worked better with B near 6.6 than 64.9 s in 49, with preparation also changed. | Keep the satisfying A release. Compare those B entries with the same feasible preparation. Check for a stray outgoing syllable. |
| 48/55 · DJ Got Us Fallin' In Love → Dangerous | The pair went from two rejects to two keeps. The 49.2 s B entry changed to 14.4 s and A changed too. | Rescue a pair by changing one anchor at a time. Test earlier establishing rhythm under a completed chorus. Never blacklist the track pair from 48. |
| 52 · Without You → Without You | Same A exit near 75 s. The 46.6 s chorus won over the 89.6 s verse despite a lower level-derived payoff score, 0.505 vs 0.825. | Preserve B's 0.606 s pickup. Hand the build to a clear first accent and a sustained phrase. Verify the first consonant at its actual gain. The alternatives require different pickup handling. |
| 37/58 and reel 37 · Low → Last Friday Night | A brief transition failed to deliver enough of Low. The reference lets the guitar emerge around 0:35 and the singer take over around 0:51. | Hold the full familiar response. Try a quiet backing introduction under it and keep the new singer out until the response ends. Contrast against staying for another phrase. |
| 59, 62 and 64 | My smoother melodic choice in 62 lost to a more forceful rap entrance for Zuraxy. Both sides in 64 were strongly rejected despite two-second RMS changes of +0.2 and −0.3 dB. | Ask whether the destination delivers enough energy and whether the seam works. Test 59's strong entrance after the full outgoing response. Preserve a deliberate high-to-high option. |
| 22, room 1, E23–25 tracks 05/07/13/16 | Two ears can disagree on the same arrangement. Older material isolates destination color, continuity, cut lines and dueling leads. | Use deck isolation and A-only continuation to distinguish source, cue, renderer and taste. Keep original 07 as a continuity anchor. Room reviews with incomplete exposure stay diagnostic. |

## 3. Implementation sequence I would use

### M0 · Make the baseline reproducible and reserve the evidence

1. Read the root and stack agreements, inspect status, claim the relevant item, state invariants and trace all callers before changing behavior. Work in the existing Windows checkout. Preserve pending files. Use one local job at a time. From WSL use the existing environment and verify the imported module path before interpreting a result.

```bash
cd /mnt/d/DJ/FreeReign/engine
export PYTHONPATH="$PWD/src"
export RDJ_LAB_ROOT="$HOME/freereign-local-review"
export RDJ_SONGS_ROOT="$HOME/freereign/songs"
export RDJ_LIBRARY_ROOT="$RDJ_LAB_ROOT/library"
py="$HOME/freereign/engine/.venv/bin/python"
"$py" -c 'import rdj,sys; print(sys.executable,rdj.__file__)'
"$py" -m rdj.cli learn --help
"$py" -m rdj.cli replay --audio 07,13,16
```

2. Freeze source and configuration hashes including untracked implementation files, versions of the renderer, diagnostics, critic, features, lab snapshot, song overrides, route labels, source and stem hashes, seeds, exact commands and hardware. Verify old plan IDs and corresponding PCM against the archives. For a mismatch isolate checkout, library, renderer and crop before calling it a regression. Use private development copies and immutable run directories. Never overwrite a family map, old pack, listener answer, model, source file or library analysis.
3. **Fix the split mismatch before drawing a question.** `duel_sampler.Studio.families` groups party records while `learn_cli.family_map` groups all records. On 18 Dec a read-only count over 1,111 party IDs with the same reel links found 21 differing family IDs and nine differing partitions. Freeze one full-library map, then filter to party IDs. Cover edits, alternate versions and connected reel songs. Quarantine changed families from fresh tests. Apply the union of touched histories including old experiments, reviewed pairs, renders used for tuning, rejected trial contexts, all destinations and manual fixtures. Existing `touched` reads only A/B from duel contexts and must include every arm of a cross-destination comparison. Record the map digest in every split and fail on conflicting joins.
4. **Inventory before promising a sample.** E34 found the following upper bounds after the current touched ledger and family disagreements. No sealed audio was opened. Recompute after the expanded exclusions and all practical checks. This is a capacity estimate only.

| Partition | Remaining families | Ceiling for disjoint A/B pairs | Ceiling for disjoint A/B1/B2 contexts |
| --- | ---: | ---: | ---: |
| Development | 606 | 303 | 202 |
| Validation | 159 | 79 | 53 |
| Confirmation | 122 | 61 | 40 |

A context counts every song family it actually uses. Pair and triplet ceilings are alternatives. Within a selection test the two policies may search the same larger reserved pool. The disjointness count refers to distinct presented contexts and their destinations. Track all additional candidate exposure separately. The proposed validation needs 48 + 72 = 120 families before exclusions. A 120-pair sealed comparison would require 240 families under disjoint sampling. It does not fit. Forty sealed pairs might fit after routing, tempo, usable material and rendering checks. Never borrow validation or confirmation songs to fill a development quota.

5. Predeclare each batch, its distribution of questions, allowed parameter differences, statistical unit, exposure rule, primary outcome, handling of identical choices, unfilled cases and stopping rule. Freeze predictions before opening labels. Keep development data available for the next fit, validation unavailable until the final candidate freezes and confirmation untouched until authorized. Do not let global “newest model”, “latest report” or the older discovery packs choose the inputs implicitly.

### M1 · Give v4 a real execution path

Prefer a small policy module over a cloned planner. Preserve archived plan readers and the legacy CLI. Start with schema 2 `MixPlan` and existing primitives. Attach additional decision evidence to versioned private sidecars keyed by run and plan ID. Add a schema only for a genuinely new audible action. A plan ID is not a sufficient experiment key. Record policy, feature and renderer digests as well as decoded and delivered clip hashes. D10 applies to new analysis. Store overrides separately and respect existing precedence.

| Files under `engine/` unless stated | Required change and check |
| --- | --- |
| `src/rdj/rule4.py` (new), `rule3.py`, `mixsearch.py` | Supply explicit policy selection to planning, finalist diversity, repair and verification. Current `choose` calls rule-3 directly. Preserve its default call semantics. An ablation can freeze anchors and generate just the allowed variants. A fallback to an older policy must be explicit in the trace. |
| `events.py`, `cues.py`, `buses.py` | Cache source-time events and compact passage descriptors with confidence. Keep v3 scores reproducible. Extend the shortlist through an injected strategy. Expose misses before and after each cap. |
| `mixplan.py`, `mixrender.py`, `diagnostics.py` | Use the existing compiler, source maps, equal-power or linear gain segments, contiguous routes, low EQ and short echo. Inspect real bus levels and timing. Keep existing rejection rules for broken renders. If renderer behavior changes, preserve old replay under its original renderer ID. |
| `planner.py`, `reviewset.version_arm`, `duel_sampler.Studio`, `focus.py`, `learn_cli.py`, `scripts/{reel_metric,planner_eval,window_recall}.py` | Explicitly dispatch `rule-4` in experiments and evaluation. Existing `next_tracks` uses the best legacy plan, `Studio.followers` asks it for 20 and `version_arm` special-cases rule-3. A legacy `TrackView` alone cannot supply heavy buses. Provide an experiment service for v4 and a cheap retrieval function. Verify actual arm provenance end to end. |
| `evidence.py`, `preference.py`, `duel_sampler.py`, `release.py` | Version the feature and target schemas. Separate comparisons about execution from those about destination. Validate family and exposure joins. Fit in shadow and preserve the release hold. |
| `duels.py`, `review_api.py`, `listening_pack.py`, `review_export.py`, `feedback.py`, `cards.py` and `web/{lib,components}/review/` | Extend both local and pack paths together. Store distinct B per arm, blind judgments, actual listened intervals, versioned results and private export. Include `DuelRoom`, `DuelStage`, `PackApp`, both review clients, types, outbox and results. Retain waveform seeking and free voting. |

Use **three namespaces** without ambiguity. Deck A/B means outgoing/incoming music. Left/right means randomized screen position. Old/new means analysis after the blind vote. Label the resulting technique factually, for example “B fades in for eight bars. A stops on the downbeat. Bass transfers there.” Do not reveal the policy before scoring.

### M2 · Handover H — plan what should be audible

A beat grid supplies coordinates. A phrase or vocal observation supplies a reason to make a move. In a v4 candidate store these edges with source time, output sample, confidence and provenance.

| Event | How to find and verify it |
| --- | --- |
| Last protected A event | End of the intended word, note, hook response, drum fill or resolved riff. Check the decay and where the next unwanted pickup actually starts. |
| B first useful backing | First sustained audible pulse or supporting texture from B. Compare routed B to A in the occupied bands. Silence and a loud competing riff both fail as priming. |
| B pickup and accent | Preserve breath/consonant or instrumental transient before the structural landing. Trace the full interval through `SourceMap`, gain and route. |
| Low transfer | First promised new kick or bass onset and last outgoing one. Measure actual low-band power and timing. Require a clear owner unless a genuine arranged break is declared. |
| A exit | Log lead off, dry stop and last audible echo separately. Inspect residual syllables and old-tempo repeats. |
| B established | Verify the first complete thought and at least the next four bars, preferably eight. Detect a brief hit followed by emptiness, a second unexpected energy fall or audible tempo recovery. |

**Why the present bridge often misses.** B typically rises to linear gain 0.75 while A settles to 0.85. B can reach full gain as early as its pickup or an early bass swap. A can still disappear at the reveal. Current priming counts time with B gain above 0.2 and little B singing. It does not verify that the sound is both perceptible and supportive. With the available buses, removing vocals still leaves pitched hooks. A full-deck fader also attenuates the protected final word.

**Generate a few alternatives with a reason.** All numbers in this table are proposed initial trials for stable 4/4 passages. Use actual accents, line boundaries, the available pre-roll and the compiler as constraints. Try one meaningful contrast at a time.

| Musical situation | First treatment | Counterfactual and failure rule |
| --- | --- | --- |
| A has an exposed lead and B has useful backing | Introduce 2, 4 or 8 bars of low-restrained backing. Start B at silence. Try a midpoint gain around 0.25–0.45, then grow toward its pickup. Keep A's lead near its original level until it resolves. | Compare the legacy early rise with the same launch and pickup. If B's riff dominates, shorten or omit that lead-in. If the backing disappears, bring the useful rhythm forward. |
| A has resolved and compatible backing remains | Route past the last word to the instrumental only when stem alignment is reliable. Compare A stopping at the accent with a 1- or 2-bar backing fade. Carry one bass line and remove A before its next fill. | Keep B automation fixed. Use a short clean cut when A's harmony or vocal residue contaminates B. Allow a longer retirement only when there is useful material. |
| Two strong leads, one obvious answer | Keep A alone through the answer. Expose B's complete pickup in the opening and let the accent land on the expected pulse. Use a short gain ramp at the boundary. | Test a prepared entry against a direct one. If both words demand attention, move a cue. Do not clip a line to make the grid look correct. |
| A build into a B chorus or drop | Protect the buildup's expected duration. A new high can answer it if B has a convincing first accent and the energy survives the next phrase. | Compare a post-resolution switch. If B enters a small verse and the requested direction is hold/up, try another B section or wait. |
| Different texture, tempo or sparse landing | Capture one complete final event from A. Compare dry with a half-beat echo using the existing delay. Start with lower wet/feedback than v3, for example 0.25/0.25. Fade the tail within 1–2 beats if legal. | Keep filtering identical for the echo-only test. Check that no old kick or partial syllable repeats over B. Prefer dry if it gets in the way. No drum overlap on an uncertain clock. |
| Unreliable stems, grid or line timing | Use a safe whole-mix phrase boundary with a short fade, a clean cut or continue A. | Do not fabricate stem isolation, silently choose half-time or force a transition across a hard route block. |

**A concrete timeline.** At 120 BPM let B's main accent be beat 0. A finishes at −1 beat, B begins a pickup at −0.5. Start quiet B support at −16 beats (−8 s) if available. By −8 beats it should supply rhythm without stealing the melody. Preserve A to −1, expose B's pickup by −0.5 (−250 ms), exchange bass on 0 if B's kick exists and retire A backing by +4 (+2 s). If A resolves at +1, the vocal conflict spans 1.5 beats. Move the alignment or wait for a different exit. If B has no pre-roll, a quiet fabricated intro is not an option.

**Do not accidentally change two independent controls.** The v3 bridge couples stop, tempo ramp and sometimes gain recovery. For an A-only contrast, hold B's compiled source map, rate, native return, gain recovery, routes, EQ and pickup constant. Where possible schedule a common ramp no earlier than the later stop. Compare the rendered B buses on the shared output timeline before limiting and loudness normalization. For a B-only edit verify the reciprocal A invariant. If the two compiled rates differ because of drift tolerance, relabel the comparison as a combined change or exclude it from that stratum. Archive the action diff and proof. An unchanged recipe string is insufficient.

For stop versus fade, low-end ownership must transfer consistently even if the compiler requires an outgoing low cut only on the longer arm. Compare the audible overlap and document the necessary dependent action. If an exact old policy cannot stay unchanged, call the reference a **controlled v3-derived arm** and save the unmodified old arm offline. Reserve claims about the whole policy for a full planner comparison.

**Render verification.** Reuse `MixRender.a_bus`, `b_bus`, summed PCM and limiter diagnostics. In short time frames measure attack displacement, missing or doubled transients, low-energy holes, cancellation, vocal-band competition, first exposed onset, tail intrusion, local level trend and native return. Distinguish planned breaks from lost sound. Check the unchanged source to identify a natural quiet passage. Unknown measurements remain unknown and carry confidence. Listen to flagged moments and matched clean controls. Hard failures include invalid maps, impossible routes, unintended silence, clipping and broken seams. Soft musical risks stay visible as individual features. Avoid charging one event twice in predicted and measured costs.

### M3 · Cue choice C — predict what each passage promises

**Inputs.** Keep the current bar anchors, structural points and ±2-bar neighbors. Add reliable onset and release offsets relative to each anchor. Use the actual downbeat grid with local confidence, vocal line intervals, recurrence of melody and rhythm, bass/percussion onsets, tonal change, tension or release in the arrangement, section position and local level trend. Use time-aligned words only to locate phrasing. If words are absent or wrong in bilingual material, fall back to acoustic lines. Infer first occurrence and repetitions from actual session history where available. An offline clip that starts just before a refrain cannot prove the crowd has already heard it.

**For each outgoing candidate** compare the past phrase and the following intact 4–8 bars of A with a possible continuation. Detect a rise still waiting for a response, a recognizable hook already underway, an ending that settles, a new syllable starting and a quiet passage that is actually a setup. Give a high penalty to cutting through an exposed hook just before its answer. Reduce the penalty after a completed repeat. A downbeat inside a line remains an unsafe cut. Label uncertain estimates and retain a contrasting candidate. Never assume a louder next bar is the definition of a climax.

**For each arrival** map the earliest usable backing, first exposed event, lead pickup, main accent, length to the next rewarding phrase and what is still present four and eight bars later. Compare pulse, subdivisions, bottom end, vocal force, melodic density and local harmonic movement with A. High harmonic disagreement matters much more when pitched stems overlap audibly than in a dry reset. Keep three distinct roles where they exist — a short approach into a recognizable section, immediate strong continuation and an intentional cooling passage. Score their fit to `up`, `hold` or `down` separately.

**Initial search budget.** Retain the existing 24-window and four-render budget for a fair first comparison. Try three incumbent windows, seven completed-phrase/nearby windows, six approaches into a B hook, four sustained high-to-high cases and four contrasting reset or alternative-role cases. These are soft reservations within the hard cap. Deduplicate by actual source intervals and role, refill unused places by score with per-anchor caps, and log every elimination. Preserve two different endings on the same window where useful. V3's `finalists` can collapse these because it considers nearby anchors and launch spacing. Render the predicted leader, a different exit or destination passage, a materially different way to hand over, and a repair or remaining diverse finalist. For controlled experiments force both specified arms through this process. Do not silently substitute the best available plan for one side.

**Scoring I would start with.** Reject hard violations first. Scale continuous descriptors explicitly and store their values before and after transformation. Use transparent bounded component scores for A completion, B arrival and persistence, requested energy trajectory, foreground clarity, groove and low-end continuity. For a first reproducible challenger use a weighted mean with respective weights 0.22, 0.22, 0.14, 0.17, 0.15 and 0.10. Each component ranges from 0 to 1, higher is better. Define 1 as the intended event delivered, 0 as strongly contradicted and 0.5 as unknown. Shrink uncertain evidence toward 0.5 and record missingness. These are engineering priors, not measured taste. Compare to equal weights. Move a single relevant weight group only after a controlled result. Never fit the entire table to 24 votes.

| Component | First computable form to test |
| --- | --- |
| A completion | One minus the larger of the confidence-weighted fraction of the selected line lost and the risk of interrupting an active, unresolved repeated motif. Estimate motif risk from aligned occurrences and their observed endings. |
| B arrival and persistence | Combine audible fraction of the pickup/first attack with presence of the chosen lead or groove through the following phrase. A masked first syllable lowers this even when its audio exists. |
| Trajectory | Compare normalized changes in pulse strength, low-end support and lead activity with the intended direction over the landing and following phrase. Calibrate “hold” on within-section variation. |
| Foreground clarity | Count duration and strength of simultaneous salient voices or exposed competing riffs, weighted by actual gain. Penalize unstable chord overlap only where measured with confidence. |
| Groove | Fraction of expected accented beats covered by a well-aligned attack, accounting for active clock and subdivisions. Distinguish planned silence from missed attacks. |
| Low end | Fraction of intended bass passages with one effective owner and appropriate level. Check the sum for cancellation, doubles and gaps as well as the plan. |

Keep a source-only estimate for pruning. Replace its components with the observations that can actually be verified on render. Test a diagnostics-as-evidence variant against current fixed fault pricing. If either crucial event cannot be placed, offer another window or keep playing A. Do not let five attractive features average away a confirmed missing lead.

### M4 · Song choice S — rank destinations independently, then prove feasibility

**Why a separate selector is essential.** A same-song duel holds both songs constant. A feature such as B popularity or global style cancels when the two feature vectors are subtracted. Those comparisons alone cannot tell us which B to choose. Conversely a song poll alone cannot say whether A's chorus should finish.

1. Given the current song, playhead, intended direction, history and cold-start confidence, filter blocked OPM/non-OPM routes, duplicate edits, unavailable sources, repeated tracks and impossible playback windows. Use the same allowed pool for old and new. Keep the current OPM rule and overrides. Do not extrapolate to a scene absent from the test.
2. Cache lightweight descriptors by stamped source. Retrieve, for example, 40 diverse candidates from the eligible pool using tempo plausibility, local groove, energy trajectory, vocal texture, production color, raw style cosine plus a missing flag, mood and era. Retain a legacy shortlist lane to measure recall. Never use only `Studio.followers` as the new pool. It selects through the old planner. Do not load hundreds of stems. The existing per-deck cache is deliberately small.
3. Compare the best plausible passage roles for the top 12 without rendering. Then fully evaluate a small fixed number of finalists, initially three B songs sequentially with the same four-render cap per B. Log CPU/GPU time, peak memory and p50/p95 latency. E26 took about 25.8 s per rule-3 pair. This is an offline prototype. Precompute ahead of the playhead and reject expired options. A five-second scheduling margin is not a latency guarantee.
4. Give each destination two scores. **Fit** describes how B's next phrase follows this A given the requested direction. **Execution** describes the best verified legal handover. Start with a transparent 50/50 combination for eligible plans, break ties toward a second viable distinct window and lower uncertainty. Record raw and combined rankings. A missing safe plan disqualifies that B. Compare to the original best-plan-only ranking and to a fit-only baseline. Do not count extra template variants as extra evidence. Derive a cue-specific reason when the top destination loses after rendering.
5. Include waiting until A's next genuine phrase release as an explicit action while A has enough playable material. Bound deferral to one proposed next anchor per decision and recompute. Near the end, offer the safest legal exit with a clear warning if quality is uncertain. Preserve hard exclusions. Report unnecessary waits, forced transitions and no-plan cases alongside successful transitions. An engine that never switches cannot pass.
6. For destination comparisons store A, common decision time, listener goal, both B IDs and families, both actual exits and entries, retrieval ranks, candidate lists and why other tracks were removed. `duel_sampler.matched` currently takes one B and `reviewset.compare` uses that B to pad clips. Build each arm with its own source and post-roll on a shared presentation clock. Give both arms identical A context for a selection-only test. Check a distinctive synthetic B1/B2 ending so the wrong continuation cannot pass. Use opaque labels and suppress title, cover and results leakage until the blind response. Musical identity may be recognizable. Policy identity must remain hidden.

### M5 · Make a response teach the right lesson

**One private set per round, one mapping per listener.** Add exact set selection to local review and `learn pack`. Today the pack builder queues all open non-confirmation sets. Otherwise Yin can receive unanswered v3 comparisons. Bind pack ID to listener, set, schema, manifest digest and arm mapping. Preserve immutable raw results, reject mismatched imports, handle retries idempotently and separate any later correction from the first blind response. Keep the private confirmation cohort out of packs. No extra shared accounts.

**Listening flow.** Two cards, waveform seeking, independent randomness for order and sides. Keep free voting. Show the requested direction and short listening task. Use plain labels before reveal. Keep the main response quick.

1. “Which sounds better?” Left / Right / Both good / Both bad / Can't tell. Record Skip separately. A neutral tie is distinct from incomplete playback.
2. “Which would you actually play?” Left only / Right only / Both / Neither / Unsure. One optional tap before reveal. Keep each arm's judgment distinct. For selection also ask “Which song should come next?” Left / Right / Either / Neither / Keep A longer / Unsure. In diagnostic contexts provide the same optional A-only continuation for both choices after the first blind answer. Log when it was played. Mark hypothetical waits without exposure separately.
3. On issues, allow one or more optional side-specific tags — wrong song, lost momentum, A too early, A too late, A fragment, B too early, B late or clipped, weak B passage, competing leads, harmony, pulse, bass, level, echo, other. Save timestamp, confidence and free text. Familiarity and “wanted to hear more A” are useful context. Let people skip tags. Reveal details only after the blind response is saved. Corrections or notes after reveal stay attributable.

**Exposure.** Build equal-length, loudness-matched versions from a common raw crop policy, enough lead-in to hear the protected A phrase, the earliest changed event, full handover, echo return, tempo recovery and a complete B phrase. Extend both clips when necessary. For paired alternate anchor tests align the handover, preserving their actual A passages. When comparing wait versus switch, align the decision time and allow different transfer instants. Do not pad missing music with silence. Check downloaded/encoded pack playback alignment, codec delay and clipping. Log per-clip loudness, true peak if available, duration and normalized gain. A starting matching tolerance of 0.5 LU is an engineering check, not a musical correction.

Merge real played intervals per side and compute coverage separately for preparation, final A event, B pickup, transfer, A tail and B landing. Seeking over an event does not count. Keep all responses. For the primary development analysis require the changed events in both arms and their critical edges to be heard and at least 90% of each relevant window on both sides. Compare with legacy eligibility and all responses. Mark missing events unknown. E33 found three eligible owner votes missed the transfer on at least one side. In 7, 11 and 22 most of the distinguishing information comes *after* the handover. Exposure is an analysis rule, never a playback lock. Preserve D13's separately declared stricter release protocol. Test the difference between “whole” and the current `HEARD_SHARE=0.9` implementation before claiming full coverage.

## 4. The 3–5 evaluation → tuning rounds

These are **development** batches. Each begins with a frozen policy and ends in one recorded decision to keep, revise or roll back a change. Build the next pack only after analyzing real answers from the previous one. Never render five static packs in advance. No repeated votes for the same audio. Run old regression fixtures offline rather than charging listeners for them again.

| Round | Exactly 24 requested A/B questions | Hold fixed | Primary readout and permitted change |
| --- | --- | --- | --- |
| **1 · Handover** | 12 tests of B's preparation gain curve, 12 tests of A's release. In each half use three cases each of a vocal pickup, a competing instrumental hook, a post-chorus release and a strong-to-strong change. | Songs, anchor pair, clock, routing, pickup, bass owner and non-target controls within each duel. Choose contexts where a controlled edit is legal. | Per-listener new-only keeps minus old-only keeps, plus competing-lead or cut-A tags. Change either the B envelope policy or A release policy by musical situation. Do not infer the value of blend length. |
| **2 · Moments** | 12 outgoing tests, six unresolved hooks and six completed repeats/turnarounds. 12 incoming tests, six approaches into a hook and six immediate strong or deliberate cooling arrivals. | In exit tests keep B and its entry fixed. In entry tests keep A's exit fixed. Freeze the round-one handover policy and intended direction. | A interruption rate and B landing approval. Change cue features or shortlist reservations. Record when different anchors necessarily change the pickup or routing. Separate these from literal single-control edits. |
| **3 · Next song** | 12 selection-focused comparisons with a common A passage, exit, preparation class and comparable clean B excerpts. 12 end-to-end comparisons with the same A decision and each selector's best feasible B and plan. In each half request six hold, three up and three down. | Same eligible pool, route, history and requested direction. For the selection half use the same presentation treatment. For the end-to-end half keep H and C policy fixed while the chosen destination can change the realized plan. | Destination keep, stay-with-A rate, selector preference and final mix keep. Change retrieval or ranking separately from H and C. If the song wins and mix fails, diagnose the handover first. |
| **4 · Integration, recommended** | Eight fixed-pair best-plan comparisons against frozen rule-3, eight open-destination comparisons against legacy `rule-2` selection with the same downstream v4 mixer, four dry versus restrained echo releases and four short versus longer backing fades with preparation held fixed. | Keep source anchors and non-target controls fixed for the last eight. Keep pool and context fixed for the middle eight. Full-planner comparisons deliberately allow multiple changes. | Look for regressions across the preceding wins, effects that conceal bad cues, and disagreement between isolated and end-to-end performance. Roll back any new systematic failure. Use the best simple treatment only where supported. |
| **5 · Targeted recovery, conditional** | 12 one-change repairs for the most reproducible unresolved failure, six fresh regressions from previously strong contexts and six fresh open-destination challenges. | Freeze every component outside the named failure. Use a new seed and unseen development contexts. | Confirm the repair is audible, improves both listeners' keep judgments and leaves previous strengths intact. If the failure persists, mark v4 incomplete and explain why. |

**How the number of rounds is decided.** Plan for four. Three is defensible only if all core skills have been exercised, no unresolved adverse trend remains, neither listener raises an unresolved critical objection and additional techniques needing isolation are disabled or already covered. If short on time after three, freeze only the tested scope and report omissions. Use five when a reproducible defect is attributable to one change and there are adequate unused development contexts. Do not keep rolling new batches until a favorable number appears.

**Planning counts and fatigue.** At three, four and five rounds, respectively, the target is 72, 96 and 120 distinct comparison contexts, 144, 192 and 240 playback slots, and up to 144, 192 and 240 two-listener responses. At 30 seconds per version one round is about 24 minutes of audio per person before replay and notes. Split into three blocks of eight with progress saved. Report actual duration. No requirement to judge all in one sitting.

**Choose fairly.** Use separate seeded strata, stratified by musical circumstance first. Balance directions, slower/faster material, vocal density, tempo neighborhoods, familiarity and scene where the eligible pool permits. For a matched contrast enforce the invariant with a programmatic diff. For each stratum log the number attempted, blocked, identical, too short, unverified, eligible, sampled, heard and rated. If the selectors pick the same destination, record agreement in the natural draw and count it once in coverage. Draw a fresh disagreement for the contrast quota. Do not force an inferior runner-up and call it a top-one decision. Report conditional-on-disagreement results alongside agreement and absolute quality. An unfilled quota is a result. Never silently relax a safety rule, reuse a family or open a holdout.

**Exact references for the first three batches.** In round 1 the reference is the frozen v3 action sequence when the control is valid. Otherwise use its declared common-clock reconstruction. In round 2 compare v3's chosen anchor to the candidate from C under the same accepted H configuration. In round 3 compare the actual top legacy retrieval result against the top S result on the identical eligible pool. If the new proposal equals the reference, count that agreement before looking for an informative contrast. Use disjoint A and B families across the development listening contexts. For the full four-round design allow 48 + 48 + 72 + 56 = 224 presented families before extra candidates, failures and prior-exposure exclusions. Keep one manifest per listener over the same underlying contexts.

### The decision after every batch

1. **Close and audit.** Save both imports, verify correct side maps and play spans against clips, freeze blind records, identify partial, duplicate, synthetic, corrected or unplayed ballots and document missing people. If only one listener answers, show exploratory results for that person, keep the two-person decision pending and finish independent technical checks.
2. **Count before modeling.** For each question and listener tabulate new-only, old-only, both, neither and unknown. On resolved paired keep responses report `Δkeep = (new_only − old_only) / resolved_pairs`. Separately report decisive preference, ties, both-bad, listener agreement, the rate both would play the same version, and each targeted defect rate. Give counts with denominators. A 3/3 cell is a lead for listening, not a general rule.
3. **Classify the cause.** Inspect representative gains, event times, sources, candidate availability and both comments in original orientation. If the desired action never existed, fix generation. If it was present but pruned, fix coverage. If it survived and ranked low, inspect scoring. If the plan looks right and the waveform disagrees, fix rendering. If the assignment, crop or exposure is wrong, invalidate the affected inference.
4. **Tune narrowly.** Propose one falsifiable change per diagnosis. Save a challenger configuration and exact delta. Compare with its parent on identical offline fixtures and group-held-out development data. Never relabel the batch after fitting. Verify on fresh contexts in the next batch. Keep a changelog of unsuccessful fixes.
5. **Operational stopping rule.** As a proposed safeguard, require at least 20 of 24 jointly exposed contexts and at least eight resolved keeps per listener for each 12-case primary contrast before using that contrast to change defaults within the experiment. Fewer cases mean uncertain. Small four- and six-case probes are diagnostic. Favor a change when both listeners' paired keep counts are non-worse, at least one improves, the targeted defect declines and hard failures stay at zero. If split or neutral, retain the parent as fallback and test a specific interaction. This is a tuning heuristic, not a significance test or release rule.
6. **Carry forward negative evidence.** Track every newly failed old fixture, all no-plan cases, unwanted waits and degraded scene or direction coverage. If a regression is attributable to the new setting, roll back that setting. Save the eligible cohort and old prediction before using any returned votes for training.

| What the listener reports | First adjustment to test | Hold constant |
| --- | --- | --- |
| “B steals the spotlight” | Delay the strong part of the gain curve or withhold a competing riff until A resolves. | Launch, B pickup, A ending and bass transfer |
| “A disappeared mid-sentence” | Move to the next complete release, or end before the next line begins when the previous phrase is already complete. | B passage and handover policy |
| “A left a piece of the next word” | Shorten the surviving A lead before its next onset. Fade backing alone if verified. | B timeline and main accent |
| “B came in late” | Restore the pickup or move the landing to the beginning of the phrase. | A completion and intended energy |
| “It sounds like Next” | Compare an audible supporting rhythm before the singer with a deliberate short reset. Inspect the B phrase that follows. | Selected songs, target arrival and level match |
| “Good seam, wrong song” | Test a different B with stronger local groove and appropriate energy. | A decision and mixing policy |
| “Nice at first, then it dies” | Rerank on the following phrase and time to sustained payoff. | Handover controls |
| “The echo sounds messy” | Check the feed, old kick and line completeness. Compare dry before tweaking wet gain. | Same cue and filter treatment |

## 5. Reinforcement learning and fine-tuning

### What changes after human feedback

Start with **controlled tuning of interpretable rules**, a **regularized reward model in shadow**, and a **contextual dueling bandit that selects the next questions**. These have different jobs. Updating a fader manually is a rule change. Fitting a model to stored preferences is supervised preference learning. The feedback loop becomes adaptive when the model changes the distribution of future questions and fresh listeners supply the next reward. Do not claim a playback policy learned to DJ from a few dozen duels.

**Keep model targets separate.**

| Target | Inputs and labels | Exclusions |
| --- | --- | --- |
| Relative execution | Within-song-pair feature differences for H/C with the human's directional vote. Model a genuine tie as half where consistent with the existing convention. | No ranking label from both-bad. Distinguish can't tell from a genuine tie. |
| Absolute willingness to play | One observation per explicitly judged version and listener. For legacy data only, retain the present both-good/both-bad acceptance mapping with source flag. | No automatic positive from winning. Do not duplicate an explicit keep with a derived label. Flag contradictory responses for sensitivity analysis. |
| Destination preference | Same A with different B, local continuation features and independent song preference. Model “keep A longer” separately as a deferral decision. | Never feed these votes to the fixed-pair execution leaderboard. Both rejected gives no order between B1/B2. |
| Integrated choice | Final willingness to play the whole selected transition and its failure tags. | Different song and mix can change together. Attribute only a policy-level result. |

For small data keep a shared slope vector and shrink per-listener thresholds toward a common threshold. No deep network or separate high-dimensional taste model for two listeners. Use independent orientation and first-play terms only as training nuisance variables. Never give the model names, IDs, planner labels, filenames, side, report order, post-reveal notes, fixture membership or a proxy for the target at inference.

```text
P(prefer left | context) = sigmoid(w · (features_left − features_right)
                                   + side_bias + first_play_effect)
P(keep arm | person)      = sigmoid(u · arm_features − person_threshold)
P(prefer B1 to B2 | A)    = sigmoid(v · (fit(A,B1) − fit(A,B2)))
```

Start from the existing NumPy ridge-logistic fit in `preference.py`. Add only a few varying musical features at a time — interrupted payoff risk, audible pickup coverage, foreground competition, following-phrase persistence, low-end continuity and local groove. Bump `evidence.EXTRACTION` and model schema when meaning changes. Historical records that lack a feature require a versioned replay or a missing flag. Never turn absence into a clean score. Keep historical and v4-only analyses side by side. Test the current both-good half-tie convention against dropping that relative row. Preserve D13's separate release scoring.

**Fit and evaluate.** Group connected families across all arms, common A contexts, remixes and reel links, with all answers on the same side of any split. Fit normalization, feature selection and regularization inside training folds. Hold out entire groups, then score the next frozen batch before adding it. Compare constant, legacy rule, lower-diagnostic-penalty and equal-weight baselines. Report log loss and calibration for acceptance, false accepts, decisive accuracy with ties separate, uncertainty by resampling groups with both people together, and the number of genuinely independent groups. Test sensitivity to partial listens and the noisier earlier batches. Keep the existing evidence floors and require adequate variation and both classes. Exit 3 or insufficient data is a valid result. Do not lower floors to produce a model.

**Bandit policy.** Preserve fixed causal questions. Use the bandit only where several legal contrasts meet the same stratum. Until a fit is useful, sample uniformly within it. Then compare the existing 50% strong, 30% disagreement, 20% uniform mixture against uniform discovery. Upweight cases where bootstraps disagree on a consequential choice and audio actually differs. Do not spend the whole budget on borderline bad examples. Never let this policy touch locked evaluation.

Borrow the `rankingSongs` branch's shrinkage, position-bias check, uncertainty and balanced exploration. A song's prior strength in a relevant crowd is optional weak evidence when real votes exist. A fixed poll threshold is no substitute for each listener's transition standard. Its `choosePair` can return a path probability. For the same unordered pair, sum uniform and both possible adaptive paths after eligibility restrictions, then log conditional orientation separately. A pool with only one eligible pair must give probability 1. Verify mass sums to 1, no seen fallback and no zero-probability realized action. Preserve `duel_sampler.mixture`'s full conditional sum.

Keep each development family in one partition for the entire study. A candidate evaluated during tuning must not migrate into a holdout. Limit retrieval to the preassigned partition for listening experiments. The separately pinned Q10 benchmark retains its own frozen pool and metrics. Log the context draw, stratum, complete allowed action set, exclusions, candidate IDs, model and seed, selected pair probability, assigned sides, observed play order, reward and later version. If context probabilities are unknown, estimates are conditional on sampled contexts. Never infer unbiased population lift from the manually curated focus sets. Inspect effective sample size before any propensity weighting. No support means no off-policy claim.

Use conservative predicted acceptance across the two listeners only in shadow. Compare what the model **would** choose with the deterministic leader. Only a separate frozen challenger can earn deployment. Longer-horizon reinforcement learning would require actual histories, chained transitions and delayed responses. Collecting those is outside this v4 study.

## 6. What earns a move to v5

**Mastery is the target. A round count cannot award it.** The following is my proposed operational bar for this library, these listeners and the tested directions. Agree and freeze it before viewing validation outcomes. It is stricter than winning against a weak opponent. It cannot establish universal taste or certify every genre.

### A. Freeze after development, then validate once

Stop all tuning. Pin the finalist, retrieval pool, code and model hashes, policies, family map, seeds and reporting script. Draw untouched validation contexts in two independent blocks. This is a readout, not an extra tuning round.

- **Blend block.** 24 fixed ordered pairs, six per musical situation used in round 1. Compare the best complete v4 plan against frozen rule-3 with the same inputs. Retain the genuine policy output. Record no-plan cases and identical audio. Include both restrained echo and dry solutions when the policies actually choose them.
- **Selection block.** 24 starts with the same current passage and direction for both systems. Use 12 hold, six up and six down. Compare the real top choice from the legacy selector with v4's top choice using the frozen downstream v4 mixer for both. Ask destination fit and actual mix keep separately. Draw from the intended pool without conditioning on disagreement. If both choose the same thing, log agreement and ask absolute quality once. Never double a shared choice into a directional win.
- **Same-context reality check.** Include full A lead-in and sustained B continuation. For a predeclared subset of six starts evenly spread over directions, save extended context from the same songs through at least the next full phrase. Collect a separate delayed “still works?” judgment after the main vote. Retain that result in its original group. It is a check on durability, not six more independent examples.
- **No favorable replacements.** If a sampled eligible context gets no legal output, record it against coverage. When the correct choice genuinely is waiting, verify the subsequent proposed handoff in the same episode. A wait by itself never earns a successful transition. Predeclare hard exclusions before sampling. For missing ratings show both the rated denominator and the conservative full-block denominator. Insufficient data stays on hold.

| Proposed readiness test | Required result on the frozen candidate |
| --- | --- |
| Coverage and sound | At least 23/24 contexts in **each** block deliver a legal, playable transition within the allowed episode. Zero confirmed broken renders, wrong-source playback or hard route violations. |
| Absolute willingness to play | In **each** block, each listener marks the v4 transition playable on at least 21/24 contexts. Both mark the same v4 transition playable on at least 20/24. Unknown or missing does not count as a pass. |
| Song choice specifically | Each listener accepts v4's destination on at least 21/24 selection starts, with at least 20 shared approvals. Count “either” only when the listener explicitly says both destinations work. A preference alone never implies acceptance. |
| Specific failures | Collect a short explicit check on each anonymous arm after the blind preference, still before revealing identity. For each listener in each block, at most two of 24 unacceptable A exits and two of 24 unacceptable B entries. Require at least 23 assessed for each measure. Missing tags alone are not evidence of success. |
| Breadth and durability | At least four shared playable v4 results in each six-case blend category. In each selection direction require at least two thirds shared destination acceptance. Both listeners still approve at least five of the six extended contexts. Any recurrent systematic defect gets an explicit review. |
| Transparency | Show counts, denominators, per-listener estimates, paired differences, group intervals, missingness, time and abstention. Any failed or unevaluable criterion remains visible. Small strata are diagnostic and the panel represents these two people only. |

Include separate judgments for A exit, B entry and continuity on **both** anonymized arms in validation. Never reveal which arm is v4 to collect the judgment. When both policies produce the same audio, count a single absolute assessment, mark agreement and omit the directional comparison. A technical failure suppresses unsafe playback and still counts in the coverage ledger. If a validation result drives another change, those songs have become development evidence for that change. Require a fresh, independently reserved validation before claiming a pass. If capacity is exhausted, say so.

### B. Keep D13 independent

The decision to adopt a new default remains with the owner. No automatic release. With owner approval of the unresolved protocol, use a single sealed comparison of frozen `rule-4` versus shipping `rule-2` on the same songs. It measures execution separately from the destination test. Use sample planning and the actual untouched family inventory. E26's power illustrations in Q19 do not promise detection of a modest gain with 40 pairs. Run the existing power tool before committing a size. Do not consume sealed music to try out the code.

Require complete panel, blind first eligible votes, adequate independent groups, complete critical event exposure and no broken or silently missing challenger output. D13 counts both-bad and ties as half. Report both-bad separately. Require a share above 50% with both proposed 95% lower bounds above 50%, no degradation on any Q10 endpoint and explicit human approval. Report per-listener objections. Reject a release result that improves by covering only easy songs.

**Check the metric wiring.** The existing reel script uses legacy planner dispatch, legacy cut fields and a `by_planner` summary. `release.check_reel` wants a benchmark digest and `planners[version]` with `hit10`, `exit`, `entry`, `joint`. Add a tested adapter or explicit v4 benchmark exporter. Recompute for both versions on identical trusted rows, same full retrieval pool and pinned digest. Count missing plans as misses. For joint, both anchors of the **same top plan** must fall within one bar of the relevant reference intervals. Two independent best errors from different plans do not qualify. Show top-1/5/20/any joint coverage and where a good window was lost. Keep diagnostic reference rows separate from held-out discovery claims. Preserve `release.report`'s hold rather than overriding it with a CLI flag.

### C. Decision recorded for v5

Give two explicit conclusions, **fundamentals readiness** and **production release**. Each has PASS, FAIL or INSUFFICIENT EVIDENCE with a reason. Production can remain HOLD pending an owner decision even when the experimental targets pass. Recommend opening the v5 design discussion only after both listeners endorse the fundamentals and the readiness evidence supports it. Preserve unresolved release obligations. If a fundamental still fails, identify the smallest v4 repair and what new evidence would settle it. Never introduce advanced effects to conceal failed phrasing.

## 7. Execution contract, tests and handback after each round

### Commands and boundaries

Existing commands include `rdj learn receive`, `feedback`, `fit`, `evaluate`, `release power`, `replay` and `review verify`. Check each command's live help. **The following is a proposed interface to implement**, including set-scoped pack selection and per-task evaluation. Equivalent commands are fine if the actual invocations are documented and replayable. The old focus command cannot make these controls by itself.

```bash
# From the environment in M0. Choose a fresh study root outside the repository.
study=/mnt/d/DJ/Feedback-v4
rdj_local() { "$py" -m rdj.cli "$@"; }
rdj_local learn v4 preflight --study "$study" --seed 41801
rdj_local learn v4 build --study "$study" --round 1 --name v4-r01 --count 24 --seed 41801
rdj_local learn v4 verify --set v4-r01 --study "$study"
rdj_local learn pack --set v4-r01 --listener yin --out "$study/r01/pack-yin"
rdj_local learn pack --set v4-r01 --listener zuraxy --out "$study/r01/pack-zuraxy"
# Later, only when genuine answers exist
rdj_local learn receive "$study/r01/answers-yin.json"
rdj_local learn receive "$study/r01/answers-zuraxy.json"
rdj_local learn v4 analyze --study "$study" --set v4-r01 --shadow
rdj_local learn v4 report --study "$study" --through-round 1
```

Prefer Yin's local set-filtered review path if it is already in use. In that case load those votes directly and do not require a second import or duplicate pack submission. Use `npm run build:pack -- --outDir DIR` from `web/` for the private offline client as appropriate. Verify that the build keeps the existing pack data and media intact. No external upload or distribution implicit in building a pack. A synthetic rehearsal must use a separate test lab and pseudonyms that cannot enter live metrics.

Persist study state with parent policy ID, current frozen batch, seed, hashes, completed tests, outstanding real responses, inclusion counts, decision and next allowed operation. A re-run must resume or create a new run with provenance. Never delete an earlier answer or reroll an inconvenient seed. Save a sanitized round evidence table and the full private manifest. If a batch is already waiting, verify and return it instead of creating another.

### Minimum failure-first tests

| Boundary | Test before accepting the implementation |
| --- | --- |
| Replay and versions | Old plans, snapshots and vote schema still load. Replay 07/13/16. A new audible action changes identity. Re-ranking alone leaves the rendered plan reproducible. Verify selected policy in CLI, review, benchmark and repair. |
| Source clocks | Synthetic impulse, half-beat pickup, pickup before available source, irregular turnaround, trailing vowel, displaced kick, unmapped stems, uncertain half-time, late bass and exhausted playhead. Check samples before, at and after the tempo ramp. |
| Rendering | Gain and route continuity, distinct dry stop vs echo return, no double low end, no undeclared gap, no new A syllable, intact B attack, no unintended limiter step and native B continuity. Verify invariant bus null checks for H. |
| Search and selection | A clean but dull B vs a strong arrival, a protected hook vs waiting, one bad stem, both destinations blocked, identical choices and a second viable window. Test OPM boundaries and history exclusions. Reproduce rank traces under a fixed seed. |
| Two destinations | B1 and B2 have different source lengths and synthetic endings. Check each clip, join, metadata, playable tail, family grouping, IDs, feedback page and report. Fail if either arm inherits the other B. |
| UI and evidence | Two listeners, opposite mapping, no revealed policy before vote, seek across an unheard event, replay, partial response, wrong listener, duplicate import, correction, normal skip, post-reveal note, set-scoped queue and legacy pack import. Verify both real clients. |
| Learning and holdout | No leaked families, context IDs or policy labels. Side swap reverses predictions after removing nuisance terms. Probabilities normalize. Sparse fits abstain. Simulated, partial and confirmation records cannot silently become discovery labels. |
| Release and report | Tiny or single-group wins, all both-bad, identical arms, missing metric, joint from two plans, wrong digest, one missing person and approval absent all fail closed. Report totals regenerate from the raw records without hand edits. |

Run the repository gates for every changed stack from the checkout being modified. Engine in WSL with its configured environment — `uv run pytest -q`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run rdj doctor`. Web — `npm run verify` plus the private pack build and a round-trip rehearsal. Record actual commands, counts and failures. Preserve user changes, respect the single-job laptop limit, update project memory and leave commits to the humans.

**First useful handback.** Return tested H, the complete blind feedback path for H, the baseline and split audit, offline examples, verified real round-one listening materials and the exact location for the returned answers. Build subsequent components behind experimental flags as useful. Do not pretend later choices have been tuned, publish anything externally or synthesize missing human observations. After answers arrive, perform the analysis, targeted change, verification and next batch in sequence.

## 8. Required Markdown output for my v5 analysis

Produce one entry point at **`D:\DJ\Feedback-v4\V4-to-V5-listening-and-learning-report.md`**. This is a future output of the implementation. Generate it from the study ledger and immutable round reports. Save a dated snapshot after every analyzed round and update the entry point atomically. A partial report must say exactly what is pending. Keep the raw material private outside Git. The Markdown must answer the substantive questions without requiring the reader to reconstruct the study from JSON.

Use the following section order. The first section must let the next reviewer listen independently without seeing the verdicts. Use neutral paths and separate answer-free manifests. Do not embed votes or implementation labels in filenames.

```markdown
# FreeReign v4 listening and learning report
## 0. Blind listening index
## 1. Frozen scope, participating listeners and decision requested
## 2. Executive verdict and unmet criteria
## 3. Reproducibility, cohort map, exposures and exclusions
## 4. What changed from v3 and what was kept
## 5. Round-by-round evidence and exact policy changes
## 6. Full comparison ledger and individual comments
## 7. Song retrieval, A exits, B entries and rendered handovers
## 8. Listener agreement, acceptance and disagreements
## 9. Model, sampling and learning evidence
## 10. Untouched validation, reel benchmark and release status
## 11. Remaining failures, successful controls and questions for v5
## 12. Artifact index, checksums, commands and test results
```

### Required contents

- **0. Blind index.** One neutral ID per comparison, relative links to both complete clips, direction, instruction, handover timestamps, common A continuation where available and a link to an answer-free playlist or manifest. Put a clear stop marker before answers. Give the future reviewer the blind index separately first. Include the full set plus a neutral listening order. Put any outcome-enriched highlights in the later analysis only.
- **1–4. Provenance.** Dates, policy lineage including pending worktree hash, model/renderer/analysis hashes, exact changes, planned vs actual sample, prior exposure, independent family counts, missing tracks, tested scenes and directions. State whose votes exist and what cannot be generalized. Show a threshold-by-threshold PASS/FAIL/INSUFFICIENT table for both people and both validation blocks. Distinguish forecasts, observed measurements and interpretation.
- **5. For each round.** Record hypothesis, comparator, constants, intended edit, action diff, actual change after compilation, counts per stratum, exposure exclusions, before/after prediction, listener-level wins/ties/both-bad and keep matrix, group uncertainty, failures, exact configuration delta, why it was chosen, parent policy, rollback and the *next batch's* check. Include rejected alternatives. Separate within-batch fitting from future evidence.
- **6. Every duel.** Include stable ID, round, task, song names and versions, source timestamps for A exit and each B entry, pickup, bar, confidence, actual prep, bass change, A final word/dry stop/tail, B landing, clip timestamp, plan/clip IDs, eligibility per listener and reason. Preserve each listener's original vote, normalized arm, side mapping, first play, keep, song choice, tags, timestamps, unedited notes and pre/post-reveal status. Do not paraphrase away conflicting comments. Leave missing as missing.
- **7–8. Diagnosis.** Show at least three strong controls, three rejections, three disagreements and three interesting rescues if available, including actual A-only and B-only evidence for disputed examples. Include all remaining systematic failures. Attach the top candidate list and lost-at-stage reason for each cited miss. Explain why the proposed alternative could help. Identify which evidence would overturn that interpretation.
- **9. Learning.** Show feature definitions and versions, baseline vs model, effective groups and labels by target, held-out metrics, calibration, uncertainty, sampler probabilities and support, false accepts and switches the model would have made. Explicitly state whether an adaptive batch actually ran and whether playback used learned decisions.
- **10. Independent results.** Full denominators, absolute keep and joint keep, specific faults, delayed judgments, stay rate, coverage, natural selector agreement and disagreement-only comparisons. Include frozen reel hit@10, exit, entry and joint with matched denominators. Keep unused confirmation data sealed. If release is pending, say HOLD and identify missing decisions without guessing an outcome.
- **11–12. Handover.** Which fundamentals still need work, evidence for starting or delaying v5, best simple baseline for each future comparison and unresolved questions. Link to exact private clips, referenced reel timestamps, manifests, per-arm JSON, raw answers, models, tests and run digests. Do not include credentials or proprietary media in the repository.

Use relative links within the bundle. Suggested supporting layout under `D:\DJ\Feedback-v4\` is `blind/index.md`, `blind/manifest.json`, `r01/` through the last actual round, `validation/`, `reports/<run-id>/`, `policy/` and `artifacts.json`. Each round holds its manifest, neutral media references, per-listener exports, coverage, diagnostics and analysis. Record where WSL-only artifacts live. Verify links, clip hashes, orientation, every aggregate against the raw records and absence of outcomes in the blind manifest. Do not duplicate copyrighted media merely to satisfy a layout.

**The report must answer this question**

When a simple mix fails, did we choose the wrong song, the wrong part of a good song, the wrong way to hand over, or a poor realization of a sound plan? V5 should inherit a demonstrated simple solution and an explicit list of its limits.
