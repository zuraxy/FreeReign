# V3 listening audit and engine design · 17 December 2026

**RES-007 / ENG-055 · E33 · collaborator + Codex GPT-6.** Design recommendation for the Windows 68730ed checkout including the pending rule-3 work. No change to playback, training, votes or authorization. The human report and audio remain private in the location listed in [Data](../../Data.md).

**First change. Give the planner a choice about what the audience hears while attention moves from A to B.** Make it possible to finish a recognizable idea on A, introduce only useful backing from B, preserve B's first syllable or instrumental attack and hear what follows it. If the next few bars of A would be more rewarding, wait. Test this against the current handover at the same cues before changing how songs are ranked.

The clearest teaching example is **33 and 65, We Found Love → Outside**. Three versions have the same source anchors, 82.67 s → 71.37 s. The listener rejected both versions in 33 and preferred 65B in a different comparison. I heard a convincing long blend in 65B. Zuraxy heard an interesting alternation. The plan resolves that apparent contradiction.

| Version | B preparation | A after the transfer | What the listener chose |
| --- | --- | --- | --- |
| 33A | 8 bars | 2-bar fade | Both rejected |
| 33B | 4 bars | Stops | Both rejected |
| 65B | 8 bars | Stops | Preferred over a different moment, still needs work |
| Missing combination | 4 bars | 2-bar fade | Untested |

B can have been audible for bars and A can still disappear in an instant. The UI calls all three a gradual blend. Describe **how B appears and how A ends separately**. Complete this grid offline, pin the other controls, and compare the actual fader moves. The different opponents prevent reading a causal win for any cell.

## What I heard before opening the report

[First-pass log](2026-12-17-v3-first-pass.md) covers the 65 numbered comparisons, two three-way rooms and 14 reference reels. The two reversed repeats inherit their originals after a decoded audio check. I had seen aggregate counts and broad themes for sets 1 and 2 in project memory. I saved individual impressions before reading the report or answer data. These were mono 16 kHz listening copies, with the original stereo FLACs used for signal checks. No stereo listening verdict. “Side A/B” always means the file in the report. “Deck A/B” always means outgoing/incoming. The report already translates Yin's votes. Yin's free text can use the opposite sides.

On Zuraxy's 32 directional choices I also took a side 23 times, counting weak leans. We aligned 12 times and differed 11. I made no directional call on nine. On 40B and 50A I even leaned in different directions relative to different opponents for the same plan. **My listening is useful for locating things to test. It should contribute zero training labels.**

