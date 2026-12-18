# FreeReign • Build a transition planner and a private listening room

Implementation specification for Claude Opus 5.5 • 16 December 2026 • RES-006 • Route DJ

**Finish with playable music.** On the collaborator laptop, select an ordered pair, generate alternatives, listen to three blinded outputs, record independent marks, restart both services, recover the review, and export the evidence. Repeat with a different pair. Show which musical decisions changed and why. Run the learning code on eligible real evidence when it exists. Keep the existing default available throughout.

[Listening decisions and research](2026-12-16-musical-judgment-and-arena.md) · [E23 audit](../audits/2026-12-16-listening-audit.md) · [Handbook](2026-12-15-dj-technique-handbook.md) · [Decisions](../../Decisions.md) · [Backlog](../../Backlog.md)

## 1. What to build and in what order

| Milestone | Deliverable | Proof before moving on |
| --- | --- | --- |
| M0 • ENG-042 | Frozen replay and private development set | Reproduce 16 sidecars, the seven PCM checks and E24 denominators, or explain and isolate any divergence. |
| M1 • ENG-040/045 | Event inventory and diverse candidate generator | Recover both improved 10 cues together. Print where every proposed window was retained or lost. |
| M2 • ENG-041/045/046 | Deterministic rendering, explicit roles, technique sequences and verification | Real local renders for the listening matrix, including failures and fallbacks. Protect 07. |
| M3 • ENG-038/043, WEB-12 | Matched blind three-way localhost review and export | A reviewer can resume after restart and all eight mark states per clip round-trip. Compare changed versions and controlled variants separately. |
| M4 • ENG-047, ENG-015/028 | Feedback analysis, grouped training, advisory ranking and discovery sampling | Reproduce the report from one export. Train and evaluate when eligible. Test refusal to fit on unsuitable data. |
| M5 • ENG-044, WEB-8, ENG-027 | Independent two-way evaluation path and release safeguards | Prove that neither one vote nor development data can promote a model. Real release voting waits for both people. |

Start with engine changes and a playable 07/13/16 batch. Then fill the seven-pair set and finish the review and learning loop. Work sequentially. Do not stop at architecture, a static UI, a list of commands or a synthetic demonstration. Ship a locally usable experiment even if it is too early to train or release.

**Authority and boundaries.** This document specifies a development experiment. It records the request for local feedback. It leaves D1–D13, production schema, Q13 delivery, Q16 human veto, Q17 cohort rules and Q18 release statistics intact. Use isolated opt-in modules for unresolved choices. Keep existing planner defaults, legacy arena files, vote meanings and clip cohorts readable and unchanged. Record required owner decisions before changing shared defaults. Do not deploy, publish, tunnel, request credentials, touch Netlify or Cloudflare, send clips to services or create public links. Hosting needs a later successful human listening test and explicit authorization.

### Working environment

1. Follow root AGENTS.md and CLAUDE.md, ProjectState.md, Backlog.md, Decisions.md, Data.md and the engine and web CLAUDE.md files. Claim the relevant unclaimed rows, preserve other work, inspect git status and list callers and invariants before cross-stack edits. Work test first. No Git writes. Use scripts for recordings under the standing repo rule. Human listeners provide the votes.
2. Edit the Windows checkout `D:\DJ\FreeReign`. WSL has the actual audio, analyses and Python environment at `~/freereign`. Verify the paths, current commit, dirty source hash, codecs, storage, device and selected library. Run one processing job at a time on this laptop. No mass reanalysis. Do not silently test the other checkout.
3. Use a separate private WSL experiment root. Have the prepare command validate and copy the snapshot from a read-only input root, supplied via `--source-library` on the first run. Copy the required analysis snapshots, overrides, labels, benchmark inputs and stems while preserving paths and hashes. Treat the originals and source songs as read-only. Use a manifest of missing dependencies. Test fixtures go in a different temporary root. Never edit generated analysis JSON by hand. No audio, votes, personal notes, stems, models or generated sets in Git.
4. Before work, locate the CLI, scripts, loaders, API serializers, ID and cache clients, arena builders, route controller, browser timeline, exports and tests that consume each changed type. Document the actual list in the implementation summary. Preserve existing schema 1 behavior byte for byte. Add new types through adapters.

Example WSL shell for this machine for creating and verifying the snapshot. Use the same environment for both measurement and service processes. `rdj` below abbreviates `python -m rdj.cli` from that environment.

```bash
export CODE=/mnt/d/DJ/FreeReign
export LAB="$HOME/freereign-local-review"
export RDJ_SONGS_ROOT="$HOME/freereign/songs"
export RDJ_LIBRARY_ROOT="$LAB/library"
export PYTHONPATH="$CODE/engine/src"
source "$HOME/freereign/engine/.venv/bin/activate"
cd "$CODE/engine"
python -c 'import rdj.planner as p; print(p.__file__)'
python -m rdj.cli doctor
```

