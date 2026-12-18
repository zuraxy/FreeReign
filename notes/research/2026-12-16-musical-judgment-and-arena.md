# Where the mix loses the phrase

**FreeReign / Route DJ** • Research and architecture proposal • 16 December 2026

A listener can follow the beat perfectly and still lose the sentence. FreeReign needs to represent what the outgoing record has set up, what the incoming record must deliver, and when each can be heard.

> **First investment** Give the planner more than one plausible musical moment. Check the entire rendered handover. Then let listeners choose between credible alternatives on the same songs.

## Listening amendment • 16 December 2026 • RES-006 / E25

**Keep the original 07 as the bar for smoothness.** A good transition lets me hear why the second song belongs before it takes over. In 07 I can follow the buildup, the first burst of synth and the change of groove as a single movement. In 13 the voice changes before either singer gets a complete gesture. This is the most useful distinction for the next build. **Give the ear time to learn the next rhythm while letting one singer finish.** Long musical preparation can coexist with a very short transfer of the lead.

[Implementation plan for Claude Opus 5.5](2026-12-16-engine-and-local-listening-plan.md) • [Original listening audit](../audits/2026-12-16-listening-audit.md) • [Private comparisons](../../../Listening-20261216/)

**Which listening happened when?** The PDF reports E24. I ran signal and metadata checks then, following the repository instruction to use scripts for audio. The ear judgments in that edition came from E23. For this amendment you specifically requested another listen. I listened through all seven named 15 December WSL originals, then checked selected isolated decks, native passages, the alternate 13 and the E23 changes for 07 and 16. I knew your comments first. These are unblinded AI listening impressions on 16 kHz mono review copies. I cannot judge the stereo image from them. I independently rerendered all seven from their saved plan identities and verified exact equality after 44.1 kHz stereo PCM16 conversion. The isolated renders are diagnostic comparisons. Muting a deck can change the limiter.

Use the judgments below where they revise the earlier report. All times below are seconds in the original full preview unless marked **source**. My ratings describe what I would keep today. They are separate from your feedback, both people's release decision and any future blind votes.

### Seven listening decisions

| File and songs | Your judgment | My fresh rating and what I hear |
| --- | --- | --- |
| **07 blend** • Heroes → Levels | Smooth. Minimum quality to beat. | **Keep as reference.** The held voice and rising drums give the synth a runway. At 30.71 the tune opens up while the bottom stays light. The kick at 45.95 feels like a second arrival. I don't lose the pulse between them. |
| **16 filter_fade** • Chosen → Baby By Me | Good except for two singers crowding each other. | **Keep pair, redo lead transfer.** Around 22–31 I have to choose which words to follow. I can follow B much more easily in the instrumental substitution. The refrain repeats for a long time over a thin beat before the weight comes back near 35.84. |
| **13 drop_mix** • Secrets → No Promises | Poor, typical of the fast cuts. Let the beats overlap first. | **Reject this edit.** At 17.73 a held male syllable gives way to the middle of an emphatic female one. The sweep announces a cut but gives me little sense of B's pulse. I'd try the same payoff with B's pickup, then add preparation. |
| **02 blend** • When Did You Get Hot? → Too Many Nights | Good, with a very conspicuous late change. | **Keep idea, retime reveal.** I hear the darker backing creep under a busy vocal, then a short pocket of space and a very exposed sub entrance around 37.25. That is my strongest candidate for the moment you mean. I hear a much smaller change at the later file join. |
| **03 cut** • NASA → E.T. | Okay. Wrong pair and entry, but B's highlight is recognizable. | **Keep the B passage for another pairing.** A seems to finish and breathe. At 15.80 the new voice is suddenly close and sharply articulated. Listening back from before B's cue makes the missing lead-in clear. A shared theme doesn't make these grooves feel alike. |
| **04 echo_out** • Don't Stop Me Now → Sk8er Boi | Some smoothness and a promising idea. Far short on execution. Try 2–8 bars. The style shift is unwelcome. | **Keep as a deliberate contrast test only.** Guitar carries the join around 16.16. The drum sound, weight and feel change much more abruptly. The singer's entrance a few seconds later makes the distance between the productions especially clear. |
| **05 blend** • We Still Don't Trust You → Passionfruit | Good idea. The backing seems in tune under A and odd under B. | **Keep the first half, investigate the landing.** I hear the syncopated pitched figure behind the high sustained lead around 22–30. It stands out differently as the bed thins and Drake takes over near 33. I hear the change in fit. I can't confidently call it a tuning error. |

### What the extra listening changes

**05 • That repeating sound is already in B.** I can follow the plucked, rounded figure on the Passionfruit deck alone before the new voice, including the point where A is still very audible in the blend. Native B around source 76.10 also has the change of texture and vocal entrance. From 0.2 s after A stops, the B-only render matches the saved preview exactly through the end. A lingering A loop cannot explain that stretch. B has been playing slightly slower with pitch-preserving processing, starts returning to normal speed at the handoff, and its initial +2.94 dB match is being unwound. Compare native B, processed B and the mix at equal perceived level, then vary the exposed chord cycle while preserving the lead attack. Mark where the discomfort begins. If it begins in native B too, try another part or partner. If only in processed B, inspect stretch and gain separately. If confined to the blend, test the two pitched layers together. Downgrade the earlier “clean control” interpretation to a **useful start with a disputed landing**. Keep R100 as a positive comparison.

**02 • Two different endings.** A fades out at 37.25, while the rendered segment hands back to the original B file at 48.31. The sub jump also happens in native Too Many Nights around source 21.84. Original stereo low-band RMS below 150 Hz rises from about −22 to −8 dBFS across the seconds starting at 36 and 37. B alone accounts for the post-exit samples from +0.2 s onward. The arrangement supplies the contrast and the planner decides how exposed it will be. Audition the same B hit with A clearing one bar earlier, then change bass preparation alone. Let the listener bookmark either time before diagnosing a splice.

**13 and 03 • The singer can start before the grid target.** In 13, A stops at source 120.26 inside an estimated 119.455–120.583 event. B starts at 26.42 inside 26.148–26.670, with the line beginning near 25.103. The isolated sources support the impression of clipping both sides. The existing four-beat high-pass sweep is entirely on A. In my listen to rule-2's top eight-bar blend (exit bar 60, entry 28, plan `9d8747a92c8cce69`), the groove carries through much better, though the rising synth crowds the outgoing singer. This alternative changes cues and technique together. The original 13 ranked 25/651 and 16 ranked 226/284 on their pairs. Both were move demonstrations. Keep them as failure tests separately from a version's best output.

In 03, the cut and echo tie for first at A bar 26 / B bar 7. Both are phrase candidates. Tempo, groove and vibe score almost perfectly, the line warning fires, and the B drop flag is false. The search is deterministic and favored a plausible region. There is no evidence that it recognized Katy Perry's highlight as a listener would. Preserve the passage, bring in the preceding pickup, and ask separately whether to play these records together. Test whether a recurrence or hook detector improves held-out passage choices over the phrase-only baseline.

**07 and 16 • A measured dip needs a musical interpretation.** In the later-swap 07 I hear a fuller first hit, then a retreat. I would keep the original as the standard until blind listeners prefer a change over the full arc. A 6.26 dB recovery in one bar cannot make that decision. In 16 the selected lead is clearer in the E23 variant, but it is also 1.26 LU quieter. Match level, vary only the voice first, then separately test an earlier low-end transfer. Those are different listening questions.

### Practical answers for the engine

**What is stem routing?** The library can hold a song's separated voice and accompaniment. The current renderer loads a stereo record per deck. In E23 a script substituted A's instrumental at a breath in 16. The planner still cannot issue that instruction. Give it a timed choice of full song or verified accompaniment on either deck. For 16 keep A intact through its last word, crossfade to the aligned instrumental over the tested 80 ms near 20.05, and let B own the words. Test against simply delaying B and against a naturally open section. If a stem bleeds, shifts timing, hollows the drums or is unavailable, use the cleanest full-record alternative. Two stems cannot independently turn down a kick. Reserve separate vocal mixing for cases where it earns its processing cost.

**Does beat matching happen gradually?** Sometimes. In a qualifying rule-2 blend A stays at its original tempo. B starts matched, holds that speed during the overlap, then eases back over eight **B input beats**. In 02 that is 88 → 88.99 BPM at launch, held for 32 beats, then back to 88. In 05 it is 112 → 110 → 112. In 07 and 16 the tempos match already. Tiny ratio differences within 0.002 skip stretching. The 03, 04 and 13 edits change sources without this ramp. Fading volume, changing tempo and aligning attacks are three independent jobs.