| Case | Listening and human evidence | Engineering consequence |
| --- | --- | --- |
| 8 and 20 | I leaned toward 8A and picked 20B. Both people preferred 8B. Zuraxy preferred 20A and Yin accepted both. I rewarded an immediate answer while Zuraxy wanted more of the departing song. | Compare against the next intact phrase of A. Mark what the transition sacrifices even when the splice is on beat. |
| 22 and room 1 | I heard good continuity in 22. Zuraxy liked both, Yin rejected both while finding the mechanics tolerable. I preferred C in Heroes → Levels. Yin preferred A's long build and release despite five reported double beats and other flags. | Separate continuity, sustained excitement and willingness to keep. Check the harmony under two riffs. Room playback was partial. |
| 27, 31, 37 and 58 | I faulted the style jump in 27. Zuraxy would keep playing São Paulo. I liked 58A's completed Low refrain more than 58B. Zuraxy rejected both. Reel 37 brings the guitar under the rap around 0:35 and gives the new singer the space around 0:51. | Low → Last Friday Night can work to my ear. The guitar establishes a pulse while Low gets a whole recognizable passage. Test earlier quiet backing over the *same* full refrain. A late exit in seconds alone cannot guarantee that the hook was played. |
| 44 and 49 | 44A and 49B are sample-identical after decoding. One was in a rejected duel, the other described positively. In 49A we both preferred the softer opening. A leaves at 89.7 s in both. B moves from 64.9 to 6.6 s and preparation from eight to two bars. | Keep the exit and vary B's destination and preparation independently where legal. An opponent changes how a take is heard. Never promote a duel winner to an absolute positive automatically. |
| 45 and 46 | I heard an extra vocal fragment in 45 and a buried voice in 46A. Zuraxy wanted 45B's impact without the debris, and preferred 46B. At 107.30 → 29.89 s in 46 the planned overlap of voices falls from 2.965 to 0.607 s. Both renders mark lead verification unavailable. | Distinguish the last intended line from the stray onset of the next one. Inspect actual routed outputs. The overlap numbers are predictions. Longer was preferred in 34 despite *more* predicted voice overlap. |
| 48 and 55 | The same Usher → Dangerous pairing changes from two rejects to two positives. In 48 both use 104.2 → 49.2 s. Both in 55 enter at 14.4 s from different exits. Reel 48 establishes the new rhythm under the chorus before the lead changes around 0:22. | Strong reason to keep the pair eligible. Try the 14.4 s entry with several completed exits. A pair rejection cannot by itself blacklist a song. |
| 52 | We both preferred B. At the same 75.0 s exit and four-bar build with echo, B at 46.6 s answers the rise with a chorus. A at 89.6 s retreats to a verse. Both have zero diagnostic penalty. The existing payoff feature actually favors A, 0.825 vs 0.505. | A rise in level underspecifies a payoff. B also has a 0.606 s pickup and different routing, so this is a useful fixture for preserving the attack, not an isolated section experiment. |
| 59–62 | I preferred 60A's completed rising line, as did Zuraxy. I favored 59A's space and 62A's melodic continuity. Zuraxy favored the more immediate 59B and 62B. 59B has impact but leaves Low before a familiar answer. Reel 59 gives that answer around 0:44–0:48. In 61 we both leaned toward B but Zuraxy rejected both. | Test 59B's arrival after the full refrain. Preserve a high-to-high option for 26/62 alongside a gentler option. Ask separately if the landing has enough momentum. |
| 54 and 64 | I felt a satisfying impact in 64A. Both versions were among Zuraxy's least liked. In 54A a very exposed build comes down into a small fragment. Reel 54 lets guitar take shape under the outgoing singer long before the new lead around 1:06. | A loud hit can still interrupt a promised answer. A thin destination can work if listeners have heard its rhythm and the old thought has finished. |

## What the feedback can support

Recounted from the local export, checking the comments in all rounds. The three sets changed the sampling, songs and versions. Only Zuraxy judged sets 2 and 3. The table counts each presented comparison once per listener after removing controls 19 and 21. Eleven ordered pairs recur across sets 2 and 3.

| Listener and set | Comparisons | Both bad | One better | Both good | Eligible for current learning |
| --- | ---: | ---: | ---: | ---: | ---: |
| Zuraxy · discovery | 22 | 11 | 10 | 1 | 18 |
| Zuraxy · focus | 24 | 10 | 13 | 1 | 24 |
| Zuraxy · moment | 17 | 7 | 9 | 1 | 17 |
| Yin · discovery | 21 | 17 | 2 | 2 | 17 |

- **63 comparisons, 52 ordered pairs for Zuraxy.** 28 both bad. At least six set 1 directional wins (7, 11, 13, 16–18) still come with reservations about both versions. Neither listener rejected 3, 8, 9 or 20. They split on 9. Among the **15** comparisons eligible for both, Yin rejected 11 and Zuraxy four, with all four shared. That is the learning subset of the report's 10 shared rejections across 21. This sample cannot establish how Yin would vote on the revised song pool.
- **Handover hypothesis.** E31's 32/60 stop versions vs 19/51 other endings in rejected duels counts both versions against the same verdict. Restrict to two bridges with identical exported exit and entry and exactly one stop and one fade. Rounds 2, 7, 12 plus all 13 focus length duels give **4 stop wins, 4 fade wins, 8 both bad**. All 13 length duels also change the ending. Among the three with the same preparation, 2 and 12 were rejected, 7 preferred a fade but still drew criticism. Only 7 has both versions played across the handover. There is very little evidence about changing the ending *alone*.
- **The moment test.** Own 6, DJ-derived 3, both bad 7, both good 1. The anchors come from approximate lyric matches. Three DJ arms only allowed a straight cut. The report's “3 vs 5” after excluding those agrees with the data. The DJ-aligned arm uses our own mix. This test leaves considerable uncertainty about both timing and execution.
- **Zero penalty is weak reassurance.** Both sides have zero in 14, 24, 36, 39, 51, 56 and 58, all rejected. In focus, 13/24 pairs score exactly 1.0 on the first arm's clipped style metric. Five of those were rejected. That metric is constant across moments of the same tracks by construction.
- **Exposure matters.** Of 59 eligible Zuraxy answers, 36 show 100% reported transition coverage for both versions. In 2, 14 and 38 at least one side's logged spans miss the export's handover instant entirely. For 38A playback ends at 22.991 s before the 24.148 s handover. The complaint about leaving early could reflect the preparation itself. Keep existing records intact. A missing instant does not mean the listener heard nothing.
- **Signal checks.** At 44.1 kHz stereo, compare corresponding frames before the exported handover, fitting one constant gain from side A to side B by least squares. Residual RMS relative to B was −81, −78 and −81 dB for 7, 11 and 22. The listener has to hear the ending to tell those moves apart. In 11B playback ends only 0.886 s after the handover. In 64A/B the RMS change from the two seconds before to the two seconds after is +0.2/−0.3 dB despite two strong rejections. These are signal differences, not perceptual thresholds. Six cross-set plan IDs recur, but clip crops can differ. Store both plan identity and clip identity.