When using uv for the repository gates, verify the effective environment still includes the installed extras and the intended source tree. Keep the shared GPU environment intact.

## 2. Freeze the baseline before improving it

**M0.** Extend the evaluation flow in `engine/scripts/{listening_set,transition_eval,reel_metric}.py` through a new replay command. Never overwrite date-based output. Snapshot selection and order, direction, playhead, seed, labels and overrides, IDs and source hashes, analyzer stamps, versions of renderer, critic and dependencies, candidate features, scores, decisions, and the actual selected plans. Save the source-tree digest as well as the commit. Cache each immutable run by a content digest, with atomic artifact writes and a manifest written last. A retry resumes only verified files.

Use `library/_listening/20261215/list.csv` and its sidecars. Resolve both track IDs from each file. Freeze the seven ordered pairs **07, 16, 13, 02, 03, 04, 05**. Add 10 for cue regression, 09 and R100 for preservation, R052 for intentional space. Handpick shared anchors and intended surprises now. Keep archive replays, top-policy output and hand-edited diagnostics in distinct sets. The archived 13 and 16 are move showcases. Replacing the top rule-2 result with the showcase would bias the contest.

| Identity | Meaning |
| --- | --- |
| v1, v2, v3 in the listening room | Working interpretation of three audible choices. Best eligible rule-1, frozen rule-2 and experimental rule-3 on the same ordered pair, direction, playhead and evidence. One deterministic winner per policy. |
| Critic 1, 2, 3 | Historical measurement versions. A critic measures a render. To compare critics, replay verified historical evaluators on identical audio or show unavailable. Keep the same frozen critic v3 measurement on every candidate. In results, compare critic 1/2/3 scores, faults and disagreements against listener marks on the same clips. Show sample counts and missing evaluators. |
| Controlled variants A/B/C | Same policy, one declared change such as preparation length. Store the actual delta. If cues or processing must also change, label the comparison multifactor. |
| Release A/B | Frozen incumbent and challenger on unseen contexts after approval. Use direct two-way outcomes only. |

Record missing plan, rejected plan, render error, duplicate audio, insufficient context, excluded exposure and human skip separately. Keep full denominators. If policy outputs coincide, show that in the coverage report and offer a separate variant study. Never manufacture a third version. Freeze `plan_id` for schema 1 and add a separate identity over effective inputs, DSP build, routing and timeline. Hash raw PCM and delivered clips too. Detect near-duplicates by aligned level-matched signal comparison and event differences. Verify borderline duplicates manually during development.

**Targets for replay.** At E24, 38 usable reel rows cover 28 starts, 34 ordered pairs and 14 connected track groups. Joint one-bar hits were 1/38 at top, 18/38 anywhere, 23/38 in expanded geometry. The last count is an opportunity, not guaranteed playable coverage. Preserve the Q10 destination hit@10 and separate one-bar exit and entry metrics. Reproduce the existing definitions and splits first. Pin the current baseline because an earlier pre-prior report selected different moves. For E25 compare the seven archived and regenerated PCM16 stereo arrays after identical WAV conversion. Float peaks before file encoding are a different comparison.

## 3. Generate the right musical alternatives

**M1.** Keep `planner.py`, `rule2.py` and `plan.py` old paths callable. Add an opt-in rule-3 planner, a typed event inventory and an experimental plan compiler. Register with planner version selection, CLI, evaluation scripts and the private API. The model chooses among legal plans. Only deterministic DSP produces sound.

**Event inventory.** Build on `planner.load_view`, `_points`, `analyzers/{beats,structure,energy,key,lyrics,stems,style}.py` and `keys.py`. Add versioned, stamped derived features. For each event store track, source sample and seconds, beat/bar and phase, uncertainty interval, confidence source, role, salience, and dependency stamps. Distinguish detected, inferred, manually annotated and unknown. Rebuild only stale derivatives. Fall back gracefully without lyrics or stems.

- Track local pulse, kick/snare accents, downbeats, subdivisions, fills, tempo drift, quiet rests and sustained bass returns. Distinguish a synth arrival from a drum drop.
- Identify line onsets, protected pickups, meaningful release, breaths, lead versus ad-lib and held vowels. Intersect word timings with vocal activity and compare to the source. Two vocal-active bars do not prove a cut through a word.
- Build candidate hooks from repeated melodic/rhythmic material, prominence and changes in texture. Report salience and uncertainty. Validate against independent highlighted passages. Keep the target distinct from where the incoming file must start.
- Store aligned local pitch-class profiles, bass notes and chord-cycle position with confidence. Compare only audible pitched roles during simultaneous exposure. Test unpitched drums, a compatible chord change, ambiguous key, wrong chord phase and no simultaneous notes. Keep the global wheel as weak context. Evaluate exact key and wheel-neighbor agreement on human-labeled passages separately from preference lift.
- Persist local drum character, density, energy trajectory and vocal delivery alongside whole-song style. For development, the manifest fixes B and a reason for the match. Separately evaluate automatic suggestions on the fixed party pool. Respect scene, direction, recent songs and playhead. Return multiple feasible moments for each shortlisted B. Report failures in retrieval independently of failures in mixing.