**Why can a beat double or go missing?** Put the expected beat at zero. If A's last loud kick is 60 ms early and B's first is 60 ms late, the ear can hear two attacks 120 ms apart at a nominal 500 ms pulse. If both attacks get ducked, the salient interval could instead stretch to 1,000 ms. These are illustrations. In 13 the tracked intervals around the cut are roughly 0.96–1.04 times the expected period despite its poor sound. Compare the actual kick, snare, bass and vocal attacks in each deck and the final sum, including the tail and return to native B. Check for a flam, a weak downbeat, a deliberate rest and a severed syllable separately. Give listeners a timestamp button to distinguish them.

**How good is the Camelot wheel here?** Accuracy is unmeasured. The key analyzer compares whole-track pitch-class energy with major and minor templates, preferring the instrumental when available. The margin between the top two correlations measures how clearly one template won. It is not a probability of being correct. The planner counts circular wheel steps plus a mode change. A blend fault needs distance at least three and minimum margin at least 0.05. Explanations can say “clash” even with weak evidence.

| Preview | A → B | Smaller margin | Practical lesson |
| --- | --- | ---: | --- |
| 02 | 8B → 6A | 0.0221 | Inspect the sub entry first. |
| 03 | 2B → 3B | 0.0059 | Neighbors still cut into a line. |
| 04 | 7B → 7B | 0.0181 | Same tag leaves a style change. |
| 05 | 5A → 3B | 0.0193 | Listen to the exposed notes under each voice. |
| 07 | 8A → 12B | 0.0026 | A distant tag on the smoothest example. |
| 13 | 7B → 6B | 0.0694 | Strongest minimum margin here, poor phrasing. |
| 16 | 10A → 4B | 0.0231 | Clear the voices before changing pitch. |

Six of seven pairs fall below the margin threshold. For an accuracy claim, check annotated local keys and ambiguous sections first. For usefulness, test whether listeners prefer the selections when local chord phase, bass notes and actual pitched overlap supplement the wheel. Keep uncertainty visible. Avoid automatic transposition on a weak tag.

**How long, and which technique?** Default to offering several preparations at 2, 4, 8 and, where stable, 16 bars plus a short control. Keep the lead handoff independently timed. A useful sequence might introduce B's rhythm, exchange the lows on a real bass arrival and echo the end of A into a gap. Drop the echo if it covers B's first word. In 04 the existing echo begins two **beats** early and tails six beats after the cut. A dry overlap currently fails both the 3% tempo guard (155.13 → 149.97) and A's regularity check. Try 2/4/8-bar setups entirely on A with a timed tail first. Longer simultaneous drums need independently verified local alignment.

**Which songs?** Handpick the ordered pairs and planned surprises for this round. Record the shared anchor and when the listener should hear it. In 04 the same broad Rock tag and 0.74 vibe still mask a style jump. In 03 both are tagged Pop with vibe 1.00. In 02 a Pop → Hip Hop pair at 0.62 still shows promise. A “same feel” request should favor the local groove, drum texture and vocal delivery. Save a marked change for an explicit contrast. Ask “Would you put these songs together?” separately. Holding the two songs fixed teaches which moment works, with no direct evidence about which other song would win.

**How this changes the feedback loop.** First master both singers' attacks and decide whose drop it is. Hold song choice and surprise setup fixed by hand. Then use three blind versions per selected pair and separate same-engine comparisons that change one decision. Each clip has independent **✗ bad**, **✓ good**, **♡ best of three** toggles. Keep all combinations, including multiple hearts and a favorite the listener would still reject. Save the original marks for analysis. A three-way review never silently becomes a D13 duel. See [WEB-12 in the backlog](../../Backlog.md) and the implementation plan above.

---

## Original research record • RES-005 / E24

The following is the earlier analysis behind the PDF. Its listening attribution, proposed priorities and control choices describe that pass. The E25 amendment above records the subsequent listen and current direction.

### Three decisions the evidence supports

**Keep rule-2 frozen as a comparison.** It can produce convincing combinations such as 05 and R100. Its top-scoring example 07 also removes bass at the first payoff. A global penalty on blends would sacrifice the controls. Test the timing of the handover directly.

**Make the unit of learning a complete, playable plan.** The current menu misses both improved downbeats in 10. Across 38 usable reel transitions, one top plan meets both lyric-derived windows within one bar. Eighteen have such a plan somewhere in the menu. Finding alternatives and choosing among them each need a test.

**Repair the evidence pipeline before collecting votes.** The current crop would end before A stops in 07. The builder compares moves within one planner, while the release test needs two planners. An in-memory example with one win passes the current statistical test. These issues can mislead a well-trained model.

### What this review establishes

I read the full 29-section handbook, including its 177 cards, 12 recipes, exercises and source register. The root and repository copies match byte for byte. I checked the audit, engine, web timing code, experiment records and local data. E24 below is a new read-only analysis. E23 supplies the listening judgments. Under the repository audio rule, I used scripts for the recordings and made no fresh by-ear ratings.

The recommendations await owner review. The closed-beta decision stays with the owner and collaborator. No model was trained, no votes were submitted, and no engine or web behavior changed.

## The evidence behind the diagnosis

The 16 previews answer a narrower question than the full party library. Their selection determines what we can infer from them.

### From the first baseline to the listening set

| Evidence | Observed result | What it can establish |
| --- | --- | --- |
| E14–15 | 1,111 party tracks. 217 have meter consistency below 0.8 in E14. | Exact fitted tempo improved. Local meter and phrase accuracy remain uncertain. |
| E19 | A collaborator reviewed 14 rule-1 files, including four segment-only exports. Twelve entered at B’s first bar. | Real complaints about sparse entries, vocal cuts and pairing. The incomplete previews complicate the comparison. |
| E22 | Critic v3 means were 0.869 and 0.894 for rule-1 and rule-2. Each rendered 39 of 40 sampled starts. | On the same starts, 20 passed both, nine passed only rule-2, seven only rule-1 and three failed both. Net gain of two clean starts. |
| E22–23 | Twelve of 17 attempted picks passed the critic. Four additional examples demonstrate other moves. | The 16 retained clips are selected survivors. No library-wide human approval rate follows. |
| E24 | Replanning recovered all 16 saved plan IDs within their pairs. All 16 have groove 1.0 and critic 1.0. | Neither number separates the good and bad examples in this set. The planner does flag some of them. |

**Scope of comparison.** In E22 the planners may choose different B tracks. A clean-score change combines selection and mixing. In the five reel comparisons B is supplied. They test what the engine does after the destination has been chosen. They cannot measure whether it would have found that song.

### Five distinct failure locations

**Source evidence** can miss a downbeat or misplace a word. **Candidate generation** can omit the right launch. **Ranking** can bury it. **Execution** can realize an unhelpful transfer exactly as written. **Evaluation** can omit the defect or reward a proxy. Record the first stage where a plausible plan disappears, then check for downstream faults as well.

E24 uses the Windows checkout at 68730ed and local WSL data. The newer implementation sections and code resolve stale summaries in ProjectState. The renderer, style features, reel metric and optional API playback exist. Arena voting UI, a trained preference model and an adaptive sampler remain future work.

## 10  /  Give both singers their attack

**After Hours → Just the Way You Are** • Plain cut • 109 BPM on both sides • E23 comparison at 6.55 and 21.55 seconds

The first edit interrupts the outgoing thought and introduces the next singer inside a held vowel. On the second pass the incoming singer has time to lead into the chorus. The dark-to-bright production change remains available for a separate taste judgment.

| Source | Estimated word interval | Current cue | Earlier downbeat |
| --- | --- | --- | --- |
| Outgoing A | 167.158–167.624 s | 167.44 s, bar 109 | 165.24 s, bar 108 |
| Incoming B | 52.872–53.899 s | 53.18 s, bar 24 | 50.98 s, bar 23 |

### Why a better weight cannot fix this case

In planner.py, _points admits stored phrase and section bars. The underlying downbeat lists contain 108 and 23. Neither appears in the corresponding menu. Rule-2 proposes 814 plans, with line_chopped on 190 of its 198 plain cuts. Its first-ranked plan still carries that flag. The two earlier cues fall outside the estimated word interiors. This is a concrete search omission, even if a listener ultimately prefers a different pairing.

The timing evidence is approximate. The archived word alignment scores at the old cut are 0.630 and 0.538. They are model outputs, with no demonstrated probability calibration. In 03 the audit identifies a lost pickup even though neither cue is strictly inside a timed word. In 06 the B cue is just 8 ms inside a word estimate and the audit describes a clear attack. A word-intersection veto alone would mislead.

