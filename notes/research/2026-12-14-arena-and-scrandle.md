# Arena and Scrandle: how they work, and what Route DJ takes from them (14 Dec 2026)

Owner (Zuraxy) + Claude Opus 5.5. Written so an agent who has never opened either site can build
Route DJ's arena (D13, decided 14 Dec 2026). What this note says about the two sites was seen on
their live pages on 14 Dec 2026 or read in their own changelog, blog and methodology pages. Where
a site does not publish something, the note says so. Backlog: WEB-8, ENG-026, ENG-027, ENG-015,
ENG-028, WEB-9.

## In short

- Arena (arena.ai) ranks AI models by crowd votes. A visitor asks a question, two anonymous models
  answer side by side, the visitor picks the better answer, and only then are the names shown.
  Millions of these votes go into a Bradley-Terry model, which turns win-loss records into one
  score per model with a confidence interval around it.
- Scrandle (scrandle.com) is a daily food game. A player sees two dishes and guesses which one
  the crowd rated higher. The crowd ratings come from the players' own votes, which the game
  collects in unscored "bonus rounds".
- Route DJ takes the arena as its benchmark and main reward (D13): a listener hears two rendered
  transitions and picks the better one. Scrandle's game loop is a later idea for collecting votes
  from friends in a way they enjoy.

## Arena ranks models by blind pairwise votes

Its method is the one in the Chatbot Arena paper (Chiang et al., ICML 2024), from the LMSYS
research group at UC Berkeley. The site has three modes, and only one of them feeds the
leaderboard.

### Battle mode: what a visitor sees

1. The visitor types a prompt, any question or task.
2. Two models answer it side by side, labelled only as A and B. The visitor cannot tell which
   models they are.
3. The visitor reads both answers and votes with one of four buttons: A is better, B is better,
   tie (about as good as each other), or both are bad.
4. Right after the vote, the page shows both model names.
5. The next battle draws a fresh pair. The site picks pairs again after every vote, so a visitor
   cannot steer which models meet.

Only votes cast while both models are still anonymous count toward the leaderboard. Model makers
also put unreleased models into Battle mode under code names, so the crowd judges them before
launch.

### The two modes whose votes don't count

- Side by Side: the visitor picks both models by name. Since the visitor knows who is who, these
  votes would be biased, and they stay out of the leaderboard.
- Direct: a chat with one chosen model, with no vote at all.

### Votes become scores through a Bradley-Terry fit

Think of a chess rating. Each model has a hidden strength. When two models meet, the stronger one
usually wins, though not always, and the bigger the gap, the more lopsided the expected result.
The Bradley-Terry model (Bradley and Terry, 1952) picks the set of strengths that makes the wins
and losses actually observed most likely.

On the arena's scale, the chance that model i beats model j is

```
P(i beats j) = 1 / (1 + 10^((R_j - R_i) / 400))
```

where R_i and R_j are the two models' scores. The 400 comes from chess Elo ratings, so the scores
read the same way: equal scores mean 50%, a 100-point gap means the higher model is expected to
win about 64% of its battles, a 200-point gap about 76%, and a 400-point gap about 91%.

The fit is an ordinary logistic regression. Each battle becomes one row with one column per
model. The left model's column gets +1, the right model's column gets -1, every other column gets
0, and the outcome is 1 if the left model won. The fitted coefficients, multiplied by 400/ln(10)
(about 174) and shifted so a reference model sits at a fixed score, are the arena scores. Two
details matter for Route DJ:

- Ties count as half a win for each side. The leaderboard also has an "Exclude ties" switch that
  drops them.
- The site serves some pairs more often than others (new models get more battles), and so the fit
  reweights battles to undo that.

Each score comes with a 95% confidence interval from the bootstrap: resample the battles with
replacement many times, refit each time, and keep the middle 95% of each model's scores. The rank
shown, "Rank (UB)" for upper bound, is 1 plus the number of models that are clearly better, which
means their lower bound sits above this model's upper bound. As such, several models can share
rank 1 when their intervals overlap.