## How to revise the engine

The [handbook](../research/2026-12-15-dj-technique-handbook.md) gives useful tests in §§4.3, 4.6, F03, B01, B04–05, E01–02, R01–03 and §§22–24. The [earlier audit](2026-12-16-listening-audit.md) and [E24–25](../research/2026-12-16-musical-judgment-and-arena.md) show why the tests need the actual music. Keep original 07 as the continuity reference, 13 for clipped lines, 16 for lead competition and 05 for a disputed color change already present in B alone. Use these as development fixtures only. The following choices and numerical ranges are proposals.

### 1. Design the handover around audible events

In `engine/src/rdj/rule3.py`, `bridge` already separates voice routing, bass timing, pickup and resolution. But the early rise tends toward 0.75 for B and 0.85 for A. Those are linear deck gains. They say very little about whether a bright synth hook steals attention from a quieter vocal. `predict` counts pre-reveal time with B gain above 0.2 and low B vocal activity as preparation. Silence, a useful rhythm and a competing instrumental hook can all qualify. `mixrender.Source` currently exposes full, vocals and instrumental. “Instrumental” can include the most salient riff in the song.

Keep the current plan compiler and deterministic renderer. Give each candidate six events in output beats, with source seconds and confidence attached. The times need not coincide.

| Event | Test against actual audio |
| --- | --- |
| First useful B backing | A pulse or texture is audible without displacing A. If the only backing is a competing lead, delay it or choose a later entrance. |
| A's last protected event | Preserve the final accented word, hook response or instrumental resolution through its decay. Exclude the next unfinished pickup. |
| B's first exposed event | Back up from the downbeat for breath, pickup or attack. Verify intelligibility at actual gain and against the echo return. |
| Low-end transfer | Give one kick/bass pattern priority at a real attack. If B has no bass yet, retain compatible A support or explicitly plan a brief break. |
| A's last audible sound | Distinguish voice off, dry deck off and tail below audibility. Ramp the supporting material independently of the protected lead. |
| B established | Check the following phrase for pulse, presence, tonal character, energy direction and a second unwanted drop. |

**Three ways to use the existing controls**

1. **A still has the hook.** Start B quietly only if it provides useful, compatible rhythm. Hold A's lead through the answer. Let the backing rise into the space it leaves. Fade the remaining A backing over a short window clear of its next line. A long preparation is optional.
2. **Both passages have strong leads.** Reduce or remove pitched overlap. Keep A clear until release, then expose B's full pickup. A short fade or a precise stop can beat eight bars of competing music. High-to-high works when the second hit answers the first and continues to carry the room.
3. **Clock or texture changes.** Let A complete a terminal hit. Try a dry release against a short declining echo of that event. Remove old low-end repeats before B's pulse asserts itself. Discard the echo if it repeats a partial word or masks B. If no clean slot exists, advance to the next A phrase or another B.

For a **hypothetical 120 BPM** case, place B's main accent at beat 0. A resolves at −1, B's pickup begins at −½. Bring in compatible B backing from −16, keep its lead out until −½, exchange low end on 0 if the kick is there and fade the remaining A support by +4. If A actually resolves at +1, the pickup now overlaps it by 1½ beats. Try a different phrase alignment. A steeper fade would erase the ending. A missing stem or unreliable grid should narrow the available moves to ones that work on the full mix.