### What to change and how to isolate it

Keep the structural arrival fixed in musical time. Search the preceding and following downbeats, then test earlier breaths, consonants, releases and sustained tails. Carry an interval for uncertain attacks. Check the vocal stem against the mix and the intended envelope. Do not shift the accented syllable onto a different beat to rescue its pickup.

> **Listening test** Compare the original with the joint one-bar shift first. Then vary A alone and B alone, keeping the move and level policy fixed. Ask about outgoing completion and incoming intelligibility separately. The existing two-pass file changes both cues and cannot identify their individual effects.

Handbook F03, F08–10, C01, C07, C12 and recipe R02. Code anchors are planner.py 150–172, rule2.py 263–337 and rhythm.py phrase_offset.

## 07  /  Decide whose drop it is

**Heroes → Levels** • 16-bar blend • 126 BPM • Planner 0.9094 • Critic 1.0

A rising snare sets up a release. The synth arrives at preview 30.71 s. The template simultaneously removes A’s low band and opens B’s, although the incoming kick only takes over at 45.95 s. The tracked deck offsets are 0 ms median and 20 ms at p90. Beat alignment and the musical payoff tell different stories.

### Bass through the first payoff

| Preview time | Original | Later EQ swap | Change |
| --- | --- | --- | --- |
| 30.71–32.62 s | −21.10 | −14.84 | +6.26 dB |
| 32.62–34.52 s | −19.30 | −14.00 | +5.30 dB |
| 38.33–40.24 s | −17.84 | −19.19 | −1.35 dB |
| 44.05–45.95 s | −29.07 | −29.07 | 0.00 dB |
| 45.95–47.86 s | −10.79 | −10.79 | 0.00 dB |

Stereo low-band dBFS, E24. The two passes measure −7.89 and −7.90 LUFS integrated. The large local difference nearly disappears in a whole-excerpt loudness comparison.

### Two defensible musical intentions

**Preserve A’s drop.** Retain its foundation through the first impact. Bring B’s upper material in quietly, then hand over when its own kick can carry the floor. Try a shorter overlap or a new B launch if A cannot support the intervening bars.

**Replace A’s drop.** Find B’s first full groove, confirm its preparatory gap and count backward to its launch. Remove competing A material at that impact. Test the next two bars and the last bar before native B. A volume rise alone cannot prove a drop.

The later swap moves both EQ ramps from −32 to −16 beats relative to A’s stop. It restores the first bar, weakens another and leaves the final dip. Keep all three windows in the regression test. Compare with 05 and R100 before changing the default.

Handbook F09, B04–06, C04–06, P03–04 and recipes R01/R04. Code anchors are rule2.py _common, _overlap and primitives, and critic.py critique.

## 16  /  Separate lead clarity from bass

**Chosen → Baby By Me** • Filter fade • Demonstration ranked 226 of 284 • First choice for this pair was 01

The planner already identifies vocal overlap in eight of eight bars, assigns zero to its vocal component and applies a clash penalty. The preview is present because the export specifically requested a filter-fade example. Treating it as a top-ranked failure would train the wrong correction.

### What the two passes isolate

E23 reports clearer words when A switches to its instrumental over 80 ms at preview 20.05 s. That removes a competing line while B’s refrain continues. It also changes the mix level. The second pass is 1.26 LU quieter integrated. Compare again after matching perceived level before treating the result as a preference label.

| E24 measurement | Original | Instrumental variant |
| --- | --- | --- |
| Full excerpt, LUFS | −9.74 | −11.00 |
| 4–14 s in each half, broadband RMS | −13.21 dBFS | −16.26 dBFS |
| Same interval below 150 Hz | −24.75 dBFS | −26.33 dBFS |
| Final four overlap bars, low band | −30.37 / −30.19 / −30.15 / −30.81 | −30.16 / −29.99 / −30.05 / −30.81 |
| First bar after dry A stops | −13.38 dBFS | −13.38 dBFS |

### How this passes the critic

The outgoing high-pass sweep strips A’s lows. B’s low EQ stays down until a quarter beat before A stops. Critic v3 compares low-band medians on opposite sides of that stop. Its signed drop is −17.9 dB, a rise. The prolonged weakness occurred earlier. Filtering bass also leaves lead consonants in the midrange.

**Proposed factorial comparison.** Cross master versus instrumental A with current versus event-timed B lows. Keep sources, cue, clock and fade length fixed. Measure residual voice, exposure below the intended low-band envelope and restoration artifacts. Compare each factor within the other, then check interaction. Include a shorter full-mix cut as a practical alternative.

> **Guardrail** Two stems support vocal subtraction in principle. They cannot cleanly separate kick from bass or melody. Check bleed, phase, doubled vocals and the seam back to the master. The experiment did not add stem routing to the engine.

Handbook B08–09, M01–03, M08, M10–11 and D03. Contrast 11, where no predicted vocal collision still leaves a new thought unfinished.

## What to keep in the regression set

The times below refer to the full previews. Single times mark A’s dry stop. Ranges run from B’s scheduled entry to that stop. These are E23 listening observations with proposed tests, including examples that should survive a change.

| Preview | E23 finding | Isolated comparison or control |
| --- | --- | --- |
| 01 • 16.89 | Chosen → Baby By Me. Chant remains clear. | Anchor for 14/15. Preserve clarity and compare tail value. |
| 02 • 15.67–37.25 | When Did You Get Hot? → Too Many Nights. Busy verse, useful pause before sub. | Shorten accompaniment only. Keep the source pause as a test against false bass alarms. |
| 03 • 15.80 | NASA → E.T. A breathes, B loses its pickup. | Include B before 22.58 source seconds. Rate each voice independently. |
| 04 • 16.16 | Don’t Stop Me Now → Sk8er Boi. Guitar attack carries speed. | Preserve as a positive riff-to-riff control even if the bass thins. |
| 05 • 15.55–33.00 | We Still Don’t Trust You → Passionfruit. Sustained lead over pluck. | Keep the local fit despite a global key warning. E23 swap −15.9 to −15.7 dBFS. |
| 06 • 15.49 | abcdefu → Good Days. Possible joke, possible lost payoff. | Compare completion with intentional substitution. Record recognition after the vote. |
| 07 • 15.48–45.95 | Heroes → Levels. First drop loses weight. | Test both intended owners and the last weak bar. |
| 08 • 16.43 | Pain → La La La. Local rate and snare change. | Verify 0.56 s intervals against 125.56 BPM tag. Compare hold and framed reset separately. |
| 09 • 15.50–31.50 | Hard Times → Take My Breath. Strong pulse, final aside recedes. | Preserve the gradual version against a faster handover. |
| 10 • 15.55 | After Hours → Just the Way You Are. Both words interrupted. | Recover 108/23, then isolate each cue change. |
| 11 • 15.63–35.84 | Style → All The Stars. New verse fades unfinished. | Leave near the earlier hook closure or let the verse finish. Check B’s own filtered vocal. |
| 12 • 16.16 | Everybody Talks → Midnight Memories. Guitar and backbeat answer. | Compare with a plain cut. Preserve B’s source pause. |
| 13 • 17.73 | Secrets → No Promises. Lost pickup, rank 25/651. | Compare about 1.3 s more B pre-roll with the current sweep. |
| 14 • 18.16 | Wash on 01’s cues, rank 3/284. | Compare guitar edge and masking at fixed cues. |
| 15 • 16.89 | Brake on 01’s cues, rank 37/284. | Compare for an explicit reset versus continuity. |
| 16 • 15.63–35.84 | Earlier A cue than 01, dual leads, thin lows. | Use the factorial test. Comparing directly with 01 confounds cue and technique. |

## Five references, five different jobs

Each comparison keeps the ordered songs fixed. The engine plays first. The reel follows a one-second gap. E24 measured all ten halves at −18.00 LUFS integrated to two decimals. Different masters, arrangements, tempi and edits remain confounds.