### Selection sequence

```text
choose(context, ordered_pair):
    locate A's protected ending and B's intended reveal
    propose structural points, adjacent downbeats and pickup-safe lead-ins
    pair exit, entry, reveal and lead/low ownership alternatives
    reject unavailable source, impossible timing and unsafe transforms
    keep a diverse shortlist including incumbent and a simple fallback
    compile legal technique sequences and predict costs
    render distinct finalists, measure whole handovers and try bounded repairs
    return best verified plan plus alternatives, or continue A with a reason
```

Search around each section, phrase, complete line and plausible drum or hook arrival. Start with ±1 downbeat, then ±2 where needed. Keep the structural downbeat as anchor. Represent pickup audio as measured preroll. Count backward from the target through B's source map. For constant rate r, a pickup at v before target u needs (u − v) / r output seconds. If it cannot fit, move the anchor or select another launch. Respect source bounds, A's current position, preparation latency and B's remaining continuation.

Start with 24 distinct windows per fixed pair and four renders total including repairs. Compare 8/24/48 against uncapped offline search. Reserve slots across moments, duration, method and intended payoff, with a deterministic tie-break. Log candidates after generation, feasibility, pruning, ranking and render. Report joint recall at each stage, median rank, p50/p95 planning and preparation latency, CPU/GPU cost and cache hits. Tune breadth before weights if usable cues disappear early. Keep diagnostic ablations outside the live budget.

**Test first.** In 10 recover A bar 108 at 165.24 s and B bar 23 at 50.98 s together, without hardcoding IDs in production. Preserve the pickup before the hook. Check a first-bar launch, missing timestamp, uncertain breath, long rest, half-time reading, playhead already past cue and no safe transition. Verify every result is reproducible with shuffled input ordering.

## 4. Render a sequence with a single clock

**M2.** Introduce a versioned experimental representation alongside schema 1. Carry A/B IDs, context, anchors, pickup, reveal, expected resolution, one lead owner and low-end owner per interval, optional intentional gaps, stem source, processing, confidence and fallback. Compile it into explicit sample ranges and primitives in `render.py`. Extend tests and serializers for schema dispatch. Unknown or malformed instructions must fail clearly. Include every audible choice in identity. Keep ranking explanations outside playback identity.

### Legal techniques and durations

1. **Prepare.** Compare a short control against 2, 4, 8 and 16 bars when allowed. Use an open instrumental region, rhythm under A, or A-only filtering. Specify separately how many bars both drums sound, both lead voices sound and how long the tail lasts.
2. **Transfer.** Exchange bass when the target source actually has a kick or bass note. Preserve A's last syllable, make space before B's pickup and assign one dominant verbal stream. Allow an explicitly tagged response or sustained vowel when roles remain intelligible. A moment of thin bass can be intentional if a recovery is scheduled.
3. **Resolve.** A clean release, a short filtered echo in an empty space or a controlled wash. Restore B to the original file with gain and speed back at unity. Ensure an unbroken next phrase.

Generate one to three compatible actions, including simple cuts. For example, in 16 introduce B's rhythm, clear A's voice during a breath, exchange lows at the next viable B hit. Compare the simplest equivalent. Prevent duplicate starts, overlapping conflicting automation, contradictory low owners, dry A after stop, chopped pickups, an echo over a new lyric, simultaneous full-strength bass without a tested reason, and indefinite tails. Penalize unnecessary processing. Reject invalid states at compilation. Never concatenate arbitrary move names.

### Clock and local beat matching

- Use integer output samples at the renderer's 44,100 Hz timeline. Store A source → output and B source → output maps, inverse maps, event samples and measured residuals. For legacy plans preserve A exit = beat 0, one beat of preroll before the earliest primitive, A-clock gain/EQ and B stretches expressed in input beats consumed from B's launch. Track dry stop, wet end, first audible B, rate restoration and native `b_from_s` separately.
- For one B beat spanning q A periods use r = T_B / (q × T_A). Compare q in {0.5, 1, 2} against snare, subdivision, bar phase and groove. Retain current hard overlap guards in the first pilot, including straight-time mapping, 3% tempo difference, grid spread 0.10, regularity and 32 s cap. Unknown timing calls for a shorter verified alternative. Test the 0.002 near-unity exception explicitly.
- Hold B matched while drums coexist. For the baseline return to unity over eight B input beats. For experiments compare a later or gentler return when musically free. Derive maps from the actual DSP output lengths and measured landmarks. Ramp integral and inverse must agree within the chosen sample rounding. Validate on impulses and real drum attacks. A nominal rate curve alone cannot prove local phase.
- Measure signed onset error per matched event over time. A fixed bias suggests launch phase, a slope suggests rate, a jump suggests a grid or splice fault. Repair candidates once within the render budget. Preserve swing and deliberate displacement. If unstable, shorten or reset rather than force a long blend.
- Reuse the same map in private preview, metrics, exports and `web/lib/music-engine/api/timeline.ts`. Never project native speed backward through stretched material. Verify scheduling, pause, seek and resume on both sides of launch, A stop, ramp and segment end. Test late queue and visual track flip separately from uninterrupted playback.