Implement with gain breakpoints and existing routes first. Distinguish **fader shape** from **number of bars**. Compare a late shallow rise under the lead with the existing early rise. Measure the routed B-to-A level in the occupied vocal and instrument bands, transient prominence and foreground changes. Use the actual summed render to catch masking and limiter action. Calibrate on listening, since neither a fixed gain ratio nor equal power ensures perceptual balance. Do not assume independent drums exist on the current renderer bus.

### 2. Decide what A is being asked to give up and where B is going

- **A.** Extend `events.py` and `cues.exit_cue` with the next 4–8 bars of uninterrupted A plus the preceding phrase and actual play history. Combine section boundaries, recurrence of the hook, line ends and pickups, vocal activity, drum density, bass withdrawal/return, fills and changes in harmonic rhythm. Mark probable build, expected answer, active hook, completed answer and release as intervals with confidence. A downbeat is only a timing candidate. Protect a first anticipated payoff more strongly than the tail of a repeated chorus. Low lyric confidence means rely on acoustic lines and mark uncertainty.
- **B.** Extend `entry_cue` beyond the current four-bar level rise, attack, bass and repetition. Enumerate a clean approach into a hook, a ready chorus/drop and a lower-intensity continuation. Describe pre-roll, pickup, the landing and 4–8 bars after it. Score delay to a recognizable idea, groove persistence and vocal or instrumental force relative to the requested up/hold/down direction. An exposed verse can be a wonderful reset. It is costly after a build that promised a hit. Round 52 is a regression test.
- **Together.** Compare the two actual passages in `_pair_value` and `rule3.predict`. Use a local beat map, swing/subdivision, bass pattern, chord compatibility only while pitched material overlaps, timbre, vocal density, lead prominence and energy trajectory. Consider both continuing A to its next release and switching now. Log why a candidate loses at generation, shortlist, render or selection. Use uncertainty to propose another cue or abstain. Never infer that an absent lyric timestamp means silence.
- **Keep multiple useful options.** E26 found 24/38 joint reel windows somewhere in uncapped rule-3, only 6/38 after the 24-window budget and 1/38 at rank one. Preserve incumbent and neighbor coverage in `cues._shortlist`, then reserve contrasting phrase roles within the same budget. In `rule3.finalists` nearby bridges with similar launch times can be treated as alike despite different releases. Retain an explicit same-cue ending contrast before deduplication. Measure survival and human acceptability at each stage. A ranker cannot recover a discarded candidate.

### 3. Give song selection its own evidence

`planner.next_tracks` ranks by each B's best legacy plan. Its dispatcher currently lists rule-1 and rule-2. Wire an experimental retrieval and reranking path explicitly. A modification to `rule3.bridge` alone will not update that list.

1. Apply route restrictions, playhead feasibility and repeat exclusions. Retrieve diverse plausible destinations using tempo and groove, scene, mood, era, vocal character and the requested direction. Keep a little exploration among feasible, less obvious pairs. Use raw style similarity and a missingness flag as weak features. `rule2._vibe` clips a rescaled cosine, saturating much of this pool.
2. For each B, examine the same budget of distinct passage pairs. Compare the best safe handover, how many different windows would work, the uncertainty and the cost of waiting. Downrank a song whose only apparent win depends on an unreliable cue. Include “let A continue” when no arrival offers a credible improvement.
3. Measure retrieval separately from mixing. First compare candidate B songs after the same A passage with comparable loudness and a standardized presentation. Include an option to stay with A. Then compare the best feasible mixes into those songs. A popular destination can fail as a continuation. A clean handoff can make a weak destination look better. Same-pair plan comparisons alone cannot identify a song preference because song-only features cancel in a difference.

### 4. Read the reels as demonstrations of timing and exposure

For each trusted reference, align local fingerprints/onsets and repeated phrases against both source tracks. Manually verify ambiguous repeats. Mark intervals for first B backing, last complete A thought, B pickup, bass change, last A and sustained B. Estimate how much each source contributes only where the alignment is credible. Keep uncertainty for edits, crowd sounds, compression and missing stems. Do not infer exact faders from a mastered reel. Compare 37, 48 and 54 for early preparation, 52 for an immediate answer, 33 for a busy overlay. Imitate the timing function with A and B alone. No external presets, looping, wordplay or new effects in this iteration.