| Reference and start in file | What E23 hears in the source reel | What an engine candidate would need |
| --- | --- | --- |
| R052 • 24 s | California Gurls → Good Time. A short vocal call repeats with changing answers. Backing returns around source 21 s. | W04/W09, M07. Mark response slots and require a later groove return. First compare a complete answer with the current verse entry. |
| R067 • 25 s | Too Many Nights → Ransom. A pluck fits between stretched endings. Rap enters as a unit near 19 s. | T11, C12, B12. Search for the pluck before the full line. Check snare and flow across the subdivision change. Group with possible R008/R061 variants. |
| R078 • 21 s | Without You → Without You. A shared subject carries the singer change around 8–12 s. | C12, W02–03. Keep the rising note. Compare a complete incoming sentence with the current partial answer. |
| R100 • 26 s | Heroes → We Found Love. Sustained hook, new chord rhythm, then clear next lead. | B01/B08, H06. Keep the existing eight-bar blend as a positive control. A similar sequence can work without matching the reference waveform. |
| R107 • 26 s | Heroes → Just Dance. A short tag fits under a held note, then a groove supports another line before the new verse. | M08, B03, T08. Test a brief response or a reset. The 126 to 119 BPM pairing exceeds today’s blend guard. Avoid widening it just for this pair. |

### An important counterexample for the bass detector

The R052 reference falls from −23.94 to −47.26 dBFS below 150 Hz across its first two four-second windows. R100 falls from −29.31 to −59.78, then reaches −21.11 at 20–24 s. R107 moves from −49.68 at 4–8 s to −21.73 at 12–16 s. The window clock here starts at each excerpt’s beginning.

E23 describes useful anticipation in these arrangements. Train a detector to locate and describe a gap. Judge its fit against the intended pulse, remaining focus and promised return. A universal bass floor would reward some of the wrong edits.

## Where the search loses options

For each of 38 usable reel rows, I held A and B fixed and enumerated current rule-2 candidates. A hit requires **the same candidate** to put both cues within the stated distance of the two reference intervals. Separate best errors need not come from the same plan.

| Tolerance | Top 1 | Top 5 | Top 20 | Any plan | Any exit | Any entry |
| --- | --- | --- | --- | --- | --- | --- |
| 1 bar | 1 | 3 | 5 | 18 | 22 | 31 |
| 4 bars | 2 | 6 | 11 | 25 | 27 | 36 |
| 8 bars | 8 | 12 | 20 | 30 | 31 | 37 |

The one-bar result separates 20 menu misses, 17 covered rows where the first choice misses, and one joint first choice. Thirteen of the 18 covered rows lack a hit even in the first 20. A render-and-rerank stage confined to those 20 would inherit that ceiling.

### How far to expand the cue search

| Eligible source positions | Cut cue pairs | Joint within 1 bar | Joint within 8 bars |
| --- | --- | --- | --- |
| Current structural landmarks | 4,782 | 18 / 38 | 30 / 38 |
| Add neighbors one bar away | 37,570 | 23 / 38 | 32 / 38 |
| Add neighbors up to two bars away | 92,641 | 24 / 38 | 32 / 38 |
| Every downbeat within current bounds | 207,619 | 27 / 38 | 33 / 38 |

These are geometric possibilities before scoring, rendering or listening. The first expansion costs 7.86 times as many distinct cue pairs summed over rows. Expanding only around the top 1, 5 or 20 plans reaches 1, 4 or 9 rows respectively. Preserve diverse positions before pruning by score.

**The boundary itself matters.** Of 11 remaining misses with every in-bounds downbeat, nine miss on A and two on B. Ignoring both positional bounds makes all 38 geometrically reachable within one bar. Some would be poor or unusable choices. Test exceptions when a compelling event falls outside the prior and enough playable material remains.

> **Interpret carefully** The matcher locates sung anchors. A DJ can introduce backing long before the next vocal. This measures reference proximity under the project’s bar convention. It cannot identify the best audible join.

## Choosing B is a separate experiment

When every battle uses the same songs on both sides, a linear preference model cannot learn a preference for those songs. This follows directly from subtracting the feature vectors.

### What cancels in the proposed reward model

Suppose both alternatives share a style similarity of 0.86, the same global key distance and a 2% tempo gap. Their differences are zero. The vote can distinguish the pickup, an echo tail or a local clash. It supplies no direct estimate of the effect of a 0.86 style match. A tempo-gap interaction with overlap duration can still vary.

The archived reel benchmark reports one hit in the top ten, median rank 91 and a typical pool of 1,109 destinations. E24 reproduced every rank across 28 distinct starts. The current top move differed on 25 of 38 rows, while both top cue errors matched the archive throughout. E22 records that the old run preceded the effect priors. The shared rule-2 label hides that distinction. The 38 rows contain 34 ordered pairs and 47 track IDs. Repeated destinations and versions make them less independent than 38 new pairings.

### Build a shortlist that can explain its reach

**Retrieval.** Start with multiple shortlists under the route restrictions. Use whole-track style and mood for continuity, local groove and density for support, and a sparse lane for contrasting destinations with a credible reset or identifiable motif. Include explicit requests. Measure each lane’s incremental recall and runtime at fixed total budget.

**Reachability.** For each B, search several actual A and B windows with a playhead deadline. Return the strongest viable plan and a reason. If the source evidence is weak, preserve a simpler route or continue A. A globally similar B with no usable remaining exit cannot fill a compass slot.

**Later supervision.** Once Q14’s same-pair phase and the ranker are complete, compare different destinations with A, session goal and listening context fixed. Record familiarity after the vote. Estimate destination taste separately from execution quality. Log the alternatives shown when the listener steers the compass.

### Why the distinction matters in the product

The API caches next plans by A and direction. At preparation it searches again for an exit after the current position plus lead time. The selected plan can change. Record recommended, prepared and actually played IDs with time and user intent. Train only against the exposure that happened. Guard against a recommendation that can no longer be prepared.

Handbook §§4, 17, 19, 21 and 22.8. Evidence in planner.py next_tracks, api.py 111–163, Decisions D8/D11/D13, Q14 and the E21–24 records.

## What the handbook changes in the engine

The handbook describes 177 ways to reason about or perform DJ work. They share a much smaller set of audio controls. This map covers each family by card range. “Partial” means some evidence or controls exist while the musical decision still needs work.

| Cards | Current boundary | Proposed use and test |
| --- | --- | --- |
| F01–18 | Partial. Hashes, timed lyrics, fitted BPM, downbeats, novelty, levels and overrides. | Verify versions and regional timing. Protect pickups, prepare a recovery and check native B through the splice. |
| B01–12 | Partial. B01/B05/B09 approximated by 8/16-bar blend and 8-bar filter fade. Low/rest EQ. | Derive lengths from roles. B03 short blend, B08 lead transfer. Reject exposed clashes, double kicks and holes. |
| C01–14 | C01 cut executes. C04 drop proxy. C07/08 can happen incidentally. | C12 pickup before structural arrival. C09 fills and C13 attack matches. For C14 require an audible alternative payoff. |
| E01–14 | E01/E07/E08 presets. Filtered returns and residual handover partly covered. | Verify captured event and return clock. No arbitrary throws, freeze or spinback. Test 01/14/15 before adding FX. |
| L01–14 | No loop, roll or beat-jump state. | Later. Store capture span, repeat count, release destination and any shadow clock. Check seam and next word. |
| T01–12 | T01 guarded, B restoration partly covers T02. A fold affects score. | Verify local phase and feel. Use T08 as a deliberate reset. T06 needs evidence beyond a ratio. |
| H01–10 | Global Camelot and confidence only. | Weight H06 chord phase by actual pitched exposure. H09 uncertainty can favor a shorter connection. Preserve 05. |
| W01–10 | Text and timing exist, no wordplay planner. | Later. Verify stress, audible context, response and language eligibility. Test R052 and R078 against filler links. |
| N01–09 | No note performance, pitch-play or sample map. | Distinguish N03 motif resemblance from N01/N02 performed notes. Use R015 only as a contour lead. |
| M01–12 | Vocal and instrumental files exist. Renderer has no stem bus. | Compare M11 subtraction before M01/M10 reveals. M04–06 need independently usable parts. Check leakage and doubling. |
| SC01–20, J01–10 | No scratch motion, repeated cue trajectories or multi-deck score. | Defer. Separate implied motion from known audio results. Require verified gestures, clock, gains and release state. |
| P01–14 | Steering and direction exist. No learned route objective. | Start with P03/04 and P09. Track resets, recurrence, delivered hooks, duration and listener overrides. |
| D01–08 | General delay and filter operations only. | D03 subtraction and D04 return control inform role timing. Live MC and extra sources remain outside this proposal. |

## What the research changes

The most useful experiments separate cue choice, control and musical intent. The studies below suggest comparisons to run on this library. Their reported outcomes do not validate FreeReign.

### Cue selection and the rendered result

Hsu et al. [1] compare pop transitions on 12 pairs with 103 respondents in the first listening test. Replacing their cue proposals while retaining the pipeline reduced mean ratings from 5.6 to 4.8. Their system remained below a human DJ at 6.7. Checker-driven repair helped particular failures without a clear average lift. This is a recent preprint. Reproduce the **fixed renderer, different cue source** comparison before considering an LLM.