### Optional stem routing

Extend the deck loader to resolve the correct stamped vocal and instrumental assets for the exact source. Decode, resample once, verify lengths, channel layout, delay and local alignment against the original. Measure bleed and drum damage. Estimate offset using reliable shared nonvocal passages. Reject inconsistent offsets. Keep stereo alignment and apply the same time map to all routes.

Start with `full → instrumental → full` where musically needed, or stay instrumental until A stops. Switch at a measured gap in singing. Compare a short phase-aware gain crossfade with the 80 ms E23 example. Correlated material can gain level in an equal-power fade. Check summed peaks, pumping, timbre, cancellation, residual voice and rhythm against the untouched mix. Avoid adding a vocal to a full mix containing it. Preserve wet-tail source history. If stem quality or stamps fail, fall back to a verified full-mix plan with a new identity and recorded reason. A two-stem split gives no isolated drum or bass channel.

### Verify the entire transition

Preserve `critic.py` VERSION 3 and its callers. Run it on the canonical untrimmed preview. Store new measurements in a separate versioned diagnostic record. Reference the exact input, pre-limiter deck buses, gain envelopes, final sum and delivered decoded clip. Muted rerenders may drive a limiter differently. Test the deck signals and the actual sum. Measure from setup through at least two settled B bars, extending through any remaining tail or return to native playback.

| Detector | Output and action |
| --- | --- |
| Pulse | Local expected kicks/snares versus matched salient attacks per deck and sum. Keep signed residual, inter-onset interval divided by local period, unmatched attacks, phase dispersion, confidence and where a double or hole occurred. Match monotonically with skips. Inspect around every switch, fade and splice. |
| Lead | Protected attack/release retained, weighted seconds of competing intelligible words, longest collision, time to first complete B line and residual stem leakage. Repair launch or clear one role. |
| Low end | Per-beat and per-bar power below 150 Hz, attack strength, depth and duration of deficits, section medians, recovery time and promised drop owner. Compare to native passage and declared intent. |
| Harmony | Exposed local chroma and bass compatibility with tuning and chord phase. Report coverage, uncertainty and competing sources. Isolate native B, processed B and the blend when listeners flag a change. |
| Render integrity | Bounds, continuity, audible seams, clipping, true peak, limiter action, level drift, speed restoration and unexpected silence. Reject broken files before review. |

Synthetic fixtures at 120 BPM should include 500 ms steady hits, two attacks 120 ms apart straddling the switch, a missing hit producing 1,000 ms, and offbeats, swing, ghost notes, fills, half-time and planned breaks as controls. Include constant offset, opposing drift that cancels in total duration, weak bass, inverted polarity, a pickup before the beat and two singing voices at equal BPM. Evaluate false positives and missed cases on human bookmarks. Treat musical warnings as evidence. Only verified technical failures automatically disqualify a render. Log every rejection and prevent a failed diagnostic from looking like a perfect score.

## 5. What to play first

Keep originals accessible separately after the blind review. Use the following **development** trials. Pin the untouched source and comparable event per row. Render a focused contrast with controls held fixed wherever possible. Repeat with fresh song groups before generalizing. The plan can pass engineering tests while the sound still fails.