A worked example (this note's own arithmetic, using the normal approximation): two models meet
100 times, and A wins 64.

- A's win rate is 64%, which by the formula above is a gap of about 100 points.
- The 95% interval on the win rate is 64% ± 1.96 × √(0.64 × 0.36 / 100) = 64% ± 9.4%, so 54.6% to
  73.4%. In points, the gap is somewhere between 32 and 176.
- The interval stays above 50%, so A is better, though the size of the gap is still loose.
- With 20 battles at the same 64%, the interval is 43% to 85%. It includes 50%, so 20 battles
  cannot tell the two apart.

The same arithmetic gives a rule of thumb: confirming a 60/40 preference takes about 100
head-to-head votes, and a 55/45 preference about 400.

### Style control separates content from length

Arena found that voters lean toward longer answers and answers with more formatting (headers,
bold text, lists), whatever the content. To separate "better answer" from "longer answer", it
adds style features to the same regression:

```
P(left wins) = sigmoid(X·β + Z·γ)
```

Here X holds the +1/-1 model columns from before and β the model strengths. Z holds the style
differences between the two answers, each normalized as (left - right) / (left + right): length
in tokens, and the number of markdown headers, bold spans and list items. γ measures how much each
style feature sways votes on its own. Length had the largest effect, and the ranking changed once
style was controlled. Arena calls this analysis observational, since style was not assigned at
random, and says it plans randomized tests.

Route DJ's equivalents are loudness and clip length. A louder or longer clip may win votes for
reasons that have nothing to do with the transition.

### The leaderboard shows the uncertainty next to every score

Each model's row shows its score, its 95% interval, its vote count and its Rank (UB). The board
can be filtered by category (for example coding, math or a language), can exclude ties, and has
plots of pairwise win fractions, battle counts per pair and the intervals, plus a chart of score
against price that marks the models no other model beats on both. On 14 Dec 2026 the text
leaderboard held 9,241,799 votes over 427 models. That volume is why its intervals are narrow.
Route DJ will start with tens or hundreds of votes, so its intervals will be wide and must always
be shown.

### Votes can also train models

Arena releases some anonymized votes publicly (on Hugging Face and in its "Arena Explorer"). A
post on its blog, "Interaction-as-a-Judge" (12 Nov 2026), used votes on generated web apps as a
training signal:

- An AI agent that clicks through each generated app judged it closer to the human votes than
  judges that read only the code, or the code plus a screenshot.
- A reward model of 9 billion parameters trained this way agreed with human votes 70.8% of the
  time.
- Training Qwen-3.5-9B with reinforcement learning on that reward raised its arena score by more
  than 50 points.

The idea Route DJ may borrow later: what a listener does with a clip (plays it to the end, skips
it, replays it) is also a signal, and may sit next to the explicit vote as an extra reward.

## Scrandle turns rating collection into a daily game

Scrandle ("scran" is British slang for food) calls itself infinite food comparison action. It is
a browser game in the style of Wordle: everyone gets the same set each day, and the result is
shared as a grid of emoji.

### A daily game, as played on 14 Dec 2026

1. A bonus round comes first. Two dishes appear, and the player picks the one they prefer. There
   is no right answer, and the page just thanks the player for voting. Bonus rounds don't count
   toward the score.
2. Then come 10 scored rounds. Each shows two dishes, and the player guesses which one the crowd
   rated higher. After the guess, both ratings appear as percentages, for example 42.37% against
   77.31%. Each percentage is that dish's own rating, so the two don't add up to 100.
3. The end screen gives the score out of 10, a title for that score (5/10 earned "Small Fry
   Scranner"), and a grid to share.

### Ratings come from unscored bonus votes

The first dishes were rated by FootyScran, a social media account that posts food from football
grounds. These "static" ratings never change. On 20 Sep 2025, Scrandle 2 added 1,500+ dishes
whose "dynamic" ratings come from players' votes. The changelog describes how the game spends
those votes:

- A new dish first appears in bonus rounds, so it collects votes and gets a starting rating
  before it can show up in a scored round.
- Static and dynamic dishes are never paired with each other, since their ratings come from
  different sources.
- Since 20 Apr 2026, the daily set favours dishes that have been seen less, and dishes without a
  price are only paired with other dishes without a price.
- Since 19 May 2026, every dish in the daily is rated dynamically, and bonus rounds pair dishes
  with similar ratings, because a vote between two close dishes tells more than a vote between a
  great dish and a bad one.
- Ratings are saved per day (since 5 Oct 2025), so replaying an old day uses that day's ratings.
  When two dishes have the same rating, the player wins that round either way.

The site does not publish how a dynamic rating is computed from votes. It may be a win rate, an
Elo-style score or something else, and this note does not assume one.

### Modes keep players coming back

- Daily: the same set for everyone, reset at midnight GMT.
- Random (once called Practice): unlimited play. Since 24 Jun 2026 a random set can be seeded, so
  friends can play the same one.
- History: replay earlier days (since 2 Jul 2025).
- League tables (since 27 May 2026): compare scores within a group.
- Difficulty variants named Evil, Mensa and Safe.
- Super Scrandle, for supporters: a survival mode where the player wagers on each round, the
  difficulty starts at 20% and rises, a yellow card skips a round and lowers the difficulty, some
  rounds are "Evil" rounds, a comeback mechanic gives a second chance, and players earn ranks.
- "Scran Level" replaced the plain streak counter, and community stats arrived on 28 Sep 2025.

### What Route DJ takes from Scrandle

The guessing rounds are the fun part, and the bonus rounds are where the data comes from. Players
give those votes freely because each one costs a second and sits inside a game they already
enjoy. On top of this, the game spends votes where they teach the most: unseen items first, close
pairs, and never two items whose ratings can't be compared.

One caution carries over. A guess in a scored round says what the player thinks the crowd
prefers, which is a different question from what the player prefers. Only bonus-round votes are
preference votes, and only those may feed a reward model.

## Route DJ's arena: votes on rendered transitions are the benchmark and the reward

The owner decided on 14 Dec 2026 that blind pairwise votes on rendered transitions are Route DJ's
benchmark and main reward (Decisions.md, D13). The reel metric (ENG-009) stays as the cold-start
check, and 👍/👎 during a session becomes a secondary signal.

### The mapping

| Arena | Route DJ |
| --- | --- |
| Model | A planner version, a move type, or one plan |
| Prompt | The context: song A, and later the session so far |
| Answer | A rendered clip of about 30 s: the end of song A, the transition, the start of song B |
| A better / B better / tie / both bad | The same four votes. "Both bad" marks both plans as bad examples (hard negatives) for the reward model |
| Names shown after the vote | The move, the planner version and how earlier listeners voted, shown after the vote |
| Leaderboard | Bradley-Terry scores with 95% intervals and battle counts, sliced by tempo gap, OPM against international, and language |
| Style control | Loudness in LUFS (loudness units relative to full scale, the standard measure of how loud audio sounds) and clip length as control features |

Battles come in two kinds, built in this order:

1. Same songs, two plans: one A → B pair rendered by two different plans (for example `echo_out`
   against `cut`, or one move at two cut points). This measures plan quality.
2. Same song A, two different songs B. This measures the choice of the next song, and it comes
   once the ranker exists.

### What each vote records

One JSON line per vote, appended to `library/_arena/votes.jsonl`, which is gitignored with the
rest of `library/`. This is a proposal, and ENG-026 settles it when it builds the vote store.

- `vote_id`, `time` (UTC), `app_version`
- `listener`: an anonymous ID, the same across one listener's votes, never a name
- `battle_type`: `same_pair` or `same_a`
- `context`: the track IDs of song A, and of song B for `same_pair`
- `left`, `right`: each `{plan_id, planner_version, move, stamps}`, where `stamps` are the D10
  analysis stamps the plan was built from
- `swapped`: true when the plan drawn first was shown on the right
- `outcome`: `left`, `right`, `tie` or `both_bad`
- `listened_ms_left`, `listened_ms_right`: how long each clip played before the vote
- `lufs_left`, `lufs_right`, `clip_ms_left`, `clip_ms_right`: the style features

### The learning loop

1. Reels give the cold start. Their transitions are recipes (D3), and the reel metric (hit@10 and
   cut accuracy within one bar, ENG-009) checks a planner before any votes exist.
2. The rule planner (`echo_out` + `cut`, ENG-005) is the baseline every later planner must beat.
3. Votes train a reward model (ENG-015, re-scoped): a logistic regression on the difference
   between the two plans' features, P(left wins) = sigmoid(w · (f_left - f_right)). The features
   are ones the planner already computes: BPM ratio, Camelot distance (how far apart the two keys
   sit on the DJ key wheel), phrase alignment, energy change, move type, vocal overlap and lyric
   match. This is Bradley-Terry again, where a plan's strength is computed from its features
   (w · f). As such, it can score plans that never appeared in a battle.
4. A bandit chooses what to render next (ENG-028). For each new song A, it picks two candidate
   plans to put in front of a listener, mostly plans the reward model rates highly and sometimes
   uncertain ones, so it keeps learning. Thompson sampling and ε-greedy are two standard ways to
   strike that balance. This setup is called a contextual dueling bandit.
5. The gate (ENG-027, and the D4 amendment): a new planner ships only if its arena win rate
   against the current baseline is above 50% with a 95% interval that excludes 50%, and its reel
   metric does not drop.

Q8's "training started" means this loop runs end to end on real data.

A worked example of the gate: planner v2 meets baseline v1 in 120 battles and wins 74, loses 40
and ties 6. With ties as half a win, v2's win rate is (74 + 3) / 120 = 64.2%. The 95% interval is
64.2% ± 1.96 × √(0.642 × 0.358 / 120) = 64.2% ± 8.6%, so 55.6% to 72.8%. It excludes 50%, so the
arena half of the gate passes, and v2 ships if its reel metric holds.

### Pitfalls the arena must handle

- Position bias: listeners may favour the clip they hear first. Randomize the order in each
  battle, record it (`swapped`), and check that the first-played side wins about half the time.
- Identity leaks: a listener who knows which plan is the new one votes differently. Hide the move
  and the planner version until after the vote, and count only votes cast blind.
- Loudness: the louder clip tends to sound better. Normalize every clip to the same loudness
  before serving it, and record each side's measured LUFS in case normalization slips.
- Length and attention: render both clips to the same length, keep them near 30 s, and record how
  long each one played. A vote cast after hearing only one side gets flagged.
- Small samples: show the 95% interval and the battle count next to every score, and keep items
  with few battles off the leaderboard until they have more.
- Few listeners: one person's taste may dominate. The anonymous listener ID lets us check whether
  a result holds across listeners.
- Fatigue: short clips, and a few battles per sitting.
- Sampling: pick new pairs after every vote, give less-seen plans more battles, and pair plans the
  reward model rates closely, as Scrandle's bonus rounds do. The Chatbot Arena paper describes an
  active sampling rule with the same aim, cutting uncertainty as fast as possible.

### Limits

The audio is for personal use only (Data.md, Rights), and so the arena and its clips stay private
to the owner and the people the owner invites. Clips are never hosted publicly. How listeners get
the clips is open question Q13 in Decisions.md. Votes hold no audio, though they stay out of the
public repository with the rest of `library/`.

A Scrandle-style daily game, "which transition did the crowd like more?", whose bonus rounds are
real arena votes, is a later idea (WEB-9), once the arena works.

## Sources

- arena.ai: the Battle, Side by Side and Direct modes, the leaderboard and its methodology and
  style-control pages, seen 14 Dec 2026.
- arena.ai blog, "Interaction-as-a-Judge", 12 Nov 2026.
- Chiang et al., "Chatbot Arena: An Open Platform for Evaluating LLMs by Human Preference", ICML
  2024.
- Bradley, R. A. and Terry, M. E., "Rank Analysis of Incomplete Block Designs: I. The Method of
  Paired Comparisons", Biometrika, 1952.
- scrandle.com: a daily game played on 14 Dec 2026, and the site's changelog (entries from 2 Jul
  2025 to 24 Jun 2026).
- The worked examples and vote counts are this note's own arithmetic (normal approximation to the
  binomial).
