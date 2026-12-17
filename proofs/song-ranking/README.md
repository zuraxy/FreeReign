# proofs/song-ranking: machine-checked guarantees of the song ranker

Lean 4 proofs for the ranker in `web/lib/song-ranking/`. Method, evidence and the
implementation guide: `notes/research/2026-12-17-song-poller.md`. Core Lean 4 only, no Mathlib.

## Checking

Install Lean through elan, then, from this folder:

```
lake build            # or: lean SongRank.lean
```

`lean-toolchain` pins Lean 4.37.0. The file ends with `#print axioms` for each main theorem.
A clean check lists only Lean's standard axioms (`propext`, `Classical.choice`, `Quot.sound`)
and never `sorryAx`. Last checked on 17 Dec 2026 (Lean 4.37.0 built from source, exit 0,
12 of 12 main theorems free of `sorry`). This check is not part of the repository's gates.

## What is proved

| Theorem | Guarantee | Stated for |
| --- | --- | --- |
| `best_rank_le_true_rank` | If every interval contains its song's true score, the shown best rank never understates a song | Any linear order |
| `true_rank_le_worst_rank` | Under the same condition, the shown worst rank never overstates it | Any linear order |
| `best_le_worst`, `best_rank_pos`, `worst_rank_le_n` | Rank ranges are well formed: 1 ≤ best ≤ worst ≤ n | Any linear order |
| `separated_ranks_strict` | A song whose interval lies entirely above another's gets a strictly better best rank | Any linear order |
| `bt_input_order_invariant` | The Bradley-Terry input (the win matrix) is the same for any order of the votes | Any vote list |
| `elo_order_dependent` | Online Elo: two new songs split one win each, and the vote order decides which ends higher | Any Elo-style step that shrinks as the gap grows |
| `elo_zero_sum` | Each Elo step keeps the total points the same | Any ordered ring |
| `bt_complement` | P(i beats j) + P(j beats i) = 1 | Any ordered field |
| `undefeated_gradient_pos`, `undefeated_no_mle` | An unbeaten song's likelihood keeps rising with its score, so without a prior it has no finite best fit | Any ordered field |
| `map_one_win_bounded` | With prior precision λ = 1/τ², a song with one win fits strictly between 0 and 1/λ | Any ordered field |
| `map_unique` | With a prior, a song's fitted score is unique when the other songs are held fixed | Any ordered field |
| `coinflip_most_informative` | A vote's information p(1 − p) is at most ¼, reached only at p = ½ | Any ordered field |

## Limits

- The logistic curve enters through four properties (positive, below 1, increasing,
  σ(−x) = 1 − σ(x)), not as a formula: core Lean has no `exp`.
- Two standard results are not formalized: a concave, smooth objective is maximized exactly where
  its slope is zero, and the fit is unique for all songs at once (strict concavity). The file
  proves the one-song versions.
- The model theorems use core Lean's `grind` classes for ordered fields. `Rat` is checked in the
  file; Mathlib provides the same classes for its ordered fields such as `ℝ`, which this file
  does not import.