Zehren et al. [2] found meaningful disagreement between expert switch-point annotations in EDM. Score multiple admissible intervals. Kim et al. [3] recover timing relationships from dance mixes. Treat a lyric-based cut window as evidence about a vocal event. It has less authority over an instrumental launch or bass transfer.

Vande Veire and De Bie [4] show what genre-specific structure and vocal rules can achieve in drum and bass. Their listening study involved 18 fans of that style. A long blend deserves different assumptions on a dense pop verse, swung rap, a live guitar fill or a sparse breakdown.

### Which parts are worth learning

Beat This [5] reports strong event accuracy with remaining continuity weaknesses. All-In-One [6] connects meter and functional sections using demixed audio. CASM [7], a preprint, considers alternate periodicities. Use the existing beat path first, then test whether retaining alternatives actually reduces wrong accents or drift on uncertain windows.

DJtransGAN [8] demonstrates constrained EQ and fader learning. Its listeners still raised pair and cue problems. MixWeaver [9] searches stem-specific templates. Its stated smooth-blend objective and four-part representation differ from FreeReign’s hard cuts and two stems. Compare a simple event-timed transfer against any more complex optimizer.

### Why surprise needs a setup

In separate experiments, Witek et al. [10] relate syncopation to wanting to move and Cheung et al. [11] find that surprise interacts with uncertainty in chord listening. Neither supplies a DJ reward formula. Test an interrupted payoff against a complete one with and without the preceding setup. Measure whether the listener recognized the answer before rewarding novelty.

## A planner built around musical events

Use a bounded search that works backward from a desired arrival. For each destination, retain several ways to reach it. Keep the current deterministic renderer and make any vocabulary change explicit under D3–D6.

### The proposed decision sequence

**1   Read the context.** Use A’s actual playhead, available preparation time, direction, selected lens, scene, recent songs and moves. Mark an obligation such as “finish this hook” and a goal such as “hold the pulse while exposing a new lead.” A requested destination fixes B.

**2   Build an event inventory.** Store raw seconds, source hash, bar and beat, uncertainty interval, salience, evidence type and analyzer version. Represent breaths, syllable attacks and tails, sustained notes, drum starts, fills, full bass returns and possible section roles. Retain unknown values. Corroborate a section using recurrence, novelty and local changes.

**3   Choose the reveal and count backward.** If B’s target is at source time u and its pickup at v, launch the pickup (u − v) / r seconds before the target for constant playback rate r. Intersect this interval with what A can give up. Test no dry overlap, short overlap, or a longer blend when complementary roles persist. Track wet tails independently.

**4   Retain alternatives.** Start with a simple cut and the strongest existing plan. Select diverse exit, entry and move combinations before expanding adjacent downbeats near high-impact events. Within each choice test an early, coincident or late handover tied to observed low-end arrivals. Keep one simple fallback. Cap equivalent variations per moment.

**5   Verify the best distinct plans.** A proposed pilot budget is 24 windows per fixed pair and at most four renders. Compare budgets 8/24/48 against full-menu recall, render cost and p95 preparation time. Deduplicate audibly identical plans by content. If the window cap loses acceptable cues, change the shortlist before increasing render cost.

**6   Repair the failing decision.** A missing attack triggers an earlier launch. A late kick triggers a new bass handover or entry. A drifting clock shortens the overlap. A failed stem substitution returns to a clean full-mix candidate. Bound retries, then continue A or indicate unavailable if no valid path remains.

> **Risk policy for testing** Favor a verified groove and complementary roles for a hold. Accept one controlled contrast with a strong anchor. For a bold change require an audible connection or clear reset and a fallback. Decline unsupported combinations. Never rename a mistake a reset after it fails.

## One clock for playback and evaluation

The handbook’s recipe zero is the musical switch. Schema 1 uses A’s exit. In the renderer, B stretch durations consume B input beats, beginning at B’s launch. Gains and EQ are positioned with A beat duration. These coordinates must be translated explicitly.

### A worked translation for 07

| Event | Preview seconds | A-exit beats | Interpretation |
| --- | --- | --- | --- |
| Segment start | 15.00 | −65 | One beat of pre-roll. |
| Scheduled B start | 15.48 | −64 | A still carries the foreground. B gain begins at zero. |
| First payoff | 30.71 | −32 | Original low EQ exchange. Possible switch, not an observed perceptual label. |
| Later test | 38.33 | −16 | Variant EQ exchange. Neither source was re-cued. |
| Dry A stops | 45.95 | 0 | New kick and B-only continuation. |

If the first payoff is the desired switch, subtract 32 from each switch-relative beat to obtain this plan’s A-exit coordinate. For varying rates, use the mapped output sample timeline. Keep scheduled, first audible, dominant and last audible events distinct.

### A testable timing model

For local A and B pulse periods T_A and T_B, let q be A intervals per B interval. Source seconds advanced per output second are r = T_B / (q × T_A). At 140 against 70 BPM, q = 2 gives r = 1. Compare half, straight and double mappings alongside bar phase, snare, swing, local meter and phrasing. An octave fold cannot decide the feel.

With a changing rate, source position equals its initial value plus accumulated rate over output time. Map each intended beat, downbeat, pickup and restoration marker. Inspect signed deviations against rendered deck onsets. A constant offset suggests a phase correction, a slope suggests rate error, and a step suggests a missed beat or map discontinuity. Preserve intentional microtiming. Rubber Band documents variable local input/output behavior [12].

**Keep the 3% guard.** _regular checks total span within half a beat, assuming four beats per bar. Local errors can cancel. Stretch is omitted within 0.002 of unity. Even a 0.19% difference over 30 seconds can accumulate roughly 57 ms. Test these paths separately before widening anything. The >5% stretch_far penalty cannot fire under the current overlap guard.

## What a plan must remember

This is an illustrative research contract for owner review. Keep the deployed schema stable while testing which added fields improve diagnosis. Version any future change in musical meaning, rendering or analysis.

| Record | Required content and reason |
| --- | --- |
| Context | A and B identities, user direction, lens, scene, remaining A, previous moves, recording hashes, eligible set and time budget. Allows evaluation of what was possible then. |
| Evidence | Analyzer stamps including style, effective overrides, event intervals and confidence, proposed meter paths, stems present, missingness and provenance. Keep copyrighted words out of shared reports. |
| Intention | One primary job, desired switch interval, A obligation, B reveal and acceptable pulse break. Set these before rendering. |
| Action | Source maps, pitch policy, timed controls and curves, role owner by interval, dry and residual spans, target ending state and an independently viable fallback. |
| Verification | Pre/post levels, phase residuals and coverage, low-band owner and sum, lead exposure, predicted and observed events, critic version, failed checks, repairs and remaining uncertainty. |
| Artifact | Plan ID, canonical control hash, code and dependency versions, source hashes, renderer fingerprint, clip framing, gains, codec, measured output and content digest. Enables replay and duplicate checks. |

### Legal transitions between states

Prepare sources → establish B → transfer roles → release A → restore B. A cut can collapse several stages into one event. A tail can outlive the dry source. For each interval label pulse, low end, lead, harmony, texture and perceived song identity as A, B, shared, absent or uncertain. Shared leads need a musical role. A brief absence needs a planned return.

Reject an out-of-range cue, an unavailable stem, a control after its source has ended without a return bus, a late launch, an impossible tempo map or a missing native continuation. Verify the exact B sample consumed, unity gain, no unintended active effects and no copied audio at the splice. If a plan cannot meet the preparation deadline, choose a still-valid alternative.

### Why existing IDs need a companion record

Plan.plan_id includes the planner version, track IDs, points, move and primitives. It omits audio hashes, actual deck LUFS and BPM inputs, renderer build, crop and encoding. load_view uses style separately from the four light stamps. Arena’s _side does not snapshot the full feature vector. Archive the evidence as played, check cache identity before reuse and never silently re-create historical labels from changed analysis.

Code anchors are plan.py Plan, planner.py 395–450, render.py 279–400, api.py transition and arena.py _side. D10 overrides remain authoritative.

## A critic that can explain its limits

Keep the v3 measurements comparable. Add a parallel diagnostic report until each new feature is calibrated against listeners. Separate an integrity block, an audible-risk warning and an unknown result.