Treat silence, clipping, broken seams and invalid plans as safety failures. Report pulse drift, double attacks, missing bass, exposed cut syllables, harmonic clashes and masking separately with time and confidence. Unknown stays unknown. In `mixsearch.verified_score`, the measured penalty currently changes the order. Test it against a version that removes only broken renders and leaves other flags as evidence. Include the clean-but-rejected and rough-but-liked examples. Keep D3's reel checks independent of taste.

## How learning should change the choices

**Begin with a small preference model and a contextual dueling bandit for choosing informative questions.** Keep the model in shadow while the generator improves. The report's held-out decisive accuracy of 0.43 with both listeners gives no reason to let it drive playback. There are only 10 positive acceptance examples against the current minimum of 12. Crossing that minimum permits a fit, nothing more. These components already exist in `evidence.py`, `preference.py`, `duel_sampler.py` and `release.py`.

### What to borrow from rankingSongs

I inspected `origin/rankingSongs` at `8508b9b`, in particular `notes/research/2026-12-17-song-poller.md` and `web/lib/song-ranking/ranker.ts`. The branch's simulations concern a song poll. Borrow its regularized Bradley–Terry fit, display-order bias, uncertainty and randomized coverage. A crowd's song score can become a weak prior for retrieval once there are real votes from that crowd. For an unseen song shrink toward the group average. Do not turn the poll's fixed party threshold into either person's transition standard. A table of individual plan IDs would be almost entirely disconnected here. Share statistical strength through musical features.

**A specific sampling trap.** `choosePair` returns the probability of the selected path. Uniform draws and either first-song order can all give the same unordered pair. Retry after seen pairs changes the distribution, and the fallback can report zero. With two unseen songs there is exactly one unordered pair, so its probability must be 1 even when sampled through the 15% lane. Sum over paths and condition on the actual eligible set before using inverse weights. Preserve the engine's existing `duel_sampler.mixture` over enumerated legal arm pairs. That probability is conditional on the context and available options. It cannot correct missing song exposure.

### What a vote teaches

| Observation | Use |
| --- | --- |
| Left or right better | One relative preference. Absolute willingness to play either remains unknown unless independently marked. |
| Both bad | Two negative acceptance observations in the same cluster. No forced ranking and no automatic permanent ban on the pair. |
| Both good | Two positive observations in the same cluster. Preserve the existing half-preference convention for the current model. Test omitting that relative row if “both usable” does not mean equally preferred. |
| Indistinguishable or skipped | Record separately from quality. Skip gives no taste label. A true tie can have half relative weight on each side. |
| After-reveal note, incomplete room review, correction or AI opinion | Diagnostic context. Preserve original blind records and correction provenance. Do not silently rewrite votes or convert text into rewards. |

Keep free voting. Record whether the listener reached the **changed event**, its lead-in and the following phrase on each side. A partial listen can tell us about an intrusive entrance but little about the final fade. Compare current eligibility with an exposure-qualified subset. Keep first play, side and listener identities distinct from report labels. Ask one short optional follow-up before reveal, “Which would you actually play?” with either, both, neither or unsure. Optional reasons should distinguish wrong next song, unfinished A, weak B, competing leads and broken pulse. On a small development subset include “keep A for one more phrase” to measure opportunity cost directly.

Use the existing regularized logistic difference model. Begin with a handful of interpretable features for interrupted payoff, exposed pickup, conflicting foreground, sustained landing, low-end continuity and local groove. Add a feature only if it improves held-out performance. Model the two questions separately.

```text
P(left preferred) = sigmoid(w · (x_left − x_right) + side + first_play)
P(keep version v for listener l) = sigmoid(u · x_v − threshold_l)
```

Shrink listener thresholds toward a common value. Start with shared feature weights. Two directional comparisons by Yin cannot support a personalized taste model. Report each person's keep and rejection rates, their disagreements and the fraction both would keep. Use a conservative lower estimate of the less satisfied listener's acceptance to shortlist candidates once calibrated. Preserve both people's veto. A relative preference only breaks ties among acceptable options. Where support is weak, retain the incumbent or wait for the next phrase.

