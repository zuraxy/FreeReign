# DJ Technique Handbook: Musical Practice and a Foundation for Route DJ

**Research dates:** 15-16 December 2026. **Prepared by:** Codex GPT-6, in the DJ subject-matter-expert role requested for this project. **Status:** research reference; not an implementation specification, architecture approval, or listening certification.

This handbook brings the major documented traditions of DJ mixing into one practical vocabulary: choosing music, preparing it, controlling overlapping musical elements, making deliberate transitions, manipulating recordings, and judging the result. It covers both continuous club mixing and techniques whose purpose is interruption, recognition, contrast, or performance. Route DJ's party-music use case is the immediate application; the wider traditions prevent that use case from becoming a narrow collection of social-media tricks.

**How to use it:** read sections 1-5 for the musical model; use the technique cards in sections 6-18 as the reference; use sections 19-26 when turning that knowledge into planning, rendering, annotation, and evaluation. Every numbered technique has an ID that can be cited in future project work. The IDs are a handbook taxonomy, not names of implemented engine moves.

## Contents

1. [Scope and evidence](#1-scope-and-evidence)
2. [Project context and implementation boundary](#2-project-context-and-implementation-boundary)
3. [Historical traditions and what they contributed](#3-historical-traditions-and-what-they-contributed)
4. [The musical model](#4-the-musical-model)
5. [Preparation and foundational skills](#5-preparation-and-foundational-skills)
6. [Blends and EQ handovers](#6-blends-and-eq-handovers)
7. [Cuts and structural transitions](#7-cuts-and-structural-transitions)
8. [Effects and exit gestures](#8-effects-and-exit-gestures)
9. [Loops and arrangement manipulation](#9-loops-and-arrangement-manipulation)
10. [Tempo and rhythmic-feel transitions](#10-tempo-and-rhythmic-feel-transitions)
11. [Harmonic and tonal techniques](#11-harmonic-and-tonal-techniques)
12. [Wordplay and lyrical transitions](#12-wordplay-and-lyrical-transitions)
13. [Toneplay, samples, and cue performance](#13-toneplay-samples-and-cue-performance)
14. [Mashups and stem mixing](#14-mashups-and-stem-mixing)
15. [Scratching](#15-scratching)
16. [Beat juggling and multi-deck performance](#16-beat-juggling-and-multi-deck-performance)
17. [Set programming and audience response](#17-set-programming-and-audience-response)
18. [Dub and sound-system performance](#18-dub-and-sound-system-performance)
19. [Genre and event contexts](#19-genre-and-event-contexts)
20. [Worked transition recipes](#20-worked-transition-recipes)
21. [Selecting songs, overlap, and the handover](#21-selecting-songs-overlap-and-the-handover)
22. [Translating DJ judgment and beatmatching into Route DJ](#22-translating-dj-judgment-and-beatmatching-into-route-dj)
23. [Evaluation and fault diagnosis](#23-evaluation-and-fault-diagnosis)
24. [Building useful evidence from mixes and reels](#24-building-useful-evidence-from-mixes-and-reels)
25. [Practice and validation exercises](#25-practice-and-validation-exercises)
26. [Misconceptions and exceptions](#26-misconceptions-and-exceptions)
27. [Glossary](#27-glossary)
28. [Coverage, limits, and research gaps](#28-coverage-limits-and-research-gaps)
29. [Source register](#29-source-register)

## 1. Scope and evidence

### 1.1 What comprehensive means here

There is no closed, universally agreed list of every DJ technique. DJs invent combinations continuously; names vary by teacher, scene, language, equipment, and period. A cut, echo, bass exchange, and vocal sample can produce hundreds of routines without creating hundreds of independent techniques. This document therefore aims for **broad coverage of the major technique families and their operational variations**, with explicit limits, rather than claiming that every local name or possible performance has been discovered.

Included: musical preparation; beat, bar and phrase alignment; gain and EQ; blends; cuts; drops; effects; loops; tempo changes; harmonic mixing; lyric links; toneplay; mashups; stem exchanges; scratch vocabulary; beat juggling; dub performance; set programming; recovery; and the evidence needed to automate or evaluate them. Studio preparation appears when it supports DJ performance. Full record production, live band engineering, hardware purchasing, lighting, and business operations are outside this handbook.

### 1.2 Evidence types

| Label | Meaning | How to use it |
| --- | --- | --- |
| **Documented practice** | A practitioner teaches or describes it, or a manufacturer documents the relevant operation | Establishes that a practice or control exists; does not prove universal quality |
| **Historical testimony** | A participant describes their own work in an interview or lecture | Attribute the account; do not turn a contested origin story into an uncontested invention claim |
| **Research finding** | A paper reports a method, dataset, experiment or result | Keep its genre, sample, method and evaluation limits attached |
| **SME synthesis** | The handbook's organization, execution guidance, hypothetical recipes and diagnosis | A reasoned application of musical principles; not a copied tutorial or experimentally established rule |
| **Project fact** | Observed in this repository's instructions, memory files or inspected code | A snapshot of this checkout on the research date |
| **Proposal** | Suggested feature, parameter, annotation, rubric or investigation | Requires subsequent project decision and validation; not silently approved by this document |

Source links such as [S01] resolve to the register at the end. Citations near a family support its documented concepts. The technique cards and worked recipes are original SME synthesis, not reproductions of a source's routines. Example durations and control amounts are starting points for audition unless explicitly described otherwise. No numerical tolerance in a card should be mistaken for a universal threshold of hearing or dancefloor acceptance.

### 1.3 Research method and honesty about the corpus

The research used first-party DJ instruction, manufacturer manuals, interviews with practitioners, technical documentation, and original MIR papers. Search results were followed into source pages; abstracts and incomplete access are identified in the register. Promotional statements, software features, oral histories, and controlled listening studies have different evidential weight.

These research sessions **did not listen to the project's recordings or reference reels, extract a new mix corpus, conduct interviews, or run a new audio experiment**. Their knowledge of project listening results comes from repository records. "Decades of mixing" means a synthesis of documented practice across those decades, not a claim that these sessions analyzed every recording made during them. Musical examples using A, B and C are hypothetical; no song-specific compatibility is asserted without an audition.

### 1.4 The standard of a good transition

A good transition accomplishes its musical intention at an appropriate moment. Seamlessness is one intention. Surprise, a recognizable hook, a lyrical joke, a tempo reset, an emotional release, and a scratch routine are others. A deliberate silence may succeed where a continuous crossfade fails. A technically clean transition may still choose the wrong next song. Keep **execution quality**, **pair suitability**, **musical intention**, and **set-level usefulness** separate.

## 2. Project context and implementation boundary

### 2.1 What Route DJ is

Route DJ uses local recordings and a compass of reachable next-track choices. The listener steers; the engine analyzes, proposes and prepares a transition. Models output plans, and deterministic processing renders the audio. The intended experience is a continuous route through music without exposing deck operation to the listener. The current party focus includes commercial pop/EDM, hip-hop/R&B and reel-inspired transitions. These are repository facts, not assumptions based on the folder name.

The controlling sources are the root `CLAUDE.md`, `AGENTS.md`, `AboutProjectContext.md`, `Decisions.md`, `Backlog.md`, `ProjectState.md`, `Data.md`, `Experiments.md`, and the dated engine-state research note. Current implementation was cross-checked against `engine/src/rdj/plan.py`, the move declarations and relevant operations in `rule2.py` and `render.py`, and the documented critic. This was a capability inspection, not a code audit.

### 2.2 Snapshot on 15 December 2026

| Area | Present in repository evidence | Material qualification |
| --- | --- | --- |
| Track analysis | Beats/downbeats, key, loudness, per-bar levels, novelty-based structure, style embeddings; stems and timed lyrics | A computed feature is not a verified musical label |
| Party analysis | Root records report 1,111 party tracks analyzed; heavy-tier MVP is 1,428 tracks | These counts describe prior runs; not recounted here |
| Rule-2 move menu | `cut`, `drop_mix`, `echo_out`, `wash_out`, `brake`, `blend`, `filter_fade` | Broad handbook coverage does not imply these other techniques exist in code |
| Renderer primitive set | `stop`, `start`, `echo`, `filter`, `stretch`, `gain`, `eq`, `reverb`, `brake` | Low-band EQ only; not arbitrary semantic stems or full three-band exchange |
| Overlap safeguards | Rule-2 restricts blends to a small tempo gap and regular grids | The 3% limit is a present engineering guard, not a professional-DJ law |
| Phrase representation | An eight-bar phrase grid plus novelty section candidates | Regular spacing cannot establish every actual musical phrase |
| Critic | Silence, level dips/jumps, bass dropout, beat irregularity, overlap timing, clipping proxies | No taste judgment; incomplete vocal-line and semantic assessment |
| Evaluation | Reel matching/metrics, preview renders, arena infrastructure | Root records say the final rule-2 listening set awaited human judgment |
| Delivery | Engine/API and optional real web playback; arena UI pending in records | Not exercised in these research sessions |

Some summary passages in `ProjectState.md` lag its later implementation sections: “no renderer yet” and “planners beyond rule-1” remain in older wording although later sections describe the renderer and rule-2. Use the more specific dated record and inspected code for this snapshot. This handbook does not revise unrelated historical or state wording silently.

### 2.3 Constraints this research preserves

1. Human direction and explainable plans remain central.
2. The personal local library remains the audio source. This document introduces no streaming audio dependency.
3. Processing remains on the designated collaborator machine, sequentially, under the existing project agreement. This research launches no processing jobs.
4. MVP OPM/non-OPM separation and the mixed-language wordplay restriction remain project policy. They are not statements that such mixing is musically impossible.
5. Research suggestions do not change the owner-approved work order: improve convincing transitions before wordplay and arena expansion.
6. Earlier notes and decision records remain historical. New recommendations belong in new records or explicit amendments.

### 2.4 The most useful musical corrections for this project

**Evaluate windows, not just tracks.** A useful transition joins a particular passage of A to a particular passage of B, under particular transformations. Whole-song key, embedding, BPM and loudness values only shortlist possibilities.

**Model the handover, not merely an exit timestamp.** The first audible B, the transfer of drums, transfer of bass, transfer of lead vocal, musical switch point, last dry A, and final effect tail can all happen at different times.

**Judge the declared move.** A silence detector can flag a failed blend while approving a deliberately framed stop. A bass-continuity rule must distinguish an unintended hole from a planned breakdown. These are proposals for interpreting evidence, not changes implemented here.

## 3. Historical traditions and what they contributed

The table is a lineage of useful practices, not a contest for a single inventor. Traditions overlap and developed in exchange with dancers, musicians, engineers and equipment makers.

| Tradition or period | Durable contribution | Lesson for Route DJ | Evidence |
| --- | --- | --- | --- |
| Record selection and radio presentation before modern club mixing | Programming, pacing, introductions, clean endings and semantic links | Beatmatching is one option among several ways to connect music | SME contextual synthesis; modern cross-tempo teaching [S23] |
| Jamaican sound systems and dub | Versions, vocal/instrumental exchange, space, muting, live effects, selector/MC response | Negative space and audience response can be deliberate | Practitioner context [S33]; dub-specific gaps noted in section 28 |
| Late-1960s/1970s disco club practice | Sustained dancing through blends, cueing, beat alignment and long-form programming | The room's groove is the objective, not an arbitrary transition count | Grasso's testimony [S31] |
| Early hip-hop break mixing | Repeating and extending selected breaks with duplicate records | The best material may be a small section, not an entire recording | Flash's first-person explanation [S32] |
| Disco's additional decks and effects | Layering sounds beyond two complete songs | A third deck can have a separate role rather than add another full arrangement | Siano's account of a third turntable for effects [S34] |
| House, techno and related club traditions | Layering, EQ exchanges, evolving textures, tension and long blends | Musical ownership can transfer gradually across frequency bands | First-party instruction [S19] and genre discussion [S27] |
| Jungle and drum & bass | Drop alignment, quick exchanges, rolling blends and layered rhythmic arrangements | Two drops together need intentional low-end and phrase management | [S20], [S36] |
| Battle turntablism | Scratching, beat juggling, recomposition, technical and rhythmic performance | Manipulating a recording can create a new musical part | Roc Raida's testimony [S30]; demonstrated vocabulary [S28], [S29] |
| Eclectic/cosmic practice | Cross-genre selection and creative playback speed | Native tempo is not always the artistic destination | Baldelli demonstrates alternate-speed playback [S35] |
| Digital controller performance | Hot cues, beat jump, slip, rolls, pitch play, prepared routines | Reliable clocks enable new gestures but cannot select their purpose | [S07]-[S09], [S24] |
| Modern stem workflows | Independent vocal, drum, bass and melodic control | Semantic parts can exchange where full mixes collide | Manufacturer behavior [S10], [S11] |
| Computational DJ research | Structure-aware cue choice, mix-to-track alignment, controlled effects and stem coordination | Search over musically meaningful windows and assess the output | [S36]-[S42] |

Historical interviews occasionally make incompatible priority claims. This handbook attributes descriptions to speakers rather than resolving those claims without further historical evidence. The operational lessons are useful even where authorship remains disputed.

## 4. The musical model

### 4.1 Five different kinds of alignment

| Alignment | Question | Common mistake |
| --- | --- | --- |
| Tempo | Do pulses progress at compatible rates during the actual overlap? | Reading the same rounded BPM as identical timing |
| Beat phase | Do the intended pulses coincide? | Correct tempo, one kick arriving late |
| Bar position | Does beat one meet the intended beat one? | Snare landing on the wrong part of the bar |
| Phrase position | Do musical units reach their changes together? | Perfectly synchronized drums but the next verse begins halfway through the old chorus |
| Functional arrangement | Do the two passages have complementary roles? | Two competing leads, or two simultaneous empty breakdowns |

Phrasing instruction explicitly connects mixing to musical structure [S02]. The extra separation of bar, phrase and functional arrangement here is the handbook's operational model. A phrase can begin with a pickup; the first sound of a file need not be its downbeat. A loud kick is evidence of a pulse, not proof of phrase position.

### 4.2 Musical ownership

For any moment in a transition, ask which source owns each role:

- **Pulse:** the beat the listener follows.
- **Low end:** the dominant kick/sub/bass relationship.
- **Lead:** the voice, melody or riff attracting attention.
- **Harmony:** the chordal setting under that lead.
- **Texture:** percussion, pads, ambience and effects.
- **Narrative:** which song the listener thinks they are hearing and what they expect next.

The DJ can transfer these roles simultaneously in a cut, or separately in a blend. Competing ownership is not automatically wrong; an intentional counterpoint can work. Unexamined competition is the problem. A simple two-track bass swap is useful because it makes the low-end handover explicit, but it does not resolve two clashing vocals above it.

### 4.3 Musical energy is multidimensional

Loudness, pulse rate, subdivision density, bass pressure, brightness, harmonic tension, rhythmic aggression, vocal insistence, familiarity and anticipation all contribute. Increasing BPM or measured level does not necessarily make a passage feel more energetic. A recognized slow anthem can lift a party more than an unfamiliar fast track. A quiet buildup can increase anticipation while acoustic energy falls.

Research on dancers found responses associated with breakdown/build/drop structure in a particular experimental setting; it does not establish a universal crowd-response formula [S43]. For this project, store or infer separate acoustic and contextual dimensions rather than treating one scalar as their truth.

### 4.4 Time, beats and bars

For a constant quarter-note pulse at tempo `b` BPM:

`seconds_per_beat = 60 / b`

`seconds_per_bar = beats_per_bar * 60 / b`

At 120 BPM in 4/4, a beat lasts 0.5 seconds; a bar lasts 2 seconds; eight bars last 16 seconds; sixteen bars last 32 seconds. **Thirty-two beats are eight bars, not thirty-two bars.** Several DJ tutorials use “counts,” “beats,” and “phrases” loosely, so annotate units explicitly.

At variable tempo, a fixed BPM formula is insufficient. Use the observed local beat map. A one-bar count error is a musical error even if the engine schedules every sample perfectly.

### 4.5 Three transition times, then finer events

A useful minimal model is **B first audible -> musical switch -> A last audible**. Cue-point research distinguishes the beginning, dominance change and end of a transition [S38]. The midpoint of a fade need not be the musical switch; later research cautions against treating an arithmetic midpoint as that event [S39].

For more detailed recipes, add A's last lead syllable, B's pickup onset, bass handover, drum handover and effect-tail end. This richer event vocabulary is an SME proposal for annotation, not a claim that the current schema supports it.

### 4.6 Compatibility belongs to a plan, not just a pair

"A and B are compatible" is incomplete. The operational statement is: **this passage of A can reach this passage of B, through this transformation and handover, in this session context, with this confidence**. Two tracks may be poor candidates for a long harmonic blend but excellent candidates for a one-word cut. They may share genre, tempo and Camelot code yet still fail because both vocals or bass arrangements demand ownership at once. Conversely, tracks from distant genres may connect through a complete lyric, shared sample, rhythmic motif, beatless reset, prepared edit or third-track bridge.

This is why selection and execution must be coupled without being collapsed. Track-level similarity is useful for retrieval. Window-level evidence decides whether a specific transition is executable. Set-level intent decides whether the destination is worth reaching. Research on DJ-created EDM sets found timbre and ordering effects in its particular corpus, while key did not distinguish its tested orderings; that result supports a multi-feature model, not a universal claim that key never matters [S69]. Harmonic compatibility becomes more important as pitched material overlaps for longer; it can become nearly irrelevant to a dry hard cut after the old harmony has ended.

### 4.7 Confidence changes the acceptable ambition

Uncertainty is not another musical feature to average away. A low-confidence downbeat, ambiguous tempo octave, unreliable local key, unidentified vocal pickup or unknown recording version raises the execution risk of every technique that depends on it. The same pair can therefore warrant a plain cut today and a long blend after its grid, phrase and roles are verified. Boldness should increase because the system has **positive musical evidence and a recovery path**, not because its compatibility score is mediocre enough to look adventurous.

## 5. Preparation and foundational skills

These cards are foundations (**F**), not additional branded transition types. Cue preparation, gridding and reliable control are documented by manufacturers [S03], [S08], [S13], [S50].

### F01. Inspect the exact recording

**Purpose:** know which audio is actually available. Check version, intro, ending, clean/explicit edit, live/studio character, abrupt edits and lead-in dialogue. Compare metadata to the recording rather than assuming a title identifies an arrangement. **Failure:** using a cue from another version or assuming a music-video rip matches the album file. **Route DJ:** tie cues and analysis to the content hash; the project's known short edits make this essential.

### F02. Find the pulse and the musical one

Count along through a stable section, distinguish kick placement from the bar's first beat, and confirm against repeating harmonic or vocal changes. Then trace backward if the opening is ambiguous. **Failure:** setting “one” on the first transient of a syncopated riff. **Automation evidence:** multiple local onsets plus bar-level repetition; a downbeat detector's confidence alone does not settle it.

### F03. Map phrase lengths and exceptions

Mark recurring four-, eight-, sixteen- or other-length units, then record actual departures: extra turnaround bars, fills, shortened choruses and pickups. **Failure:** extrapolating an eight-bar grid over an inserted two-bar break. **Route DJ:** a periodic grid is a hypothesis; corroborate boundaries with novelty, repetition, cadence and phrase-ending vocals. Do not repair music to fit the grid unless a deliberate edit is intended.

### F04. Beatmatch by ear

Cue B privately, match its rate to A, align the desired beats, then listen long enough to distinguish a constant offset from accumulating drift. Correct the offset with a small nudge and the drift with a rate change. **Failure:** repeatedly nudging while leaving the wrong tempo unchanged. **Automation equivalent:** estimate local phase error and its slope, rather than only comparing BPM tags.

### F05. Ride the pitch on moving tempo

Follow a live drummer or drifting recording using small, anticipatory speed corrections. Keep the overlap within a region you can control. **Failure:** fighting every human microtiming difference until the groove becomes unstable. **Route DJ:** distinguish structural tempo drift from intentional swing; use local alignment or choose a shorter transition when the distinction is uncertain.

### F06. Validate the beatgrid

Check the beginning, the intended overlap and later sections. Verify pulse rate, bar count, phase and any tempo changes. Quantized operations follow the grid, so an incorrect grid can make every “correctly quantized” action wrong [S08], [S50]. **Failure:** accepting a long track because its first four kicks line up. **Fallback:** use a musically framed cut or a beatless connection when grid confidence cannot support an overlap.

### F07. Distinguish sync from musical alignment

Know whether a control matches rate only, beat phase, bar position or something else. Listen after synchronization. **Failure:** expecting sync to align two choruses or fix a snare placed on the wrong beat. **Route DJ:** make explicit which clocks and events a plan aligns; “synced” is too vague to be a sufficient explanation.

### F08. Prepare functional cues

Mark reliable mix-in/out windows, first meaningful vocal, pickup, hook, first full groove, breakdown, drop, drum-only passage and emergency exit. Cues should explain why the point matters, not merely occupy a colored pad [S03]. **Failure:** marking only file start and chorus start, then having no place to escape a collision. Keep raw source time and musical position together.

### F09. Count backward from the target

Choose where B's important event should land, then work backward through B's intro to determine its launch. If B needs eight bars before its vocal, launch eight bars before the desired vocal handover. **Failure:** starting both tracks at phrase boundaries without considering the distance to their next lead events. This is often the missing step in otherwise accurate phrase mixing.

### F10. Preserve pickups and consonants

A voice may start before the downbeat, and its intelligibility may depend on an earlier breath or consonant. Include that material in the cue or choose a different handover. **Failure:** a word arriving on time with its initial consonant missing. **Automation evidence:** syllable onset and phrase context, not just a word midpoint or the nearest bar marker.

### F11. Match perceived level

Compare the sections that actually meet, then use gain to avoid unintended jumps. Whole-track integrated loudness can mislead at sparse intros and dense choruses. Manufacturer gain/autogain behavior is a control mechanism, not a substitute for listening [S15]. **Failure:** normalizing a quiet intro to a full chorus, then clipping when the rest of B arrives. Allow for B's later density.

### F12. Maintain headroom

Set input/channel levels before combining signals; watch the summed output and effects returns. Two good individual levels can overload when layered. **Failure:** trying to repair overload only with the final master after earlier stages have clipped. **Route DJ:** inspect peaks, sustained limiting, full transition level and splice level. Use hardware-specific metering conventions; an analog mixer's “0” is not digital 0 dBFS [S47].

### F13. Understand the EQ and filter topology

An EQ attenuates a band according to its curve; an isolator may provide a deeper kill; an HPF removes lows and an LPF removes highs. Mixer curves and crossover frequencies differ [S47]. **Failure:** assuming turning the low EQ down isolates a vocal, or using an LPF when the goal is to remove bass. **Route DJ:** describe actual filters and bands rather than reproducing clock-face knob positions from unrelated hardware.

### F14. Choose pitch behavior deliberately

Decide whether tempo change should preserve musical pitch, shift it with playback speed, or apply a separate pitch transformation. Listen for transient smear and vocal timbre changes. Warping supports different combinations and material-dependent modes [S13]. **Failure:** matching keys before changing speed with keylock disabled, then evaluating the wrong keys. Reassess the transformed overlap.

### F15. Audition the complete handover

Hear enough A to establish expectation, every part of the overlap, and enough B to reveal whether its entrance resolves. **Failure:** approving a beautiful two-second cut that immediately leads into an empty eight-bar intro. **Route DJ:** previews must include overlap start, switch, processing restoration and the original-audio splice; thirty seconds may be insufficient for a long blend.

### F16. Prepare an exit and reset state

Have a fallback cue, modest tail, or continuation of A ready. After the move, verify that loops, FX, EQ, pitch settings and channel routing are in the intended state. **Failure:** the next transition inherits a killed low band or forgotten loop. **Automation equivalent:** explicit postconditions for playback position, gains, filters, active effects and B's clock.

### F17. Listen to the room and the cue separately

Use the cue to prepare and the program signal to judge what the listener actually receives. Booth or room delay can make a good alignment seem late if monitoring paths are confused. **Failure:** adding a compensating nudge for an acoustic delay that never existed in the recorded mix. **Route DJ:** evaluate digital timing independently of device/output latency; a browser animation is not an audio measurement.

### F18. Rehearse without making every transition a routine

Learn both a simple dependable handover and a more expressive option for a pair. Know the recovery path if the expressive one stops working. **Failure:** forcing a technically demanding trick into a moment that needs an unobtrusive change. **Route DJ:** preserve a viable alternative and a confidence-based abstention path; complexity should serve a detectable musical purpose.

## 6. Blends and EQ handovers

**Documented foundation:** first-party instruction covers phrase-based transitions, EQ blending and layered techno arrangements [S01], [S19], [S44]. The cards below distinguish musical choices that can share the same mixer controls. All durations are examples.

### B01. Straight phrase blend

**Use:** compatible passages with room for a gradual handover. **Execute:** match local pulse, choose complementary phrases, introduce B at restrained level, transfer low-end responsibility, and remove A before its next competing lead. **Failure:** extending the blend because it is mechanically easy while both arrangements become busy. **Detect:** phrase boundaries, future lead events and bass activity. **Route DJ:** the existing `blend` is this family's first approximation, not a guarantee that the chosen windows are suitable.

### B02. Long blend

**Use:** slowly evolving, compatible arrangements in which the changing combination is enjoyable. **Execute:** spend several phrases introducing texture, then harmony, then the new rhythmic foundation; keep listening through every incoming event. **Failure:** overlapping full songs for a long time instead of building an intentional combined arrangement. **Detect:** stable timing over the entire span, section changes, harmonic persistence and lead density. Long blends require more evidence, not merely longer fades.

### B03. Short blend

**Use:** dense pop, live drums, or passages with only a small safe window. **Execute:** prepare the target entry, overlap for a brief musical unit, transfer the principal roles decisively, then commit to B. **Failure:** a short gain fade that still leaves both lead hooks audible. **Detect:** the actual collision window and phrase resolution. This can sound more polished than a longer blend because it respects the material's limited space.

### B04. Gradual bass exchange

**Use:** both tracks have a stable low-end groove and the change should feel continuous. **Execute:** bring B's upper material in while reducing its lows, then lower A's lows as B's become dominant around a planned musical event. **Failure:** a long hollow interval, a doubled kick, or two basslines briefly fighting in the middle. **Detect:** band-limited loudness, transient structure and bass-note compatibility. The crossovers and gain curves need audition; equal knob movement does not ensure equal acoustic energy.

### B05. Immediate bass swap

**Use:** an audible phrase change or drop should transfer weight decisively. **Execute:** establish B's non-bass material, then remove A's low band while opening B's on the chosen boundary. Keep the upper arrangement under control afterward. **Failure:** changing bass at the mathematical fade midpoint rather than the musical event. **Detect:** onset and low-band energy around the swap, including a deliberate pre-drop gap. Current Route DJ swaps halfway through its template; musical event placement remains a separate judgment.

### B06. Sequential band exchange

**Use:** complementary parts can move independently. **Execute:** introduce one useful band, exchange the dominant bass, then transfer mids/highs as the arrangements permit. The sequence may differ by pair. **Failure:** treating the spectrum as three isolated instruments; a vocal, kick and synth can span multiple bands. **Detect:** band occupancy plus semantic roles where possible. Full three-band control is beyond the current low/rest EQ primitive.

### B07. Percussion or hi-hat bridge

**Use:** B's percussion can introduce a new groove without announcing its full song. **Execute:** expose a suitable high-frequency rhythmic layer, align it with A, and transfer the rest when a phrase opens. **Failure:** two incompatible swing patterns or a sudden loss of weight when A is removed. **Detect:** rhythmic subdivision, transient density and the subsequent source of bass. A high-pass filter can approximate a layer, but it will not isolate only percussion.

### B08. Lead-aware midrange handover

**Use:** A's lead should recede as B's lead becomes recognizable. **Execute:** reduce or remove A's competing melodic/vocal material before presenting B prominently; retain support only where it helps. **Failure:** both singers remain intelligible at equal priority despite a successful bass swap. **Detect:** vocal and lead timing, not only mid-band level. With two stems, semantic vocal removal is possible; melody-only removal generally is not.

### B09. High-pass fade

**Use:** A should become lighter while B takes the foundation. **Execute:** progressively remove A's lows, manage resonance and level, then complete its gain exit. **Failure:** harsh resonance, an unnaturally thin extended overlap, or the assumption that filtering removes all harmonic conflict. **Detect:** band balance and buildup of resonant energy. In the current engine, `filter_fade` belongs here; choose its time and intensity for the actual material.

### B10. Low-pass fade

**Use:** A should move into the distance or leave a darker supporting texture. **Execute:** remove its highs while B's clear transients/lead emerge, then remove A's remaining lows. **Failure:** leaving A's bass dominant under B's bass because the top sounds quiet. **Detect:** low-end ownership through the entire fade. An LPF is an aesthetic change, not an automatic low-end solution.

### B11. Breakdown or beatless blend

**Use:** two passages have little competing percussion and compatible tonal or textural content. **Execute:** let the outgoing rhythmic framework dissolve, introduce B's atmosphere/voice, and establish its new pulse intentionally. **Failure:** assuming “no kick” means “no rhythm”; arpeggios, delay repeats and syllables may expose mismatched rates. **Detect:** residual pulse and harmonic behavior. This can bridge very different BPMs without pretending both grooves are beatmatched.

### B12. Texture overlay and subtractive blend

**Use:** a pad, ambience, sparse riff or effect from A should remain under B. **Execute:** select the useful material, reduce everything else, then fade the residue only when it stops adding value. **Failure:** leaving a whole track running quietly and calling the result a texture. **Detect:** sustained pitch, stereo interaction and lead distraction. This is often an arrangement choice rather than a new move primitive.

## 7. Cuts and structural transitions

Quick fades and phrase-point switches are documented alternatives to long overlaps [S21]. Pop instruction emphasizes the relationship between the departing chorus and arriving verse [S22]. Drop terminology varies across teachers: this handbook separates **replacement**, **layering**, and **low-end exchange** by what becomes audible.

### C01. Clean hard cut

**Use:** overlap would create more conflict than continuity, or immediate contrast is intended. **Execute:** cue B's meaningful entry, finish the intended A event, and transfer on the chosen pulse or structural point. Use only a very short de-click envelope where necessary. **Failure:** cutting a word, transient, or emotional payoff unintentionally. **Detect:** source tails, pickup, boundary and level. A musically hard cut need not be a literal discontinuity between unrelated sample values.

### C02. One-bar quick mix

**Use:** a short recognizable lead-in is sufficient. **Execute:** introduce a brief B cue or drum phrase while A completes its final bar, then switch ownership on the next intended event. **Failure:** treating any four beats as a complete phrase. **Detect:** B's pickup and A's local cadence. The name describes a performance approach, not a mandatory four-quarter-note duration for every meter.

### C03. Slam or full-arrangement swap

**Use:** the new groove should arrive with no ambiguity. **Execute:** establish timing privately, then replace A's full arrangement with B's at the selected point. **Failure:** both channels stay fully open for a beat, creating a burst of bass and loudness. **Detect:** summed envelope and source overlap. Differentiate this from B05, where the upper parts may continue together after the bass swap.

### C04. Drop replacement

**Use:** A's buildup can resolve into B's drop. **Execute:** align B's drop with the moment A promises impact, remove A's competing drop, and let B deliver the release. **Failure:** replacing a known payoff repeatedly until the crowd stops trusting buildups. **Detect:** the actual drop, pre-drop pause and first full groove; a section becoming louder is only a candidate. Current `drop_mix` is a partial template, not verified semantic drop detection.

### C05. Double drop

**Use:** two drops are deliberately combined as a new arrangement. **Execute:** count backward from both drops so they land together; choose which source owns bass and which contributes useful drums, riffs or accents. **Failure:** two complete, dense drops fighting because their downbeats coincide. **Detect:** post-drop compatibility, low-end roles, phrase lengths and breakdown timing. This differs from a drop replacement. D&B research and instruction document the family, but conventions differ [S20], [S36].

### C06. Drop swap with upper-layer retention

**Use:** retain A's familiar top line while B supplies a stronger or different foundation. **Execute:** keep the selected A layer, bring in B's drop, transfer bass decisively, and retire A when its next event conflicts. **Failure:** calling a low-EQ kill a clean drum/bass stem replacement. **Detect:** spectral spill and harmony. The result may be excellent with EQ alone, but its isolation remains approximate.

### C07. Chorus-to-verse handover

**Use:** preserve A's payoff and give B's story a clear entrance. **Execute:** let A's chorus complete, launch B early enough that its first desired verse begins as A's lead resolves. **Failure:** cutting the last chorus line because a generic phrase grid says it ended. **Detect:** vocal completion and B's first line/pickup. This is a functional arrangement technique; it can use either a blend or a cut.

### C08. Hook-to-hook or chorus-to-chorus cut

**Use:** rapid recognition, party momentum or a prepared medley. **Execute:** give A's hook enough time to register, choose a complete departure, and introduce B at its meaningful hook. **Failure:** a set of disconnected fragments that never lets people sing or dance through a payoff. **Detect:** recognition context and hook completion. More recognizable passages do not automatically make the sequence more satisfying.

### C09. Fill or turnaround substitution

**Use:** A's fill can announce B's next bar, or B's fill can replace A's turnaround. **Execute:** align the fill's resolution, then commit to the receiving groove. **Failure:** a fill that is shifted by a beat or ends on a different expected accent. **Detect:** local rhythmic trajectory. The loudest transient may be the fill's last offbeat, not the next downbeat.

### C10. Negative-space cut

**Use:** a brief intentional gap increases impact or clears incompatible clocks. **Execute:** end A at a meaningful point, leave the planned amount of space, then introduce a confident B event. **Failure:** an unexplained gap caused by a late launch. **Detect:** an explicit silence intention and the following resolution. Evaluation should still flag excessive or misplaced silence; intentionality is not a blanket exemption.

### C11. Natural ending into cold opening

**Use:** song identity, live performance, singalong, lounge, radio or dramatic closure matters more than uninterrupted beats. **Execute:** let A resolve and retain its natural decay, then start B's opening in the chosen relationship to that ending. **Failure:** trimming applause or a final note that gives A its meaning, or leaving accidental dead air afterward. **Detect:** ending type, tail and B's opening. Continuous listening does not require continuous percussion.

### C12. Pickup-led cut

**Use:** B announces itself before its first full bar. **Execute:** cue the pickup early enough to preserve its rhythm and word shape; complete A's role as B's downbeat arrives. **Failure:** launching the pickup on the downbeat and shifting B's whole entry late. **Detect:** pickup duration in musical time. A future planner should represent pre-entry material separately from the structural event it prepares.

### C13. Impact or sonic-shape match

**Use:** compatible stabs, drum hits, guitar attacks or other sound shapes can connect different songs. **Execute:** align the relevant sound events and manage the new groove immediately after them. **Failure:** matching a single impact while the following rhythm collapses. **Detect:** transient shape plus post-cut arrangement. It is a timbral link, distinct from matching melody or literal words.

### C14. Deliberate interrupted payoff or fake-out

**Use:** a prepared surprise is the point of the performance. **Execute:** establish an expectation, interrupt it clearly, and offer a sufficiently strong alternative resolution. **Failure:** treating a weak entry or timing mistake as a “fake-out” after the fact. **Detect:** the setup and payoff, not just the cut. This requires contextual judgment and should not be a default fallback.

## 8. Effects and exit gestures

Effects should create a controlled consequence: repeat a final event, remove rhythmic certainty, move material into the distance, or articulate a change. An FX tail does not automatically repair a poor entry. Tutorials document effect-assisted connections [S16], [S17], [S21]; the processing controls themselves are described in technical documentation [S48]. The following recipes are independent synthesis.

### E01. Echo-out

**Use:** let a final word, hit or short phrase persist while the dry track leaves. **Execute:** select the material, engage a controlled delay, stop feeding unwanted subsequent content, and introduce B against the decaying repeats. **Failure:** echoing a whole dense mix or its kick into B, creating rhythmic clutter. **Detect:** captured content, repeat spacing, feedback, tail level and B's rhythm. Across a large tempo change, shorten or de-rhythmize the tail instead of leaving an incompatible old pulse loud.

### E02. Filtered echo-out

**Use:** preserve the departing event with less bass or brightness. **Execute:** filter the signal feeding the delay or its return according to the intended timbre, then make the dry exit. **Failure:** assuming a filtered dry channel means its already-captured repeats are also filtered. **Detect:** effect routing and tail spectrum. The order of filter, send, delay and fader is part of the recipe; these configurations can sound substantially different.

### E03. Single delay throw

**Use:** accent one chosen syllable or hit without applying an obvious effect to the whole phrase. **Execute:** open the send briefly for the target event, close it before the next event, and let the return decay into the handover. **Failure:** capturing the beginning of the next word or too much low end. **Detect:** precise event bounds and return duration. A tasteful throw may support a transition while the rest remains a plain blend.

### E04. Delay freeze or held repeat

**Use:** sustain a rhythmic fragment as a bridge. **Execute:** capture a clean fragment, hold it with the specific device's freeze behavior, manage tone/level, then release or remove it on a planned boundary. **Failure:** assuming every “freeze” behaves identically, or leaving self-repeating material with no planned exit. **Detect:** looped content and whether the frozen clock changes with tempo. A finite rendered repeat and an actual feedback freeze are different mechanisms.

### E05. Ping-pong or spatial delay accent

**Use:** create motion around a sparse vocal or texture. **Execute:** keep the dry lead clear, introduce modest alternating repeats, and test the summed/mono result. **Failure:** a stereo-only trick obscures the lead or disappears on a different playback system. **Detect:** left/right level, mono compatibility and repeat collisions. Spatial drama is optional; the musical handover should survive without it.

### E06. Reverb-out

**Use:** dissolve A into an atmospheric tail. **Execute:** feed the intended material into reverb, reduce the dry source, and place B so its lead remains clear while the space decays. **Failure:** a long low-frequency wash masks B's kick and articulation. **Detect:** decay, low-band accumulation and the relation of A's harmonic tail to B. A reverb tail can carry pitch even when its rhythm has become vague.

### E07. Echo and reverb wash-out

**Use:** a conspicuous, spacious reset between passages. **Execute:** progressively reduce A's dry definition, use a controlled repeat/space combination, and bring B into a deliberate resolution. **Failure:** stacking echo, filter and reverb until no clean next beat is perceptible. **Detect:** tail duration, residual rhythm, harmonic spill and B's arrival strength. The current `wash_out` is a specific preset in this family, not a universal rescue for arbitrary pairs.

### E08. Brake or power-down

**Use:** signal a clear ending, surprise or reset. **Execute:** slow A toward a stop over an intentional gesture, and cue B relative to that gesture's end or planned overlap. **Failure:** braking through a crucial lyric or producing an unintended gap afterward. **Detect:** speed curve, pitch descent, usable source duration and target entry. A brake changes the sound's time trajectory; it is not simply a gain fade.

### E09. Spinback

**Use:** a deliberately audible reverse-speed flourish or audience-response punctuation. **Execute:** cut or reduce unwanted material, perform the reverse gesture, then release into the intended next event or replay. **Failure:** excessive volume or a gesture that collides with B's first vocal. **Detect:** reverse trajectory, gain envelope and reset position. A prerecorded backspin sound, reversed buffer and physically spun record are related in impression but not identical in execution.

### E10. Reverse accent or reverse roll

**Use:** temporarily reverse a fragment for a fill or transition accent. **Execute:** isolate the intended material and decide whether forward playback will continue from the reversed position or return to a background clock. **Failure:** resuming from the wrong place. **Detect:** playhead semantics and source length. Slip/reverse behavior is implementation-specific; the plan must state the desired position after the effect.

### E11. Rhythmic gate or transform effect

**Use:** chop sustained audio into a rhythmic pattern. **Execute:** choose material with usable sustain, align the gate pattern to the intended pulse, and resolve it into a clean B entrance. **Failure:** destroying the only clear beat or word while the gate's rate disagrees with B. **Detect:** pattern phase, duty cycle, source intelligibility and resolution. This is an automated amplitude pattern; a hand-played transformer scratch has additional record motion.

### E12. Flanger, phaser or modulation sweep

**Use:** give a prepared passage a temporary moving texture. **Execute:** keep depth and feedback appropriate, choose the phrase over which the motion matters, and remove or resolve it before it masks the handover. **Failure:** dramatic combing that weakens drums, obscures harmony or becomes the whole point of every transition. **Detect:** summed level and timbre. It is an ornament, not evidence that two tracks fit.

### E13. Noise sweep or transition sound

**Use:** reinforce a buildup, veil a change of texture or punctuate a reset. **Execute:** shape an independent sound's spectrum and gain toward the target event, then clear it promptly. **Failure:** noise covers the incoming hook, raises the output unexpectedly, or disguises rather than resolves a broken arrangement. **Detect:** masking and level. The source is an additional layer and must be accounted for in rendering, attribution and headroom.

### E14. Effect-tail handover without overlapping dry tracks

**Use:** preserve continuity of space while avoiding simultaneous beats or leads. **Execute:** end dry A, carry only a bounded tail, and launch dry B once its entry can be heard clearly. **Failure:** evaluating it as a long beat blend or leaving an old delay rhythm too strong. **Detect:** dry-versus-wet contribution separately. This is a useful compositional distinction even when built from existing echo/reverb primitives.

### Effect timing and routing notes

For a delay measured in quarter-note beats, `delay_seconds = delay_beats * 60 / local_BPM`. A device's “1/2” display may use its own note/beat convention; record the actual unit instead of copying the label. Dotted and triplet delays are intentionally different rhythmic relationships. Feedback controls the repeated return, wet/dry controls the direct-versus-processed mixture, and a send controls how much new source enters an effect.

Define whether the tail survives a fader cut. In a send/return design it may; a channel insert followed by a gain stage can cut the tail too. The Allen & Heath guide shows that hardware routing can distinguish pre- and post-fader sends [S47]. For a renderer, serialize the intended behavior rather than assuming a brand-neutral knob sequence.

## 9. Loops and arrangement manipulation

Looping is a way to redesign available time. Ordinary loops repeat source material and delay progression through it. Slip operations can preserve a background progression while the foreground is manipulated [S07]. Manual and automatic loops are documented separately [S12]. Loop and roll are not interchangeable words.

### L01. Intro extension

**Use:** B has too little clean lead-in for the desired handover. **Execute:** repeat a stable instrumental/percussion passage until A's lead is ready to finish, then release B into its intended next section. **Failure:** looping a partial vocal, fill or unresolved chord that sounds broken on repetition. **Detect:** loop boundary continuity and release destination. A loop of an existing passage is often better than moving every B entry to file start.

### L02. Outro extension

**Use:** A is running out of useful support before B can arrive. **Execute:** capture a stable passage before the ending degrades, maintain it only as long as needed, and transfer the groove. **Failure:** looping a decaying fade or an obvious concluding fill. **Detect:** usable source span, steadiness and tonal closure. Repeating a weak outro cannot create the weight the source lacks.

### L03. Safety or escape loop

**Use:** provide reliable musical time to recover or prepare. **Execute:** enter a prepared stable loop before the danger point, keep it restrained, and select a viable exit. **Failure:** the emergency loop itself cuts a phrase or repeats a conspicuous word indefinitely. **Detect:** entry confidence and escape options. In automation this should be a designed recovery state with a bounded policy, not an endless default.

### L04. Loop tightening

**Use:** turn a phrase into increasing rhythmic tension. **Execute:** shorten a suitable loop in intentional stages, shape its level/tone, and resolve at B's important event. **Failure:** shortening into an unpleasant fragment or placing the final release a beat late. **Detect:** the resulting fragment at every size, not only the original loop. More repetitions increase density, not necessarily musical excitement.

### L05. Loop expansion

**Use:** restore musical context or reduce repetition density. **Execute:** move from a short repeated event into longer coherent units while preserving a clear clock. **Failure:** revealing unrelated words or harmony when the loop doubles. **Detect:** source content at the expanded boundaries. Expansion is not simply tightening played backward unless the source windows are designed that way.

### L06. Loop roll

**Use:** a momentary repeating effect that returns to the track's continuing background position. **Execute:** trigger the roll rhythmically, release it at an intentional point, and verify the resumed phrase. **Failure:** expecting a normal loop to skip ahead on release, or expecting a roll to resume from the captured point. **Detect:** foreground repetition and shadow-playhead position. Hardware controls must be verified; the musical requirement is the return behavior, not the button's label [S54].

### L07. Rhythmic loop cutting

**Use:** create a pattern from a loop by muting/unmuting it against a continuing beat. **Execute:** pick an identifiable but short fragment, gate it into meaningful rhythmic space, and finish with a clear release or exit. **Failure:** chopping both sources so the room loses the pulse. **Detect:** pattern and main-beat ownership. This can be performed with a fader, pad or explicit gain automation.

### L08. Teaser loop

**Use:** hint at B without committing to it yet. **Execute:** introduce a brief recognizable fragment under A, withdraw it, then let its later full entry answer the hint. **Failure:** giving away B so early that its eventual entrance feels stale, or teasing incompatible material with no payoff. **Detect:** recognition content and future plan. Teasing is a set-level promise, not just a loop state.

### L09. Loop move or phrase relocation

**Use:** keep duration constant while replacing the repeated source window with another. **Execute:** move by a musically meaningful interval and confirm the new loop has compatible content and boundary shape. **Failure:** a moved loop captures a fill or new chord that breaks the established pattern. **Detect:** source positions and transition boundaries. A loop's beat length does not specify its harmonic or semantic role.

### L10. Beat jump and structural shortening

**Use:** skip or repeat a whole musical unit while keeping the desired pulse. **Execute:** jump between compatible phrase positions, then verify that the next vocal or harmonic event still makes sense. **Failure:** a precise sixteen-beat jump that deletes half a sentence or lands in a different chord phase. **Detect:** musical equivalence of source and destination. Grid correctness is necessary but not sufficient [S24], [S49].

### L11. Cue-based rearrangement

**Use:** play a more effective order of a recording's own sections. **Execute:** choose complete sections, preserve or intentionally rewrite their transitions, and know how the new structure ends. **Failure:** cue jumps that accumulate unplanned phrase-length changes. **Detect:** structural roles, pickup dependencies and harmonic continuity. This is a live edit; it can also be prepared offline under the exact recording's identity.

### L12. Fractional-beat or odd-length loop bridge

**Use:** introduce an intentional alternative rhythmic grouping. **Execute:** select a clean fragment whose repeat period suggests the new pulse, establish that grouping, then land B at the intended phase. **Failure:** presenting accidental drift as polyrhythm. **Detect:** the exact repeat period in beats and seconds, its accents and the intended destination rate. A `3/2`-beat loop is a 1.5-beat duration, not automatically a change to a 3/2 time signature [S17].

### L13. Multi-loop layering

**Use:** combine a rhythmic bed, texture and lead as a new arrangement. **Execute:** assign each loop a role, align the necessary clocks, and vary or retire parts before repetition becomes static. **Failure:** adding loops without removing anything until the spectrum and attention are crowded. **Detect:** roles, layer count, cycle lengths and headroom. Multiple decks do not make an overloaded arrangement more intentional.

### L14. Prepared edit or transition tool

**Use:** make a repeatable arrangement change that is cumbersome or fragile live. **Execute:** construct the needed intro, shortened break, vocal-free section or tempo bridge, then validate the resulting file's structure and levels. **Failure:** applying old cues/analysis to the edited bytes. **Detect:** exact new file identity and transformation record. Practitioner guidance documents edits as preparation, while cautioning that changes should preserve the record's musical character [S49].

### Loop boundary checklist

Listen across the seam repeatedly: does the kick retain weight; does a cymbal or reverb tail cut unnaturally; do words remain intact; does the harmony return coherently; does the loop's final beat actually lead to its first; does release go where the listener expects? A short de-click fade can remove a discontinuity, but it cannot repair a missing drum hit or syntactically broken phrase.

## 10. Tempo and rhythmic-feel transitions

Cross-tempo teaching documents gradual changes, built-in tempo changes, half/double relationships and connections that abandon beatmatching [S23], [S53]. The following mathematics explains candidate relationships; the musical decision still depends on feel and context.

### T01. Small matched-tempo blend

**Use:** the passages can share a pulse with modest transformation. **Execute:** choose a common performance tempo, align the actual beats, and listen over the full overlap. **Failure:** a small percentage difference hides a bad grid, swing clash or wrong pulse interpretation. **Detect:** local transformed onset correspondence. A valid stretch amount does not excuse source-map errors. The project's present 3% restriction is a guard while those errors are investigated.

### T02. Gradual shared tempo migration

**Use:** move a set toward a new rate without a conspicuous reset. **Execute:** adjust A slowly while it plays, choose a common rate for the overlap, then let B continue toward the desired rate at a suitable point. **Failure:** audible acceleration under a famous sustained vocal, or a second rate change immediately after the mix. **Detect:** material sensitivity, source-to-output mapping and set direction. Splitting the change between tracks can reduce either track's distortion.

### T03. Breakdown tempo ramp

**Use:** a breakdown or buildup provides room for a noticeable rate change. **Execute:** choose material with a clear intended target event, change tempo over a controlled span, then make B's arrival settle the new clock. **Failure:** two changing clocks overlap without a defined relationship, or a delay keeps the old tempo loud. **Detect:** pulse-carrying elements during the ramp, not just the absence of kick drums.

### T04. Percussion-loop tempo bridge

**Use:** a rhythmically simple fragment can carry the rate change more convincingly than a full song. **Execute:** mix into the loop at A's rate, retire A, move the loop toward B's rate, then establish B. **Failure:** the loop becomes too unnatural, loses transient weight, or has no recognizable resolution. **Detect:** material-dependent stretch quality and post-bridge groove. This is a bridge with its own source and duration.

### T05. Built-in tempo-change track

**Use:** a recording already contains a convincing transition between rate regions. **Execute:** enter its first region at a compatible point and leave from the later region toward B. **Failure:** analysis stores one global BPM and the planner schedules through the internal change incorrectly. **Detect:** section-level tempo and the recording's own transition. The track's composed change may sound more natural than an externally imposed ramp.

### T06. Half-time or double-time relationship

**Use:** related pulse levels can support a change of dance feel. **Execute:** decide which level listeners follow, align its relevant accents, and reveal the new backbeat intentionally. **Failure:** calling 80 and 160 BPM equivalent in every musical respect. **Detect:** snare placement, subdivisions, phrase duration and likely perceived beat. A successful fold is a deliberate rhythmic reinterpretation; a metadata fold merely identifies a possible ratio.

### T07. Ratio-based or metric-modulation bridge

**Use:** an old subdivision can become a new beat. **Execute:** state the chosen relationship, establish it audibly with a sparse fragment, then resolve B onto that pulse. **Failure:** selecting a mathematically related rate with no audible common grouping. **Detect:** accent pattern and phase. For example, three eighth-note durations at 120 BPM last 0.75 seconds; repeating that span yields an 80-BPM pulse. Whether it feels convincing depends on the selected sound.

### T08. Non-beatmatched tempo reset

**Use:** a clean structural or semantic link is stronger than a forced rate match. **Execute:** end A confidently using a cut, stop, natural ending or bounded tail; start B at a meaningful event and establish its pulse immediately. **Failure:** a vague old beat competes with the new one. **Detect:** remaining rhythmic material and B's entry strength. BPM distance can be large because simultaneous clock compatibility is no longer required.

### T09. Prepared tempo-transition edit

**Use:** a repeatable performance needs a designed tempo journey. **Execute:** construct or choose an edit whose first and last rate regions match the planned route; verify the exact intermediate beats and source position. **Failure:** assuming every transition edit marked “100-128” has the same structure. **Detect:** local clock map and version. This technique changes the preparation problem, not the requirement for accurate timing.

### T10. Alternate-speed playback

**Use:** changing speed and pitch is an aesthetic choice, as in eclectic record manipulation. **Execute:** audition the transformed recording as a new musical object, then choose neighboring material that fits its new timbre and feel. **Failure:** evaluating compatibility against native-speed metadata. **Detect:** actual transformed pitch and pulse. Historical testimony describes creative alternate-speed playback [S35]; its usefulness here is experimental, not an instruction to distort every song.

### T11. Groove or swing reset at constant BPM

**Use:** a rate stays similar while the bodily rhythm changes. **Execute:** move between straight, swung, broken, half-time or syncopated feels using a clear break, sparse bridge or deliberate accent change. **Failure:** a long overlap of incompatible subdivisions despite equal BPM/key. **Detect:** onset distribution and accent role. Practitioner discussion explicitly treats swing and feel as separate from BPM [S52].

### T12. Variable-meter or free-time connection

**Use:** one passage lacks a reliable common bar structure. **Execute:** identify a musical cadence or shared event, shorten the exposed overlap, and establish B's pulse clearly; preserve free time if that is the point. **Failure:** forcing rubato into a false 4/4 grid or cutting a three-beat bar as though it contains four. **Detect:** meter confidence, local pulse and cadence. The correct decision may be to avoid beat-led overlap entirely.

### Tempo mathematics and rendering consequences

If a source at 120 BPM plays at 126 BPM, the **playback-rate ratio** is `126 / 120 = 1.05`; duration becomes `1 / 1.05` of the original for that segment. Some libraries call the inverse a “time ratio.” Never infer semantics from the variable name alone.

If pitch changes with playback speed, the pitch change in semitones is `12 * log2(playback_rate_ratio)`. A 2x speed change is +12 semitones, while a small change can be a fraction of a semitone. Keylock separates rate from pitch but introduces a quality tradeoff that depends on source and algorithm.

For a time-varying output tempo, cumulative musical beats are `q(t) = integral(BPM(t) / 60 dt)`. Events should be scheduled against that cumulative clock or an equivalent exact mapping. A linear speed ramp, a linear BPM ramp, and a linear source-time-ratio ramp are not automatically the same curve. Rubber Band's documentation also distinguishes offline and real-time alignment/delay handling [S14].

As an illustration, 64 beats last 32 seconds at 120 BPM and about 31.736 seconds at 121 BPM: roughly 264 ms of drift if two uncorrected clocks start aligned. Small rounded BPM differences can therefore become obvious over a long overlap. The example is arithmetic, not a universal perceptual threshold.

## 11. Harmonic and tonal techniques

Harmonic mixing is a way to shortlist combinations, not a verdict. Mixed In Key's wheel distinguishes same, adjacent and relative-key options and explicitly advises testing the actual overlap [S04]. Interviews with DJs and manufacturer instruction also emphasize judgment and exceptions [S05], [S06].

### H01. Same-key blend

**Use:** substantial pitched material will overlap and a shared tonal center may help. **Execute:** compare the actual passages at performance pitch, then test melody, chord phase and bass movement together. **Failure:** two same-key hooks fight rhythmically or use conflicting simultaneous chords. **Detect:** local harmonic content, not only the whole-song label. Same key reduces one type of risk; it does not certify a mashup.

### H02. Relative major/minor movement

**Use:** related tonal material may support a change of mood. **Execute:** shortlist the relative relationship, audition the specific phrases, and choose an overlap that leaves room for each lead. **Failure:** assuming shared pitch classes guarantee the same emotional direction or compatible bass notes. **Detect:** local harmony and lead emphasis. In Camelot notation, the same number with the other letter indicates this relationship [S04].

### H03. Adjacent-wheel movement

**Use:** a neighboring tonal relationship may allow a smooth blend. **Execute:** try one number either way with the same letter, wrapping 12/1, then listen to the actual parts. **Failure:** treating Camelot distance as a pitch interval in semitones. **Detect:** correctly converted key labels and local overlap. The wheel encodes relationships, not a linear pitch keyboard [S04].

### H04. Deliberate key-shift preparation

**Use:** a useful pair needs a modest pitch adjustment to make the desired overlap work. **Execute:** shift one source, reassess its timbre and harmonic behavior, and compare against an unshifted short-cut alternative. **Failure:** large shifts make a famous voice unnatural, or a global key shift fixes one chord while worsening another. **Detect:** shift in semitones, local fit and quality. A smaller technical distance is not necessarily a better artistic result.

### H05. Percussive or tonal-free harmonic escape

**Use:** pitched sections conflict, but clean rhythmic sections can connect. **Execute:** move the overlap to sparse percussion or temporarily remove the conflicting pitched material, then introduce B's harmony once A's has left. **Failure:** assuming drums contain no pitch; tuned kicks, toms and percussion may carry obvious notes. **Detect:** residual tonal content. This can allow a much better next song than a rigid key filter would permit.

### H06. Phrase- or chord-phase matching

**Use:** long melodic layering needs harmonic events to meet coherently. **Execute:** align compatible parts of the chord cycles, audition their cadences, and adjust entry by a musical unit if needed. **Failure:** aligning only bar one while the two progressions resolve on different bars. **Detect:** chord sequence and local bass line, with uncertainty. The same progression at a different phase can sound much worse than different but compatible progressions.

### H07. Common-note or pedal-tone bridge

**Use:** a sustained pitch or short stable motif can connect otherwise different tonal settings. **Execute:** isolate the common material, remove contradictory harmony, then let B establish its context. **Failure:** the shared note is unimportant or dissonant against B's first chord. **Detect:** the note's role in both passages. Sharing a pitch is a possible bridge, not toneplay by itself.

### H08. Deliberate contrasting key jump

**Use:** a noticeable tonal change supports a new section or energy gesture. **Execute:** reduce exposed conflicting overlap, place the change at a clear structural event, and judge the full before/after effect. **Failure:** assuming a branded wheel move automatically produces excitement. **Detect:** transformed keys, duration of pitched overlap, arrangement and intended contrast. This is a proposed candidate family for Route DJ, not a universal bonus for key distance.

### H09. Modal, ambiguous or locally changing harmony

**Use:** a song's single major/minor key label is uncertain or incomplete. **Execute:** compare candidate local passages by their actual notes and harmonic behavior, or shorten the overlap. **Failure:** forcing an ambiguous riff into a high-confidence Camelot code and discarding useful pairs. **Detect:** competing key hypotheses, local tonal changes and sparse evidence. Unknown key is uncertainty; it is neither proof of a clash nor proof of freedom from one.

### H10. Same-key block programming

**Use:** several records can share a coherent tonal environment while other dimensions change. **Execute:** vary texture, rhythm, familiarity and density within the block, then choose an intentional departure. **Failure:** a monotonous sequence selected solely because every key label matches. **Detect:** repetition at set level. This is programming rather than a distinct two-track transition, although wheel-based teaching gives it named forms [S04].

### Exact key reference

| Camelot | Minor (A) | Major (B) |
| --- | --- | --- |
| 1 | G-sharp / A-flat minor | B major |
| 2 | D-sharp / E-flat minor | F-sharp / G-flat major |
| 3 | A-sharp / B-flat minor | D-flat / C-sharp major |
| 4 | F minor | A-flat major |
| 5 | C minor | E-flat major |
| 6 | G minor | B-flat major |
| 7 | D minor | F major |
| 8 | A minor | C major |
| 9 | E minor | G major |
| 10 | B minor | D major |
| 11 | F-sharp / G-flat minor | A major |
| 12 | C-sharp / D-flat minor | E major |

The enharmonic spellings refer to the same pitch collections in the equal-tempered comparison used here. They do not imply identical notation choices in every composition. This table is a conversion aid; compatibility still requires an audition of the selected musical windows.

## 12. Wordplay and lyrical transitions

Wordplay uses the audible meaning, wording or phonetic shape of lyrics as the connection. First-party tutorials distinguish wordplay from sample links and toneplay [S18]. A text match is only a search result: the chosen recording must deliver a recognizable relationship at the correct syllable, stress, tempo and point in the phrase. The cards below broaden the possible relationships as SME synthesis; their subcategories are not a standardized industry taxonomy.

### W01. Exact shared-word handover

**Use:** A and B contain the same salient word in useful positions. **Execute:** preserve enough A context to establish the word, switch to B at a corresponding stress or phrase, and let its next line resolve the connection. **Failure:** matching a common filler word that nobody notices. **Detect:** verified text, pronunciation, word onset/end, stress and surrounding audio. The lexical match should explain a musical choice, not dominate it.

### W02. Shared-phrase handover

**Use:** a longer recognizable phrase links two songs. **Execute:** align meaningful portions without doubling the entire phrase unintentionally, then choose which version continues. **Failure:** two similar phrases have different pickup rhythms, causing an awkward stumble. **Detect:** word- and syllable-level alignment with timing uncertainty. Longer shared text is more specific but may require more intricate rhythmic preparation.

### W03. Sentence completion

**Use:** B completes or deliberately changes the apparent statement started by A. **Execute:** cut at a syntactically meaningful place and introduce B so the combined line is intelligible. **Failure:** a grammatically neat transcript produces an inaudible joke because breaths, stress or musical cadence conflict. **Detect:** sentence structure, phonetic onset, context and exact recording. This is semantic editing, not merely replacing the nearest repeated word.

### W04. Question and answer

**Use:** one lyric poses a question or invitation and the next supplies a recognizable response. **Execute:** allow A's question to register, leave appropriate response space, and place B's reply rhythmically. **Failure:** overlapping both lines until neither is understandable. **Detect:** semantic relationship and timing. An answer may be literal, humorous or emotional; the explanation should identify which rather than claim an objective universal response.

### W05. Rhyme-based connection

**Use:** different words share a sufficiently noticeable sound pattern. **Execute:** emphasize the corresponding stressed endings while maintaining the local cadence. **Failure:** an orthographic rhyme is pronounced differently, or an incidental rhyme lacks recognizable context. **Detect:** phonemes, stress, vowel length and performance variation. This requires audio evidence beyond spelling or an automatic rhyme dictionary.

### W06. Homophone or near-phonetic substitution

**Use:** one sound can be reinterpreted as another word or syllable. **Execute:** choose the closest audible match and enough setup for the reinterpretation to be clear, then commit to B. **Failure:** a match exists only in the planner's explanation. **Detect:** pronunciation in the actual performance, including accent and processing. Treat near-matches as high-risk candidates requiring stronger review.

### W07. Thematic or narrative link

**Use:** lyrics share a subject, emotional turn, person, place or idea. **Execute:** choose passages that make the connection available to the audience; a simple transition can be sufficient. **Failure:** a distant textual similarity has no audible relevance. **Detect:** salient contextual meaning and listener familiarity. This is story-based programming and may not sound like a wordplay “cut” at all.

### W08. Name, number or countdown link

**Use:** a prominent name/number or a countdown can introduce B's event. **Execute:** preserve the rhythmic sequence and land the new passage where the count or name implies. **Failure:** treating all instances of the same number as interchangeable regardless of stress and context. **Detect:** syllable count, ordering, accent and implied target. Countdowns are especially sensitive to premature or late resolution.

### W09. Vocal call-and-response chopping

**Use:** brief fragments alternate as though the performers answer each other. **Execute:** assign noncompeting rhythmic spaces to each voice, keep a stable supporting groove, and resolve into a lead owner. **Failure:** rapid alternation creates meaningless syllables or changes the intended meaning unintentionally. **Detect:** fragment intelligibility and exact gain/cue timing. This can become a short mashup rather than a transition between full tracks.

### W10. Lyric teaser and later payoff

**Use:** a brief vocal reference foreshadows a later song. **Execute:** expose enough to trigger recognition, remove it cleanly, and later introduce the promised material. **Failure:** the snippet is either too obscure to matter or so complete that the payoff has already occurred. **Detect:** occurrence history and recognizability. A pairwise planner without session memory cannot evaluate whether the promise has been made or fulfilled.

### Lyrical execution checklist

Verify the recording's actual words; official text may belong to another version. Check the beginning and ending of each fragment; a timestamp around a word is not its complete intelligible audio. Test processing at the intended rate. Retain enough setup. Confirm the cut's semantic consequence and whether the audience is likely to hear it. A first-class lyric event should carry timing uncertainty and provenance.

For Route DJ's MVP, the existing mixed-language restriction remains in force. That policy avoids risky wordplay; it should not be generalized into a claim that multilingual DJing cannot work. No copyrighted song lyrics are reproduced in this handbook's recipes.

## 13. Toneplay, samples, and cue performance

**Toneplay** generally means using notes or samples from one recording to perform a recognizable melodic idea associated with another. **Pitch play** is an operation that transposes a cue across pitches; it can enable toneplay but is not synonymous with it. Serato documents semitone-based cue triggering [S09]; practitioner teaching demonstrates both sampled-note rearrangement and pitch-assisted melodies [S17], [S18].

### N01. Cue-note toneplay

**Use:** isolated notes in A can be rearranged into B's recognizable motif. **Execute:** identify clean source notes, mark their attacks, perform the target rhythm/order, then reveal B at a satisfying continuation. **Failure:** sharing a key but lacking the actual needed notes or clean note onsets. **Detect:** note pitches, polyphony, attack/decay and target rhythm. Matching a single note across tracks is a tonal link, not a complete toneplay routine.

### N02. Pitch-play melody

**Use:** a clean note or syllable can be transposed into the target melody. **Execute:** prepare its root pitch, map the needed intervals, control repeated attacks and note length, then transition into the destination. **Failure:** repeated sample attacks make the line unrecognizable, or voice formants become distracting. **Detect:** pitch confidence, transposition quality and target note timing. The system needs note-sequence representation beyond a global key code.

### N03. Melodic motif handover

**Use:** two existing riffs resemble or answer each other without reperforming notes. **Execute:** align their meaningful motif points, clear conflicting harmony and let B complete or reinterpret the idea. **Failure:** resemblance exists only in a short pitch sequence but not rhythm or sound. **Detect:** pitch/rhythm contour and local arrangement. Distinguish this from true toneplay in labels and explanations.

### N04. Sample-source transition

**Use:** a newer recording contains a recognizable sample of an older one, or both share a source. **Execute:** expose the relationship, align the relevant fragment, and exchange arrangements intentionally. **Failure:** the sampled version is chopped, retuned or structurally changed so the expected seamless handover does not exist. **Detect:** actual sample alignment and transformations. A metadata claim of a sample relationship does not supply usable cue points.

### N05. Original-to-remix switch

**Use:** preserve song recognition while changing groove, tempo or intensity. **Execute:** match a shared vocal or motif, then transfer to the alternate arrangement at a prepared point. **Failure:** shared vocals are slightly different performances or have different processing, producing a doubled or phasey voice. **Detect:** version identity and time/pitch mapping. A remix can be a bridge between genre regions without needing unrelated songs to blend directly.

### N06. Finger drumming or cue drumming

**Use:** perform a new rhythmic part from cues or samples. **Execute:** choose clear attacks, play a coherent pattern against a stable clock, and leave space for the receiving groove. **Failure:** a busy pattern masks the track's main rhythm or reveals accidental sample tails. **Detect:** onset, velocity/gain, duration and phrase intention. Cue-point teaching documents this performance family [S03]; automation would require an explicit rhythmic pattern, not random pad triggers.

### N07. Rhythmic cue stutter

**Use:** repeated cue triggers create a fill, vocal fragment or build. **Execute:** control retrigger rate and release point, then return to an intelligible phrase or a decisive transition. **Failure:** a stutter begins on the wrong syllable or resumes at an unintended source position. **Detect:** retrigger semantics, fragment content and postcondition. A cue stutter restarts a source; a gate merely changes the gain of continuing audio.

### N08. Pitched percussion or one-shot bridge

**Use:** a drum, stab or short vocal can carry a tonal/rhythmic idea between tracks. **Execute:** audition its tuning, create a restrained phrase, and clear it when B's main lead arrives. **Failure:** a resonant percussion note clashes despite appearing to be “just drums.” **Detect:** sustain and fundamental/harmonic content. This is a composition using source material rather than a compatibility score between complete songs.

### N09. Tease-and-switch performance

**Use:** cue a recognizable fragment that implies one arrival, then deliberately reveal another related track or version. **Execute:** make the link and subsequent payoff understandable. **Failure:** an arbitrary bait-and-switch that deprives the room of the track it wanted. **Detect:** relationship, setup, audience context and repeated-use fatigue. Treat this as a prepared contextual routine, not a generic high-score transition.

## 14. Mashups and stem mixing

A mashup creates a meaningful combined arrangement. Simultaneously playing two tracks is not enough. Manufacturer stem controls expose vocals, melody, bass and drums as independently controllable parts [S10]. Prepared stem analysis trades computation and storage for more reliable performance access [S11]. Source separation remains imperfect; this handbook does not assume that a separated stem equals an original multitrack.

### M01. Vocal over instrumental

**Use:** one vocal can tell its story over another track's backing. **Execute:** choose a clear lead vocal, establish its phrase relationship to the backing, test chords and groove, balance it, and plan the eventual return or handover. **Failure:** matching BPM/key while the voice's accent pattern or chord cadence conflicts. **Detect:** local harmony, vocal phrase length, pickup, stem quality and lead priority. The two-stem library can support this conceptually, but current move/render support must be implemented separately.

### M02. Instrumental swap under a continuing vocal

**Use:** preserve a familiar vocal while its musical world changes. **Execute:** keep the voice's continuity, replace the backing at a musically meaningful point, and make the new groove sound like intentional support. **Failure:** a backing switch coincides with an unresolved vocal cadence or dramatic loudness difference. **Detect:** voice alignment, pitch relationship and backing event. This requires careful use of full-mix versus separated-vocal material to avoid a doubled singer.

### M03. Vocal handoff between stem arrangements

**Use:** A's singer completes a phrase and B's takes over while a common bed persists or changes. **Execute:** specify the last lead A and first lead B events, leave appropriate breathing space, then restore the intended accompaniment. **Failure:** an awkward empty verse or simultaneous lead vocals. **Detect:** phrase completion and background ad-libs. Vocal presence as one Boolean per bar cannot describe all the necessary decisions.

### M04. Drum replacement

**Use:** retain musical content while changing the rhythmic foundation. **Execute:** remove the old drums, align and balance the new pattern, and check the bass relationship. **Failure:** two-stem “instrumental” still contains drums, making clean replacement impossible. **Detect:** independent drum availability, residual bleed and timing. A high-pass or low-EQ kill cannot fully remove a drum kit. Four-stem or original multitrack material is typically the stronger basis.

### M05. Bass replacement

**Use:** change the bass line while preserving other parts. **Execute:** isolate or sufficiently suppress the old bass, introduce a harmonically suitable new bass and account for its interaction with the retained kick. **Failure:** conflating low-band attenuation with bass-only removal; both kick and bass occupy that band. **Detect:** bass stem, note movement, kick phase/weight and leakage. This is more specific than an ordinary EQ bass swap.

### M06. Melodic-layer replacement

**Use:** a new riff or chord part can accompany the retained voice/rhythm. **Execute:** remove the original competing musical layer, audition the new harmonic sequence, and maintain a clear lead. **Failure:** melody stem includes several inseparable instruments or residual vocal artifacts. **Detect:** separation quality and chord sequence. This operation needs a richer stem model than vocals/instrumental.

### M07. Complementary vocal call-and-response mashup

**Use:** two voices alternate intelligibly over a coherent backing. **Execute:** give each a deliberate rhythmic slot, preserve semantic context, and make the chorus/verse relationship audible. **Failure:** alternating too quickly or allowing unseen ad-libs to fill the other singer's space. **Detect:** all vocal activity, not just the main transcript. A successful result can be playful without requiring both complete vocal stems to run continuously.

### M08. Intentional simultaneous-vocal layering

**Use:** complementary hooks, sustained notes, repeated chants or a prepared counterpoint can coexist. **Execute:** choose lead versus support, align phrasing and harmony, and keep both intelligible at the intended balance. **Failure:** using this exception to justify arbitrary vocal-on-vocal collision. **Detect:** density, register, rhythmic independence and meaning. This belongs behind a stronger confidence/review requirement than ordinary vocal avoidance.

### M09. Three-source arrangement

**Use:** different recordings supply the vocal, harmonic bed and rhythm. **Execute:** assign roles explicitly, check each pair and the full sum, then vary/remove layers intentionally. **Failure:** every pair sounds acceptable alone but the three-way texture is overloaded. **Detect:** joint masking, summed headroom and competing patterns. Pairwise compatibility is insufficient; the unit of judgment is the full arrangement.

### M10. Mashup-to-full-track reveal

**Use:** a borrowed vocal or hook becomes the next complete song. **Execute:** align the borrowed material with the full version, exchange support without doubling shared audio, then continue B naturally. **Failure:** a level/timbre jump when the separated stem rejoins the master, or misaligned duplicate vocal. **Detect:** reconstruction mismatch, exact version and source mapping. The reveal can be the payoff; it needs an explicit plan.

### M11. Stem mute and live subtractive arrangement

**Use:** remove a role temporarily to create space or anticipation. **Execute:** mute/reduce the selected part at a phrase event, retain enough musical support, and restore or replace it deliberately. **Failure:** muting the only pulse or lead without a planned consequence. **Detect:** which role remains, stem quality and target restoration. A stem mute is a primitive; the musical technique is the reason and timing of the subtraction.

### M12. Collage or prepared multi-song medley

**Use:** a performance intentionally recombines many recognizable fragments. **Execute:** build a coherent rhythm, narrative or melodic chain; prepare all cues and exits; give each fragment enough context to register. **Failure:** treating track count as quality or attributing every clean join to a novel technique. **Detect:** fragment identity, transformation and global structure. This may require studio preparation or complex multi-deck planning beyond Route DJ's current one-pair schema.

### Stem quality and recombination

Audition exposed vocals for watery consonants, missing syllables, pumping or instrumental bleed. Audition instrumentals for ghost vocals and missing lead material. Check transient preservation on separated drums and low-end stability on separated bass. Some artifacts disappear in a dense mix but become obvious in an exposed intro; assess quality in the actual proposed use.

Do not mix the full master and its complete separated components together without accounting for duplication. Aligned duplicate content increases level; tiny time offsets can create combing. Switching between a separated reconstruction and the original master can reveal processing differences even when the playheads are correct. A time-aligned crossfade may help a technical seam but cannot guarantee perceptual identity.

| Intended operation | Vocals + instrumental sufficient in principle? | Additional need |
| --- | --- | --- |
| Vocal over a different instrumental | Yes | Local pitch/phrase fit and acceptable separation |
| Remove a vocal before B enters | Yes | Preserve surrounding arrangement and tail |
| Exchange entire accompaniment under a vocal | Yes | Exact timing and controlled reconstruction |
| Replace drums while keeping bass/music | No, not cleanly | Drum-specific separation or original stems |
| Replace bass while keeping kick | No, not cleanly | Bass-specific separation and residual check |
| Replace only a melody/chord layer | No, not cleanly | Appropriate musical stems and harmonic analysis |
| Separate two singers in the same vocal stem | Usually no | More specialized separation or prepared edits |

These are availability constraints. They do not certify that today's renderer implements any of the operations.

## 15. Scratching

Scratching combines controlled source/playhead motion with amplitude gating. It is musical performance, not just “reverse sound.” Studio Scratches and Phase provide demonstrated vocabularies [S28], [S29]; TTM describes record motion and fader behavior as separate notational dimensions [S58]. Chirp and flare have dedicated first-party written explanations [S55], [S56], and their combination is explicitly documented [S57].

The following cards identify audible mechanisms and performance purposes. They are not substitutes for watching and practicing hand technique. Fader orientation, cut-in distance, platter behavior and controller response vary. “Click” here means a very short fader close/reopen interruption, not an unwanted audio click. The list includes common foundations and named advanced families; it does not pretend to enumerate every regional variation or combination.

### SC01. Baby scratch

Move the source forward and backward with the sound open, controlling the duration and pitch through motion. **Use:** basic rhythmic articulation and a foundation for more complex gestures. **Failure:** uncontrolled speed or position, causing unrelated parts of the sample to appear. **Automation:** requires a bidirectional, time-varying source trajectory; a repeating forward sample alone does not reproduce it. Written foundation: [S61].

### SC02. Forward or release scratch

Play the forward stroke audibly and conceal the return used to re-cue. **Use:** rhythmic insertion of a clear sample attack. **Failure:** the return leaks or the release speed makes each repetition unintentionally different. **Automation:** separate source reset from audible playback and specify gain around both. An unmuted cue jump is not the same gesture.

### SC03. Backward or reverse scratch

Make the backward stroke the intended audible event and conceal or control the forward reset. **Use:** answering phrases, reverse timbres and contrasting accents. **Failure:** inconsistent source range produces a random rather than deliberate sound. **Automation:** reverse playback must have a defined trajectory and endpoint, not just a reversed entire file.

### SC04. Stab

Use a short, sharply gated forward articulation, typically with an immediate concealed return. **Use:** percussive accents. **Failure:** overly long gates obscure the intended rhythm or overlap the next accent. **Automation:** joint motion and gain envelope define the result; gain-only chopping produces a related but different texture.

### SC05. Tear

Break a record stroke into multiple motion segments or pauses without relying solely on fader chopping. **Use:** distinctive rhythmic and pitch articulation. **Failure:** unequal gesture timing without intended swing. **Automation:** represent the velocity/pause shape. A repeated gain gate cannot fully imitate changes produced by interrupted source motion. Forward/back variants: [S62].

### SC06. Scribble

Use very short, rapid back-and-forth motion over a small source span. **Use:** a buzzing or dense rhythmic texture. **Failure:** speed without phrase control becomes undifferentiated noise. **Automation:** high-rate trajectory and source interpolation are material; the audible pattern should still serve a beat or phrase.

### SC07. Drag

Move the source more slowly to create a lower-pitched drawn-out articulation. **Use:** contrast and expressive phrase endings. **Failure:** losing track of sample position or leaving the sound too quiet to function. **Automation:** slow playback and its amplitude envelope must be specified together. “Lower pitch” alone does not specify a drag's timing.

### SC08. Chirp

Coordinate forward/back source motion with fader closure near turnarounds so the sound has clipped, chirping articulation. **Use:** clear rhythmic vocabulary with room for swing. **Failure:** poorly timed closure exposes or removes the wrong portion. **Automation:** requires the gate relative to the direction changes, not just a named effect. See the written lesson for the hand sequence [S55].

### SC09. Transformer

Chop moving source audio into multiple short bursts with the fader. **Use:** rhythmic fragmentation and changing pitch across a pattern. **Failure:** an arbitrary gate pattern or uncontrolled source speed. **Automation:** a source trajectory plus a gate pattern; compare to E11, where the source may simply continue forward. Do not infer inventor priority from the technique's modern name. Written foundation: [S63].

### SC10. One-click flare

Begin with an open sound and insert a brief close/reopen interruption into a stroke, creating separated articulations. **Use:** a different open-fader rhythmic character from a transformer. **Failure:** accidentally treating a direction change as a fader action or closing at the wrong point. **Automation:** motion direction and interruption timing are explicit. Written teaching confirms forward and backward use [S56].

### SC11. Multi-click flare

Insert additional brief interruptions during the stroke for a denser articulation pattern. **Use:** more elaborate rhythmic subdivision. **Failure:** counting clicks while losing the musical accent pattern. **Automation:** the number of interruptions is not sufficient; their positions, source speed and phrase context matter. Two- and three-click forms are named in demonstrated tutorial indexes [S28], [S29].

### SC12. Orbit

Use repeated forward/back flare cycles as a continuous pattern. **Use:** sustained rhythmic texture and combinations. **Failure:** assuming one click count uniquely specifies every orbit pattern or hand method. **Automation:** preserve the full cyclical trajectory and gate sequence. Names can vary; a notation or verified performance is a stronger specification than the word alone.

### SC13. Crab

Use successive finger actions against the fader to create a fast series of sound interruptions. **Use:** dense rhythmic articulation. **Failure:** fader chatter with no consistent rhythm or mismatched source motion. **Automation:** reproduce the resulting gate times and record path, not the human finger gesture itself. Open/closed-fader variants and finger counts vary across teaching conventions [S64].

### SC14. Twiddle

Use a shorter finger sequence for rapid fader articulation, often described in relation to crab technique. **Use:** a compact repeated rhythmic gesture. **Failure:** treating a hardware-sensitive hand motion as a universal timing pattern. **Automation:** record the resulting gain pattern plus trajectory. Consult the demonstrated form being referenced rather than assuming all named twiddles are identical.

### SC15. Fading or echo scratch

Repeat a scratch phrase while reducing its level, producing an echo-like performance. **Use:** an expressive exit or answer. **Failure:** each repeat changes unintentionally or a loud final return breaks the decay. **Automation:** repeated trajectories with controlled gain changes. This can resemble a delay but need not use a delay processor at all.

### SC16. Chirp-flare combination

Combine chirp and flare articulations into a coherent phrase. **Use:** richer rhythmic vocabulary through recombination. **Failure:** joining named moves without keeping their timing and accents musical. **Automation:** concatenate verified trajectories with continuous source-state handling. The existence of one- and two-click variants is documented in the written combination lesson [S57].

### SC17. Advanced motion-and-gate combinations

Boomerang, swing flare, autobahn, translice and other named patterns combine segmented motion, clicks and phrase organization. **Use:** specialized performance vocabulary. **Failure:** inventing a simplified hand recipe from the name or counting all variants as unrelated mixing principles. **Automation:** requires a verified annotated performance or reliable notation per variant. These names are documented in tutorial indexes [S28], [S29]; their exact patterns are a stated depth gap here.

### SC18. Scratch phrasing and call-and-response

Arrange scratches as complete rhythmic statements with space, repetition, variation and resolution. **Use:** music rather than a technical demonstration. **Failure:** continuous maximum-speed scratching with no relation to the backing or audience. **Automation:** phrase-level pattern design and dynamic hierarchy. The same elementary scratch can communicate more effectively through timing than a dense advanced combination.

### SC19. Scratch-in transition

Use a short scratch phrase to introduce B's recognizable sound, then release B into playback at the intended point. **Use:** a performative entrance with clear identity. **Failure:** the routine's final release lands late or from the wrong source position. **Automation:** ending position and rate matter as much as the scratch itself. This combines a scratch family with a transition; it is not a new scratch mechanism.

### SC20. Scratch drumming

Manipulate drum samples as the rhythm section, rather than scratching over a complete independent beat. **Use:** recomposition and solo/team routines. **Failure:** no stable rhythmic framework because both motion and source choice are uncontrolled. **Automation:** sample-specific trajectories, polyphony and timing. It is closer to instrumental performance than to the existing Route DJ cut/blend vocabulary.

## 16. Beat juggling and multi-deck performance

Beat juggling rearranges recorded events into a new pattern; it is distinct from merely extending an unaltered break. Roc Raida's interview describes recomposing kicks, snares and hats [S30]. Flash's testimony describes duplicate-record break extension and reliable return to a marked position [S32]. These statements document related lineages, not an assertion that the same name meant the same thing in every era.

### J01. Duplicate-record break extension

Alternate copies of a selected break while privately returning the other copy to its start. **Use:** maintain a desirable passage beyond its recorded length. **Failure:** late switches or audible re-cueing. **Automation:** a prepared loop can reproduce the repeated result, but the annotation should preserve that the reference performance used two copies rather than assume a loop button.

### J02. Backspin return and clocked re-cue

Return the inactive record by a known amount while the other supplies the program audio. **Use:** repeatable access to a chosen passage. **Failure:** confusing the privately muted return with an audible spinback exit. **Automation:** separate source-position resetting from an effect the listener hears. This distinction prevents mislabeling a reel based only on the visible hand motion.

### J03. Chase or delayed doubles

Offset duplicate sources by an intentional interval and cut or layer between them. **Use:** rhythmic echo, repetition or a new syncopation. **Failure:** an unintended small offset causes flams or comb filtering. **Automation:** exact offset, source coherence and gain schedule. Unlike an FX delay, the two copies can be independently manipulated and re-cued.

### J04. Beat-level rearrangement

Select individual hits or small units from two sources and reassemble a new beat. **Use:** a genuinely different groove. **Failure:** copying full bars and calling it recomposition, or losing the time framework while rearranging. **Automation:** hit identity, source location, output event time and articulation. A deterministic arrangement can represent it, but current pair-transition plans do not describe the required event sequence.

### J05. Strobing or repeated-event cuts

Alternate copies so a selected event repeats rhythmically before the passage continues. **Use:** a performance accent or extended hit pattern. **Failure:** inconsistent offset produces accidental doubles. **Automation:** explicit repeat positions and gate timing. Naming varies; annotate the audible repeat pattern and source map rather than relying on the label alone.

### J06. Offbeat repositioning

Move a familiar event to a new beat position to change the groove. **Use:** syncopation or a deliberate rhythmic reinterpretation. **Failure:** the listener hears only a mistake because no stable new pattern emerges. **Automation:** intentional output-grid placement separate from source-grid position. The target rhythm must be defined; “offbeat” is a relation, not randomness.

### J07. Slowdown or time-reconstructed juggle

Use re-cueing, rests, repetitions or altered source motion to make recorded events imply a slower new rhythm. **Use:** transform feel without simply playing the whole recording slower. **Failure:** losing the rhythmic pattern while pausing/repeating. **Automation:** distinguish event scheduling from continuous playback-rate change. A recreated slower beat may preserve individual hit timbre differently from a global slow-down.

### J08. Instant-double transfer

Copy the current track and position to another deck, then transfer, scratch, layer or prepare a different role. **Use:** free a deck or manipulate duplicate material. **Failure:** both copies stay audible unintentionally, or copied states such as loops affect the next action. **Automation:** source identity, exact position and inherited state. Serato documents position and state copying in its DJ preferences [S59].

### J09. Role-based multi-deck layering

Give decks distinct roles such as rhythmic bed, lead, texture and next destination. **Use:** a controllable evolving arrangement. **Failure:** every deck contributes a full arrangement and nothing is retired. **Automation:** ownership constraints and layer lifecycle. A third deck is useful because it supplies another role, not because “more decks” is itself a quality criterion.

### J10. Team or prepared routine orchestration

Coordinate multiple performers/decks with a shared arrangement and cue structure. **Use:** coherent complex performance. **Failure:** each part sounds good alone but timing, masking or handovers fail jointly. **Automation:** event score, shared clock and part-level state. TTM is one documented approach to communicating turntable parts [S58]; this handbook does not reproduce its graphical system.

## 17. Set programming and audience response

Programming is a DJ technique. The next technically compatible song can still be the wrong destination. Practitioner guidance discusses preparing for a specific audience and observing the room [S25], [S26]; opening-set guidance distinguishes the slot's purpose from a generic demand for constant escalation [S51]. The following framework is an original synthesis for this project.

### P01. Establish the room

Choose an opening that communicates the musical world and suits the room's present state. **Execute:** observe context, present a clear first idea, and allow enough time for people to enter it. **Failure:** starting at the most intense point because there is no prior track to blend. **Route DJ:** session-start choice needs context beyond pairwise similarity.

### P02. Build an energy arc

Plan rises, plateaus, releases and returns across several records. **Execute:** vary more than BPM and loudness; use density, familiarity and anticipation. **Failure:** perpetual escalation leaves nowhere to go and makes every subsequent track seem smaller. **Route DJ:** local direction should be interpreted against recent history, not rewarded independently on every pair.

### P03. Hold the groove

Stay within a coherent feel while changing musical detail. **Execute:** choose records that sustain bodily continuity but avoid unnecessary repetition of the same hook or texture. **Failure:** confusing a stable groove with a monotonous sequence. **Route DJ:** a “hold” intent should preserve useful continuity while allowing novelty in other dimensions.

### P04. Deliberate release or reset

Create breathing room, emotional contrast or a new chapter. **Execute:** frame the reduction so it feels intentional, then establish the next direction. **Failure:** an unintended thin intro is interpreted as a tasteful reset without evidence. **Route DJ:** require the plan's declared intent and a credible resolution. Reduction is a compositional action, not automatically a fault or automatically a success.

### P05. Familiarity and novelty exchange

Use recognizable material to welcome listeners, then introduce less familiar material with an audible bridge. **Execute:** choose the bridge from actual musical relationships rather than assuming a popularity score. **Failure:** too many unknown tracks lose the room; too many obvious hooks flatten discovery. **Route DJ:** preference is listener- and setting-specific; a global popularity number cannot settle it.

### P06. Genre corridor

Move through intermediate records or versions that share useful features with neighboring regions. **Execute:** preserve one or more of groove, timbre, vocal identity or theme while another dimension changes. **Failure:** an unnecessarily long detour to avoid a perfectly good direct reset. **Route DJ:** a short future route can make an otherwise weak pair unnecessary.

### P07. Thematic block

Group music through a subject, mood, era or musical reference. **Execute:** make the association audible or contextually relevant, vary the actual sound, and leave before the concept becomes restrictive. **Failure:** a clever metadata grouping that produces poor pacing. **Route DJ:** explanations can identify the connection, but a listener should not need to read one to enjoy the sequence.

### P08. Teaser, return and reprise

Introduce an idea briefly, revisit it later, or bring back an earlier motif in changed surroundings. **Execute:** track what was heard and what remains unresolved. **Failure:** an accidental repeat masquerades as a reprise. **Route DJ:** session memory is required to distinguish intentional recurrence from repetitive recommendations.

### P09. Vary transition density

Alternate quick mixing, full phrases, longer rides and occasional routines according to the music. **Execute:** let listeners receive the song's payoff before changing it when that is the setting's expectation. **Failure:** every track exits at the same percentage or every transition uses the same effect. **Route DJ:** reel-derived timing is a conditional style prior, not a universal instruction to leave before the midpoint.

### P10. Respond to audience evidence

Observe engagement, movement, singing, requests and departures in context. **Execute:** make a considered change and observe whether the response persists. **Failure:** attributing every person leaving to the last song, or stereotyping preference from appearance. **Route DJ:** explicit user steering is stronger evidence than an unverified inference about a crowd. Do not equate one skip with permanent dislike.

### P11. Request integration

Treat a request as information about desired material or mood, then choose a musically useful point to include it when appropriate. **Execute:** assess the fit and prepare the route. **Failure:** an immediate jarring jump solely because a request exists. **Route DJ:** a requested destination may need a different move or bridge, with honest preparation status.

### P12. Support another DJ and hand over

Understand the event's shared musical purpose and the next performer's needs. **Execute:** leave a stable, usable groove and clear state, communicate the outgoing recording and timing where relevant. **Failure:** ending with uncontrolled FX or an extreme tempo that forces recovery. **Route DJ:** the analogous concern is leaving B in a predictable native state for the next plan.

### P13. Close with purpose

Choose whether the ending should release, celebrate, resolve or deliberately suspend. **Execute:** allow the selected ending to be heard and avoid an accidental trailing loop. **Failure:** a sequence simply stops when the file list runs out. **Route DJ:** ending a session is its own musical action; an endless “best next track” loop has no concept of closure.

### P14. Recover the floor musically

If the direction is failing, simplify and reestablish a credible groove or recognizable anchor. **Execute:** choose the next coherent opportunity, use a dependable transition, then give the new direction time to work. **Failure:** frantic switching through many unrelated records. **Route DJ:** recovery may mean reducing novelty or technique complexity, not merely increasing score weights or output loudness.

## 18. Dub and sound-system performance

Dub work and record-to-record DJ transitions are related but distinct. A dub engineer may perform the mix of a multitrack recording; a selector may use completed vocal/dub versions in a dance. Neither should be reduced to an echo preset. Practitioner testimony establishes the engineering and sound-system context [S33], and a later practitioner discussion describes cross-scene riddim and house combinations [S60]. The procedural cards are SME synthesis; detailed local sound-clash conventions remain a research gap.

### D01. Vocal-to-version exchange

Move from a vocal recording into a corresponding instrumental/dub version, or vice versa. **Execute:** align the common riddim, choose a meaningful vocal departure and let the version expose a different arrangement. **Failure:** assuming versions share exact timing, mix or structure. **Detect:** common backing alignment and version differences. The shared composition can supply continuity while the vocal presence changes dramatically.

### D02. Riddim-based sequencing

Sequence different vocal performances over a related backing pattern. **Execute:** make each handover intelligible and rhythmically coherent, vary emphasis, and avoid treating every version as identical. **Failure:** entering an unexpected mix/version with incompatible timing or repeated setup. **Detect:** exact recording, backing relationship and vocal entry. Metadata alone cannot establish sample-accurate compatibility.

### D03. Subtractive dub performance

Remove and return parts so absence becomes part of the arrangement. **Execute:** retain a meaningful foundation, expose selected instruments, and let returns create contrast. **Failure:** arbitrary mute combinations with no phrasing. **Detect:** semantic stems, role ownership and restoration events. Two-stem analysis supplies a limited version of this control, not a complete dub mixing console.

### D04. Dub delay throws and return performance

Send chosen hits or phrases into delay, shape the return, and play its repetitions against the remaining parts. **Execute:** control the feed and feedback separately and keep the return's role clear. **Failure:** uncontrolled accumulation or repeats that mask the groove. **Detect:** signal routing, repeat clock and return energy. A live feedback interaction is not fully specified by one fixed delay value.

### D05. Space and filter performance

Use reverb, filter and level changes to make parts seem to enter, recede or transform. **Execute:** choose which part moves and what remains for the listener to follow. **Failure:** processing the entire mix until the arrangement disappears unintentionally. **Detect:** isolated routing and post-effect spectral balance. This can be a musical part in its own right, beyond an exit effect.

### D06. Pull-up, rewind or reload

Stop or rewind a track and restart a desired section as an audience-response gesture. **Execute:** make the interruption purposeful and the restart confident, with suitable context. **Failure:** interrupting repeatedly without audience or musical justification. **Detect:** restart destination, gesture and context. This is distinct from a spinback into another track and from privately backspinning a muted duplicate. Scene-specific names and expectations vary.

### D07. Selector and MC space

Choose and shape passages to leave intelligible room for live vocal communication. **Execute:** manage lead competition and returns, follow agreed signals, and keep a recoverable groove. **Failure:** both recorded lead and live voice compete at full density. **Detect:** live input/routing and performer intent. This handbook recognizes the tradition; adding live MC interaction to Route DJ would be a separate scope decision.

### D08. Siren or sound-effect punctuation

Use a separate sound as a recognizable performance accent or bridge. **Execute:** place it with intention, control its level and tail, and clear it for the next lead. **Failure:** a sound effect overwhelms musical detail or substitutes for a planned handover. **Detect:** additional source identity and routing. The third source needs the same arrangement/headroom discipline as another track.

## 19. Genre and event contexts

These are **conditional starting points for audition**, not descriptions of what every artist, scene or audience requires. Genre labels conceal major differences in arrangement and performance practice. The exact passages remain decisive. The broad contrast between genre-specific mixing approaches is documented [S27]; the table's expanded application is SME synthesis.

| Context | Often useful approaches | Inspect particularly carefully | Avoid assuming |
| --- | --- | --- | --- |
| Commercial pop / party open format | Short blends, chorus-to-verse, hook cuts, recognizable remix bridges, lyric links | Pickups, compressed mastering, short intros, expected singalong completion | Every track needs a DJ intro or an early exit |
| Hip-hop | Cuts, scratch-ins, instrumental bridges, cue routines, wordplay, tempo resets | Flow, snare position, ad-libs, dense lead vocals | Matching half-time BPM means the flows fit |
| R&B | Vocal-sensitive blends, phrase handovers, instrumental/mashup support | Chord changes, melismas, sustained notes and rubato | A long fade will hide harmonic conflict |
| Disco / funk / soul | Pitch riding, short stable overlaps, break loops, natural phrase changes | Live-drum drift, swing, fills, alternate edits | A global BPM can align every bar |
| House | Phrase blends, bass swaps, percussive introductions, acapella overlays | Bass notes, vocal entry, chord cycles, evolving density | A long blend is always better than a clear cut |
| Techno | Role-based layering, loops, band exchanges, restrained/intentional FX | Accumulating low mids, repetitive fatigue, polyrhythmic phases | Minimal melody means unlimited overlap |
| Tech house | Bold phrase exchanges, vocal teases, drop/bass swaps | Repeated hooks, short breaks, bass pressure | Every new track should replace the previous drop |
| Progressive house / melodic techno | Longer harmonic blends, controlled arcs, textural bridges | Simultaneous lead melodies and harmonic cadences | Same key guarantees compatible chord phase |
| Trance | Phrase-aware long development, careful breakdown/drop alignment | Anthems' long lead phrases and expected releases | Cutting early always improves energy |
| Big-room EDM | Drop replacement, prepared mashup, strong structural resets | Pre-drop silence, risers, vocal commands and payoff | A loud section boundary is necessarily a drop |
| Jungle / drum & bass | Rolling blends, doubles, drop swaps, short cuts, rewinds when context supports them | Break complexity, sub ownership, mismatched phrase lengths | Both basslines should run full level in a double drop |
| Dubstep / bass music | Sparse-to-impact cuts, drop exchange, half-time relationships | Bass-call patterns, halftime backbeat and busy sound design | Two equal BPM tags share a compatible groove |
| UK garage / breaks | Groove-conscious blends, short swaps, vocal edits | Swing, syncopation, shuffled hats and bass phrasing | Aligning straight kicks preserves swing |
| Dancehall / reggae / sound-system setting | Version/riddim exchanges, pull-ups, vocal/dub transitions | Exact version, vocal space and scene expectations | Continuous house-style blending is the only skilled approach |
| Reggaeton / dembow-led open format | Phrase cuts, percussion-led bridges, recognizable hooks | Percussion pattern, vocal pickup and density | A shared pattern eliminates arrangement differences |
| Afrobeats / amapiano / related open-format routes | Local-groove continuity, patient handovers, vocal-sensitive selection | Distinct rhythmic identities, layered percussion, bass/percussion prominence | Geographical labels define one rhythm, tempo or energy level |
| Afro house / rhythmically layered house | Percussion bridges, phrase blends, controlled harmonic layers | Interlocking patterns, long cycles, competing resonant percussion | Any polyrhythm can be overlaid without phase planning |
| Rock / indie | Clear cuts, endings, stable riff/beat windows, prepared edits | Live tempo, abrupt intros, guitar/vocal density | A drum machine is necessary for a convincing transition |
| Latin partner-dance events | Preserve dance-form identity, cadences and usable timing; use context-appropriate endings or changes | Clave/feel, phrase conventions, dancers' expectations | A generic 4/4 nightclub rule substitutes for dance-form expertise |
| Ambient / downtempo / experimental | Textural/harmonic blends, spatial tails, free-time connections | Long decays, tonal ambiguity and stereo summing | No kick means no musical structure |
| Weddings / mobile events | Familiarity, requests, complete payoffs, deliberate genre/tempo changes | Event sequence, audience mixture and announced moments | Nightclub transition density fits every event |
| Radio / recorded mixes | Editorial narrative, clean joins, context and purposeful pacing | Spoken content, show structure and listener attention | Dancefloor movement is the sole success criterion |
| Battle / showcase / social clip | Prepared routines, toneplay, scratches, fast recognizable chains | Setup/payoff, executable control sequences, audio/video edits | A forty-second showcase describes an hour's ideal pacing |
| OPM chill bar / karaoke-oriented listening | Preserve singable phrases, emotional continuity, natural endings and version-sensitive cues | Live/rubato passages, familiar chorus completion, mixed languages | OPM means one language, one tempo behavior or one genre |

The final row is context for the wider library, not a change to the MVP's separate OPM route policy. It also avoids the opposite mistake: many OPM recordings have stable electronic production and can support ordinary club techniques. Determine behavior from the recording, not the category.

## 20. Worked transition recipes

These are **original hypothetical recipes**, not tested song pairings. They show how to operationalize the cards without pretending that general instructions have verified actual tracks. The notation is deliberately richer than today's engine schema.

**Recipe clock:** `t=0` is the intended musical switch. Negative time precedes it. Beat offsets use the specified performance clock; each example names any independent clock. This differs from the current engine's convention, where beat zero is A's exit. A future implementation must translate explicitly, not paste these tables into schema 1.

### R01. Sixteen-bar phrase blend with a lead-aware bass swap

**Assumptions:** both passages sustain a stable 120-BPM 4/4 clock. B has an eight-bar instrumental lead-in before its desired vocal. A's lead finishes before the switch; A's noncompeting support can continue for eight bars afterward. Local harmony is compatible. **Cards:** B01, B04/B05, C07, F09.

| Output offset | Operation | Musical reason |
| --- | --- | --- |
| -32 beats / -16 s | Start B's eight-bar lead-in under A, with B lows restrained | Prepare B without competing low end |
| -32 to -16 beats | Introduce B's useful upper material; keep A's lead dominant | Maintain a clear foreground |
| -16 to 0 beats | Complete A's lead, control its remaining mids, prepare bass exchange | Give B's vocal a clean opening |
| 0 | Transfer dominant bass and present B's vocal | Make the new song musically prevalent |
| 0 to +32 beats | Retire the remaining A support before any new A lead | Let the combined arrangement resolve into B |
| +32 beats / +16 s | A dry and any unwanted tail are gone; B continues | Finish the sixteen-bar overlap |

**Reject if:** A has an extra turnaround bar, B's pickup arrives earlier than assumed, either grid misses a downbeat, or the retained A material conflicts harmonically. **Compare:** a shorter eight-bar blend and a plain chorus-to-verse cut. The long version wins only if the extra overlap is musically useful.

### R02. Pop chorus to verse with an early pickup

**Assumptions:** common 96 BPM; B's main verse starts at `t=0`, but its vocal pickup begins half a beat earlier. A's final lyric resolves one beat before zero. B has four bars of clean support before the verse. **Cards:** C07, C12, F10.

1. Start B's support at `t=-16 beats` (10 seconds before its verse).
2. Keep A's chorus intelligible and prevent B's backing from becoming an unwanted second hook.
3. Let A's last sung line resolve at `t=-1 beat`.
4. Preserve B's pickup at `t=-0.5 beat`; do not snap the first syllable to zero.
5. Complete the rhythm/lead handover at zero and remove A's incompatible residue.

**What this demonstrates:** “vocal starts at the verse downbeat” can be false even when the verse's structural marker is correct. Bar-level vocal flags may miss the half-beat conflict. A lyric-aware candidate should carry both pickup onset and structural arrival.

### R03. Echo reset across unrelated tempos

**Assumptions:** A plays at 128 BPM, B at 100 BPM. A has a clean final word/hit and B has a strong cold entrance. There is no attempted beatmatched overlap. **Cards:** E01/E02, T08, C13.

Capture only the intended final event, remove A's dry source, and keep a short, declining tail. Launch B at the chosen point in that tail and let its clock become unambiguous. Filter the captured low end if it competes with B. Audition the old-tempo repeats specifically; if they sound like a second incorrect beat, shorten/remove them or use a more diffuse tail.

**Reject if:** the tail loops an incomplete word, its old kick keeps fighting B, or B's “strong entrance” immediately disappears into a sparse passage. **Do not:** stretch B heavily merely to make the transition qualify as a beat blend. This recipe succeeds by framing a clock change.

### R04. Double drop with one low-end owner

**Assumptions:** both D&B passages have a verified 174-BPM performance clock and matching drop phase. A's drop arrives after sixteen bars; B has a compatible sixteen-bar pre-drop span. **Cards:** C05, B05, F09.

Start B sixteen bars before both drops, but expose only useful buildup material. At zero, choose B as the main low-end source while A contributes a tested upper riff/percussion layer. Judge the next eight bars, not only the shared first impact. Retire A before its fill, vocal or breakdown introduces conflict.

**Reject if:** a pre-drop pause changes either count, both full bass arrangements remain, or the combined break pattern becomes unreadable. **Alternative:** C04, a clean replacement that avoids layering. Two simultaneous drops are not inherently more energetic than one well-presented drop.

### R05. Simple wordplay cut

**Assumptions:** A ends a clear phrase on a salient word and B begins a recognizable related phrase using that word. The actual recorded words and times have been verified. **Cards:** W01, C01, F10.

Keep enough preceding A context for the connection to register. Choose whether to replace the shared word, repeat it, or overlap it as an intentional echo; those are different edits. Cue B with its needed consonant/pickup, align the intended stress, and remove A's competing lead. Let B's following phrase confirm the destination.

**Reject if:** the relationship only makes sense on a transcript, the match uses a generic unstressed word, or a timing correction needed for the word breaks the groove. **Project qualification:** mixed-language wordplay remains blocked under current MVP policy. This is a recipe for future research, not a new enabled move.

### R06. Toneplay reveal

**Assumptions:** a clean pitched sound can be triggered at the notes needed to reproduce B's short recognizable motif. The source's tonal behavior and B's target notes are verified. **Cards:** N01/N02, N09.

Prepare the sample and intervals; specify note-on timing and stop/release behavior. Perform a concise motif over a sparse enough bed, then launch B where its authentic motif continues the idea. Remove or resolve the performed notes so they do not collide with B's melody. Compare the performance at its actual pitch shifts, not its native sample alone.

**Reject if:** sample attacks obscure the target rhythm, the motif cannot be recognized without explanation, or needed transpositions sound distracting. **Implementation need:** note sequences, per-trigger source positions and pitch control; neither a same-key pair nor the current downbeat-only cut schema is sufficient.

### R07. Vocal over instrumental, then full-track reveal

**Assumptions:** A contributes instrumental support; B contributes a clean vocal that fits A's local harmony and rhythm. At a later event, B's full backing should replace A. **Cards:** M01, M10, B05.

Align B's complete vocal phrase over A's backing. Keep exactly one intended B vocal path active. At the reveal, align B's full mix with the already-playing B stem, transfer the backing, and control any shared vocal duplication during the change. Continue at the correct B source position, with a postcondition for native tempo and gain if restoration is desired.

**Reject if:** B's full mix has a different edit, the stem reconstruction makes the voice jump in timbre/level, or A's bass conflicts before the reveal. **Implementation need:** stem-specific buses and a master/stem substitution strategy. Existing separated files alone do not make this an implemented capability.

### R08. Live-drum short blend

**Assumptions:** A and B have human timing; a four-bar local region can be aligned acceptably, but long-range drift is present. **Cards:** F04/F05, B03, C09.

Measure/monitor local timing at the intended window, match the relevant pulse, and begin the short overlap where both grooves are stable. Use restrained correction rather than straightening every swung subdivision. Transfer ownership at the intended fill/cadence and end the dual-drum region promptly.

**Reject if:** stable local alignment cannot be established or the correction sounds more intrusive than a cut. **Alternative:** a fill substitution, natural ending or beatless connection. The technically ambitious solution should not automatically outrank the musical one.

### R09. Beatless harmonic bridge

**Assumptions:** A's outro pad and B's introduction have compatible tonal behavior, but their drum clocks are unsuitable for overlap. **Cards:** B11, H07, T08.

Wait until A's relevant percussion has genuinely left, including repeats and arpeggios that might still imply a rate. Introduce B's nonpercussive material with a controlled harmonic overlap. Retire A before B's new drum pattern establishes. Keep enough sonic identity or a clear arc that the bridge does not feel like an accidental disappearance.

**Reject if:** two apparent “pads” contain strongly competing tremolo, arpeggio or pitch motion, or B takes too long to resolve for the intended party moment. **Evaluation:** judge the bridge as a framed pulse change, not by continuous kick detection.

### R10. Tempo-loop bridge with explicit clock ownership

**Assumptions:** A is at 110 BPM, B at 124 BPM; C is a clean percussion loop that tolerates the transformation. **Cards:** T04, L13, J09.

1. Align C with A's 110-BPM groove and introduce it as support.
2. Remove A's audible rhythmic content before changing C's rate substantially.
3. Ramp C to 124 BPM using a defined time/beat mapping.
4. Align B to C's settled 124-BPM clock; introduce the desired B passage.
5. Remove C and verify B's actual source position and final level.

**Reject if:** C sounds unnatural under the change, the ramp hides no coherent pulse, or the bridge is a long detour with no artistic benefit. **Implementation need:** a third source and its time map; it is not represented by changing only B's tempo in the current two-deck plan.

### R11. One failed blend, three valid recoveries

**Scenario:** A/B overlap begins to flam because the local map was wrong. Continuing the fade makes the failure worse. **Cards:** F16, L03, C01, E14.

| Condition | Recovery | What must be true |
| --- | --- | --- |
| A remains strong and B has barely been revealed | Remove B and continue A to a safe exit | A has enough usable remaining material |
| B is already recognizable and has a strong next boundary | Commit decisively to B | Its entry can stand alone and A can end intelligibly |
| Neither immediate continuation is suitable | Use a prepared stable A loop or bounded exit into a different candidate | The fallback itself is validated and available |

**Bad recovery:** automatically apply a long echo to the already-flamming mix. That can preserve the error as a loud tail. A safe fallback is conditional on the failure and available material.

### R12. A full-party passage with varied transition purposes

**Hypothetical sequence:** A establishes a groove; B raises familiarity through a short chorus-to-verse handover; C holds the feel with a clean blend; D is a deliberate tempo reset; E gives a longer singalong payoff; a brief E motif teases F; F later delivers the promised groove.

This sequence tests whether the system can create a musical passage rather than independently maximizing six transition scores. Evaluate the whole arc: repeated techniques, payoff timing, genre continuity, listener agency and whether any song has been reduced to a token fragment. No fixed number of bars or tracks defines its ideal shape.

## 21. Selecting songs, overlap, and the handover

### 21.1 Finding the right song is a conditional decision

The DJ is not searching for the track with the smallest total distance from A. The DJ is searching for a destination that serves the session **and** has at least one credible route from the material that is currently playing. Similarity is one route; contrast is another. The relevant questions are:

1. **Why B now?** Does it hold the groove, change chapter, raise recognition, answer a lyric, open another genre, satisfy the listener's steering, or set up C?
2. **Which A and B windows could meet?** Whole-track averages cannot answer this.
3. **Which properties must remain continuous, and which may change?** A bold genre jump can retain lyric meaning or rhythmic impact while abandoning tempo and key continuity.
4. **What is the failure cost?** A surprise in a rehearsed routine has a different risk budget from an uncertain transition in an opening set or a user-requested continuous route.
5. **Is there a simpler valid plan or recovery?** Boldness without a fallback is fragility.

The 2013 Essential Mix study provides one useful but bounded observation: across 114 EDM mixes and its chosen two-minute features, timbral continuity and original ordering differed from randomized controls, while key did not show the same ordering effect [S69]. It does not prove that timbre should dominate every genre or that harmonic clashes are harmless. It does show why a nearest-Camelot policy is too small a model of selection.

### 21.2 The compatibility map

Evaluate each axis in the **actual candidate windows after the proposed transformation**, not once per file:

| Axis | Safer evidence | Recoverable contrast | High-risk collision or unknown |
| --- | --- | --- | --- |
| Pulse and tempo | Stable local beat maps; modest or intentional ratio | Half/double-time relationship, tempo ramp or clean reset | Conflicting pulses, wrong tempo octave, uncontrolled drift |
| Meter and groove | Compatible bar phase, subdivision and swing | Explicit groove reset, percussion bridge, metric reinterpretation | Strong beats mapped to weak beats; incompatible swing during dry overlap |
| Structure | Phrase endpoints and B reveal resolve together | Deliberate fake-out, interruption or asymmetric phrase with preparation | Mid-sentence exit, pickup removed, payoff interrupted accidentally |
| Harmony | Locally compatible pitched material with credible key/chord evidence | Short dissonant impact, common tone, pitch move, percussive or beatless escape | Long exposed clash under uncertain or changing harmony |
| Arrangement and timbre | Complementary density and role occupancy | One timbral world is deliberately replaced by another | Two dominant basses, leads or full arrangements fighting |
| Energy and dynamics | Intended trajectory survives the handover | Framed release, breakdown or impact jump | Accidental hole, unbounded level jump, false drop |
| Vocal and narrative | One lead at a time, or intentional call-and-response | Wordplay, semantic answer, recognizable interruption | Simultaneous unrelated lead vocals or mutilated phrase |
| Scene and session | Fits user direction, recent history and audience state | A meaningful chapter change or bridge to a requested destination | Context is unknown and the jump has no audible reason |
| Technical confidence | Exact versions and anchors verified; renderer can execute | Rehearsed manual override or pre-rendered edit | Low-confidence grid/key/lyrics plus no recovery |

No single column mechanically decides the result. Some axes are **hard feasibility** for a chosen move: a long beat blend needs a trustworthy clock; wordplay needs the actual audible word; a bass swap needs separable or controllable low end. Others are aesthetic tradeoffs. The planner should retain the evidence vector instead of crushing it immediately into one score.

### 21.3 Four risk lanes

These lanes are an SME decision framework, not universal DJ law:

| Lane | Typical evidence | Suitable behavior |
| --- | --- | --- |
| **Safe** | Familiar style corridor; stable compatible pulse; verified phrase windows; complementary roles; local harmony compatible when exposed | Straight blend, bass handover, phrase cut; little explanatory burden |
| **Stretched but controlled** | One material contrast, while several other anchors remain strong | Shorter overlap, selective EQ, loop or percussion bridge, planned key/tempo movement |
| **Bold with an audible reason** | Cross-genre, large tempo/key/texture change, but a clear lyric, sample, motif, impact, narrative or deliberately framed reset makes the relationship legible | Wordplay/toneplay cut, sample-source reveal, breakdown bridge, prepared edit, third-track corridor |
| **Unsupported** | Several uncertain or conflicting axes; no clear anchor; dense overlap; no validated execution or fallback | Do not force it: continue A, choose another B, insert a bridge, or expose an unavailable state |

A useful conceptual risk model is:

`transition_risk = collision_exposure + transformation_cost + analysis_uncertainty + contextual_cost - verified_anchors - recovery_value`

This is not a calibrated formula. It names what an eventual model must learn. **Collision exposure** grows with the duration and salience of simultaneous incompatible roles. **Transformation cost** includes audible time-stretch, pitch, separation and effect artifacts. **Contextual cost** is higher when continuity is expected or audience knowledge is weak. A 200-millisecond clash under an intentional impact is different from sixteen bars of competing vocals.

### 21.4 When to stay within genre and adjacent Camelot codes

Stay in the safer corridor when:

- the objective is continuity rather than surprise;
- the intended technique exposes both tracks' pitched and rhythmic material for many bars;
- the audience, room or user tolerance is unknown;
- the set is establishing trust, supporting another performer or recovering from a weak direction;
- analysis confidence is merely adequate and there has been no rehearsal or listening check;
- the tracks have dense arrangements, so small compatibility errors remain exposed;
- the system has no robust fallback once B is launched.

In those conditions, related style, compatible groove, limited tempo transformation, and same/relative/adjacent Camelot relationships can shrink the search space. The Camelot Wheel is a convenient encoding of several related-key moves [S04]. It is **not** proof that two tracks can share a long overlap. The tag may be wrong or low-confidence; a track may change key or use ambiguous/modal harmony; the chosen windows may carry different chords; two vocals can clash while both songs have the same key; keylock and pitch processing can change the rendered evidence [S05], [S06]. Require more harmonic certainty as the amount, salience and duration of pitched overlap increase.

Genre is likewise a prior, not permission. Same-genre records often share production language, phrase conventions and tempo range, which makes their usable windows easier to find. They can still have incompatible swing, bass tuning, vocal density, energy shape or phrase exceptions. A system should therefore use genre/style to retrieve candidates and set priors, then inspect the windows.

### 21.5 When to be bold

Bold movement is justified when the contrast performs a clear job and the plan contains enough anchors to survive it. Good conditions include:

- the user deliberately requests exploration or a destination outside the current corridor;
- a shared word, completed sentence, sample, artist reference, melody, note, countdown or rhythmic impact is plainly audible;
- a breakdown, silence, natural ending, echo tail, brake or edit creates a boundary at which the old clock/harmony no longer claims continuity;
- a bridge track, remix, original/sample pair or third source preserves one relationship while another changes;
- the room already trusts the DJ and the contrast supplies needed release or a new chapter;
- the transition has been prepared, rendered or rehearsed, and a clean recovery is available.

As a planning heuristic, a bold dry transition should have either **(a) one strong structural anchor plus one strong perceptual/narrative anchor, or (b) an unmistakably framed reset**. This two-anchor rule is a conservative project proposal, not a historical convention. Examples: a completed vocal phrase plus a shared word; a phrase boundary plus a recognizable sample; a breakdown plus a rhythmically congruent pickup. Merely finding similar metadata or matching one lyric token is not enough.

The bolder the destination, the less the transition should pretend to be a conventional seamless blend unless the local audio genuinely supports one. Wordplay can connect opposite genres precisely because it makes a quick semantic switch; it does not magically make their bass, harmony and groove safe to overlap. A third-record corridor may be more musical than forcing the direct pair.

### 21.6 Overlap is an available musical window, not a preset

Define at least two intervals:

- **Dry overlap:** B's first dry audible material to A's last dry audible material.
- **Residual overlap:** any A effect tail, reverb, echo or held sample continuing after the dry handover.

The overlap length is the intersection of what A can relinquish and what B can introduce while the intended roles remain intelligible. It is not automatically half the crossfade and not always the distance between track-boundary annotations. Real-world mix research found peaks at multiples of 32 beats in its dance-music corpus, consistent with phrase-aware cueing [S37]. That is a distribution of practice, not a command to use 32 bars; **32 beats in 4/4 are eight bars**. The same research found substantial, not perfect, cue agreement among DJs, which is evidence for shared structure and creative alternatives rather than one exact answer.

Useful starting search bands are:

| Dry overlap | Often useful for | Main danger |
| --- | --- | --- |
| **0 bars** | Clean cut, wordplay, drop replacement, natural end; an FX tail may still continue | Level/energy discontinuity or truncated pickup |
| **1-2 bars** | Impact switch, fill substitution, dense pop quick mix | Sounds accidental if not tied to a turnaround |
| **4 bars** | Short intro, vocal-dense tracks, rapid genre handover | Insufficient time to establish B or release A |
| **8 bars** | Common phrase blend, early/late bass exchange, many dance/pop windows | Fixed grid can miss extra bars or incoming vocals |
| **16 bars** | Sparse extended intros/outros, gradual role transfer | Prolonged harmonic/vocal/bass exposure |
| **32+ bars** | Minimal/progressive layering, texture construction, multi-deck arrangements | Narrative stagnation, drift and accumulated collision |

These are enumeration seeds. An actual phrase might be 6, 10 or 12 bars, include a pickup, or change meter. Candidate endpoints should come from detected and verified musical events; powers of two help search, but must not overwrite the recording.

### 21.7 Deriving overlap length and internal handovers

For every candidate pair of exit and entry anchors:

1. **List A's obligations.** Last complete vocal thought, expected drop/chorus payoff, loopable material, next fill, earliest acceptable release and latest safe exit.
2. **List B's requirements.** Pickup onset, first stable clock, first useful groove, vocal/lead arrival, bass entry, drop, and how long the introduction needs to make that event feel earned.
3. **Choose the target reveal.** Decide where B should become narratively dominant. Count backward through B to obtain its launch; do not start at file zero merely because it exists.
4. **Enumerate structural lengths.** Try zero overlap and actual phrase/section distances around 1, 2, 4, 8, 16 and longer-bar hypotheses where the music supports them.
5. **Create a role-occupancy timeline.** At beat/bar resolution record pulse, low end, lead vocal, other lead, harmony, texture, density and confidence for both sources after transformation.
6. **Assign handovers.** Every salient role should have an intended owner, a controlled exchange, or a deliberate interval of shared ownership. A single crossfader curve is not that plan.
7. **Reject impossible exposure.** Remove candidates that cut syllables, erase pickups, map the wrong strong beats, exceed processing limits, collide in irreplaceable roles or leave no valid B continuation.
8. **Score the survivors by intention.** Prefer the shortest overlap that fully communicates the intended handover unless extended layering itself is the musical point. Longer is not automatically smoother.
9. **Render, re-analyze and listen.** Confirm the full transition and enough native B afterward. If a candidate fails, repair the relevant decision—cue, length, role transfer, technique or destination—instead of moving unrelated weights.

An implementation may estimate a salience-weighted collision exposure:

`exposure(role) = integral overlap_probability(role, t) * salience_A(role, t) * salience_B(role, t) dt`

This is a modeling suggestion. It should distinguish intentional call-and-response from unplanned simultaneity and must retain uncertainty. The goal is not to prohibit overlap, but to make its audible cost explicit.

### 21.8 Common role-transfer topologies

| Topology | When it fits | Typical internal schedule | Failure to test |
| --- | --- | --- | --- |
| Simple subtractive fade | Both windows are sparse and complementary | B texture/pulse rises while A as a whole recedes | Low-end summation and a hollow midpoint |
| Early bass swap | B's bass defines its groove; A's upper material can remain | Exchange low end near B's first stable phrase, then fade A lead/texture later | B bass arrives before its kick or phrase makes sense |
| Midpoint bass swap | Symmetrical dance blend with stable intros/outros | Establish B drums/highs, exchange lows at a phrase event, release A | Treating arithmetic half as musical event |
| Late bass swap | A bass carries tension while B teases percussion/texture | Keep A lows, introduce B upper layer, transfer lows at B reveal | Two drops arrive without enough preparation |
| Vocal replacement | A phrase completes and B pickup/lead answers | Cut or duck A lead before B lead; other roles may overlap | Missing consonant, simultaneous unrelated lines |
| Drum/percussion bridge | Harmony or tempo is risky but rhythm can connect | Loop or isolate percussion, change other roles behind it, release bridge | Bridge implies the wrong pulse or swing |
| Stem-led re-orchestration | Clean stems and compatible local content exist | Transfer drums, bass, harmony and vocals on separate events | Separation bleed, phase artifacts and no single narrative owner |
| FX-tail handover | Dry material should not overlap | Stop/filter A, carry a bounded tail under B's start | Tail rhythm/key masks B or outlasts the promised reset |

“Bass swap early” should therefore mean early **relative to the overall overlap but on a verified low-end/phrase event**, not “at 25% because that is the preset.” Similarly, cutting A's vocal to use B's vocal is justified by completed/intentional language and B's pickup, not merely by a vocal-activity bit changing from 1 to 0.

### 21.9 A practical decision procedure

1. **Establish the intention.** Hold the groove, raise intensity, lower intensity, introduce a new feel, deliver recognition, tell a story, perform a routine, or close.
2. **Choose a risk lane.** Decide how much continuity, contrast and uncertainty this context can carry.
3. **Inspect the remaining A passage.** What must finish; what can repeat; where is the next credible exit; how much useful time remains?
4. **Inspect B's usable entries.** Its file start is one candidate among several. Identify the first meaningful groove, vocal pickup, hook, drop and later continuation.
5. **Test simultaneous compatibility.** Local timing, low end, harmony, leads, density and processing. The longer and denser the overlap, the stronger the evidence required.
6. **Choose an overlap topology and family.** Compatible roles suggest blend/layering; sparse space suggests a tonal bridge; collision suggests a short structural switch; a large clock change suggests a reset or prepared bridge.
7. **Add a creative link only when it earns its place.** A word, motif or sample relationship should improve the audible transition, not merely its explanation.
8. **Specify events, transformations and postconditions.** Include every audible layer, clock and recovery state.
9. **Render or audition multiple viable variants.** Compare a strong simple baseline, not only elaborate versions.
10. **Abstain when needed.** Some pairs should be declined, rerouted through C or deferred until analysis is corrected.

### 21.10 Move-selection matrix

| Evidence in the selected windows | Candidate approach | Additional check |
| --- | --- | --- |
| Stable aligned grooves, complementary lead content | B01-B08 | Entire overlap and future competing events |
| Compatible atmosphere, no competing pulse | B11-B12 | Residual rhythm, pitch tails and resolution |
| Dense competing leads but a clear phrase boundary | C01-C03, C07-C08 | Complete words and adequate B arrival |
| Strong buildup plus a suitable new drop | C04 or C06 | Do not confuse section loudness with drop identity |
| Two genuinely complementary drops | C05 | Joint arrangement, one controlled low-end plan |
| Large tempo/feel change with a strong destination | T08, E08/E14 or a natural ending | Old clock/tail should not undermine the new one |
| Strong lyric/phonetic relationship and verified timing | W01-W10 | Meaning, stress and project eligibility |
| Isolated notes and a known target motif | N01-N02 | Pitch sequence, rhythmic recognizability, timbre |
| Suitable stems plus harmonic/rhythmic fit | M01-M12 | Available independent parts and artifacts |
| Low-confidence grid but useful nonrhythmic windows | B11, C11, T12 | Do not invent a confident beat map |
| No musically plausible path for the requested moment | Continue A, choose another B, insert C, or show unavailable state | A fallback must itself be viable |

### 21.11 Parameter guidance without false universals

| Parameter | Useful way to choose it | What would make a rigid constant wrong |
| --- | --- | --- |
| Overlap length | Complete compatible units between chosen anchors | Short intro, live drift, extra bar, pickup or arriving vocal |
| Bass-swap time | Verified phrase/drop/low-end event and intended owner | Arbitrary fade fraction misses the impact or swaps into silence |
| Vocal handover | Completed/intentional A phrase plus preserved B pickup | Binary vocal activity cannot certify a complete sentence |
| Gain curve | Material correlation, density and desired dominance | Universal equal-power curve can boost correlated material |
| EQ depth/band | Source spectrum, mixer model and role ownership | One crossover cannot isolate every kick/bass/vocal |
| Filter sweep | Purpose, source material and resonance behavior | Wide sweep can remove the only useful groove |
| Echo length | Captured event, local clock and incoming arrangement | Old rhythm may fight the new tempo |
| Reverb decay | Space needed before/under B's lead | Long low-end tails can mask the first drop |
| Brake duration | Gesture and room for the next event | Long brake can mutilate a lyric or lose momentum |
| Tempo change | Metrical mapping, source tolerance and intended feel | Percentage alone says nothing about tempo octave or vocal artifacts |
| Pitch shift | Local harmonic need and timbral tolerance | Same shift behaves differently on voice, drums and pads |
| Exit position | Delivered payoff and session style | “Leave by halfway” can violate a long intro or beloved chorus |

**Linear versus equal-power fades:** for uncorrelated signals, keeping squared gains approximately constant can help maintain average power. At the midpoint, gains of about 0.707 each give that relationship. For identical in-phase signals those gains sum to about 1.414, approximately +3 dB; gains of 0.5 each reproduce the original level. Other correlations produce other behavior. This elementary signal-sum example explains why a curve label cannot guarantee a level result.

For two identical in-phase sources at unity gain, amplitudes sum to 2x (about +6 dB). For two uncorrelated sources of equal average power at unity gain, expected power sums to 2x (about +3 dB). Real tracks change correlation over time and frequency. Preserve headroom and measure the actual result rather than relying on these idealized cases.

## 22. Translating DJ judgment and beatmatching into Route DJ

This entire section is **proposal and interpretation**. It describes useful musical requirements without selecting a new architecture, changing the approved work order or claiming that the current engine implements them.

### 22.1 Can a waveform tell software exactly how to beatmatch?

An MP3 or other decoded audio waveform contains enough acoustic evidence to **estimate** beats, tempo, downbeats, meter, local drift and likely subdivisions. It does not always contain one uniquely correct human interpretation. Syncopation, sparse intros, pickups, breakdowns, swung rhythms, half-time/double-time feels, changing meter, live timing and beatless passages can support competing pulse hypotheses. Music-cognition and MIR evaluation both recognize metrical ambiguity; a system that emits one BPM and one grid without alternatives hides that ambiguity [S70].

Therefore:

- **Yes:** software can beatmatch many recordings precisely enough for professional-sounding transitions, especially stable, percussive, regular material.
- **No:** the waveform cannot guarantee one exact musical “one,” tempo octave or phrase interpretation for every recording without uncertainty, contextual evidence or human correction.
- **Crucially:** BPM equality is not beatmatching. The system must choose a metrical level, align phase, align the intended strong beats/downbeats, maintain that relationship through the overlap, and respect the musical phrases.

Modern beat/downbeat systems are strong but not infallible. Beat This reports high accuracy across diverse training material while explicitly noting failures on difficult/underrepresented genres and weaker continuity behavior [S71]. Earlier automatic-DJ research identified beat/downbeat errors as a primary transition bottleneck [S67]. A 2009 automatic-mixing study already isolated half/double-tempo mistakes and strong-beat-to-weak-beat alignment as failure modes [S73]. Better models reduce these errors; they do not turn them into impossible states.

### 22.2 What must be inferred from the audio

The minimum useful rhythmic representation is not a scalar BPM. It is a set of local, confidence-bearing hypotheses:

| Quantity | Why it matters | Common ambiguity |
| --- | --- | --- |
| Beat activation/onset evidence | Candidate pulse events | Vocal/consonant or hi-hat onset mistaken for beat |
| Beat times | Phase and local interval | Missing/doubled events; expressive timing |
| Tempo curve | Rate and drift | Global average hides local ramp or live drift |
| Subdivision/tatum | Relates fast surface to slower tactus | 70/140 interpretation; triplet versus straight subdivision |
| Downbeats | Bar phase and strong-beat alignment | Loud kick is not always beat one |
| Meter and changes | Beats per bar and grouping | 3/4, 6/8, 4/4 half-time, inserted/short bar |
| Phrase/section anchors | Musical launch and reveal | Fixed eight-bar grid misses extra bar or pickup |
| Groove/microtiming | Swing and bodily feel | Quantizing expressive offsets can worsen the groove |
| Confidence and alternatives | Controls plan risk and fallback | A single forced grid looks falsely exact |

Joint models can benefit from sharing beat, downbeat and functional-structure evidence, and demixed instrument channels can expose cues hidden in the full mixture [S72]. This does not mean a single all-in-one network must be adopted. It establishes that pulse, meter and structure inform one another and should be checked together.

### 22.3 A robust analysis-to-render pipeline

1. **Decode the exact recording to PCM.** Preserve sample rate/time mapping, encoder delay where relevant, duration and content hash. A title or streaming metadata BPM is not the source of truth.
2. **Create complementary evidence channels.** Analyze the full mix plus useful percussive/harmonic or separated channels when available. A kick-poor intro may reveal meter through chord changes; a dense chorus may reveal pulse better in drums.
3. **Estimate activations, not only events.** Retain beat/downbeat probabilities or comparable evidence before peak selection. Hard event lists discard useful alternatives.
4. **Decode multiple metrical paths.** Produce candidate beat periods, phases, tempo octaves, meters and downbeat phases with local confidence. Include plausible half/double relationships rather than repairing them after a single forced answer.
5. **Segment by clock behavior.** Identify stable regions, gradual drift, abrupt tempo changes and beatless/uncertain regions. Do not extrapolate a stable chorus backward across a free-time intro without evidence.
6. **Cross-check musical structure.** Repetition, harmonic change, drum fills, vocal boundaries and section novelty can confirm or challenge the selected downbeat/phrase path.
7. **Choose a mapping for the proposed windows.** The correct hypothesis is conditional on the intended transition. A half-time bridge can use a different metrical relationship from a straight four-on-the-floor blend.
8. **Construct an explicit source-time map.** Align selected anchors and define whether tempo is constant, ramped or piecewise. Keep pitch policy independent.
9. **Render with a material-appropriate algorithm.** Time stretching, resampling and keylock have different artifact profiles; control latency/padding and output duration [S13], [S14].
10. **Re-analyze the rendered sources and mix.** Measure phase error and drift throughout the overlap, not only at its first beat. Verify A and B separately when both play, because the mixed waveform may conceal a trainwreck.
11. **Audition uncertain/high-impact cases and preserve overrides.** A corrected grid, meter or phrase anchor should be versioned evidence tied to the exact recording.

This pipeline uses learned models where they help and explicit musical constraints where violations are unambiguous. It does not hardcode a transition for each song pair.

### 22.4 Preventing half/double-tempo and strong/weak-beat errors

Suppose the selected A pulse has period `T_A` seconds and B's candidate annotated beat period is `T_B`. Let `q` be how many A beat intervals one B annotated beat is intended to occupy. For a straight mapping, `q = 1`. For a 70-BPM half-time B under a 140-BPM A, `q = 2`: one B beat spans two A beats, while B's subdivisions may coincide with A's faster pulse. If source time advances at speed `s` per output second, the constant-rate mapping is:

`s = T_B / (q * T_A) = BPM_A / (q * BPM_B)`

With A at 140 and B at 70, choosing `q = 2` gives `s = 1`; B need not be sped up by 100%. Choosing `q = 1` would produce the destructive two-times adjustment the question warns about. For the reverse direction, the corresponding ratio hypothesis maps the fast track's two beats against one slower beat where musically appropriate.

The arithmetic only sets rate. The algorithm must also test:

- whether the chosen pulse level is the listener's likely tactus or a useful intentional reinterpretation;
- whether downbeat one meets downbeat one, or another explicitly intended bar relationship;
- whether the bar spans agree under the selected ratio;
- whether kicks/snares and strong/weak accents reinforce rather than contradict the mapping;
- whether phrases resolve on compatible boundaries;
- whether the groove remains meaningful after the transformation.

Keep several hypotheses such as `{0.5x, 1x, 2x}` plus their meter/phase variants until window and structure evidence select among them. These ratios are useful candidates, not a complete hardcoded theory; compound meter, triplet pulse and other metric relationships may require different ratios. Recent context-aware decoding research explicitly models competing half/double-tempo interpretations, supporting the value of hypothesis retention while remaining an emerging preprint rather than a project mandate [S76].

### 22.5 Instant beatmatching

“Instant” means the incoming source is already mapped to the selected session clock before it becomes audible. A robust procedure is:

1. choose A's reference beat/downbeat and B's target beat/downbeat;
2. choose the metrical ratio and target tempo from local evidence;
3. calculate the time mapping and transformed B launch time, including any pickup before its downbeat;
4. start/seek B inaudibly early enough to absorb processing latency if needed;
5. align the selected anchors sample-accurately in output time;
6. bring B in at the mapped rate, then monitor beat-phase residuals across the full overlap;
7. restore B toward native tempo only when the audible musical plan permits it, or keep the session at the new tempo.

The phase residual at matched event `i` can be represented as `e_i = t_output(B_i) - t_target(A_i)`. A constant nonzero `e_i` is an offset; an error that grows approximately linearly is rate mismatch; a nonlinear curve suggests local tempo variation, wrong events, or warp errors. This implements the human distinction in F04 between nudging phase and correcting tempo.

Do not align only the first kick. Require several beats/bars in the actual overlap, downbeat consistency, and the intended phrase relationship. If the source contains live drift, a piecewise map may align musically important anchors while preserving some microtiming instead of forcing every transient to a rigid grid.

### 22.6 Gradual beatmatching and tempo migration

A gradual transition changes one or both source clocks while the listener can hear them. The system must schedule **phase**, not merely interpolate BPM labels. Choose start and end tempo/phase constraints, then integrate the rate curve to ensure the promised future beats arrive at their anchors. If `r(t)` is source-time advance per output second, its accumulated source position is the integral of `r(t)`; a curve with attractive endpoints can still miss every intermediate beat if the integral is wrong.

Three common policies are:

| Policy | Use | Risk |
| --- | --- | --- |
| Hold A; pre-match B | Standard overlap; B enters already synchronized | B may be far from native tempo or smear |
| Migrate A toward B before/through entry | Tempo journey is part of the set | Dancers hear acceleration; A vocal/timbre changes |
| Meet at an intermediate tempo, then release B | Shares transformation cost | Two moving clocks are harder to verify and may sound indecisive |

Place audible ramps in passages that tolerate them: percussion, sustained textures, breakdowns or deliberately designed tempo-transition material. Avoid changing rate across exposed vocal consonants, pitch-sensitive solos or a groove whose swing collapses under warping unless that deformation is wanted. Compare keylocked and varispeed behavior. Large changes may be better expressed as T08 reset, a loop bridge, a prepared edit or a different destination.

At the end of an overlap, the incoming source's native continuation must remain sample/time-map consistent. A planner that stretches B during the blend and then splices into native B without reconciling source position can repeat or skip material even when the overlap itself sounds synchronized.

### 22.7 What resources are needed without pair-specific hardcoding

For a scalable system, the essential resources are:

- decoded exact audio and reproducible content hashes;
- beat/downbeat activation models trained across the relevant genres, plus local confidence;
- multiple tempo/meter/phase hypotheses rather than only one BPM tag;
- structure, vocal/pickup and role-occupancy evidence;
- source separation or percussive/harmonic views where useful, without assuming stems are artifact-free;
- a quality-aware time-stretch/resampling engine with explicit source/output maps;
- user or curator grid/phrase overrides for the uncertain tail;
- a corpus of verified transitions and meaningful near misses;
- rendered-audio critics for timing, clipping, level, bass and vocal faults;
- pairwise human judgments for taste and context, including “both bad” and abstention;
- held-out songs, versions, genres and transition contexts for evaluation.

“Without hardcoding” should not mean “without musical structure.” Learned systems still encode priors through their data and architecture. The better goal is to avoid brittle song-specific rules while using interpretable constraints for facts that should not be violated: source bounds, event ordering, complete pickup, one declared clock mapping, finite headroom and reproducible postconditions. The algorithm can learn which valid plan is preferred; it should not have to relearn that an out-of-file cue cannot render.

For Route DJ specifically, the inspected `beats` analyzer currently produces one Beat This beat/downbeat path, a fitted BPM, interval spread, inferred beats per bar and meter consistency. Structure adds a novelty analysis and an eight-bar grid. `rule-2` folds half/double tempo in pair scoring and the critic tolerates octave-related beat intervals. Those are useful safeguards, but they are not the multi-hypothesis, locally verified metrical representation described above. This is a capability boundary, not a criticism of a completed experiment.

### 22.8 Separate four decisions

| Decision | Musical question | Required evidence |
| --- | --- | --- |
| Destination | Why this next song in this session? | User direction, familiarity, style, mood, history and available routes |
| Window | Which part of A should meet which part of B? | Local structure, cues, vocals, pulse, harmony and remaining time |
| Gesture | What should the listener hear happen? | Blend, replacement, reset, lyric link, motif, mashup or other declared intent |
| Execution | Can that gesture be rendered convincingly? | Transformations, routing, source maps, quality and final state |

A failure at one level should not automatically be “fixed” with weights at another. Poor source timing needs a timing correction; a bad pair needs another destination or bridge; an unsuitable long overlap may need a cut; an unwanted loudness step needs gain treatment. A scalar score can conceal these distinctions unless named evidence accompanies it.

### 22.9 Feature requirements by technique family

| Family | Minimum useful evidence | Additional evidence for stronger confidence |
| --- | --- | --- |
| Structural cut | Exact recording, meaningful entry/exit, level, pickup | Lyric completion, transient/tail handling, hook context |
| Beat blend | Reliable local beat map and compatible phrase windows | Drum/bass separation, groove descriptors, future events |
| Bass swap | Actual low-band content and target event | Kick versus bass roles, bass notes and onset interaction |
| Filter/FX exit | Correct routing and bounded source/tail | Tail rhythm/harmony, masking and perceptual level |
| Tempo migration | Exact rate map and source duration | Material-dependent quality score and independent clock checks |
| Wordplay | Verified audible word/phrase and timing | Phonemes, stress, meaning, recognizability and timing interval |
| Toneplay | Clean pitched samples and target notes/rhythm | Attack/decay control, polyphony, timbral acceptance |
| Vocal mashup | Usable stems plus local phrase/pitch fit | Chords, vocal articulation, ad-libs, reconstruction quality |
| Drum/bass stem swap | Independent semantic parts | Bleed/artifacts, kick/bass compatibility and joint rendering |
| Scratch/juggle | Bidirectional source trajectories and gain pattern | Verified notation/performance, expressive dynamics and phrase context |
| Programming | Session history and user's direction | Context-specific preference and short future-route assessment |

### 22.10 A source-time model that reflects the music

For each active source, maintain an explicit mapping from **output time** to **source time**, and define pitch behavior separately. A source can stop, repeat, reverse, accelerate or jump. The mapping may be piecewise and need not be monotonic for scratches/loops. Track-native seconds, track beat coordinates and session beat coordinates are different quantities.

For a simple forward-only source at playback rate `r(t)`, its source position advances according to `source_position(t) = initial_source_position + integral(r(t) dt)`, using consistent units. Time-stretch/pitch algorithms may introduce latency, padding or finite-buffer effects; the musical mapping must be verified against the resulting audio, not assumed from array lengths. The principles matter directly to ENG-037 and ENG-038.

### 22.11 Proposed recipe record

The following YAML is an **illustrative annotation shape**, not valid `rdj` input or an approved schema migration. Values are hypothetical. Empty or unknown evidence should remain explicit; a machine should not fabricate confidence because a field is required.

```yaml
record_type: research_recipe_example
status: hypothesis_not_listened
handbook_techniques: [B01, B05, C07]
intent: preserve_groove_then_reveal_new_vocal
sources:
  A:
    recording_id: example_A
    content_hash: required_before_execution
    role_before_switch: lead_and_rhythm
  B:
    recording_id: example_B
    content_hash: required_before_execution
    role_after_switch: lead_and_rhythm
clock:
  reference: explicit_session_clock
  bpm: 120
  meter: [4, 4]
  zero_event: musical_switch
events:
  B_first_audible: {beat: -32}
  A_last_lead: {beat: -1, confidence: unknown}
  B_pickup: {beat: -0.5, confidence: unknown}
  bass_handover: {beat: 0}
  B_main_phrase: {beat: 0}
  A_last_dry: {beat: 32}
  A_tail_end: {beat: 32}
transformations:
  tempo_mapping: required_for_each_source
  pitch_policy: preserve_pitch_unless_explicitly_changed
  gain_and_eq_curves: required_for_actual_render
postconditions:
  audible_sources: [B]
  source_B_position: computed_from_verified_time_map
  leftover_loops: none
  leftover_A_tails: none
evidence:
  source_versions_verified: false
  beat_maps_verified: false
  phrase_roles_verified: false
  vocal_completion_verified: false
  render_listened: false
fallback:
  policy: choose_only_an_independently_validated_alternative
```

This record separates **what the plan intends**, **what data supports it**, and **what has actually been checked**. It should not quietly replace the current schema's beat-zero convention. Any future schema must identify event clocks unambiguously, specify every audible source, version its behavior and preserve reproducibility under D10.

### 22.12 Capability ladder, not an imposed roadmap

| Existing project item | Musical question this reference helps answer | Relevant sections |
| --- | --- | --- |
| ENG-030, planner quality | Are the chosen windows and handovers meaningful? | 4-7, 19-21, 23 |
| ENG-033, critic | What faults can audio checks detect, and which depend on intention? | 8, 10, 21, 23 |
| ENG-037, wider-tempo blends | Are actual transformed beats aligned through the entire overlap? | 5, 10, 22.1-22.7, 22.10, 25 |
| ENG-038, clips/player overlaps | Does the preview include the full blend and restore B correctly? | 20, 22.10, 23.5 |
| ENG-039, song choice | Does a technically viable pair serve the session? | 17, 19, 21, 23 |
| ENG-011, wordplay/toneplay | Can the exact words/notes form the intended audible connection? | 12-13, 24 |
| ENG-014 and future stem work | Which independent parts are available and how should they exchange? | 9, 14, 22.2 |
| ENG-008/009, reference extraction | What can a reel actually establish about the performance? | 24 |
| D13 arena and learning | What are voters comparing and what bias enters the result? | 23-24 |

The project already prioritizes convincing core transitions. The catalogue's wider possibilities should inform later experiments without being mistaken for a request to implement all 177 entries.

### 22.13 What computational research contributes

The following summaries deliberately distinguish a paper's scope from the handbook's inference.

| Work | Direct contribution supported by the source | Appropriate lesson for Route DJ | Limit |
| --- | --- | --- | --- |
| Cliff, *Hang the DJ* (2000) [S65] | Separates track sequencing and tempo trajectory from beatmatched transition construction | Set-level direction and local joining are different problems | Early dance-music framework; no claim of today's broad musical adequacy |
| Ishizaki et al., automatic tempo adjustment (2009) [S73] | Models tempo/beat adjustment and explicitly addresses half/double-tempo and strong/weak-beat errors | Tempo octave and bar-phase hypotheses must be resolved before stretching | Small historical listening design and simplified transition assumptions do not define current listener comfort |
| Kell and Tzanetakis, EDM selection/order analysis (2013) [S69] | Finds timbre and original ordering effects in 114 Essential Mix sets under its features | Candidate choice should include timbre and route order, not only key/BPM | EDM corpus, two-minute excerpts and older features; not a universal weight ranking |
| Liebman et al., DJ-MC (2014) [S75] | Learns personalized preferences over songs and transitions as a sequential problem | Feedback should consider route context rather than independent song likes | Playlist recommendation, not rendered DJ-technique control |
| Davies et al., *AutoMashUpper* (2014) [S66] | Estimates phrase-local mashability using harmonic, rhythmic and spectral considerations; allows user modification | Evaluate local combinations and keep human choice | Assumes approximately stable tempo and 4/4; score does not guarantee the listener's single best choice |
| Bittner et al., *Automatic Playlist Sequencing and Transitions* (2017) [S67] | Frames sequence ordering and transition construction as separate computational problems | A route objective need not be identical to a pair-transition objective | Prepared-playlist research does not establish universal club behavior |
| Vande Veire and De Bie (2018) [S36] | Integrates structure, style, vocal-clash avoidance and several D&B transition types | Genre-specific assumptions can make systems useful within a defined domain | D&B evaluation should not be generalized to pop, live drums or semantic routines |
| Kim et al., real-world DJ mix analysis (2020) [S37] | Aligns mixes to source tracks and examines tempo/key changes and transition lengths | Real mixes can reveal distributions of practice | Estimated alignment and sampled scenes leave bias and uncertainty |
| Böck and Davies, joint rhythm estimation (2020) [S70] | Treats tempo, beat and downbeat as related metrical levels and discusses ambiguous interpretations | Retain metrical confidence/alternatives instead of equating BPM with a verified grid | Research benchmarks do not certify a project's exact recordings |
| Zehren et al., cue-point work (2020 preprint) [S38] | Distinguishes suitable transition locations from pair compatibility and defines a musical switch point | Improve event representation and window choice | Focuses on specified EDM/seamless-mixing conditions |
| Kim et al., sub-band reverse engineering (2021) [S68] | Estimates gain trajectories by band from source tracks and a mixed reference | A single crossfade envelope may miss important EQ behavior | Inferring a plausible control curve does not uniquely recover the DJ's physical actions |
| Chen et al., DJtransGAN (2021 preprint / ICASSP 2022) [S42] | Learns constrained EQ/fader control and reports subjective comparisons | Execution control can be learned within a bounded vocabulary | Reported tests do not establish general superiority over all simpler methods; cue/pair suitability remained important |
| Kim and Nam, all-in-one structure analysis (2023) [S72] | Jointly estimates beat/downbeat and functional segments/labels using demixed audio | Rhythm, source roles and structure can provide mutual evidence | Harmonix-focused results do not remove genre and recording uncertainty |
| Kim and Nam, DJ StructFreak (2023 demo) [S40] | Prioritizes structure embeddings and user-selected mix points | User control and structural matching are compatible | Demo abstract is not proof of broad evaluated quality |
| Foscarin et al., Beat This (2024) [S71] | Tracks beats/downbeats without DBN constraints across diverse training data and reports remaining failure/continuity limits | Strong learned beat evidence still needs confidence, local verification and correction | High benchmark accuracy is not exactness on the Route DJ library |
| Zehren et al., interpretable switch-point methods (2024) [S39] | Examines expert annotations and interpretable detection; notes disagreement and midpoint issues | Represent multiple valid boundaries and avoid false exactness | Dataset and annotation rules constrain applicability |
| Zhou et al., MixWeaver (2026) [S41] | Official abstract describes stem-specific template optimization; posted revisions limit claims about abrupt moves and listening evidence | Different transition intentions need different objectives | Full linked PDF was not accessible here; this row relies on the official abstract and post-review notes only |
| Hsu et al., DJustify (2026 preprint) [S74] | Jointly samples track/cue/technique plans and uses rendered-audio checks to repair some failures; controlled cue baseline highlights cue placement | Generate several structured plans, verify the render and repair the failed decision | New pop-focused study; system stayed below its human-DJ condition on pair transitions, and checker repair did not raise average ratings |
| He et al., CASM (2026 preprint) [S76] | Decodes local beat paths while accounting for half/double alternatives and context | Multi-hypothesis postprocessing is a viable direction for tempo-octave ambiguity | Emerging preprint; not independently replicated here or approved for the project |

**Inference from the combined literature:** structure, local roles and controllable execution have repeatedly mattered; none of these papers supplies a complete theory of professional DJ taste. Their distinct objectives explain why “better automix” cannot be evaluated as one universal number. Their existence also means this project can build on decades of explicit computational DJ research rather than rediscovering only BPM-based crossfades.

### 22.14 How an algorithm can learn technique selection

Do not ask one model to map two full songs directly to finished audio and then hope it discovered DJ reasoning. Use a **hierarchical constrained planner** whose learned components rank meaningful alternatives:

1. **Destination retrieval:** propose B candidates from user direction, session history, style/timbre, familiarity, semantics and reachable transition evidence.
2. **Window generation:** enumerate A exits and B entries from local structure, vocals, beats, downbeats, drops, pickups and hooks.
3. **Feasibility gates:** remove plans that require unavailable stems, invalid source time, untrusted clocks, impossible pickups or unsupported processing.
4. **Technique-skeleton generation:** propose several high-level handover topologies—cut, overlap, reset, semantic link, motif link, stem exchange—rather than one winner.
5. **Primitive sequencing:** compile a topology into timed start/stop, gain, EQ, filter, effect, loop, stretch and stem operations with explicit state.
6. **Parameter proposal/search:** choose overlap length, events, curves and tempo mapping through a learned ranker, constrained optimization or both.
7. **Deterministic rendering:** produce audio from the plan so every judgment has an inspectable cause.
8. **Rendered-audio verification:** measure source bounds, phase/drift, vocals, low end, level, clipping and postconditions; repair the specific failed choice.
9. **Preference ranking:** among technically valid renders, use human pairwise judgments and session context to rank musical preference; retain “both bad.”
10. **Set-level lookahead:** ensure the winner does not trap the next transition, repeat the same gesture or violate the listener's selected direction.

This separates **validity** from **taste**. A critic can learn or enforce that two grids drift apart; it cannot infer that a genre jump is emotionally right merely because the waveform is clean. A preference model can favor surprise; it must not be allowed to waive corrupt source timing.

### 22.15 Represent combinations as a transition grammar

A technique name should expand into a legal sequence of actions with preconditions, effects and postconditions. One useful abstract grammar is:

`prepare -> establish_B -> transfer_roles -> release_A -> normalize_B`

Any stage may be empty when the music permits it. Examples:

- **Blend + bass swap:** prepare B at a verified entry -> establish B percussion/texture -> transfer low end at a phrase event -> transfer lead/narrative -> release A -> return B to its intended native/session state.
- **Echo wordplay cut:** isolate/capture A's complete target event -> stop or attenuate A dry signal -> launch B's answering word/pickup -> bound the echo tail -> clear A and restore B.
- **Filter fade + vocal replacement:** establish B without its conflicting lows/lead -> filter/reduce A around the completed vocal phrase -> transfer B vocal and bass on declared events -> remove residual filter/loop state.
- **Tempo-loop bridge:** capture a loop with a trustworthy internal pulse -> establish that loop as temporary clock owner -> migrate its clock or introduce B subdivisions -> release loop on B's downbeat -> verify B continuation.

The planner state should include at least active sources, source positions, local clocks, gains, band/stem ownership, lead/narrative owner, active loops/effects, headroom and confidence. This prevents nonsensical strings such as swapping A's bass after A has stopped, feeding an echo from a muted source, launching B after its pickup, leaving a loop active, or ending with B at a source position that cannot splice into the original.

Technique combination is then a search problem over legal states. Beam search, dynamic programming, sampling with repair, or another planner can explore alternatives; the exact architecture is a later decision. The important requirement is that each partial plan carries musical state and can be rejected before expensive rendering when its preconditions fail.

### 22.16 A staged learning program

| Stage | Training signal | What it should learn | Guard against |
| --- | --- | --- | --- |
| 0. Expert/rule seed | Handbook topology, verified constraints, simple baselines | Legal candidates and interpretable fallbacks | Treating the seed as final taste |
| 1. Corpus reverse engineering | Aligned source tracks and real mixes; inferred cue/curve/stem behavior | Priors over windows, overlap and control shapes | Mistaking one inferred control chain for ground truth [S68] |
| 2. Technique/window supervision | Human annotations with uncertainty and multiple valid labels | Which families and events are plausible | Forcing one DJ choice to be the only answer |
| 3. Contrastive/ranking data | Positive plan versus shifted cue, wrong octave, bad bass swap, vocal clash, or valid alternative | Specific failure sensitivity and relative preference | Trivial negatives that teach only corruption detection |
| 4. Render-and-critic search | Deterministic candidates plus family-specific fault metrics | Parameter repair and robust execution | Optimizing critic proxies until music becomes sterile |
| 5. Blind pairwise preference | Same-pair and cross-pair Arena votes; “both bad”; listener/context fields | Taste among valid alternatives | Level/order/crop bias and conflating song choice with transition |
| 6. Sequential feedback | Route history, explicit steering, skips with context, later satisfaction | Repetition control, personal boldness and multi-song payoff | Unsafe online exploration and misreading absence/skip as dislike |

DJtransGAN demonstrates that EQ/fader trajectories can be learned within a constrained differentiable signal path [S42]. DJustify demonstrates a different pattern: sample structured alternatives, render them, and use acoustic failures to drive targeted repair [S74]. Neither establishes the one architecture Route DJ must use. Together they support keeping the action vocabulary interpretable while learning selection and parameters from data.

The rule planner should remain a strong baseline. A learned model earns adoption only if it improves held-out listening judgments and diagnostic reliability without losing reproducibility, abstention or explainability. Evaluate technique choice, cue choice and parameter execution separately; a better cue can make a plain crossfade beat a sophisticated control model.

### 22.17 Learning safely from Route DJ interaction

The listener's compass choice says which **destination/direction** they preferred among those shown; it does not automatically approve the hidden transition. An Arena vote says which rendered join they preferred under that crop; it may still be influenced by song preference, loudness, order and familiarity. A skip may reject B, the transition, the moment in the set, or an external interruption. Log these outcomes with their candidate set and context rather than converting them to unqualified likes/dislikes.

Use the following protections:

- compare same-pair plans when learning technique/window quality;
- include different-destination comparisons only when learning route preference, and model the additional confounds;
- randomize presentation order and loudness-match fairly;
- retain losing and “both bad” plans, critic faults and plan identities;
- log which candidates were available so selection bias is visible;
- keep held-out tracks, related versions, artists, scenes and sessions;
- measure simple fallback rate and unconditional planner failure, not only quality after critic filtering;
- constrain online exploration to plans already passing integrity gates;
- allow listener-specific boldness while retaining hard technical limits;
- audit whether a learned ranker collapses to one move, one overlap length, familiar tracks or early exits.

Sequential preference research such as DJ-MC supports treating listening as context-dependent rather than a bag of independent song ratings [S75]. Its playlist result does not validate DJ-rendering policy. Route DJ should learn the two levels separately, then test their interaction over complete routes.

## 23. Evaluation and fault diagnosis

### 23.1 Five levels of evaluation

1. **Integrity:** correct files, complete source access, valid decoding, no unintended truncation or corrupt playback.
2. **Execution:** timing, transformations, routing, gain, phase, clicks, tails and splice continuity.
3. **Arrangement:** phrase fit, lead handover, bass/drum ownership, tonal compatibility and density.
4. **Pair/gesture preference:** whether the two passages and chosen move make musical sense to the listener.
5. **Session usefulness:** whether this move advances the desired route at this moment without fatigue, broken promises or lost payoffs.

A critic can be strong at the first two and partial at the third. Human preference is needed for the later levels. Technical checks should make listening more efficient by removing obvious failures and explaining suspected faults, not certify professional quality by themselves.

### 23.2 Diagnostic matrix

| Audible problem | Plausible causes | Evidence that distinguishes them | Better response |
| --- | --- | --- | --- |
| Persistent flam between drums | Beat offset, wrong rate map, source attack difference | Isolated rendered stems/decks; local onset error through time | Fix mapping/phase or shorten overlap |
| Starts aligned, then drifts | Wrong BPM, variable tempo, time-ratio semantics | Error slope and local beat intervals | Correct rate/map; do not keep nudging blindly |
| Correct beats, wrong musical timing | Bar or phrase offset, extra bar, pickup ignored | Structural/vocal events around the change | Move the window or explicitly edit |
| Bass sounds doubled or boomy | Two low-end owners, resonance, phase relation | Band-limited sum and source contributions | Exchange/mute the correct role, adjust EQ/routing |
| Bass disappears unintentionally | Both low bands reduced, sparse B, cancellation | Individual low bands versus summed low band | Change swap or B entry; inspect phase |
| Vocal sentence gets cut | Word/phrase boundary error, premature exit | Exact lyric audio and line completion | Preserve ending or choose another exit |
| Two singers compete | Main vocal or ad-lib overlap | Full vocal activity and relative level | Re-time, stem-remove or shorten overlap |
| Harmony sounds wrong | Wrong key, local chord phase, pitch processing | Transformed local pitched material | Different window, shift, shorter overlap or different pair |
| Transition loses momentum | B sparse intro, weak entry, unplanned gap | Several bars after handover, not only the cut | Enter B at useful material or declare a supported reset |
| Sudden loudness jump | Incorrect local gain, dense overlap, tail accumulation | Short-term level, peak and source contributions | Adjust local gain/curves/routing |
| Beautiful transition, wrong next song | Pair unsuitable for mood, familiarity or direction | Listener/context evidence and session history | Change destination or route |
| B speeds up oddly after a good blend | Inappropriate restoration point/curve | Tempo map through post-overlap bars | Delay, lengthen or rethink restoration |
| End splice clicks or changes timbre | Gain/pitch mismatch, processing latency, stem/master difference | Samples around splice plus before/after spectra | Correct boundary state; audition restoration |
| Routine seems impressive but confusing | No coherent setup/payoff or too much density | Complete performance context | Simplify and clarify the musical idea |

These diagnoses are hypotheses. A fault label should carry the evidence and uncertainty rather than presenting a guessed cause as fact.

### 23.3 Suggested listening rubric

The rubric is **proposed for research**, not an alteration of D13. A simple anchored scale can distinguish severe failure, distracting defect, acceptable, convincing and exceptional. Collect named faults separately so a single number does not hide the reason for a preference.

| Dimension | A convincing result sounds like | A failure sounds like |
| --- | --- | --- |
| Timing and groove | The intended pulse/feel is clear and controlled | Flams, stumbles, accidental half-time interpretation |
| Phrase and arrangement | The musical handover has purpose | Verse/chorus interruptions, competing climaxes, unexplained emptiness |
| Vocal/lead handling | Attention moves intelligibly | Cut syllables, competing lines, unresolved lead |
| Tonal relationship | Pitched material coexists or contrast is framed | Exposed incompatible notes/chords/tails |
| Low end and balance | Weight transfers as intended | Boomy doubling, hollow handover, sudden weak groove |
| Technical quality | Processing and joins support the move | Clipping, clicks, unstable stereo, obvious stretching artifacts |
| Pair choice | The destination feels relevant | The songs fit numerically but not musically |
| Creative payoff | A trick is recognizable and worthwhile | The connection needs an explanation to work |
| Set fit | The move serves this point in the route | Fatigue, premature exit or inappropriate intensity |

Do not require “exceptional” novelty for a basic transition to pass. An unobtrusive, convincing blend can be exactly right. Conversely, a clever word match should not compensate for an unusable vocal cut.

### 23.4 Measurements and their blind spots

| Measurement | Useful for | Cannot establish alone |
| --- | --- | --- |
| Rendered onset timing | Persistent dual-drum mismatch | Intentional swing, every perceptual beat or good phrasing |
| Band-limited energy | Bass holes/overload and density shifts | Whether the bassline is harmonically or stylistically right |
| Integrated LUFS | Broad level comparisons over sufficient audio | Moment-to-moment groove or transition success |
| Short-term/momentary level | Local jumps, dips and masking candidates | Whether a deliberate drop in level is artistically wrong |
| Sample peak / true peak | Different aspects of overload risk | Perceived loudness or a clean-sounding arrangement |
| Vocal activity | Potential lead collision or unexpected disappearance | Sentence completion, lyric accuracy or a successful counterpoint |
| Local chroma/key/chord features | Tonal compatibility candidates | Recognition, timbral acceptability or semantic meaning |
| Embedding similarity | Style/texture retrieval | The best next song or a valid entry point |
| Reference reconstruction error | Fit to a selected recorded performance | Whether another valid transition is worse |
| Skip/like/vote | Listener preference under observed conditions | An unbiased permanent truth about the track or technique |

ITU-R BS.1770 defines measurement algorithms for loudness and true peak [S46]. EBU R 128 is a broadcast loudness recommendation with a -23 LUFS target [S45]; **that target is not a nightclub, DJ-mastering or arena-quality law**. The project's -16 LUFS arena clips are an existing engineering choice for comparison. Do not infer a required DJ output level from either number.

### 23.5 Preview design and fair comparisons

Include the entire evaluated operation: enough A to establish expectation, the first audible new material, the switch, A's final tail, any tempo/gain restoration and enough native B afterward to expose problems. If one variant begins its blend earlier, a common thirty-second crop centered on A's exit can omit its defining action. This is directly relevant to ENG-038.

For **execution comparisons**, keep the pair and target context fixed. For **window comparisons**, allow different source entries but give enough contextual audio to understand the consequences. For **song-choice comparisons**, fix A and user intent but allow different B; record familiarity so it can be examined as a confound. Randomize display/order, blind the planner name, retain ties and both-bad responses, and require evidence that both clips were heard sufficiently.

Normalize comparison playback consistently without flattening the local dynamics being judged. If loudness normalization itself changes the artifact under study, record the raw and normalized measurements and disclose the comparison mode. A very short loudness measurement can be dominated by a tail or one isolated hit.

### 23.6 Validate the critic as a model

Create known examples of intended cuts, gaps, bass removals and beatless bridges alongside genuine faults. Check false positives and false negatives by family. A critic that rewards every smooth waveform can penalize successful hard cuts; MixWeaver's posted revisions explicitly acknowledge this smoothness-objective limitation [S41]. This is evidence for mode-specific interpretation, not a verdict on that system's overall usefulness.

When comparing planner versions, keep critic version, dataset, crop policy and normalization comparable. A score improvement after changing the critic can reflect a new measuring instrument. The repository already warns that its critic versions are not directly comparable. Thresholds such as timing milliseconds, bass dB gaps or silence duration need calibration against listener judgments for the material being tested.

### 23.7 Acceptance and abstention

Use explicit evidence-dependent gates for basic integrity, then a family-appropriate check and a musical preference assessment. If timing, source identity or intelligibility is too uncertain, prefer a validated simpler path or decline the candidate. Do not declare success merely because nothing tripped a detector.

The existing D13 release gate remains authoritative. Further proposals here—multi-dimensional labels, family-specific critic calibration and set-level listening—add research questions; they do not override it. A human veto and a narrow automatic metric can coexist without pretending either measures everything.

## 24. Building useful evidence from mixes and reels

### 24.1 What a reference can and cannot show

A mix provides audible outcomes, not direct access to every action used to produce them. A reel may also include video edits, pre-rendered audio, samples outside the library, extra decks, time compression, key changes and cuts before/after the visible action. A hand moving a knob does not prove that knob caused the audible change.

Mix-to-track alignment research demonstrates a way to recover timing relationships and study practice [S37]. Sub-band reconstruction estimates plausible level/EQ behavior [S68]. The inference is limited: several processing chains can create similar audio, and a good reconstruction does not identify a unique physical technique. Keep observed results distinct from inferred controls.

### 24.2 Proposed annotation fields

| Field group | Record |
| --- | --- |
| Reference identity | URL/local ID, creator where publicly credited, date/access, duration, exact excerpt bounds |
| Source identity | Exact recordings/edits, library IDs, content hashes, missing/external sources |
| Candidate context | Songs/windows/moves available at the decision, retrieval scores, user direction and recent route |
| Structure | Source sections, beats, bar/phrase roles, pickups and alternative valid boundaries |
| Rhythm hypotheses | Alternative tempo octaves, pulse phases, meter/downbeat paths, local confidence and overrides |
| Timing | First/last audible source events, switch interval, source-to-output alignment, local tempo and phase residuals |
| Transformations | Tempo/rate map, pitch shift, loop/reverse/jump behavior, stem usage |
| Mixing | Source/stem gains, EQ/filter changes, low-end and lead ownership by interval |
| Effects | Feed selection, timing, routing, repeat clock, tail end |
| Plan grammar | Technique skeleton, primitive sequence, preconditions, repairs and final postconditions |
| Intention | Blend, impact, reset, recognition, semantic link, routine or other supported purpose |
| Confidence | What is directly heard; what is inferred; alternative explanations; uncertain intervals |
| Judgment | Named faults, strengths, listener preference/context, “both bad,” skip ambiguity and evidence of review |
| Reproducibility | Analyzer/renderer/planner versions, parameters, hashes and exact output artifact |

Metadata should contain only information needed for musical provenance and evaluation. Do not include unrelated personal details about listeners, collaborators or people in a video.

### 24.3 Annotate events as intervals where necessary

A lyric matcher hears words, not necessarily the instant a backing changed. A long overlap may have no single objective cut time. Record uncertainty bounds for switch and source appearance rather than inventing a millisecond point. A phrase boundary can have several defensible positions depending on the intended role. Some expert disagreement is real musical ambiguity, as switch-point research illustrates [S39].

For wordplay, retain the span necessary to understand the syllable. For toneplay, record the note sequence and sample pitches. For mashups, annotate each semantic layer and the reveal. For scratches/juggles, keep a trajectory/notation or explicitly label the detailed gesture unknown. An uncertain reference is still useful if its uncertainty is retained.

### 24.4 Derive counterexamples, not only positive recipes

For each promising recipe, construct meaningful near misses: shift by one beat; choose the wrong phrase; cut a syllable; leave both bass parts; mis-handle B's pickup; move the bass swap away from the event; lengthen a conflicting tail; or replace the strong B entry with its sparse file start. These examples test specific musical hypotheses.

Do not make every negative trivially broken. Include technically clean but tasteless pairs, a simpler equally good transition, an alternative valid entry, and a creative version that some listeners prefer. A useful ranker learns the intended tradeoffs rather than merely detecting obvious corruption.

### 24.5 Split evaluation to prevent memorization

Separate recordings, related versions, source samples, recurring song pairs and closely related reference routines where feasible. A remix and its original can leak recognition/alignment evidence across a naive split. Preserve a held-out set of sources and a separate held-out set of contexts; report which kind of generalization is being measured.

Keep tuning data, diagnostic examples and final evaluation roles explicit. If a listening set is chosen only from critic-passing examples, it evaluates the survivors, not the unconditional planner failure rate. Report both. Save per-run reports under distinct identities rather than overwriting the evidence needed to compare versions.

### 24.6 Do not turn one next song into the only correct answer

A recorded DJ chose one B, but many alternatives may be musically viable. Hit@k measures recovery of that reference choice under the candidate set, not all acceptable next choices. The reference may rely on a song not in the library, an unrevealed third source, contemporary recognition, or a longer route. Compare pair retrieval, window selection, execution and musical preference separately.

Likewise, a reel's early exit can reflect the clip's purpose and selection bias. It is evidence for a style of performance, not proof that all good sets should abandon songs early. Add full-length mixes and varied contexts if the later goal is general set behavior. That data-expansion idea is a proposal; these research sessions did not collect or process it.

### 24.7 Learning signals and confounds

Same-pair battles help isolate transition/window differences, but can still be biased by order, level, crop, recognition and repeated exposure. Different-destination battles introduce additional taste and familiarity differences. A “both bad” vote is not an ordinary tie: both plans can be unusable. A skip can reflect a disliked song, a bad transition, fatigue or an external interruption.

Store the plan and evidence identity behind the outcome. Learnable features should describe the audible musical decision, not merely the planner label or track ID. Compare against a strong simple baseline. Chen et al.'s listening study reported that pairing and cue suitability influenced evaluations, and did not demonstrate blanket superiority of its learned method over the simpler baselines [S42]. This supports careful task separation rather than a presumption that a larger model solves taste.

## 25. Practice and validation exercises

The exercises are proposed ways to operationalize the reference. They were **not run in these research sessions**. Use synthetic audio or suitable private project material, preserve the project's data rules, and run processing sequentially on the designated machine.

| Exercise | Procedure | What success demonstrates |
| --- | --- | --- |
| 1. Separate rate from phase | Use equal-rate clicks with a fixed offset, then differently paced clicks starting aligned | The system diagnoses offset versus drift correctly |
| 2. Bar and phrase confusion | Make versions shifted one beat, one bar and one phrase | Beat synchronization does not falsely certify phrase alignment |
| 3. Extra-bar challenge | Insert a turnaround bar before a target section | A fixed phrase grid is treated as uncertain rather than overriding the event |
| 4. Local live-tempo map | Compare a short drifting passage against global-BPM scheduling | The chosen mapping preserves intended local beats or declines the overlap |
| 5. Pickup preservation | Compare a complete pickup to a downbeat-snapped/cropped version | Lead intelligibility and structural arrival are evaluated separately |
| 6. Same pair, several gestures | Render cut, short blend, longer blend and bounded FX exit | The chosen family suits the passages, not only a generic smoothness metric |
| 7. Bass ownership | Compare both lows, neither low and a deliberate handover | The critic distinguishes overload, accidental hole and intentional gap |
| 8. Local versus global level | Join a sparse intro and dense chorus with whole-track versus local gain reasoning | A simple LUFS tag is not treated as an entry-level guarantee |
| 9. Harmonic phase | Compare same-key passages with different chord-cycle alignment | The evaluator notices exposed local clash despite matching key tags |
| 10. Loop versus roll | Trigger identical foreground repeats but different return positions | Post-release source state is correct and audibly distinct |
| 11. Source-map continuity | Use known onsets through a hold, ramp and return to native B | Correct timing continues through the splice, not only at the start |
| 12. Stem/master reveal | Switch a separated vocal/backing combination to its master | Duplication, timbre and level mismatches are detected |
| 13. Semantic word match | Compare a salient intended link with a generic filler-word match | Lexical equality alone does not win |
| 14. Toneplay recognition | Compare the intended motif with same-key but wrong note/rhythm variants | A key relationship is not mistaken for performed melody |
| 15. Intended silence | Compare a framed stop with an accidental gap at the same duration | Fault interpretation respects declared intent and actual resolution |
| 16. Crop robustness | Present full overlap and a crop that omits its start | Evaluation detects or discloses the loss of context |
| 17. Genre/feel change | Compare direct reset, forced long blend and prepared bridge | The best option depends on audible feel, not minimum BPM distance |
| 18. Full-session passage | Listen through several consecutive decisions | Pair-level improvements do not create fatigue or poor overall direction |
| 19. False-safe pair | Use same-genre, adjacent-Camelot passages with competing vocals/bass, then choose complementary windows | Metadata compatibility cannot overrule local role collision |
| 20. Justified bold pair | Compare an arbitrary cross-genre cut with a phrase-complete shared-word or sample reveal | The bold plan wins because of audible anchors, not novelty alone |
| 21. Tempo-octave hypotheses | Map 70 BPM against 140 BPM as 1:1 and as one slow beat to two fast beats | The system avoids unnecessary 2x stretch and documents the chosen metrical level |
| 22. Strong/weak-beat alignment | Hold tempo constant while rotating B through bar phases | Beat coincidence does not certify correct accent/downbeat alignment |
| 23. Instant versus gradual mapping | Render B pre-matched, then a phase-integrated ramp, then a naive BPM interpolation | Both valid policies meet anchors; naive curve drift is exposed |
| 24. Overlap endpoint search | Compare 0/2/4/8/16-bar seeds against actual pickup, vocal and phrase boundaries | The system derives length from usable material rather than selecting a preset |
| 25. Bass-swap placement | Move one bass exchange before, on and after the verified low-end event | Musical event placement outperforms an arbitrary crossfade fraction |
| 26. Transition-grammar state | Attempt legal and illegal action strings, including effects after source stop and a forgotten loop | Preconditions/postconditions prevent nonsensical combinations |
| 27. Preference confounds | Compare the same renders with swapped order, matched level and alternate crops; include “both bad” | Learning data separates presentation bias from plan preference |

For each, retain source identity, settings, expected musical events, actual measurements, listener comments and outcome. A training negative should be labeled with the specific change that made it worse. A new test should answer an unresolved question; repeating already-passing checks without a new hypothesis adds little evidence.

## 26. Misconceptions and exceptions

| Simplification to avoid | More accurate principle |
| --- | --- |
| Every transition should be seamless | The appropriate goal may be continuity, surprise, recognition, reset or closure |
| Every song has eight-bar phrases | Common phrase lengths are useful hypotheses; real arrangements contain exceptions |
| A downbeat is a phrase boundary | Beat one can occur inside a larger musical unit |
| The first transient is beat one | Pickups, syncopation, dialogue and free-time openings can precede the structural downbeat |
| Equal BPM means aligned beats | Phase, local drift, meter and subdivision still matter |
| 80 and 160 BPM are equivalent | They share a mathematical pulse ratio; dance feel and phrase duration may differ |
| A small tempo gap guarantees a clean blend | Bad grids, mapping errors, groove conflict or unsuitable material can defeat it |
| A universal 6-8% limit defines professional mixing | Tolerance depends on material, technique, algorithm and intent; no single percentage is a law |
| Same genre plus adjacent Camelot means the pair is safe | It is a useful retrieval prior; local roles, groove, structure, vocals and confidence still decide the plan |
| Cross-genre means the pair is unmixable | A semantic, sample, motif, structural reset, bridge or edit can create a stronger route than a forced same-genre blend |
| Same key guarantees a mashup | Local harmony, chord phase, rhythm, register, lead density and timbre remain important |
| Camelot +1 means one semitone | Wheel position and chromatic pitch interval are different representations |
| A branded energy key jump guarantees lift | Arrangement, familiarity and context determine whether it actually feels like a lift |
| Unknown key means no harmonic risk | Unknown means insufficient evidence |
| No drums means no pulse | Arpeggios, tremolo, delay and vocal rhythm can establish competing clocks |
| A low-EQ kill removes only bass guitar/synth | It affects the selected frequency range, including kick and other material |
| A high-pass filter isolates vocals | It removes lows; vocals, instruments and drums still overlap above the cutoff |
| A bass swap solves the whole mix | It handles one role; lead, harmony, groove and level can still conflict |
| Any two drops make a double drop worth playing | The combined post-drop arrangement must work |
| Echo-out makes any pair safe | A tail can preserve incompatible rhythm, pitch or a cut-off word |
| A long fade hides a mistake | It can prolong an exposed mistake |
| Eight or sixteen bars is the correct overlap | Length follows compatible source material and target events; those values are only useful search seeds |
| The overlap midpoint is where bass should swap | Transfer the low end at the intended phrase/low-end event, which may be early, late or instantaneous |
| Equal-power crossfade means constant perceived loudness | Correlation, arrangement, bands and dynamics alter the result |
| LUFS equals musical energy | It is a level descriptor, not a complete model of intensity or recognition |
| A 0 dB analog meter mark equals 0 dBFS | Meter references depend on the device and signal chain |
| A limiter repairs the arrangement | It controls level; it can add pumping and does not solve musical competition |
| Clean stems are original multitracks | Separation can leave bleed and artifacts and may not recombine identically |
| Two stems permit every stem swap | Vocals/instrumental does not provide independent drums, bass and melody |
| Loop and roll are synonyms | Their post-release source positions can differ |
| Pitch play is always toneplay | It is a cue-transposition operation; toneplay requires a musical note/motif performance |
| Any shared note is toneplay | A common note is a tonal link; a motif's note/rhythm construction is a different act |
| A shared word guarantees wordplay | Salience, stress, intelligibility, meaning and timing create the audible connection |
| All vocal overlap is wrong | It is risky by default but can be intentional counterpoint or call-and-response |
| A lyric anchor identifies the exact cut | It identifies a sung event; backing/stem changes may occur elsewhere |
| The fade midpoint is the musical switch | Dominance can transfer earlier/later or by role |
| No detected fault means professional quality | Detectors cover limited failure types; taste and arrangement remain |
| An MP3's BPM tag tells software exactly how to sync it | Beat times, tempo octave, meter, downbeat, phase, local drift and phrase interpretation must still be inferred and verified |
| Doubling 70 BPM to 140 BPM is always the right match | A half-time mapping may require no speed change; choose the metrical relationship before calculating stretch |
| Gradual BPM interpolation guarantees gradual beatmatching | Phase is the integral of rate; endpoint BPM values can still yield drifting intermediate beats |
| A learned model needs no musical rules | Data and models carry priors; explicit feasibility, state and postconditions keep learning focused on preference rather than impossible plans |
| A critic can select the artistically best technique | It can reject or diagnose measured faults; preference and session purpose require separate evidence |
| One reference B is the only correct next song | Multiple destinations and entries can be valid |
| A low reel hit rate proves all recommendations bad | It measures recovery of reference choices under specific data and matching assumptions |
| A close reconstruction proves the original controls | Different processing chains can create similar outcomes |
| A forty-second reel defines set pacing | Clip selection and showcase purpose bias what is shown |
| Every pop song should exit before halfway | The delivered payoff and context matter more than a global proportion |
| More effects, decks or tracks mean a better set | Useful musical roles, pacing and clarity determine their value |
| A successful crowd moment is universal evidence | Audience, place, familiarity and timing constrain that result |
| An OPM/mixed-language policy is a musical law | It is this project's MVP scope and risk choice |
| Research automatically approves implementation | Project decisions, engineering validation and listening remain separate |

## 27. Glossary

| Term | Meaning in this handbook |
| --- | --- |
| Acapella / a cappella | A vocal-only performance or vocal extraction; extraction quality is not implied |
| Attack | The beginning of a sound, often containing timing and intelligibility cues |
| Backbeat | A recurring secondary accent pattern, commonly a snare/clap role; placement depends on style |
| Bar / measure | A metrical unit containing the beats specified by the meter |
| Bass swap | Transfer of low-end responsibility; may use EQ or independent stems |
| Beat phase | Timing position within the intended beat cycle |
| Beatgrid | A mapping of beats/bars over source audio |
| Beat jump | A musical-time playhead jump based on a specified beat distance |
| Blend | An overlap with an intentional gradual relationship between musical parts |
| Brake | Audible reduction of playback speed toward a stop |
| Break | A selected musical passage; in hip-hop history often the rhythmic break being extended |
| Breakdown | An arrangement reduction, often but not always with diminished drums/bass |
| Buildup | A passage creating anticipation toward a musical arrival |
| Camelot | A number/letter notation for musical keys and useful harmonic relationships |
| Chroma | Representation of energy/activity by pitch class, usually folded across octaves |
| Chord phase | Position within a harmonic progression's cycle |
| Clock owner | Source or explicit session clock whose pulse relationship governs a passage |
| Cold opening | A direct, self-sufficient opening rather than a gradual mixed lead-in |
| Counterpoint | Independently meaningful musical lines sounding together |
| Cue | A marked source position or private monitoring action; specify which meaning applies |
| Cut | A rapid transfer or interruption of audible material |
| De-click | A short technical smoothing treatment for discontinuities, not a complete transition |
| Dominance / ownership | Which source supplies the role the listener primarily follows |
| Double drop | Two drops intentionally aligned and audibly combined |
| Downbeat | First beat of a bar; not automatically the first beat of a phrase |
| Drop | A salient arrival/release in an arrangement; not simply any louder section |
| Drop replacement | B's drop takes the place of A's expected drop |
| Dry overlap | Interval in which direct, non-tail material from A and B is simultaneously audible |
| EQ | Frequency-dependent gain shaping |
| Feedback | Return of processed signal into a delay/effect path, affecting repetition/persistence |
| Flamming | Closely spaced duplicate-like attacks heard as misaligned or intentionally doubled hits |
| Formant | A resonance pattern affecting vocal/instrument timbre; pitch changes can affect its perception |
| Gain | Signal-level scaling; distinct from musical intensity |
| Groove | The interacting timing, accents and feel that organize bodily/rhythmic expectation |
| Harmonic mixing | Using tonal relationships to help choose or shape overlapping music |
| Headroom | Available signal capacity above the working level before an overload limit |
| Hook | A salient recognizable phrase, riff or other musical idea |
| HPF / LPF | High-pass / low-pass filter: passes higher / lower frequencies respectively |
| Inter-mixability | Compatibility between different recordings/passages |
| Intra-mixability | Suitability of a source position/window as part of a transition |
| Isolator | A frequency control designed for strong band reduction; behavior depends on implementation |
| Keylock / master tempo | Playback processing intended to preserve pitch while changing tempo |
| Lead | Primary vocal, melody or other foreground musical part |
| Loop | A repeated source span, with explicitly defined start, end and release behavior |
| Loop roll | A temporary repeat whose release can return to a continuing shadow position |
| LUFS | Loudness Units relative to Full Scale; a measured loudness descriptor |
| Mashup | A deliberate combined arrangement from more than one recording |
| Meter | Organization of beats into recurring metrical units |
| Metrical hypothesis | Candidate interpretation of pulse period, phase, meter and downbeat organization |
| Metric modulation | A new pulse derived from a specified old beat/subdivision relationship |
| Motif | A short recognizable musical pattern, involving pitch, rhythm or both |
| Phrase | A coherent musical unit; length is material- and context-dependent |
| Pickup / anacrusis | Material before the structural beat/phrase it prepares |
| Pitch play | Triggering cues at different pitches, often in semitone steps |
| Polyrhythm | Simultaneous distinct rhythmic groupings with a defined relationship |
| Postcondition | The required source position, clock, gain/routing and active-layer state after a plan |
| Pre-roll | Material/time required before the main target event |
| Quantize | Constrain an action to specified grid locations; it inherits grid errors |
| Rate ratio | Playback-speed factor; do not confuse it with its inverse duration ratio |
| Residual overlap | Interval where a released source remains audible through an effect tail or held material |
| Riddim | A backing/rhythmic framework in relevant Jamaican-derived contexts; exact versions still differ |
| Role occupancy | Time-varying evidence that a source supplies pulse, low end, lead, harmony, texture or narrative |
| Roll | A term whose mechanism must be specified; often a temporary repeating effect |
| Rubato | Expressive timing flexibility that may resist a rigid constant pulse |
| Sample | An audio fragment; not necessarily one digital sample value |
| Sample peak | Maximum observed discrete-sample magnitude |
| Selector | A music-selection role in sound-system practice; not synonymous with every use of “deejay” |
| Send / return | Feed into an effect / the processed signal brought back into the mix |
| Slip | Manipulate foreground playback while preserving a background continuation position |
| Source map | Relationship between output time and the source positions being played |
| Stem | A separately controllable musical component; separated and original stems differ in provenance |
| Stutter | Rapid repeated articulation; may come from cues, loops, gates or scratching |
| Swing | Unequal/offset subdivision timing and associated feel; not synonymous with random drift |
| Switch point | Intended moment when the next recording becomes musically prevalent |
| Tail | Decay/repetitions continuing after the direct source event |
| Tempo octave | Half/double (or related) tempo interpretation of the same rhythmic surface |
| Teaser | Brief exposure of a recognizable idea that may be developed or revealed later |
| Time stretching | Changing duration/tempo while controlling pitch behavior |
| Toneplay | Performing/reordering notes or pitched samples to create a recognizable melodic idea |
| Trainwreck | Informal term for a conspicuously uncontrolled rhythmic collision |
| Transition grammar | Legal sequence of planning actions with musical/technical preconditions and postconditions |
| Transient | A short rapid change, often the attack of a hit |
| True peak | Estimate of the reconstructed signal's peak between as well as at discrete samples |
| Turntablism | Musical performance/recomposition using turntable or equivalent source-control techniques |
| Version | A specific recording/mix/edit; in sound-system practice can also mean a related backing/dub treatment |
| Vocal handover | Transfer of lead vocal attention from one source to another |
| Wordplay | A transition/routine using an audible lyrical or phonetic relationship |

## 28. Coverage, limits, and research gaps

### 28.1 Coverage ledger

The handbook contains **177 numbered foundation/technique cards** plus **12 worked recipes**. These are entries in a reusable taxonomy, not 177 independent canonical transition inventions. Many combine the same underlying operations for different purposes.

| Family | Card IDs | Entries | Depth |
| --- | --- | --- | --- |
| Foundations | F01-F18 | 18 | Operational preparation and failure diagnosis |
| Blends / EQ | B01-B12 | 12 | Purpose, execution, faults and evidence |
| Cuts / structure | C01-C14 | 14 | Purpose, execution, faults and evidence |
| Effects / exits | E01-E14 | 14 | Purpose, routing and failure modes |
| Loops / arrangement | L01-L14 | 14 | Mechanisms, release semantics and structure |
| Tempo / feel | T01-T12 | 12 | Musical decisions plus clock mathematics |
| Harmony | H01-H10 | 10 | Local fit, relationships, uncertainty |
| Lyrics | W01-W10 | 10 | Search relationships and audible prerequisites |
| Tone / sample / cues | N01-N09 | 9 | Performance mechanisms and evidence |
| Mashup / stems | M01-M12 | 12 | Roles, availability and recombination |
| Scratch | SC01-SC20 | 20 | Core mechanisms; advanced combinations indexed, not exhaustively taught |
| Juggling / decks | J01-J10 | 10 | Recomposition and state requirements |
| Programming | P01-P14 | 14 | Audience, pacing and session purpose |
| Dub / sound-system | D01-D08 | 8 | Operational overview; local conventions need deeper specialist evidence |
| Worked synthesis | R01-R12 | 12 recipes, additional to cards | Hypothetical; not audio-validated |

### 28.2 What remains unproven

No current Route DJ render was approved by ear in these research sessions. No thresholds were calibrated, model weights trained, new corpus aligned, or renderer behavior tested. The safe/bold lanes, two-anchor heuristic, overlap derivation, multi-hypothesis beatmatching pipeline and transition grammar are proposals to be tested, not newly implemented capabilities. The handbook does not establish that the existing 177 concepts should fit into today's closed move vocabulary. The source register documents research access, not experimental replication.

The widest gaps are specialist regional dance-form conventions; full hand/notation breakdowns of advanced scratch and juggle variants; detailed dub/sound-clash practice; multilingual phonetic wordplay; tuning and non-major/minor harmony; long-session audience evidence; and material-specific tolerance for pitch/time processing. These deserve targeted research if a later task needs them. Merely adding more aliases would not close those gaps.

### 28.3 How to extend the foundation responsibly

When a new reference cannot be explained, first ask whether the missing element is a **source**, **timing event**, **transformation**, **musical role**, **control curve**, or **selection context**. Add a new named technique only when it describes something operationally distinct. Retain aliases and scene attribution so the vocabulary stays searchable without inflating its apparent coverage.

For later engineering work, cite the relevant card and state the actual acceptance evidence: for example, “B05 bass exchange at a verified event; no competing low-end owner; full overlap and native-B continuation checked.” A task such as “improve vibes using the handbook” is not sufficiently concrete to validate.

## 29. Source register

The initial source set was accessed on **15 December 2026**; S69-S76 were accessed on **16 December 2026** for the safe/bold selection, overlap, metrical-inference and learned-planning extension. Dates below are publication years/dates where clear in the retrieved source, not search-engine crawl dates. Manufacturer pages describe their own products; tutorials describe the teacher's practice; historical interviews preserve participants' accounts. Video-linked pages were read as text; these sessions did not watch/listen to embedded performances. Sources with partial access are expressly marked.

### 29.1 Instruction and manufacturer documentation

| ID | Source | Evidence used and access qualification |
| --- | --- | --- |
| S01 | [Native Instruments, *5 basic DJ transitions to keep your music in the flow*][S01] | First-party transition instruction; foundation for distinguishing beatmatched and other handovers |
| S02 | [Native Instruments, *Phrase mixing in DJing*][S02] | First-party phrasing/structure instruction; source preparation and stem-aware phrase concepts |
| S03 | [Native Instruments, *How to set cue points for better arrangements when DJing*][S03] | Functional cues, navigation, looping and cue-performance concepts |
| S04 | [Mixed In Key, *The Camelot Wheel*][S04] | Official notation/relationship chart; guide rather than guarantee; key reference |
| S05 | [Native Instruments, *Harmonic mixing rules (and how to break them)* (2019)][S05] | First-party harmonic guidance and exceptions; embedded artist video not reviewed |
| S06 | [Pioneer DJ, *How do DJs approach harmonic mixing?*][S06] | Practitioner interview statements on key and judgment; not universal empirical rules |
| S07 | [Serato, *Slip Mode*][S07] | Official return-to-background-position behavior |
| S08 | [Serato, *Quantize*][S08] | Official grid-dependent cue/loop snapping |
| S09 | [Serato, *Using Pitch Play*][S09] | Cue triggering at semitone offsets; product entitlement details not used as enduring claims |
| S10 | [Serato, *Using Stems*][S10] | Official vocal/melody/bass/drum control and stem FX behavior |
| S11 | [Serato, *Preparing tracks for use with Stems*][S11] | Preparation versus on-demand analysis and performance considerations |
| S12 | [Serato, *Looping*][S12] | Official distinction between manual and automatic loops; product-specific size limits not generalized |
| S13 | [Ableton, Live 12 manual, *Audio Clips, Tempo, and Warping*][S13] | Tempo/pitch manipulation, warp markers and local timing; relevant text sections reviewed |
| S14 | [Breakfast Quay, *Rubber Band integration notes*][S14] | Official offline/real-time timing, padding and changing-ratio integration caveats |
| S15 | [Native Instruments, *Setting Up Channel Gain And Auto Gain*][S15] | Official distinction between channel gain and analyzed autogain |
| S16 | [Buster Bennett / DJ Gym, *5 Ways To Use Echo*][S16] | First-party performance advice on echo timing, transitional use and clearing the incoming event |
| S17 | [Crossfader, *12 High-Energy DJ Transitions You Can Learn!* (2023)][S17] | Demonstrated family names: wordplay, loop cutting, toneplay, brake, slip and other creative gestures; no source routine reproduced |
| S18 | [Crossfader, *3 Creative Mixing Tutorials For DJs*][S18] | First-party distinction among sample relationships, wordplay and cue-note toneplay |
| S19 | [Crossfader, *Mix Like A Techno DJ - 3 Ways To Mix Techno*][S19] | Original instructional examples of band exchange, drop swaps and layering; recipes here are independent |
| S20 | [Crossfader, *How to mix Drum & Bass* (2024)][S20] | First-party D&B mixing context and technique-family coverage |
| S21 | [Aden Russel / DJ TechTools, *Mixing Songs That Don't Have a DJ Intro* (2017)][S21] | Original instruction for loops, quick handovers, sparse blends and FX exits |
| S22 | [Ean Golden / DJ TechTools, *How to Mix Pop Music* (2014)][S22] | Chorus/verse interplay and intro-loop preparation; treated as a useful approach, not a rigid song-form law |
| S23 | [Phil Morse / Digital DJ Tips, *Are You Stuck In The Tempo Trap?*][S23] | First-party cross-tempo methods and non-beatmatched links |
| S24 | [Marc Santaromana / Digital DJ Tips, *Using Beat Jump To Mix Beatless Intros In Serato DJ* (2019)][S24] | Beat-jump/backward preparation concept and grid prerequisite |
| S25 | [Michael May / Digital DJ Tips, *How To Read A Crowd*][S25] | Practitioner audience/context reasoning; dated gender stereotypes in the article were not adopted |
| S26 | [Phil Morse / Digital DJ Tips, *How Pro DJs Pre-Read Their Crowds*][S26] | Preparation for a specific event/audience; no current chart or popularity recommendation made |
| S27 | [Pioneer DJ, *We uncover the mixing techniques behind every major genre*][S27] | First-party comparative context for differing DJ approaches; broad genre generalizations qualified here |
| S28 | [Studio Scratches, *Scratch Techniques Demo Video* (2019)][S28] | Written timestamp index of demonstrated names; embedded performance not reviewed |
| S29 | [Phase, *How to Scratch: Free Scratch Tutorials for DJs*][S29] | Official teacher/tutorial index of foundational and advanced families; videos not reviewed |
| S44 | [Crossfader, *House Mixing DJ Course*][S44] | Public first-party curriculum names EQ, filters, layers, loops, effects and cutting; paid lesson contents not accessed |
| S47 | [Allen & Heath, *Xone:96 User Guide*][S47] | Primary hardware reference for EQ bands, metering, routing and sends; device values not generalized to other mixers |
| S48 | [Spotify, Pedalboard API reference][S48] | Primary definitions of effect controls; no claim about project-specific library version or runtime verification |
| S49 | [Tenova / DJ TechTools, *Why Every DJ Should Be Making Edits* (2017)][S49] | First-party preparation/edit practice; avoid disturbing musical character; no copied edit recipe |
| S50 | [Serato, *Beatgrids*][S50] | Official conceptual mapping and variable-tempo behavior; iOS page contains an editorial TODO, so unresolved UI behavior was not relied on |
| S51 | [Phil Morse / Digital DJ Tips, *How To DJ Warm-Up Sets*][S51] | First-party opening/slot-context guidance and exceptions |
| S52 | [Ean Golden / DJ TechTools, *Dancing: A DJ's Secret Skill* (2011)][S52] | Original discussion of groove/swing beyond tempo and key |
| S53 | [DJ TechTools, *Mixing Techniques for DJs: 5 Creative Tempo Changes* (2013)][S53] | Textual introduction identifies a practitioner cross-tempo tutorial; embedded video not reviewed, so detailed instruction is not attributed to it |
| S54 | [Serato, *Loop Roll*][S54] | Official momentary repeat and shadow-playhead return behavior |
| S55 | [Studio Scratches, *Chirp Scratch Tutorial* (2011)][S55] | Written chirp mechanism and variation advice; diagram/video not reproduced |
| S56 | [Studio Scratches, *Flare Scratch tutorial* (2011)][S56] | Written open-fader/brief interruption mechanism |
| S57 | [Studio Scratches, *Chirp Flare Scratch Tutorial* (2011)][S57] | Written definition of the combination and variants |
| S59 | [Serato, *DJ Preferences*][S59] | Official instant-double source-position and copied-state behavior |
| S61 | [Studio Scratches, *Baby Scratch Tutorial* (2011)][S61] | Written open-sound forward/back control foundation |
| S62 | [Studio Scratches, *Tear Scratch Tutorial Video* (2012)][S62] | Written forward/reverse segmented-stroke instructions; video not reviewed |
| S63 | [Studio Scratches, *Transformer Scratch Tutorial* (2011)][S63] | Written long-sample/fader-chopping mechanism |
| S64 | [Studio Scratches, *Crab Scratch Tutorial* (2011)][S64] | Written finger-sequence mechanism and three/four-finger variation |

### 29.2 Historical testimony and performance notation

| ID | Source | Evidence used and access qualification |
| --- | --- | --- |
| S30 | [Roc Raida interview, Red Bull Music Academy Daily (published 2019)][S30] | First-person description of beat recomposition and crew lineage; priority claims attributed rather than independently certified |
| S31 | [Francis Grasso interview, DJ History / Red Bull Music Academy Daily (published 2016)][S31] | First-person early beatmixing, equipment and cueing account; historical testimony, not a complete invention history |
| S32 | [Grandmaster Flash interview, Fresh Air Archive (2002)][S32] | First-person duplicate-record break extension and clock/re-cue explanation; relevant transcript reviewed |
| S33 | [Scientist and Shafiq Husayn, *Encounters*, RBMA Daily (2018)][S33] | First-person engineering/sound-system and collaboration context; not used as a detailed delay-control tutorial |
| S34 | [Nicky Siano, RBMA lecture transcript][S34] | First-person third-turntable sound-effects usage and early mixing account; conflicting priority stories not adjudicated |
| S35 | [Daniele Baldelli, RBMA lecture transcript][S35] | First-person alternate-speed playback demonstrations described in transcript |
| S58 | [John Carluccio, Ethan Imboden and Raymond Pirtle, *Turntablist Transcription Methodology* (2000)][S58] | Primary notation booklet, hosted copy at Studio Scratches; source motion and fader events as separate dimensions; graphical patterns not transcribed here |
| S60 | [Winston Hazel, Toddla T and DJ Q, RBMA lecture transcript][S60] | First-person cross-scene rhythmic influence and slowed-house/riddim combination; not treated as a universal regional rule |

### 29.3 Research and measurement

| ID | Source | Evidence used and access qualification |
| --- | --- | --- |
| S36 | [Len Vande Veire and Tijl De Bie, *From raw audio to a seamless mix* (2018)][S36] | Original open-access D&B system paper; structure, mixing modes, vocal handling and evaluation scope |
| S37 | [Taejun Kim et al., *A Computational Analysis of Real-World DJ Mixes using Mix-To-Track Subsequence Alignment* (ISMIR 2020)][S37] | Authors' research page explaining method, corpus and findings; primary paper linked there; no data reanalysis here |
| S38 | [Mickael Zehren, Marco Alunno and Paolo Bientinesi, *Automatic Detection of Cue Points for DJ Mixing* (2020 preprint)][S38] | Full text retrieved through arXiv; switch-point and intra/inter-mixability distinctions; not conflated with later journal-version accuracy figures |
| S39 | [Zehren et al., *Interpretability of Methods for Switch Point Detection in Electronic Dance Music* (2024)][S39] | Original open-access paper; expert disagreement, dataset/annotation scope and cue-midpoint limitation |
| S40 | [Taejun Kim and Juhan Nam, *DJ StructFreak* (ISMIR 2023 late-breaking demo)][S40] | Official abstract/demo description only; no claimed replication or broad evaluation |
| S41 | [Xuran Zhou et al., *MixWeaver* (ISMIR 2026)][S41] | Official abstract and post-review updates; linked Drive PDF did not expose the full paper. Limitations and mode-specific objective caution come from posted author revisions |
| S42 | [Bo-Yu Chen et al., *Automatic DJ Transitions with Differentiable Audio Effects and Generative Adversarial Networks* (2021/2022)][S42] | Full paper text retrieved through arXiv, including listening-test caveats and baseline comparisons |
| S43 | [Alexander Refsum Jensenius, author summary of Solberg and Jensenius, *Pleasurable and Intersubjectively Embodied Experiences of Electronic Dance Music* (2017)][S43] | Author's abstract/summary of the 16-participant study; journal link was blocked. No detailed statistical claims beyond this accessible report |
| S45 | [European Broadcasting Union, Recommendation R 128 (2023)][S45] | Official publication page and stated broadcast loudness target; not a DJ-output recommendation |
| S46 | [International Telecommunication Union, Recommendation BS.1770-5 (2023)][S46] | Official measurement-standard record; algorithm purpose, not an artistic target |
| S65 | [Dave Cliff, *Hang the DJ*, HP Labs HPL-2000-104 (2000)][S65] | Original report text retrieved from an archived mirror; sequencing, trajectory and local mixing concepts, not current performance claims |
| S66 | [Matthew E. P. Davies et al., *AutoMashUpper: Automatic Creation of Multi-Song Music Mashups* (2014)][S66] | Author-hosted full paper; local compatibility, interaction, assumptions and evaluation limits |
| S67 | [Rachel Bittner et al., *Automatic Playlist Sequencing and Transitions* (ISMIR 2017)][S67] | First-party publication page and linked proceedings paper; sequencing/transition task separation |
| S68 | [Taejun Kim, Yi-Hsuan Yang and Juhan Nam, *Reverse-Engineering the Transition Regions of Real-World DJ Mixes using Sub-band Analysis with Convex Optimization* (NIME 2021)][S68] | Original full conference paper; control-curve estimation and limits of inverse explanation |
| S69 | [Thor Kell and George Tzanetakis, *Empirical Analysis of Track Selection and Ordering in Electronic Dance Music Using Audio Feature Extraction* (ISMIR 2013)][S69] | Original paper; timbre/order findings from 114 Essential Mix sets, with two-minute excerpt and EDM scope retained |
| S70 | [Sebastian Böck and Matthew E. P. Davies, *Deconstruct, Analyse, Reconstruct: How to Improve Tempo, Beat, and Downbeat Estimation* (ISMIR 2020)][S70] | Original paper; metrical hierarchy, joint estimation, stricter evaluation and ambiguity discussion |
| S71 | [Francesco Foscarin, Jan Schlüter and Gerhard Widmer, *Beat This! Accurate Beat Tracking Without DBN Postprocessing* (ISMIR 2024)][S71] | Original full preprint; diverse-data method and stated failure/continuity limitations |
| S72 | [Taejun Kim and Juhan Nam, *All-In-One Metrical and Functional Structure Analysis with Neighborhood Attentions on Demixed Audio* (2023)][S72] | Original preprint; joint beat/downbeat/segment/label estimation and demixed evidence, with dataset scope retained |
| S73 | [Hiromi Ishizaki, Keiichiro Hoashi and Yasuhiro Takishima, *Full-Automatic DJ Mixing System with Optimal Tempo Adjustment Based on Measurement Function of User Discomfort* (ISMIR 2009)][S73] | Original paper; historical treatment of half/double-tempo, strong/weak-beat alignment and gradual tempo adjustment; experiment limits retained |
| S74 | [Wei-Han Hsu et al., *DJustify: Reason-and-Verify DJ Planning for Pop Transitions and Story-Driven Sets* (2026 preprint)][S74] | Full new preprint; joint destination/cue/technique planning, rendered-audio repair, listening results and reported caveats |
| S75 | [Elad Liebman, Maytal Saar-Tsechansky and Peter Stone, *DJ-MC: A Reinforcement-Learning Agent for Music Playlist Recommendation* (2014)][S75] | Original preprint; sequential personalized song/transition preference, used only for route-learning context rather than mixing execution |
| S76 | [Zhanhong He, Hanyu Meng and Yaolong Ju, *CASM: Context-Aware Semi-Markov Post-Processor for Beat Tracking* (2026 preprint)][S76] | Emerging preprint; competing periodic interpretations and continuity decoding; not treated as replicated or selected project architecture |

### 29.4 Project sources and precedence

These relative links refer to this repository, not public web evidence:

- [Shared working agreement](../../CLAUDE.md) and [agent entry point](../../AGENTS.md).
- [Project purpose](../../AboutProjectContext.md), [current-state record](../../ProjectState.md), and [decision authority](../../Decisions.md).
- [Open work](../../Backlog.md), [historical experiments](../../Experiments.md), and [data inventory](../../Data.md).
- [Detailed engine snapshot](2026-12-15-engine-state-and-directions.md).
- [Engine instructions](../../engine/CLAUDE.md), [plan schema](../../engine/src/rdj/plan.py), [rule-2](../../engine/src/rdj/rule2.py), [renderer](../../engine/src/rdj/render.py), [critic](../../engine/src/rdj/critic.py), and [rhythm helpers](../../engine/src/rdj/rhythm.py).

Project decisions remain authoritative where they differ from general DJ possibilities. Later project state may supersede the snapshot in section 2 without changing the historical research record in this handbook.

[S01]: https://www.native-instruments.com/blogs/blog/dj-transitions
[S02]: https://www.native-instruments.com/blogs/blog/phrase-mixing
[S03]: https://www.native-instruments.com/blogs/blog/cue-points-djing
[S04]: https://mixedinkey.com/camelot-wheel/
[S05]: https://www.native-instruments.com/blogs/blog/harmonic-mixing-rules-and-how-to-break-them
[S06]: https://blog.pioneerdj.com/djtips/how-do-djs-approach-harmonic-mixing/
[S07]: https://support.serato.com/hc/en-us/articles/235191207-Slip-Mode
[S08]: https://support.serato.com/hc/en-us/articles/225122628-Quantize
[S09]: https://support.serato.com/hc/en-us/articles/115003094007-Using-Pitch-Play
[S10]: https://support.serato.com/hc/en-us/articles/5700921209615-Using-Stems
[S11]: https://support.serato.com/hc/en-us/articles/5700969287183-Preparing-tracks-for-use-with-Stems
[S12]: https://support.serato.com/hc/en-us/articles/360000067736-Looping
[S13]: https://www.ableton.com/en/manual/audio-clips-tempo-and-warping/
[S14]: https://breakfastquay.com/rubberband/integration.html
[S15]: https://support.native-instruments.com/support/solutions/articles/69000879529-traktor-setting-up-channel-gain-and-auto-gain
[S16]: https://www.djgym.co.uk/post/5-ways-to-use-echo
[S17]: https://wearecrossfader.co.uk/blog/12-high-energy-dj-transitions/
[S18]: https://blog.wearecrossfader.co.uk/blog/free-creative-mixing-dj-tutorials/
[S19]: https://blog.wearecrossfader.co.uk/blog/mix-like-a-techno-dj-3-ways-to-mix-techno/
[S20]: https://wearecrossfader.co.uk/blog/howtomixdnb/
[S21]: https://djtechtools.com/2017/09/11/mixing-songs-dont-dj-intro-4-common-techniques/
[S22]: https://djtechtools.com/2014/04/20/dj-tips-how-to-mix-pop-music/
[S23]: https://www.digitaldjtips.com/how-to-change-tempo-dj-sets/
[S24]: https://www.digitaldjtips.com/dj-tips-tricks-mixing-serato-dj-beatless-intros/
[S25]: https://www.digitaldjtips.com/how-to-read-a-crowd-and-what-happens-if-you-dont/
[S26]: https://www.digitaldjtips.com/how-pro-djs-pre-read-their-crowds/
[S27]: https://blog.pioneerdj.com/djtips/we-uncover-the-mixing-techniques-behind-every-major-genre/
[S28]: https://studioscratches.com/scratch-techniques-demo-video/
[S29]: https://www.phasedj.com/resources/scratch-tutorials
[S30]: https://daily.redbullmusicacademy.com/2019/01/roc-raida-interview/
[S31]: https://web03125.microsites03.redbull.com/2016/11/francis-grasso-interview/
[S32]: https://freshairarchive.org/segments/dj-and-hip-hop-forefather-grandmaster-flash-0
[S33]: https://daily.redbullmusicacademy.com/2018/08/encounters-scientist-and-shafiq-husayn/
[S34]: https://www.redbullmusicacademy.com/lectures/nicky-siano/
[S35]: https://www.redbullmusicacademy.com/lectures/daniele-baldelli-elevator-ride/
[S36]: https://link.springer.com/article/10.1186/s13636-018-0134-8
[S37]: https://mir-aidj.github.io/djmix-analysis/
[S38]: https://arxiv.org/abs/2007.08411
[S39]: https://www.mdpi.com/2624-6120/5/4/36
[S40]: https://ismir2023program.ismir.net/lbd_328.html
[S41]: https://ismir2026program.ismir.net/poster_428.html
[S42]: https://arxiv.org/abs/2110.06525
[S43]: https://www.arj.no/2017/05/03/emr2016/
[S44]: https://wearecrossfader.co.uk/app/online-dj-courses/house-mixing-dj-course
[S45]: https://tech.ebu.ch/publications/r128/
[S46]: https://www.itu.int/rec/R-REC-BS.1770/en
[S47]: https://support.allen-heath.com/hc/en-gb/articles/43053562464017-Xone-96-User-Guide
[S48]: https://spotify.github.io/pedalboard/reference/pedalboard.html
[S49]: https://djtechtools.com/2017/08/08/every-dj-making-edits/
[S50]: https://support.serato.com/hc/en-us/articles/18047547231247-Beatgrids
[S51]: https://www.digitaldjtips.com/how-to-dj-warm-up-sets/
[S52]: https://djtechtools.com/2011/02/23/dancing-a-djs-secret-skill/
[S53]: https://djtechtools.com/2013/04/14/mixing-techniques-for-djs-5-tempo-changing-techniques/
[S54]: https://support.serato.com/hc/en-us/articles/18046095645327-Loop-Roll
[S55]: https://studioscratches.com/chirp-scratch-tutorial/
[S56]: https://studioscratches.com/flare-scratch-tutorial/
[S57]: https://studioscratches.com/chirp-flare-scratch-tutorial/
[S58]: https://www.studioscratches.com/wp-content/uploads/2011/01/TTMv1_Eng.pdf
[S59]: https://support.serato.com/hc/en-us/articles/223363407-DJ-Preferences
[S60]: https://www.redbullmusicacademy.com/lectures/winston-hazel-toddla-t-and-dj-q/
[S61]: https://studioscratches.com/scratchy-100-baby-scratch-tutorial/
[S62]: https://studioscratches.com/tear-scratch-tutorial-video/
[S63]: https://studioscratches.com/transformer-scratch-tutorial/
[S64]: https://studioscratches.com/scratchy-100-crab-scratch-tutorial/
[S65]: https://shiftleft.com/mirrors/www.hpl.hp.com/techreports/2000/HPL-2000-104.pdf
[S66]: https://staff.aist.go.jp/m.goto/PAPER/IEEETASLP201412davies.pdf
[S67]: https://archives.ismir.net/ismir2017/paper/000086.pdf
[S68]: https://nime.pubpub.org/pub/g7avj1a7/release/1
[S69]: https://archives.ismir.net/ismir2013/paper/000210.pdf
[S70]: https://archives.ismir.net/ismir2020/paper/000223.pdf
[S71]: https://arxiv.org/abs/2407.21658
[S72]: https://arxiv.org/abs/2307.16425
[S73]: https://archives.ismir.net/ismir2009/paper/000043.pdf
[S74]: https://arxiv.org/abs/2610.33434
[S75]: https://arxiv.org/abs/1401.1880
[S76]: https://arxiv.org/abs/2610.09318
