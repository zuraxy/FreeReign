# Rule-3, the listening room and the learning pipeline (E26)

16 Dec 2026, collaborator + Claude Opus 5.5. Implements the
[plan](../research/2026-12-16-engine-and-local-listening-plan.md) (RES-006, M0–M5).

**Nobody has listened to any of it yet.** Everything below was measured by programs. It shows that
the parts work and where rule-3 has fewer measurable mistakes. It doesn't show that it sounds better.
`rule-2` is still the planner that plays.

## Rule-3 against rule-2 on 40 fresh pairs

`scripts/planner_eval.py`, run `824395572d854d89`. Pairs come from song families set apart for
validation: no tuning, comparison set or duel used them. Both planners made all 40.

| | rule-2 | rule-3 |
| --- | --- | --- |
| No fault by the new diagnostics | 7 | 29 |
| No fault by critic v3 | 29 | 25 |
| Vocal line of A or B cut | 18 / 13 | 1 / 0 |
| Beat missing / doubled | 17 / 6 | 4 / 1 |
| Low end missing too long | 12 | 0 |
| Moves | drop_mix 12, echo_out 10, blend 10, cut 8 | bridge 25, reset 13, cut 2 |
| Length of the changed part, median | 7.8 s | 23.9 s |
| Time to plan, render and check, p50 / p95 | 2.8 / 11.4 s | 25.8 / 40.3 s |

Rule-3 minus rule-2: diagnostic penalty −0.39 (95% −0.52 to −0.28), any diagnostic fault −55 points
(−73 to −35), any critic v3 fault **+10 points (−10 to +30)**.

How to read it:

- Rule-3 chooses its finalist **with** these diagnostics and their hand-set prices. Doing well on them
  says the search works. Critic v3, which it doesn't optimize, sees no improvement.
- Seven of rule-3's critic faults are level dips in `reset`, whose filter build thins the sound on
  purpose. Whether that is a build or a hole is for ears.
- Four are "trainwreck". On those, the critic's beat tracker (20 ms steps) gives a median offset of 0 to
  40 ms and a p90 of 40 to 324 ms; the diagnostics find the drum attacks 0 to 19 ms apart. **Not
  settled.** Critic v3 is unchanged.
- The next songs were ranked by rule-2, which favors rule-2.

## The seven listening pairs, and 10

The set is `pilot01`: 8 pairs × rule-1, rule-2, rule-3, and 9 one-change contrasts. All 17 are ready,
at one loudness and length each. Faults are the new diagnostics', bars are A → B.

| Pair | rule-1 | rule-2 | rule-3 |
| --- | --- | --- | --- |
| 07 Heroes → Levels | cut 44 → 16, none | **blend 44 → 0 (the smoothness reference)**: doubled beats, drift, thin low end | bridge 44 → 83, none |
| 16 Chosen → Baby By Me | echo_out 60 → 0, B's line cut | echo_out 60 → 0, missing beat, B's line cut | bridge 28 → 7, some limiting |
| 13 Secrets → No Promises | echo_out 116 → 28, A's line cut | blend 60 → 28, beats, drift, A's line cut | bridge 84 → 12, none |
| 02 When Did You Get Hot? → Too Many Nights | echo_out 39 → 4, line cut, voices clash | blend 29 → 0, missing beats, voices clash | bridge 30 → 9, none |
| 03 NASA → E.T. | cut 34 → 0, silence | cut 26 → 7, lines cut | bridge 22 → 15, none |
| 04 Don't Stop Me Now → Sk8er Boi | echo_out 91 → 0, none | echo_out 91 → 5, none | reset 74 → 25, none |
| 05 We Still Don't Trust You → Passionfruit | echo_out 88 → 8, A's line cut | blend 48 → 28, beats, drift, lines cut | bridge 72 → 36, some limiting |
| 10 After Hours → Just the Way You Are | echo_out 161 → 0, none | cut 109 → 24, B's line cut | reset 101 → 24, missing beat; critic: dip, beat break, trainwreck |

The diagnostics find the most faults in rule-2's 07, which the requester set as the standard for
smoothness. That alone is a reason not to treat their prices as taste.

## How to listen

Commands to start it are in [ProjectState](../../ProjectState.md#the-listening-room). Use headphones.

1. Enter a nickname. Each listener gets their own order. Names that start with `test-` never count.
2. **Library** (three mixes of the same songs, one change at a time). Press 1, 2, 3 to switch at the same
   moment. ✗ ✓ ♡ are independent on every version: use any, all or none. Finish, then you may see which
   is which. Start with 07, 16 and 13.
3. **Arena.** 24 blind duels. Hear both transitions whole, then: A, B, both good, or both bad. An
   answer is final; then you see what each version did and how others voted.
4. **Results and export** (person icon) writes a private folder (no names; notes only if you ask).

Nothing is learned from a half-heard review, a second take, or a duel that repeats an earlier one (two
of the 24 do, with the sides turned, to see how steady an answer is).

## Learning: what ran, and what waits for answers

| Step | State |
| --- | --- |
| Cold start: hand-set costs, measured finalists | runs |
| Supervised preference and acceptance (`learn fit`) | runs; real data: `insufficient_data`, no model. 0 usable answers; it needs 24 choices, 16 decisive, from 8 song groups, and 12 good and 12 bad for acceptance |
| On invented listeners (tests only) | recovers a known taste and beats a coin, the planner's score and the move alone; with 160 answers one of the seeds tried was just not significant |
| Contextual dueling bandit (`learn sample`) | made 24 real duels: 8 cue, 6 handover, 4 technique, 4 full plan, 2 repeats. No model yet, so every option was equally likely; probabilities are logged |
| Long-horizon RL | **not built.** It needs whole sets that people rated |
| Release check (`learn release`) | fails closed, on hold until Q17 and Q18. With 30% ties and 2 listeners, a true 60% win share needs about 120 pairs for an 89% chance of a clear result, 65% about 40 pairs for 83% |

The three-way marks never become duel votes, and neither can pass a release.

## Where this differs from the plan

- Duels and their votes live in the experiment root (`learn/`), not in `library/_arena/votes.jsonl`:
  arena votes have no measurements to learn from, and its file stays as it is.
- The web app had no arena page, so duels are a section of `/review`.
- The lead and bass questions are one stratum, `handover` (6 of 24).

## Going back

Rule-2 is the default everywhere, so there is nothing to undo. Rule-3 runs only where it is asked for.
Deleting `~/freereign-local-review` removes all experiments, **and every answer in it**: export first.