| Test | Existing blind spot | Additional observation and control |
| --- | --- | --- |
| Words and phrases | Two vocal-active bars imply a cut. Either side can trigger one penalty. | Estimate attack/release intervals and how much survives the gain curve. Compare 03, 06, 10, 13 and new verse 11. |
| Competing leads | Boolean vocal bars also count harmony, chant and ad-libs. | Measure simultaneous salient words after processing, relative gain and overlap duration. Contrast 16 with R107’s supporting tag. |
| Low end | Source averages and medians across dry A’s stop miss earlier holes. | Measure per-deck and summed low power and onset strength at every transfer. Record depth, longest gap and recovery. Compare 07, 16, 05, R052 and R100. |
| Clock | Nearest beat can be an upbeat or the wrong octave. Fewer than four usable offsets can leave no verdict. | Check signed residuals, slope, coverage, accent phase and local subdivision. Use clicks, swung audio, 08 and live fills. |
| Harmony | Whole-song key can be uncertain or irrelevant at the actual join. | Compare local transformed chroma, bass notes and chord-cycle phase only where pitched roles overlap. Test shifted cycles and 05. |
| DSP and restoration | A clean sample peak count cannot reveal every smear, click or late gain change. | Check source bounds, true peak, limiting, short-term levels, stereo and mono, native B position and regained tempo. |

### Measurement design

Measure the full sum and aligned deck contributions before the shared limiter. Also measure delivered output. Compare summed low-band power to the individual powers to distinguish double weight, cancellation and two sparse sources. Preserve the raw curve. Proposed windows include a short attack view, beat summaries and complete bars through the first two bars of payoff and native B.

For a lead collision, accumulate simultaneous salience over time and retain the longest uninterrupted interval. Test shared-role tags against ordinary clashes. For a deliberate gap require a predicted location, duration, remaining focus and observed return. Never allow an intent tag to waive a clipping or source error.

Validate by move and intent on known corruptions, valid exceptions and previously unseen examples. Report precision, recall, false alarms on controls, misses, unknown coverage and unconditional failure. The critic can diagnose physical delivery. Listener preference remains a separate endpoint [13–14].

## Can the listener hear the whole decision?

Arena’s 30-second framing assumes the dry exit occurs at 12 seconds. The code computes the amount of preceding A audio as max(0, 12 + start_s), then keeps the first 30 seconds. A long segment therefore pushes the exit later. The crop can lose the end of the transition.

| Preview | Dry exit in crop | Segment ends | Time left for native B |
| --- | --- | --- | --- |
| 02 | 22.25 s | 33.31 s | Missing 3.31 s of segment |
| 05 | 18.00 s | 26.83 s | 3.17 s before crop ends |
| 07 | 30.95 s | 30.95 s | Missing 0.95 s including dry exit |
| 09 | 16.50 s | 24.64 s | 5.36 s before crop ends |
| 11 | 20.84 s | 31.02 s | Missing 1.02 s of segment |
| 16 | 20.84 s | 20.84 s | 9.16 s before crop ends |

These are counterfactual crops of archived previews. All six miss the promised exit position. The final 1.5 seconds also fade out. E17’s actual twelve battles were all rule-1 echo versus cut. This finding does not invalidate those clips.

### Proposed comparison protocol

Center both sides on a declared comparable event. For each side measure the required span from setup through first incoming material, both dry and residual events, restoration and clear native B. Use the larger left and right extents for both clips. Never stretch one to fit. If 30 seconds cannot include both, route the duel to a separately labeled extended comparison or defer it.

Apply one gain per clip toward the project’s −16 LUFS target. For a pair at risk of limiting, lower the common target and remeasure decoded clips. Match duration, fades and context policy within battle. Keep raw diagnostic versions separate. Record actual first play, side, replays and unique played intervals. Require exposure through the critical event and resolution on both sides. Five seconds of playback can miss even a short cut.

**Playback parity.** timeline.ts schedules B from bFrom, but bPositionAt projects native speed backward through a stretched segment. Use the same source map in preview, player and measurement. Test pause, seek, late queue, flip and resume before, inside and after a ramp. Check the heard position separately from visual state.

Evidence in arena.py 49–133, render.py Render.info, web/lib/music-engine/api/timeline.ts and E24. The crop change requires review before mixing vote cohorts.

## Arena needs two kinds of comparison

The stored 20261215-s1 set contains 12 battles and 24 rule-1 clips. The inspected vote store returned zero votes. The engine has collection and leaderboard infrastructure. There is no trained reward model to validate yet.

### Discovery battles teach a specific contrast

Keep the ordered pair and direction fixed. Change one factor where possible. Alternate cue-only, handover-only and technique-only comparisons, then test full plans. Randomize left/right and recommended first play independently. Hide identity until voting. The current set response includes move, score and explanation, and complete_vote writes blind as true. Neither establishes that a listener actually saw a blind comparison.

| Proposed first 24 discovery battles | Quantity | Intended learning |
| --- | --- | --- |
| Alternate moments, same move | 8 | Completion, attack, pickup or intentional interruption. |
| Same moments, altered role transfer | 6 | Bass early/on/late, lead clearance and recovery. |
| Simple versus expressive move | 4 | Whether the tail, brake or blend adds value. |
| Strong alternatives with different windows | 4 | Tradeoffs among viable complete plans. |
| Hidden order reversals or duplicates | 2 | Position influence and repeat consistency. Exclude from training and release counts. |

This pilot tests the instrument. At 30 seconds per side it needs at least 24 minutes before replays or extended clips. Split it into short sittings. Sample fresh pairs across style, tempo, groove, vocal density and uncertainty. Do not force an OPM comparison with one eligible track. Keep E23’s recognizable examples for development.

### Release battles estimate a planner difference

Freeze two planner versions, a separate list of unseen pairs and a single protocol. Render one best eligible plan from each for the same context. Track unavailable, identical, failed, declined and unheard cases before calculating a win rate. If no plan is available, record lost coverage instead of quietly replacing that pair.

Today build_set draws B from five high-ranked tracks in hold and compares two moves from one planner. The planner board discards same-version matchups. A different-move comparison can also change cues. Introduce an explicit cross-version builder and a same-move comparison path before using Arena as a gate.

Record exposure and outcome separately. Keep left, right, tie and both bad. Add optional post-vote reason tags for timing, wording, lead, bass, payoff, pairing and processing. A skip or unheard comparison is missing feedback.

## Learning from sparse preferences

Start with ENG-015’s regularized pairwise logistic regression. It is inexpensive on the collaborator laptop and exposes which differences predict a choice. D13 makes blind human votes primary. The reel matcher supplies candidate priors and the critic supplies diagnostics.

### A minimal training specification

For context x and two eligible plans L and R, compute d = f(x,L) − f(x,R). Fit the log odds of a left win as w · d plus nuisance terms for side and actual first play. Minimize binary cross-entropy with an L2 penalty. Fit scaling and regularization on grouped training folds. Set the presentation terms to zero at ranking time. Swapping sides and presentation must invert the prediction.

Use a small feature set first. Include protected attack loss, unfinished lead, duration of competing leads, low-end deficit at a promised impact, longest unintended gap, alignment residual and coverage, exposed harmonic mismatch, transformation cost and move family. Add interactions such as gap × hold intent or tempo gap × overlap length only when supported. Keep missing flags. Exclude filenames, track IDs, planner names and display position from musical utility.

| Observation | Relative model | Acceptability and diagnosis |
| --- | --- | --- |
| Left or right | 1 or 0 for the left plan. | Winning does not certify either acceptable. |
| Tie | Half target for the first model. Check decisive-only sensitivity. | No evidence that both were good. |
| Both bad | Keep half credit for D13 reporting. Omit from the directional fit. | Two explicit rejection labels. Track rate by fault and family. |
| Incomplete playback | Exclude from primary fit and gate. | Record attrition. Do not impute dislike. |

**A critical limitation.** Pure pairwise differences cannot push both scores down together. An absolute acceptance model needs positive evidence too. Ask “Would you keep this in the set?” on a small randomized subset for each side after voting. Until both classes exist, report rejection counts and avoid publishing acceptance probabilities.

### How it earns more responsibility

Compare against chance, the frozen rule score difference with a fitted scale and a move-only model. Measure held-out log loss, Brier score and calibration on decisive choices, plus both-bad rate and per-listener direction. Inspect whether changing only loudness or order reverses rankings. If the model adds no reproducible gain, retain rules and gather better contrasts.

Grounding in ENG-015, D13, paired evaluation [15] and preference feedback [16]. These settings are proposed experiments.

## What reinforcement learning should do

There are three problems with different feedback horizons. Learning which clip wins is supervised preference learning. Choosing the next informative pair is a contextual dueling bandit. Learning how a sequence of decisions affects the rest of a set is a later reinforcement-learning problem.