| Pair | First controlled experiment | Acceptance question |
| --- | --- | --- |
| 07 Heroes → Levels | Preserve reference 15.48–45.95. Compare original low exchange at −32 beats, −16 and an event-driven exchange. Inspect 30.71, 38.33, 44.05–45.95 and the next bars. | Does the alternative keep the long arc at least as smooth and resolve the intended drop without moving a hole elsewhere? Keep original if uncertain. |
| 16 Chosen → Baby By Me | Full mix versus instrumental change at 20.05 versus a natural opening. Match level, keep low EQ fixed. Then separately test bass recovery. | Can the listener follow the complete incoming refrain without losing groove or hearing separation damage? |
| 13 Secrets → No Promises | Original, pickup-safe transition at the same reveal, then that pickup with two bars of incoming rhythm. Next try 2/4/8 while retaining the same verbal targets. Keep the existing top blend as a separate comparator. | Are both vocal gestures intact? Does priming help beyond fixing the syllables? |
| 02 When Did You Get Hot? → Too Many Nights | Keep B's sub entrance. Vary A clearance or low preparation one at a time. Include 37.25 and 48.31 in playback. | Is the contrast deliberate, or does it sound like an edit? Which time was marked? |
| 03 NASA → E.T. | Keep the chosen highlight. Try earlier B pickup, then another A completion. Rate song fit separately. | Does a complete attack help even if the listener still dislikes the pairing? |
| 04 Don't Stop Me Now → Sk8er Boi | Original echo plus A-only 2/4/8-bar preparation in staged comparisons. Keep the simultaneous-drum guard. | How much warning helps? Would the same listener still decline the style switch? |
| 05 We Still Don't Trust You → Passionfruit | Diagnose native B around 76.10 source seconds, processed B and full blend around 33.00 preview seconds. Then vary one rate, gain or chord-window choice. | Does the change in tonal fit follow the recording, processing or overlap? Keep diagnostic solos out of preference training. |

For 10 add the original, B-only correction and both corrected cues. For R052 preserve an intentional rest and for R100 protect the vocal over the arriving accompaniment. No production exception may depend on any of these track IDs.

## 6. Build the stateful localhost listening room

**M3.** Extend the FastAPI service in `api.py` and the existing Next.js app with a separate development route such as `/review`. Keep `arena.py` and `leaderboard.py` readers for prior data intact. Add a small typed review contract behind a controller, reducer, selectors and mock/API adapters. Respect `MusicEngine` boundaries. No fixtures in visual components. Use an isolated playback queue that stops the normal player on entry and releases resources on exit.

### Assemble a fair comparison

Choose the exact same ordered songs and intent. Before rendering, declare the comparable event such as the new lead's first complete attack or the target bass impact. Set zero there for every side. Compute left span from earliest required setup and right span through the last tail, restoration, native splice and clear B resolution. Use the largest left and right spans across all three, plus enough clean context for identical fades. Never time-stretch for alignment or pad one choice with silence. If no homologous event exists, move the case to a clearly labeled whole-plan review. If context is insufficient, mark unavailable.

Keep the 30 s historical protocol untouched. Use a separate extended cohort whenever necessary. Normalize with one constant gain per clip toward −16 LUFS. Lower the common target when peaks require it. Match fades outside evidence windows, codec and duration, then decode and remeasure. Initial test tolerances are ≤0.5 LU difference within the set and ≤−1 dBTP delivered ceiling. Correct or reject exceptions. Verify codec padding and seek alignment on the delivered sample timeline. Store original and delivered measurements separately.

### User experience

- Pick a local pseudonymous reviewer, select a prepared pair or queue available A and B from the real private library in order, choose intent and start. Provide the seven presets. Show analysis readiness, render status and recoverable errors. Keep processing sequential and resumable. A failed or missing version stays visible as a coverage result.
- Show three side-by-side cards on desktop and stacked cards on mobile. Randomize all six permutations per reviewer and comparison, persist the assignment and independently randomize suggested first play. Display neutral A/B/C until submission. Hide planner names, file names, scores, hints, source paths and sidecar metadata in responses, media URLs, headers and UI. Use opaque IDs. Keep alternative mode and version review distinguishable.
- Play one at a time. Provide safe play/pause, replay, keyboard shortcuts, linked seek relative to the declared event, loop, restart, full-context playback, and a “mark this moment” control storing clip and event-relative time. Avoid gaps and double playback on rapid switching. Show which required regions have played. Measure actual contiguous played intervals, excluding seeks, buffering, muted playback and background pauses. Merge unique spans. Count replays separately. Do not count a seek to the end as listening.
- On **each clip**, provide three independent toggle buttons **✗ Bad**, **✓ Good**, **♡ Best of three**. Any of the eight combinations is valid, including all three, no mark and multiple favorites across clips. Never clear another button automatically. Use readable labels, visible focus and aria-pressed. Add optional reason tags for double beat, missing beat, vocal crowding, clipped pickup, bass, harmony, style, length, processing and payoff. Support optional notes and timestamps. Ask pair fit separately from execution. A favorite can still be bad.
- Autosave changes with visible saving/saved/retry state. Resume exact queue, assignment, marks, bookmarks and progress after browser or server restart. Do not autoplay on resume. Separate draft, skipped, explicitly submitted without marks and completed with marks. Permit incomplete feedback and flag it as partial. A comparative judgment is eligible for analysis only after all three required spans were covered and submitted blind. Reveal versions and the diagnostic timeline only after submission on request. Preserve the first blind submission. Label later revisions after reveal as unblinded.
- Make export and a local summary available from the results view. Include per-pair completion, unresolved clips, marks, repetitions, bookmarks and the largest disagreements. Confirm no production votes are written when testing. Check 1440, 1024, 768 and 390 px widths plus keyboard and existing route shortcuts.

