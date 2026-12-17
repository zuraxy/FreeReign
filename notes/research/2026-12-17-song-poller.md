# Song poller: ranking party songs from A/B votes, and how to build it (17 Dec 2026)

Owner (Zuraxy) + Claude Opus 5.5. The owner plans a poller that asks people which of two party
songs they prefer, to learn which party songs a crowd likes. This note records the ranking method
chosen for it, the evidence behind it, and a step-by-step guide to building the poller. The
ranker itself is built and tested: `web/lib/song-ranking/` (code and simulation),
`web/tests/song-ranking*.test.ts`, `proofs/song-ranking/` (Lean 4 proofs). Backlog: POLL-1 to
POLL-7. Open questions: Q14 to Q16. Simulation numbers: E14 in `Experiments.md`. A longer
write-up of the same method, with charts, is the owner's Claude doc "Party song ranker:
methodology".

The poller ranks **songs**. The arena (D13, `2026-12-14-arena-and-scrandle.md`) ranks
**transitions**. They use the same statistics, and Q16 asks whether the arena's leaderboard
should share this code.

## In short

- **Don't rank by win rate.** One vote makes a song 100% (rank 1, above a 19–1 song), and win
  rate ignores who a song beat.
- **Fit a Bradley-Terry model** over all votes at once, with a Gaussian prior on each song's
  score. A new song starts as average, and one vote moves it a little. Add a fixed **party bar**
  so *Both good* / *Both bad* say whether a song is party-worthy, and a **left-side bias** term.
- **Show a rank range** (best to worst rank, from 95% intervals). Sort the list by the low end of
  each interval, so unproven songs don't sit on top.
- **Choose the next pair** by how much one vote would teach: uncertain songs first, opponents
  close to a coin flip, plus 15% random pairs.
- Simulated on 60 songs (E14): after 2,400 votes this finds 8.6 of the true top 10. Win rate
  finds 8.0 with random pairs and 6.3 with the same chosen pairs. The intervals held the true
  score 95–97% of the time.

## Why not win rate

- One vote is treated as certainty. Every 1–0 song ties for rank 1.
- Opponents don't count. 3–0 against the three weakest songs beats 8–2 against the top five.
- Without a prior, a song that never lost has no finite best-fit score (Lean
  `undefeated_no_mle`). That is the cold-start wall for any plain maximum-likelihood fit.
- Once pairs are chosen smartly, strong songs mostly meet strong songs, and win rate punishes
  them for it. In E14 its top-10 accuracy *fell* from 6.9 to 6.3 between 600 and 2,400 votes.

Ties as such are a good idea, but they should come from overlapping uncertainty, not from equal
win rates. That is what the rank range does.

## Arena's method, checked 17 Dec

The FAQ (arena.ai/faq) only names Bradley-Terry and points to the Chatbot Arena paper
(arXiv 2403.04132). The paper's pipeline: a logistic-regression Bradley-Terry fit over all votes,
reweighted by 1 ÷ the chance a pair was shown; robust "sandwich" standard errors (bootstrap as
the alternative); rank = 1 + the number of models whose interval lies entirely above, with a
multiplicity correction; pairs sampled in proportion to how much one more vote would narrow their
interval; anomalous voters flagged with per-vote p-values combined by Fisher's method. It moved
from online Elo to Bradley-Terry because Elo gave different ratings when the same votes were
replayed in another order. Lean proves this for any Elo-style update (`elo_order_dependent`),
and E14 measures it.

**Verdict: the statistics are sound.** The main criticism, "The Leaderboard Illusion" (Singh et
al., 2025, arXiv 2504.20879), is about unequal sampling rates between providers, undisclosed
private testing and silently deprecated models. None of these is a flaw in Bradley-Terry. The
lessons for the poller are to show every song at a fair rate and never drop a song's past votes.
One caveat applies to music more than to chatbots: Bradley-Terry assumes a single shared scale.
Different crowds disagree, so the poller fits one model per poll (crowd or event).

## Scrandle, seen 17 Dec: a strength score plus a displayed win rate

The 14 Dec note left open how Scrandle computes its ratings. On 17 Dec, the game's own daily
JSON (`/daily`, fetched without cookies) and its page code showed the following:

- A vote is sent as one `winner`/`loser` pair (`POST /vote`).
- Every dish carries two numbers: an `elo` field and the `rating` the game displays (e.g.
  Currywurst 43.59, Tropeiro 59.16). The scored answer is the higher `rating`. Today's ten pairs
  summed to 88–114, so each rating is a per-dish number, not a head-to-head split.
- `rating` behaves like each dish's **overall win rate across its matchups**. It tracks `elo`
  closely (Spearman 0.947 over the day's 20 dishes) but is not a function of it: Sausage roll,
  at Elo 811, rates 43.47, about the same as Currywurst at Elo 973. Ratings are squeezed toward
  50% (Mixed grill: Elo implies 81%, rating 70.9%), which is what matched-up opponents do to a
  win rate. This is inferred from data; the server code is not visible.
- New dishes appear as unscored bonus rounds with `rating` 0. That is how Scrandle seeds new
  dishes before scoring them.

For a guessing game, a win rate is a fine number to reveal. For ranking, it has the problems
above, and Scrandle itself keeps a separate strength score. The poller takes the same split:
Bradley-Terry scores for ranking and pair choice, and a friendly number for display.
`beatsBarChance`, the chance a song beats an average party song, plays that role and accounts for
opponents.

## The method

Each song i has a score sᵢ (logit scale; the party bar is 0). For a vote between songs i and j:

```
P(i beats j) = σ(sᵢ − sⱼ + h·[i on the left]),   σ(x) = 1 / (1 + e^(−x))
```

| Piece | Rule | Default |
| --- | --- | --- |
| Prior | sᵢ ~ Normal(0, τ²); fitting maximizes log-likelihood − Σ sᵢ² / (2τ²) | τ = 1 |
| Left bias | h, fitted, prior Normal(0, 1). Sides are randomized anyway | on |
| Buttons | Left / right better: a win. Both good: a tie (½ each) plus each song beats the bar with weight β. Both bad: a tie plus the bar beats each | β = 0.5 |
| Fit | Damped Newton on the strictly concave objective (unique optimum) | — |
| Uncertainty | SEᵢ from the inverse Hessian (Laplace); interval sᵢ ± z·SEᵢ | z = 1.96 |
| Best rank | 1 + #{j : loⱼ > hiᵢ} (Arena's rank) | — |
| Worst rank | n − #{j : hiⱼ < loᵢ} | — |
| Display order | By loᵢ, highest first | — |
| Provisional | SEᵢ > 0.5 or fewer than 5 votes | — |
| Party-worthy | loᵢ > 0 | — |
| Display score | 1000 + 174·sᵢ (400 points = 10:1 odds), or `beatsBarChance` = σ(sᵢ) | — |

Pair choice, each round:

1. With probability 0.15, a uniformly random pair. This keeps the comparison graph connected and
   guards against the model being wrong.
2. Otherwise, the first song with probability ∝ SEᵢ², so new songs come up most.
3. Its opponent among the top 5 by gain(i, j) = pᵢⱼ(1 − pᵢⱼ) · (SEᵢ² + SEⱼ²), where
   pᵢⱼ = σ(sᵢ − sⱼ). The first factor peaks at a coin flip (Lean `coinflip_most_informative`).
4. Random left/right, never a pair this voter already judged, and the pair's probability stored
   with the vote.

Code: `fit(songIds, votes, options)` and `choosePair(fit, rng, { seen })` in
`web/lib/song-ranking/ranker.ts`.

## Evidence

**Simulation (E14).** 60 songs with known scores, simulated voters with a left bias who sometimes
press Both good / Both bad, 20 seeds, mean over seeds. True top-10 songs found in each method's
top 10:

| Votes | Win rate | Online Elo | Win rate, chosen pairs | BT + prior, random pairs | BT + prior, chosen pairs |
| --- | --- | --- | --- | --- | --- |
| 600 | 6.6 | 6.7 | 6.9 | 6.6 | 7.5 |
| 2,400 | 8.0 | 7.8 | 6.3 | 8.3 | 8.6 |

The 95% intervals held the centered true score 95–97% of the time at every checkpoint, and the
true rank fell inside the shown range 100% of the time. Rank ranges stay wide mid-table (mean
width 30 of 60 positions at 2,400 votes), because neighbouring songs differ by tiny amounts; the
top and bottom separate first. Replaying the same 2,400 votes in reverse changes online Elo's
ranking (rank correlation 0.915 between the two orders). Reproduce with
`SONG_RANK_SIM=full npx vitest run tests/song-ranking-simulation.test.ts` from `web/`.

**Proofs.** 15 theorems in `proofs/song-ranking/SongRank.lean`, checked in Lean 4.37.0 with no
`sorry`. They cover: rank ranges never understate or overstate a song when the intervals hold;
ranges are well formed; separated songs get separate ranks; Bradley-Terry ignores vote order;
online Elo does not; an unbeaten song has no finite fit without a prior; with the prior a one-win
song fits strictly between 0 and τ², and a song's fit is unique; a coin-flip pair is the most
informative. Limits are in `proofs/song-ranking/README.md`.

**Speed.** A full fit took 0.03 s for 100 songs, 0.09 s for 300, 0.6 s for 600 and 4.2 s for
1,000 (10 votes per song, Node 22, 17 Dec). Pair choice takes under 0.3 ms.

## Building the poller

The ranking library is done. What follows builds the product around it, in order. Each step says
what to build and how to check it. Steps marked with a question wait for the owner's answer.

### 1. Answer Q14 to Q16

- Q14: what voters see and hear, and where the poller runs. This decides the vote store (step 3)
  and whether any library audio is involved (Standing constraints).
- Q15: where the poller goes in the work order.
- Q16: whether the arena's leaderboard (ENG-027) shares this ranker.

### 2. The song list (POLL-1)

An engine command, `rdj poll export --playlists <names> --out <file>`, writes the candidate songs
for one poll as JSON. It is read from `songs/manifest.csv` and `library/<id>/track.json`, never by
hand:

```json
{"poll": "bar-club-party", "made_at": "…", "songs": [
  {"id": "<spotify_id>", "title": "…", "artist": "…", "language_label": "OPM|International",
   "spotify_url": "https://open.spotify.com/track/<spotify_id>"}
]}
```

The song ID is the Spotify track ID (D10). OPM and international songs can share a poll, since the
"no OPM to non-OPM" rule (ENG-025) is about transitions, not preferences. A separate OPM poll is
also an option, since crowds differ.

**Check:** a test that the export holds only the requested playlists, has no duplicate IDs, and
skips tracks with no audio.

### 3. The vote store (POLL-2)

One JSON object per vote, append-only, like the arena's `votes.jsonl`. Where it lives depends on
Q14: `library/_polls/<poll>/votes.jsonl` if the poller runs on the collaborator's laptop, or a
hosted table with the same fields if it is hosted.

```json
{"vote_id": "…", "time": "2026-12-17T10:00:00Z", "app_version": "…",
 "poll": "bar-club-party", "voter": "anon-7f3a", "session": "…",
 "left": "<spotify_id>", "right": "<spotify_id>",
 "outcome": "left|right|both_good|both_bad",
 "pair_prob": 0.0012, "explored": false,
 "listened_ms_left": 12000, "listened_ms_right": 9000}
```

Rules on the way in:

- `voter` is an anonymous ID kept on the device, never a name.
- Reject a vote when either side played under 5 s, the pair isn't in the poll, or the same voter
  judged the same pair in the last 24 h.
- Never edit a vote. To remove a spammer, filter by `voter` at fit time and record why in
  `Data.md`.

**Check:** tests for each rejection rule and for append-only behaviour.

### 4. The fit job and the ratings snapshot (POLL-3)

Read the poll's votes, map each to `{left, right, outcome}` (weight 1), and call
`fit(songIds, votes)`. Write the result as a snapshot:

```json
{"poll": "bar-club-party", "fitted_at": "…", "n_votes": 1234, "left_bias": 0.18,
 "options": {"tau": 1, "beta": 0.5, "z": 1.96},
 "ratings": [{"id": "…", "score": 0.81, "se": 0.22, "lo": 0.38, "hi": 1.24,
              "points": 1141, "beatsBarChance": 0.69, "bestRank": 1, "worstRank": 4,
              "nVotes": 57, "provisional": false, "partyWorthy": true}]}
```

- Refit after every 25 new votes or every 60 s, whichever comes first, off the request path. A
  fit takes about 0.1 s at 300 songs and 4 s at 1,000.
- Keep old snapshots (`ratings-<fitted_at>.json`) so a leaderboard can be compared over time.
- If the fit and the pair picker run in different languages (Q16), port `ranker.ts` and run
  `tests/song-ranking.test.ts`'s cases against the port.

**Check:** the snapshot for a fixed vote file is byte-identical across runs, and
`left_bias` stays within ±0.3 (larger means side randomization is broken).

### 5. Choosing pairs (POLL-4, server side)

`choosePair(latestFit, rng, { seen })`, where `seen` is the set of `pairKey(a, b)` this voter has
judged (from the vote store). Store `pair_prob` and `explored` with the vote. Rebuild the fit
object from the latest snapshot rather than refitting per request.

**Check:** over 1,000 draws on a snapshot with one new song, the new song appears in well over
half of them; no seen pair repeats (`tests/song-ranking.test.ts` has the pattern).

### 6. The voting page (POLL-4, UI)

The page reuses the arena layout the owner already has (two cards, four buttons, keys 1 and 2 to
switch sides, Space to pause). The flow:

1. Show two songs: title, artist, cover, and the player that Q14 picks.
2. Ask the voter to play some of both before voting.
3. Take one of four buttons: Left is better, Both are bad, Both are good, Right is better.
4. **Only after the vote**, reveal each song's current rank range and `beatsBarChance`, the way
   Scrandle reveals ratings. Showing them before would bias the vote.
5. Fetch the next pair.

Following `web/CLAUDE.md`: components get data through a controller, the pure logic stays in
`lib/`, and a storage adapter sits behind an interface (for example `lib/song-poll/store.ts` with
`append(vote)` and `list(poll)`), so the page never imports storage directly. The owner picks the
look from two or three options, as for WEB-8.

**Check:** component tests for the four buttons and the keys, plus a check at 1440, 1024, 768
and 390 px.

### 7. The leaderboard (POLL-5)

Order by `lo` (the snapshot is already sorted). For each song show:

- rank range ("2–5")
- title and artist
- points, or `beatsBarChance` as a percentage
- vote count
- a *provisional* chip if `provisional`
- a *party-worthy* chip if `partyWorthy`

Hide provisional songs behind a toggle until they have votes. Add one line under the table: "Ranks
are ranges: songs whose ranges overlap can't be told apart yet."

### 8. Monitoring (POLL-6)

- **Left bias:** `left_bias` from each snapshot. Near 0 is good.
- **Prediction check:** hold out the latest 10% of votes and compare the ranker's log loss with
  win rate's. The ranker should be lower; if not, look for one voter dominating or a broken side
  randomization.
- **Voter share:** no voter above 5% of a poll's votes. Above that, down-weight them at fit time.
- **Interval health:** the share of songs whose rank range shrank since the last snapshot, as a
  rough sign that votes go where they teach.

### 9. Later (POLL-7)

- Use the scores in song selection: a crowd's `beatsBarChance` can weight next-song candidates on
  the compass (selection is the third ambition in D1).
- Per-crowd models with the global scores as each prior's center.
- Time decay (vote weight 0.5^(age / 90 days)) if tastes drift.

## Not checked

- Real votes. All numbers are simulated or measured on synthetic data.
- Whether Spotify's embed player still plays previews for signed-out listeners (relevant to Q14).
- Lean's two standard results listed in the proofs README (zero slope at the optimum; uniqueness
  across all songs at once).
- Scrandle's server code. The rating-as-win-rate reading is inferred from its data.

## Sources

- arena.ai/faq, read 17 Dec 2026.
- Chiang et al., "Chatbot Arena: An Open Platform for Evaluating LLMs by Human Preference",
  arXiv 2403.04132 (HTML version, sections 4–7).
- LMSYS, "Chatbot Arena: New models & Elo system update", 7 Dec 2023 (the move from online Elo
  to Bradley-Terry).
- Singh et al., "The Leaderboard Illusion", arXiv 2504.20879, 2025.
- Glicko (Wikipedia; Lichess marks a rating provisional while its deviation is 110 or more),
  TrueSkill (Microsoft Research; leaderboards sort by μ − 3σ), Evan Miller, "How Not To Sort By
  Average Rating" (sort by the lower bound).
- scrandle.com, the `/daily` JSON and page code, read 17 Dec 2026.