### The first adaptive loop

**State.** Use the same-pair context, eligible plans, feature differences, uncertainty, already heard comparisons, stratum coverage and current burden. **Action.** Select two distinct verified renders from that context. **Feedback.** Observe a preference, tie, rejection or incomplete exposure. Update only in versioned batches. Fit discovery models on earlier batches and test on later, untouched groups.

For a pilot, allocate 50% to strong contenders, 30% to comparisons where plausible models disagree, and 20% to uniform sampling over eligible duels. Within each stratum normalize the three distributions separately. The actual draw probability is their weighted sum, including every way a duel could be selected. For an empty lane, redistribute its mass and log the final distribution. Shuffle display order separately.

A near 50/50 prediction can reflect two indistinguishable clips. Favor informative, audible differences where parameter uncertainty is high. Compare the adaptive sampler with stratified random sampling at equal listener minutes. Track new coverage, completed comparisons, rejection burden and improvement on a frozen set. No exploration during ordinary playback.

### Keep evaluation independent

Log the candidate set, context selection probability, pair draw probability, display randomization, filtering and policy version before the outcome. With sufficient support, test an alternative sampler offline on the same context distribution. Weight an observed duel by target probability divided by collection probability. Report the effective sample size (sum of weights squared divided by the sum of squared weights), largest weights and unsupported target mass. A new unsampled move needs fresh data. Adaptive inference remains difficult even with doubly robust estimation [17–20].

### When a longer horizon is justified

Only pursue session RL if history improves held-out predictions and multi-song listening reveals tradeoffs a pair ranker misses. Use state including recent direction, played duration, unresolved teases and move fatigue. Actions are viable suggested routes with human override. Compare short lookahead with a myopic policy before learning returns. Collect whole-passage preferences. A skip alone cannot assign blame to a cue, song or interruption [21–23].

Q8 counts training as started only when the real-data loop runs end to end. No such run occurred here.

## A release test that resists false wins

D4 and D13 require a head-to-head win rate above 50% with a 95% interval excluding 50%, plus no drop on the reel metric. The current CLI computes the Arena half separately. The following safeguards are proposals for applying that decision.

### The existing gate can pass one observation

An in-memory call to leaderboard.gate with one synthetic win returned a rate and both confidence limits of 1.00. This follows from the normal approximation’s zero estimated variance at the boundary. The test row also had heard_both false. The CLI can filter this flag, but the gate function itself does not. No vote was written.

**Board versus gate.** The Bradley–Terry board bootstraps individual rows. The gate uses the direct win fraction with ties and both bad worth half. A board rating cannot replace the direct test. Inspect the comparison graph. Disconnected plan groups cannot support an overall ranking merely because regularization makes the fit finite.

### Proposed confirmatory design

**Freeze before voting.** Specify incumbent, challenger, sample and stopping point, treatment of missing plans, event coverage, eligibility, loudness tolerance, tie policy and reel endpoints. Separate the pilot and every adaptive duel. Use first eligible votes per listener/battle and audit blinded presentation. Keep independent sessions and related versions together.

**Declare the audience.** For two named beta listeners report each result, balanced panel estimates and disagreement. For adequately many independent music groups, resample whole groups with both listeners’ observations intact. With few groups, show uncertainty and withhold promotion. To generalize to more listeners, recruit a broader panel and account for listener and music clustering. A binary Wilson interval is a useful decisive-only check. It does not solve fractional ties or correlated ratings [24–25].

**Plan for limited power.** An idealized independent binary design for a true 60% share against 50%, two-sided 5% and 80% power, needs about 194 observations by normal approximation. At one minute each that is over three hours. Simulate power using pilot tie rates, repeats and clustering before fixing the real budget. Do not repeatedly peek until a win appears.

**Lock the offline check.** Q10 specifies hit@10 and one-bar exit and entry. Keep the pool and denominator fixed. Report all three separately with joint coverage, 4/8-bar diagnostics and both-bad rate. Have the owner settle discordant metrics before evaluating. Protect coverage and diverse successful moves from proxy optimization [26].

> **Hold** if the human veto is unresolved, usable evidence is insufficient, any required metric fails, or a critical playback defect remains. Keep the prior planner available for rollback.

## What to build first and what would stop it

This order preserves the closed-beta veto. Every proposed threshold is a pilot criterion for review. Start with read-only benchmarks on the collaborator’s machine, one job at a time. Keep the mock contract, user steering, route restrictions and private local media.

| Stage | Experiment and dependency | Advance only with this evidence |
| --- | --- | --- |
| 0 • Freeze | Snapshot rule-1 and current rule-2 separately. Archive code, inputs, pool, feature schema, critic, renders and run IDs. | Reproduce 16 saved plan IDs and 38 fixed-pair results. Preserve all attempts and distinguish no plan from no fault. |
| 1 • ENG-040 | Add neighboring downbeats, then vocal events. Compare generator only, ranker only and both with identical budgets. | 108/23 available for 10. Preserve old options. Confirm joint event coverage on new pairs. Compare 03/06/13, cost and top-k survival. |
| 2 • ENG-041 | Compare explicit bass-event choices and shorter overlaps. Test vocal subtraction as an isolated later capability. | Detect 07’s first and last weak bars and 16’s prolonged gap independently. Retain 05, 09, R100 and intended breaks. |
| 3 • ENG-037/038 | Test rate, phase, meter and native splices. Fix comparison framing before collecting votes. | No omitted critical events or mismapped native positions in fixtures. Keep the 3% cap until broader material passes independent checks. |
| 4 • Closed beta | Sample fresh starts without critic preselection. Include failures in the ledger and a few strong controls. | Both people approve readiness. Resolve Q13 before distributing any clips. No implicit approval from E23 or E24. |
| 5 • ENG-026/027 and WEB-8 | Side-by-side blind same-pair battles. Add cross-version comparisons and immutable feature records. | Demonstrate identical replay, swapped sides, missing exposure, duplicate handling and rejection of the one-vote example. |
| 6 • ENG-015/028 | Run the discovery pilot, fit the linear model, compare sampling methods and reserve independent confirmation. | Improve held-out preference prediction and listener time efficiency. Ship only through the full owner-approved gate. |
| 7 • ENG-039/011/014 | Study destination labels after the ranker. Add wordplay, stem or loop vocabulary when uncovered cases justify it. | Demonstrate incremental audible value against a simpler valid baseline. Recheck an entire short route. |

**Decision requested for the next phase.** Prioritize stages 0–2 and overlap framing. Reserve the current rule-2 as the proposed incumbent, with rule-1 retained for historical comparison. Keep the model advisory until it wins. The new protocol, release statistics and any plan-schema extension remain open decisions.

## Experiments that could change the plan

A useful iteration can falsify the diagnosis. Keep a separate group of tracks and routines for that purpose. The five supplied reel comparisons, original 16 and all 38 previously tuned benchmark rows are development evidence.

### A small, testable measurement ladder

**Search.** For each goal mark acceptable A intervals, B intervals and required move capabilities together. Measure recall anywhere, in the retained budget and at rank one. Compute selection success conditional on coverage. Include total attempted requests, abstentions, critic rejections, failed renders and timeouts. If timing recall rises while listeners hear worse edits, the interval definition or intent model is inadequate.

**Execution.** Compare the same cues and gesture under different transfer times. If the intended contribution changes without improving listener clarity or payoff, abandon the proposed proxy. Check identical arms and matched loudness. Test missing evidence by removing beat observations. A missing check must surface as unknown.

**Generalization.** Form connected groups using recordings on either deck, edits, sample families and related routines. The measured 38 rows already form only 14 components by track ID, with 17 rows in one component. Further grouping can reduce this. Create new disjoint pools for release, plus separate artist, style, listener and later-session challenges. Report unsupported slices rather than splitting relatives across folds.

### Handbook recipe and exercise crosswalk

| Test family | Worked recipes and §25 exercises | Minimum adversarial example |
| --- | --- | --- |
| Meter and timing | R08/R09. Exercises 1–4, 11, 21–23 | Offset versus drift, extra bar, wrong strong beat and a ramp that ends at the right BPM but wrong phase. |
| Roles and dynamics | R01–04. Exercises 5–9, 15, 19, 24–25 | Same key with wrong chord phase. Same gap with and without a promised return. Full pickup versus clipped attack. |
| Performance and recovery | R05–07/R10–11. Exercises 10, 12–14, 20, 26 | Filler word, wrong motif rhythm, duplicate stem, loop versus roll, impossible release. Defer unsupported rendering. |
| Listening and context | R12. Exercises 16–18, 27 | Full versus clipped comparison, order reversal, repeated tricks over a passage and a stronger direct reset. |