### Proposed service boundary and storage

Use a private local SQLite database outside Git, for example `$LAB/review.sqlite3` on WSL's local filesystem, with versioned migrations, transactions, foreign keys and backup/restore tests. Keep immutable clip files on disk. Store relative opaque references in the database. Explicitly configure this root. Never expose arbitrary paths or serve the source library as static content. Loopback only, approved local origin only, no remote stores, external analytics or upload. Keep reviewer state isolated, validate request origin on writes and avoid logging notes or personal identifiers.

| Proposed interface | Contract |
| --- | --- |
| GET /api/review/pairs and POST /api/review/jobs | Local selection, existing set or generation request. Validate IDs and policy against the catalog. Return an idempotent job handle. |
| GET /api/review/jobs/{id} | Queued, running, completed, partial, unavailable or failed, with retryable reason and progress. Recover stale jobs after restart. |
| POST /api/review/sessions and GET /api/review/sessions/{id} | Create or resume an assignment with opaque arms, duration, comparable event, required playback ranges, state and revision. No hidden arm mapping in the blind DTO. |
| GET /api/review/media/{token} | Only authorized session clips. Support range requests, seeking and content type. Reject unknown tokens and path traversal. |
| POST /api/review/sessions/{id}/events | Append playback intervals, marks, bookmarks, note edits, submit, skip or reveal. Validate arm membership and clip duration. Return canonical revision. |
| GET /api/review/results and POST /api/review/export | Local summaries and explicit private export. Reveal mapping only for eligible completed reviews. Use a separate analysis export for unblinded work. |

I recommend separate tables for immutable runs, pairs, candidates, clips, comparisons, assignments, review_events, submissions, jobs and schema_migrations. Bind developer manifests to policy, model, audio hashes and measurement versions. Enforce unique (session_id, event_id), plus revision checks inside the same transaction. Repeated same payload returns the original acknowledgment. Conflicting payload or stale edit returns 409 with recovery guidance. Use a client outbox for unsent events and reconcile on reconnect. A refresh cannot silently lose edits or reshuffle. Never use browser storage as the only durable record.

Example one-clip update. Server derives versions, plan identities, exposure status and reviewer from stored assignment.

```json
{
  "event_id": "evt-104",
  "expected_revision": 12,
  "type": "marks_changed",
  "arm": "opaque-72",
  "marks": {"bad": true, "good": false, "best": true},
  "reasons": ["missing_beat"],
  "bookmark_ms": 19420
}
```

**Return path for analysis.** Write a private export directory with manifest, schema version, cohort, hashes, canonical events JSONL, submitted reviews JSONL, a flat UTF-8 CSV per clip and a concise Markdown report. Use stable ordering and pseudonyms. Include pair and plan IDs, blinded order and actual first play, policy/critic versions, declared contrast, model features, marks as separate booleans, listening intervals, exposure flags, event-relative timestamps, reasons, revision, blinding and outcome status. Exclude audio, lyrics, paths, credentials and identifying information. Omit free text by default and offer a reviewed local opt-in. Escape spreadsheet formula prefixes in CSV, retaining raw values only in private JSON. Reimport into an empty test database and reproduce counts. Never merge this format into Arena votes.

Test all eight mark states and all six permutations, multiple hearts, all rejected, untouched versus submitted blank, two profiles, stale tabs, duplicate submissions, out-of-order network events, interruption mid-save, restarts, unavailable clips, order reveal, and past-end seeks. Verify decoded 07 includes the initial preparation and complete resolution. Exercise a real local set in the browser using a separate disposable test profile. Remove test data from eligible outputs.

## 7. Learn from human feedback without teaching the wrong task

**M4.** Implement working export analysis, dataset construction, grouped training, evaluation, model loading and an advisory reranker. Include deterministic CLI entry points and tests. Pre-vote work is candidate tuning against reels, fixtures and listener critiques. The seven known opinions guide development. They are unblinded and never become seven fabricated blind ratings. E24 found zero votes in the inspected store. Check again before training.

### Treat each observation according to its meaning

| Observation | Use |
| --- | --- |
| ✗ alone or ✓ alone, with or without a heart | Explicit negative or positive acceptance for that clip if submitted and heard. |
| ✗ and ✓ together | Keep both. Report mixed feedback. Exclude from binary acceptance fitting. Use reasons to inspect what worked and what failed. |
| Neither ✗ nor ✓ | No acceptance target. A heart still carries relative information. |
| One or two hearts | In a complete blind triple, every heart outranks each non-heart for exploratory analysis. Give all derived edges together weight one per review. No implied order between two hearts or two unmarked clips. |
| Zero or three hearts | Report the actual marks. No directional comparison. Three bad clips can still have a relative favorite. |
| Direct D13 left/right, tie, both bad | Directional targets 1/0, tie 0.5 with decisive-only sensitivity. Both bad gives two negatives, no directional fit row, and half credit in D13 reporting. No absolute positive label follows from a win alone. |
| Partial exposure, skipped, post-reveal edit, duplicate or synthetic | Retain for diagnostics with explicit reasons. Exclude from primary preference fitting and confirmation. |