**Adaptive loop.** Freeze a batch, collect blind votes, refit, evaluate on fresh groups, version the model, then sample the next batch. Start uniformly without a reliable model. The current 50% strong / 30% model disagreement / 20% uniform mixture is a reasonable experiment among safe choices. Within the disagreement lane test near-even predictions with uncertain *feature differences* to avoid spending votes on practically identical renders. Log context, stratum, full candidate set, exclusions, action probabilities, orientation, audio and analysis hashes, model version, plays and outcomes. Retain uniform support and track effective sample size. Do not use unlogged selection probabilities for historical off-policy claims.

Split by connected song families, versions, repeated plans and related reel material. Keep both listeners' judgments of a pair together. Compare held-out log loss, calibration, decisive accuracy and falsely accepted bad versions against constant, rule score and diagnostics baselines. Report group counts and uncertainty. If the evidence fails, keep uniform discovery. Only after a frozen policy improves on new music should the bandit influence which mixes are proposed. Multi-step reinforcement learning for an entire set needs histories, successive choices and delayed outcomes such as retention, skips and later recovery. These clips do not provide them.

## The next experiment and the release decision

**Build ENG-057 first.** No fourth batch of unchanged outputs. No use of sealed music for debugging. The following is a proposed development design, separate from confirmation.

1. Reproduce the old actions and PCM where inputs match. Use 33/65, 46, 52, 58 and 64 as development checks. Add compiler and renderer tests for a pickup before zero, a final A word extending through zero, a late bass attack, bleed into the next line, no stems, missing lyric confidence and unavailable pre-roll. Reject broken audio. Verify the new and old controls really differ at the targeted event.
2. On development material, cross **early vs late B backing** with **A stop vs short fade**. Hold source anchors, B pickup, preparation span, bass transfer, source routing, render method and gain matching fixed as far as the contrast allows. Compare adjacent cells changing one control. Mark infeasible cells explicitly. Test echo separately only on suitable terminal events. If A is interrupted in all cells, move the cue. If every B landing fails, change the destination.
3. For the first new blind pass, propose **24 fresh development pairs** across vocal pickups, instrumental hooks, post-chorus releases and strong-to-strong changes, six each. One old rule-3 vs revised handover per pair, same cues and songs. Both listeners hear the same contrasts in independently randomized order. Use equal context long enough to hear the complete outgoing idea, the change and a full B phrase. Verify exposure, matched loudness, independent identities and audio differences. Preserve the no-repeat preference. Include all infeasible plans in a coverage report.
4. Primary development outcome is each listener's paired change in willingness to play the new version, reporting new-only, old-only, both, neither and missing. Track both-bad, interrupted A and weak B separately. A preferred version can still be unusable. If either person's keep rate falls or the intended faults persist, inspect the failures before widening search. Then compare new cues with the handover held fixed, and only then compare different B songs. Twenty-four pairs diagnose problems. They cannot certify release.
5. **Keep rule-2 in production and the Arena private.** For confirmation, predeclare the actual challenger and incumbent, independent groups, panel, sample size and endpoints under Q17–19. The fixed rule-3 ablation above answers a different question. Use the sealed set once, require complete exposure from both listeners, and keep both-bad and ties at half for D13. Require win share above half with both proposed 95% lower bounds above half, no loss on Q10 hit@10, exit, entry or joint, and no broken audio. The current report stays on hold. For Q20 I would also require both people to approve and predeclare a ceiling on unusable mixes for **each** listener. One in five both-bad is a provisional additional warning level. It cannot bound how often the challenger alone is bad. Invite only approved private listeners after those checks.

**What would change the recommendation?** If controlled envelope changes make no difference but later exits and better landings rescue the same pairs, shift effort to window coverage. If both versions work technically and listeners consistently prefer continuing A or another B, prioritize destination ranking. If the model cannot beat straightforward baselines on unfamiliar songs, improve the candidate set and the questions before adding model complexity.

### Evidence trail

[Experiments E23–33](../../Experiments.md) · [Standing decisions and open questions](../../Decisions.md) · [local learning plan](../research/2026-12-16-engine-and-local-listening-plan.md) · [rule-3 evaluation](../experiments/2026-12-16-rule3-and-listening-room.md). Counts use exported rule, steps, source anchors, plan ID, coverage, played intervals and outcome in report orientation. Decoded stereo checks use the common frame range before the stated transfer and a single gain, without time warping. None of these comparisons is a prospective test of the proposed engine.