**Open research questions.** How reliably can the engine tell a breath from a sustained lead ending? When does a role transfer feel like an answer? How much stem damage is audible in context? Which preferences transfer between these listeners? The data do not yet decide these issues.

## How to reproduce the measurements

**E24 • 16 December 2026.** Read-only CPU analysis on the collaborator laptop. Python in ~/freereign/engine/.venv under Ubuntu WSL, Windows engine/src and engine/scripts at 68730ed. No analyzer runs, audio exports, training or writes to the library. Temporary diagnostic scripts were outside the repository.

### Eight independent file checks

Decode the stereo PCM to floating point at 44.1 kHz. Split at (frames − 44,100) / 2 and verify 44,100 zero frames between halves. Measure integrated loudness with pyloudnorm on each half. Low-band level is 10 log10 of mean squared stereo samples after a fourth-order 150 Hz Butterworth low-pass using causal second-order sections, applied separately per half. Compute over the stated windows. This differs from the critic’s mono medians.

| File | Seconds per pass | LUFS first / second | Low dBFS first / second |
| --- | --- | --- | --- |
| 07 | 24 | −7.89 / −7.90 | −16.25 / −15.13 |
| 10 | 14 | −8.18 / −8.28 | −10.63 / −10.74 |
| 16 | 23 | −9.74 / −11.00 | −19.39 / −19.56 |
| R052 | 23 | −18.00 / −18.00 | −23.21 / −28.25 |
| R067 | 24 | −18.00 / −18.00 | −20.79 / −26.70 |
| R078 | 20 | −18.00 / −18.00 | −27.17 / −30.36 |
| R100 | 25 | −18.00 / −18.00 | −23.49 / −26.66 |
| R107 | 25 | −18.00 / −18.00 | −24.18 / −25.33 |

The first three originals match the archived 26–50, 9–23 and 16–39 second windows exactly after excluding 20 ms per edge. In 10, comparing 1–4 and 7–11 s in pass one with pass two 2.20 s later yields stereo sample correlations of 0.99995 and 0.99887. At zero shift these are 0.37245 and 0.40254. This checks content timing only.

### Reel and Arena reproduction

Apply reel_metric.transitions to reel-matches-20261215.json. The code tolerates gaps down to −2 s. Of 81 transitions, 39 pass trust and 38 load. Rank the 1,111-view pool once per distinct A. For each pair use rule2.candidates, project interval distances with bars_off using 240/BPM and its two-decimal rounding. Count a hit only if both errors pass on one plan. For neighbors, take unique indices within radius of admissible landmarks, clipped to existing cut bounds. Multiply A and B counts and sum over rows. No new candidate was rendered.

For the crop test use render.start_s and segment_s from the archived sidecars, then exercise arena.clip on archived segment slices with silent outer placeholders. Use timing only. For the gate probe use one in-memory left win, two different version labels and heard_both false.

## Sources / Music and listening

The numbered links lead to the original paper, abstract, author page or official technical notes. Evidence from abstracts and emerging preprints is used to motivate tests, with no claim of replication.

**[1]** [Hsu et al. • DJustify, 2026 preprint](https://arxiv.org/html/2610.33434v1) • Pop cue ablation, human comparison and repair results, §4.

**[2]** [Zehren et al. • Switch point detection, 2024](https://www.mdpi.com/2624-6120/5/4/36) • EDM annotation guidelines and expert disagreement.

**[3]** [Kim et al. • Real-world DJ mixes, 2020](https://mir-aidj.github.io/djmix-analysis/) • Authors’ mix-to-track alignment study and corpus description.

**[4]** [Vande Veire and De Bie • From raw audio to a seamless mix, 2018](https://link.springer.com/article/10.1186/s13636-018-0134-8) • Drum and bass structure, selection and evaluation.

**[5]** [Foscarin et al. • Beat This!, 2024](https://arxiv.org/abs/2407.21658) • Event tracking, continuity and difficult genres.

**[6]** [Kim and Nam • All-In-One, 2023](https://arxiv.org/abs/2307.16425) • Joint metrical and functional analysis with demixed audio.

**[7]** [He et al. • CASM, 2026 preprint](https://arxiv.org/abs/2610.09318) • Alternative tempo interpretations and local decoding.

**[8]** [Chen et al. • Automatic DJ Transitions, 2021/22](https://arxiv.org/pdf/2110.06525) • Differentiable controls and listener comments, fourth PDF page.

**[9]** [Zhou et al. • MixWeaver, ISMIR 2026](https://ismir2026program.ismir.net/poster_428.html) • Official abstract and revisions only. Stem templates and scope.

**[10]** [Witek et al. • Syncopation, Body-Movement and Pleasure, 2014](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0094446) • Groove experiment. No inference of a universal optimal rhythm.

**[11]** [Cheung et al. • Uncertainty and Surprise, 2019](https://pubmed.ncbi.nlm.nih.gov/31708393/) • Chord expectation experiment, abstract.

**[12]** [Breakfast Quay • Rubber Band integration notes](https://breakfastquay.com/rubberband/integration.html) • Variable processing ratios and timing verification.

**[13]** [ITU-R BS.1770-5, 2023](https://www.itu.int/rec/R-REC-BS.1770-5-202311-I/en) • Programme loudness and true peak. No DJ taste target.

**[14]** [The Mix Evaluation Dataset, DAFx 2017](https://www.dafx17.eca.ed.ac.uk/papers/DAFx17_paper_49.pdf) • Perceptual quality versus preference in production mixing.

## Sources / Learning and evaluation

**[15]** [Chiang et al. • Chatbot Arena, ICML 2024](https://proceedings.mlr.press/v235/chiang24b.html) • Pairwise evaluation at scale. Audio presentation needs its own controls.

**[16]** [Christiano et al. • Deep reinforcement learning from human preferences, 2017](https://arxiv.org/abs/1706.03741) • Preference supervision over trajectory segments.

**[17]** [Dudík et al. • Contextual Dueling Bandits, COLT 2015](https://proceedings.mlr.press/v40/Dudik15.html) • Relative feedback and the limits of assuming a universal winner.

**[18]** [Bıyık et al. • Asking Easy Questions, 2019](https://arxiv.org/abs/1910.04365) • Informative queries that people can distinguish.

**[19]** [Dudík et al. • Doubly Robust Policy Evaluation and Learning, 2011](https://arxiv.org/abs/1103.4601) • Logged contextual feedback and alternate policy evaluation.

**[20]** [Zhan et al. • Off-Policy Evaluation via Adaptive Weighting, 2021](https://arxiv.org/abs/2106.02029) • Variance and bias under adaptive data collection.

**[21]** [Liebman et al. • DJ-MC, 2014/15](https://arxiv.org/abs/1401.1880) • Sequence and listener preferences in playlist recommendation.

**[22]** [Novoseller et al. • Dueling Posterior Sampling, UAI 2020](https://proceedings.mlr.press/v124/novoseller20a.html) • Credit assignment from preferences over complete trajectories.

**[23]** [Hadad et al. • Confidence Intervals for Policy Evaluation, 2019](https://arxiv.org/abs/1911.02768) • Why adaptively collected averages need special treatment.

**[24]** [Brown, Cai and DasGupta • Interval Estimation for a Binomial Proportion, 2001](https://projecteuclid.org/journals/statistical-science/volume-16/issue-2/Interval-Estimation-for-a-Binomial-Proportion/10.1214/ss/1009213286.pdf) • Wald interval coverage and alternative intervals.

**[25]** [Westfall, Kenny and Judd • Statistical power and optimal design, 2014](https://pubmed.ncbi.nlm.nih.gov/25111580/) • Participants and stimuli as crossed sources of variation.

**[26]** [Gao, Schulman and Hilton • Reward Model Overoptimization, 2022](https://arxiv.org/abs/2210.10760) • Proxy overoptimization in a synthetic setting. A caution for search.

### Project evidence

[DJ technique handbook](2026-12-15-dj-technique-handbook.md) • [Listening audit](../audits/2026-12-16-listening-audit.md) • [Comparison guide](../../../Listening-20261216/README.md) • [Engine snapshot](2026-12-15-engine-state-and-directions.md) • [Arena design](2026-12-14-arena-and-scrandle.md) • [Decisions](../../Decisions.md) • [Experiments](../../Experiments.md)

Local references resolve in the Markdown edition. Source paths are relative to FreeReign. Research proposal RES-005 and read-only analysis E24. Personal audio stays local.