Generate separate reports for version review, same-engine contrasts, diagnostics, direct blind duels and confirmation. Summarize bad, good, mixed, best, rejected favorites, no preference, exposure and missingness with denominators per pair, reviewer and planner. Rates need not sum to 100%. Show paired differences, disagreements and reason timestamps mapped to engineering events. Flag short-versus-long, vocal occupancy, entry continuity, low ownership and pairing hypotheses. Do not attribute a bundled version change to one technique.

### Implement training in stages

1. **Before votes.** Measure proposal recall, reel metrics, runtime and rendered faults against frozen baselines. If fitting a cue prior, isolate it as weak supervision using confidence-filtered reel windows, multiple possible matches and grouped validation. Unselected legal windows are unlabeled. No song-ID rules, critic-as-human targets or learned taste claims. Keep manual tuning separate from held-out results.
2. **Make immutable datasets.** Freeze eligibility and extraction version before reading labels. Group all shared songs, related edits, reversed orders, repeated listens and derived edges together. Partition connected components by track and associated reel family into development, validation and a sealed confirmation pool before sampling. Use grouped folds only inside development. Keep a future batch for temporal checks. Report unique groups, listeners and choices, plus excluded rows and label balance. If one giant component prevents a split, acquire fresh disjoint groups. Never fall back to a random row split.
3. **Start small.** Fit a regularized logistic pairwise model on eligible direct discovery duels. For a complete comparison use d = f(left) − f(right), probability = sigmoid(w · d + side_bias + first_play_effect). Fit preprocessing and L2 selection within grouped training folds. Remove presentation effects at inference. Test that swapping plans complements the unbiased probability. Compare against 0.5, scaled rule-score difference and move-only baselines. Keep the optional three-way heart model separate and exploratory. Compare with and without its evidence on fresh direct duels before any reuse. No triple counts as an official vote.
4. **Learn what listeners will keep.** Fit a separate regularized acceptance model only with explicit positives and negatives, adequate groups and validation. Before this, report counts. Never let a model force a winner among universally disliked choices. Use refusal or a safe fallback. Keep acceptance separate from preference ranking.
5. **Features.** Use lost attack duration and confidence, unfinished ending, competing lead duration, lead-free priming bars, pulse residual and unmatched events, bass deficit and recovery relative to intent, exposed harmonic tension, local style continuity, time-stretch cost, chosen move sequence and evidence masks. Add length × vocal collision and hold × bass gap only when supported. Exclude IDs, policy version, presentation order, filenames and future feedback from musical utility. Whole-pair constants cancel for a fixed pair. Learn destination choice only from separate appropriately designed evidence.
6. **Evidence checks.** If no eligible rows, insufficient independent folds, no usable outcomes, no feature variation or unidentifiable parameters, return `insufficient_data` with exact counts, reasons and the next useful contrasts. Write no new active weights. Run a deterministic isolated synthetic test for directional recovery, position bias, identity comparisons, stale features and grouping. Keep test results out of real metrics. When sufficient real evidence exists, actually run fitting and held-out evaluation. Save coefficients, scaler, dependency versions, training IDs and hashes, features, eligibility, seed, split and metrics. Refuse incompatible models.
7. **Evaluate in shadow.** Report group-balanced log loss, Brier score, calibration, decisive accuracy, per-listener direction, both-bad frequency, coverage, abstention, exposure and runtime. Compare held-out choices before and after reranking and rerun Q10. Inspect gains by length, vocal density, technique, tempo and scene. Save advisory rankings alongside actual choices. A poor or uncertain model leaves rule-2 in control.

### Adaptive discovery and later reinforcement learning

Build the same-pair discovery generator independently from the release builder. For the first 24 direct comparisons, schedule eight cue-only, six lead or bass transfer, four technique, four full-plan and two hidden repeat/order checks. Exclude checks from training. Use fresh songs. Match duration and evidence per comparison. Preserve randomized screen position and first-play suggestion separately.

Implement a contextual dueling bandit as a batch sampler over verified candidate pairs. Begin stratified random. With usable models, try 50% strong contenders, 30% high model disagreement and 20% uniform exploration. Define stratum and context draws first. Normalize each lane, redistribute empty mass and log the full mixture probability of each selected duel, including every lane that can draw it. Log context probability, eligible set, excluded options, seed, policy and display randomization before feedback. Test probability sums and full support. Compare with stratified random at equal listening time on untouched groups. Never explore in regular playback or confirmation. Unsupported actions cannot be evaluated by reweighting. Report effective sample size and weight extremes before any off-policy claim.

A ranker learns preferences. A bandit chooses which comparison to ask for. Long-horizon RL waits for evidence that past moves, energy trajectory, unresolved builds or fatigue change later decisions. First compare short lookahead with greedy selection on human-rated multi-song passages. Q8's real learning loop requires real feedback, a fitted model, a subsequent sampled batch and evaluation. State exactly which steps ran.

## 8. Keep the release decision independent

**M5.** Add an opt-in two-planner builder using one frozen best plan per eligible context, with blind left/right, tie and both-bad. Keep the side-by-side design. Require exposure through both complete handovers. Retain per-side keep questions separately. Verify blinding from UI and payload, with no identity in pre-vote responses. Exclude repeats, development songs, calibration trials, adapted examples and any historical row whose eligibility cannot be verified. Keep the entire coverage ledger.

Implement a separate fail-closed release report combining Arena and reel evidence. Until Q17/Q18 are settled, report proposed calculations with a hold status. Predeclare the incumbent, endpoints, exposure policy, fixed sample and stopping point before confirmation. Simulate sample requirements with realistic tie and group rates. Balance the named panel and show each person's result. Resample independent music groups with both listeners retained when enough groups exist. Withhold clearance if intervals degenerate or information is inadequate. Confirm with tests that a lone synthetic win, one repeated listener on one song, all identical versions, missing arms, unheard votes, only ties, only both-bad or a stale benchmark cannot pass.

D4/D13 require a win share above 50% with the 95% interval excluding 50%, counting ties and both bad as half, plus no reel regression. Report destination hit@10, one-bar A exit, B entry and joint success with fixed denominators. Pending Q18, flag any required endpoint decline. A critical playback fault, missing human approval or insufficient evidence keeps the incumbent. No automatic rollout. Keep an instant opt-out to rule-2.

## 9. Commands and handback

These are proposed command contracts to implement and document, **not existing commands**. Keep them scriptable. A generated manifest must supply real IDs and paths so the user never has to fill out raw JSON.

```bash
python -m rdj.cli review prepare --source-library "$HOME/freereign/library" --from-listening 20261215 --pairs 07,16,13,02,03,04,05 --set pilot01
python -m rdj.cli review build --set pilot01 --mode versions --planners rule-1,rule-2,rule-3
python -m rdj.cli review build --set pilot01 --mode contrasts
python -m rdj.cli review verify --set pilot01
python -m rdj.cli serve --host 127.0.0.1 --port 8765 --origin http://127.0.0.1:3000
```

In Windows PowerShell from the checkout, use the existing app. Verify the API base resolves to the local service.

```powershell
Set-Location -LiteralPath D:\DJ\FreeReign\web
$env:NEXT_PUBLIC_RDJ_ENGINE = "api"
npm run dev -- --hostname 127.0.0.1 --port 3000
```

Open `http://127.0.0.1:3000/review`. Once local reviews exist, the following proposed commands must work without editing the database. Keep review export and direct Arena inputs distinct. Include help, return codes, deterministic seeds, a versioned report directory and a concise status for each stage.

```bash
python -m rdj.cli review export --set pilot01 --out "$LAB/exports/pilot01"
python -m rdj.cli review analyze --input "$LAB/exports/pilot01"
python -m rdj.cli learn fit --source review --set pilot01 --target acceptance --shadow
python -m rdj.cli learn fit --source arena --cohort discovery --target preference --shadow
python -m rdj.cli learn evaluate --cohort discovery --shadow
python -m rdj.cli learn sample --cohort discovery --count 24 --seed 20261216
```

**Definition of done**

- Run the repository engine gates from engine (`uv run pytest -q`, `uv run ruff check .`, `uv run ruff format --check .` and `uv run rdj doctor`), then `npm run verify` from web. Report any environment limitations honestly. Verify browser playback, seeking, keyboard, errors, saved revisions and restart using the real API.
- Deliver private playable artifacts, one command to reopen the room, exact local URL, reviewer instructions, export location, evidence table for all seven pairs, principal differences, pending listening questions and a repeatable training run or a precise insufficient-data report. Show an example export with test-only identities. Keep tests and genuine listening separated.
- Record real runs in Experiments.md, data locations in Data.md when created, and update Backlog.md, ProjectState.md, CHANGELOG.md and any human decisions. List changed files and offer a commit message. Leave Git actions and the listening verdict to the people.
- Conclude with what actually rendered, what the users can judge now, what was or was not trained, how to revert to the incumbent and which decisions remain open. A running local review room confers no permission to publish.
