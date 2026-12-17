/-!
# SongRank: proofs behind the party song ranker

Code: `web/lib/song-ranking/`. Method and guide: `notes/research/2026-12-17-song-poller.md`.

Core Lean 4 only, no Mathlib. There are three parts:

1. **Ranks from intervals.** Any linearly ordered score type.
2. **Vote order.** Bradley-Terry inputs versus online Elo.
3. **The model.** Any ordered field, stated with the algebra classes core Lean's
   `grind` tactic uses. `Rat` is checked at the end. Mathlib provides these
   instances for its ordered fields such as `ℝ`; this file does not import
   Mathlib, so that last step is not checked here. The logistic curve enters
   only through the four properties in `Link`, because core Lean has no `exp`.

Nothing here uses `sorry`, and `#print axioms` is run on every main theorem
at the bottom of the file.
-/

set_option linter.unusedSectionVars false

namespace SongRank

open Std

/-! ## Counting helpers -/

/-- Two predicates that never hold together count at most the list's length. -/
theorem countP_add_le_length {β : Type} {l : List β} {p q : β → Bool}
    (hdis : ∀ x ∈ l, ¬ (p x = true ∧ q x = true)) :
    l.countP p + l.countP q ≤ l.length := by
  induction l with
  | nil => simp
  | cons a t ih =>
    have ih := ih (fun x hx => hdis x (List.mem_cons_of_mem a hx))
    have ha := hdis a List.mem_cons_self
    simp only [List.countP_cons, List.length_cons]
    cases hp : p a <;> cases hq : q a <;> simp_all <;> omega

/-- …and strictly less than the length if some element satisfies neither. -/
theorem countP_add_lt_length {β : Type} {l : List β} {p q : β → Bool}
    (hdis : ∀ x ∈ l, ¬ (p x = true ∧ q x = true))
    {y : β} (hy : y ∈ l) (hp : p y = false) (hq : q y = false) :
    l.countP p + l.countP q < l.length := by
  induction l with
  | nil => simp at hy
  | cons a t ih =>
    have hdis' : ∀ x ∈ t, ¬ (p x = true ∧ q x = true) :=
      fun x hx => hdis x (List.mem_cons_of_mem a hx)
    simp only [List.countP_cons, List.length_cons]
    rcases List.mem_cons.1 hy with rfl | hyt
    · have := countP_add_le_length hdis'
      simp [hp, hq]; omega
    · have := ih hdis' hyt
      cases hpa : p a <;> cases hqa : q a <;> simp_all <;> omega

/-- If `p` implies `q` everywhere and some element satisfies `q` but not `p`,
then `q` counts strictly more. -/
theorem countP_lt_countP {β : Type} {l : List β} {p q : β → Bool}
    (h : ∀ x ∈ l, p x = true → q x = true)
    {y : β} (hy : y ∈ l) (hpy : p y = false) (hqy : q y = true) :
    l.countP p < l.countP q := by
  induction l with
  | nil => simp at hy
  | cons a t ih =>
    have h' : ∀ x ∈ t, p x = true → q x = true := fun x hx => h x (List.mem_cons_of_mem a hx)
    simp only [List.countP_cons]
    rcases List.mem_cons.1 hy with rfl | hyt
    · have := List.countP_mono_left h'
      simp [hpy, hqy]; omega
    · have := ih h' hyt
      have ha := h a List.mem_cons_self
      cases hpa : p a <;> cases hqa : q a <;> simp_all <;> omega

/-! ## Part 1. Ranks from confidence intervals

Songs are numbered `0, …, n-1`. Song `j` has fitted interval `[lo j, hi j]`
and an unknown true score `s j`. -/

section Ranks

variable {α : Type} [LE α] [LT α] [IsLinearOrder α] [LawfulOrderLT α]
  [DecidableLT α]

/-- Best possible rank: 1 + the number of songs whose interval lies entirely
above song `i`'s. This is the rank Arena publishes. -/
def bestRank (lo hi : Nat → α) (n i : Nat) : Nat :=
  1 + (List.range n).countP (fun j => decide (hi i < lo j))

/-- Worst possible rank: `n` − the number of songs whose interval lies
entirely below song `i`'s. -/
def worstRank (lo hi : Nat → α) (n i : Nat) : Nat :=
  n - (List.range n).countP (fun j => decide (hi j < lo i))

/-- The true rank: 1 + the number of songs with a strictly higher true score.
Songs with equal true scores share a rank. -/
def trueRank (s : Nat → α) (n i : Nat) : Nat :=
  1 + (List.range n).countP (fun j => decide (s i < s j))

theorem best_rank_pos (lo hi : Nat → α) (n i : Nat) : 1 ≤ bestRank lo hi n i := by
  unfold bestRank; omega

theorem worst_rank_le_n (lo hi : Nat → α) (n i : Nat) : worstRank lo hi n i ≤ n := by
  unfold worstRank; omega

/-- **No song's rank is understated.** If every interval contains its song's
true score, the published best rank is never worse than the true rank. -/
theorem best_rank_le_true_rank {lo hi s : Nat → α} {n i : Nat}
    (cover : ∀ j, j < n → lo j ≤ s j ∧ s j ≤ hi j) (hi_n : i < n) :
    bestRank lo hi n i ≤ trueRank s n i := by
  unfold bestRank trueRank
  have : (List.range n).countP (fun j => decide (hi i < lo j))
      ≤ (List.range n).countP (fun j => decide (s i < s j)) := by
    apply List.countP_mono_left
    intro j hj h
    simp only [List.mem_range] at hj
    simp only [decide_eq_true_eq] at h ⊢
    have ci := cover i hi_n
    have cj := cover j hj
    grind
  omega

/-- **No song's rank is overstated.** Under the same condition, the true rank
is never worse than the worst rank. -/
theorem true_rank_le_worst_rank {lo hi s : Nat → α} {n i : Nat}
    (cover : ∀ j, j < n → lo j ≤ s j ∧ s j ≤ hi j) (hi_n : i < n) :
    trueRank s n i ≤ worstRank lo hi n i := by
  unfold trueRank worstRank
  have hlt := countP_add_lt_length
    (l := List.range n)
    (p := fun j => decide (s i < s j)) (q := fun j => decide (hi j < lo i))
    (by
      intro j hj ⟨h1, h2⟩
      simp only [List.mem_range] at hj
      simp only [decide_eq_true_eq] at h1 h2
      have ci := cover i hi_n
      have cj := cover j hj
      grind)
    (List.mem_range.2 hi_n)
    (by simp only [decide_eq_false_iff_not]; grind)
    (by have ci := cover i hi_n; simp only [decide_eq_false_iff_not]; grind)
  simp only [List.length_range] at hlt
  omega

/-- The two ranks always form a range: best ≤ worst. -/
theorem best_le_worst {lo hi : Nat → α} {n i : Nat}
    (wf : ∀ j, j < n → lo j ≤ hi j) (hi_n : i < n) :
    bestRank lo hi n i ≤ worstRank lo hi n i := by
  unfold bestRank worstRank
  have hlt := countP_add_lt_length
    (l := List.range n)
    (p := fun j => decide (hi i < lo j)) (q := fun j => decide (hi j < lo i))
    (by
      intro j hj ⟨h1, h2⟩
      simp only [List.mem_range] at hj
      simp only [decide_eq_true_eq] at h1 h2
      have wi := wf i hi_n
      have wj := wf j hj
      grind)
    (List.mem_range.2 hi_n)
    (by have wi := wf i hi_n; simp only [decide_eq_false_iff_not]; grind)
    (by have wi := wf i hi_n; simp only [decide_eq_false_iff_not]; grind)
  simp only [List.length_range] at hlt
  omega

/-- **Separated songs get separate ranks.** If song `i`'s interval lies
entirely above song `j`'s, then `i`'s best rank is strictly better. -/
theorem separated_ranks_strict {lo hi : Nat → α} {n i j : Nat}
    (wf : ∀ k, k < n → lo k ≤ hi k) (hi_n : i < n)
    (sep : hi j < lo i) :
    bestRank lo hi n i < bestRank lo hi n j := by
  unfold bestRank
  have := countP_lt_countP
    (l := List.range n)
    (p := fun k => decide (hi i < lo k)) (q := fun k => decide (hi j < lo k))
    (by
      intro k _ h
      simp only [decide_eq_true_eq] at h ⊢
      have wi := wf i hi_n
      grind)
    (List.mem_range.2 hi_n)
    (by have wi := wf i hi_n; simp only [decide_eq_false_iff_not]; grind)
    (by simpa using sep)
  omega

end Ranks

/-! ## Part 2. Vote order -/

section Order

/-- A head-to-head vote, recorded as `(winner, loser)`. -/
abbrev Vote := Nat × Nat

/-- The win matrix: how many times `a` beat `b`. -/
def wins (votes : List Vote) (a b : Nat) : Nat :=
  votes.countP (fun v => v == (a, b))

/-- **Bradley-Terry ignores vote order.** The fitted scores depend on the votes
only through the win matrix, and reordering the votes leaves it unchanged. -/
theorem bt_input_order_invariant {v₁ v₂ : List Vote} (h : v₁.Perm v₂) :
    wins v₁ = wins v₂ := by
  funext a b
  exact h.countP_eq _

variable {α : Type} [Lean.Grind.CommRing α] [LE α] [LT α] [LawfulOrderLT α]
  [IsLinearOrder α] [Lean.Grind.OrderedRing α]

/-- One online Elo update between songs A and B. The winner takes `Δ gap`
points from the loser, where `gap` = winner's rating − loser's rating. Elo uses
`Δ gap = K · (1 − E(gap))` with `E` increasing, so `Δ` is decreasing. -/
def eloStep (Δ : α → α) (r : α × α) (aWins : Bool) : α × α :=
  if aWins then (r.1 + Δ (r.1 - r.2), r.2 - Δ (r.1 - r.2))
  else (r.1 - Δ (r.2 - r.1), r.2 + Δ (r.2 - r.1))

/-- Run Elo over a sequence of A-vs-B results (`true` = A won). -/
def eloRun (Δ : α → α) : List Bool → α × α → α × α
  | [], r => r
  | b :: bs, r => eloRun Δ bs (eloStep Δ r b)

/-- Each Elo step keeps the total number of points fixed. -/
theorem elo_zero_sum (Δ : α → α) (r : α × α) (b : Bool) :
    (eloStep Δ r b).1 + (eloStep Δ r b).2 = r.1 + r.2 := by
  cases b <;> simp [eloStep] <;> grind

/-- **Online Elo depends on vote order.** Two new songs split one win each.
If A wins first, A ends *below* B; if A loses first, A ends *above* B. The
votes are identical, but the order flips the ranking. -/
theorem elo_order_dependent (Δ : α → α)
    (anti : ∀ x y, x < y → Δ y < Δ x) (pos : 0 < Δ 0) :
    (eloRun Δ [true, false] (0, 0)).1 < (eloRun Δ [true, false] (0, 0)).2 ∧
    (eloRun Δ [false, true] (0, 0)).2 < (eloRun Δ [false, true] (0, 0)).1 := by
  have key : Δ 0 < Δ (-Δ 0 - Δ 0) := anti _ _ (by grind)
  simp only [eloRun, eloStep, ite_true, Bool.false_eq_true, ite_false]
  constructor <;> grind

end Order

/-! ## Part 3. The model: link function, cold start and the prior -/

section Model

variable {α : Type} [Lean.Grind.Field α] [LE α] [LT α] [LawfulOrderLT α]
  [IsLinearOrder α] [Lean.Grind.OrderedRing α]

theorem lt_or_eq_of_le' {a b : α} (h : a ≤ b) : a < b ∨ a = b :=
  Std.le_iff_lt_or_eq.1 h

theorem lt_or_ge' (a b : α) : a < b ∨ b ≤ a := by
  rcases Std.le_total (a := a) (b := b) with h | h
  · rcases lt_or_eq_of_le' h with h' | h'
    · exact Or.inl h'
    · exact Or.inr (h' ▸ Std.le_refl a)
  · exact Or.inr h

/-- The properties of the link function that the proofs use. The logistic
curve σ(x) = 1 / (1 + e^(−x)) has all four. -/
structure Link (α : Type) [Lean.Grind.Field α] [LT α] where
  σ : α → α
  pos : ∀ x, 0 < σ x
  lt_one : ∀ x, σ x < 1
  strictMono : ∀ x y, x < y → σ x < σ y
  symm : ∀ x, σ (-x) = 1 - σ x

/-- For any pair, P(i beats j) + P(j beats i) = 1: which side is called
"A" does not change the model. -/
theorem bt_complement (L : Link α) (si sj : α) :
    L.σ (si - sj) + L.σ (sj - si) = 1 := by
  have h := L.symm (si - sj)
  have e : sj - si = -(si - sj) := by grind
  rw [e, h]; grind

/-- Expected wins of a song with score `s` against opponents with scores `ts`. -/
def expectedWins (L : Link α) (s : α) : List α → α
  | [] => 0
  | t :: ts => L.σ (s - t) + expectedWins L s ts

/-- The number of games, as an element of `α`. -/
def games : List α → α
  | [] => 0
  | _ :: ts => 1 + games ts

theorem expectedWins_le_games (L : Link α) (s : α) (ts : List α) :
    expectedWins L s ts ≤ games ts := by
  induction ts with
  | nil => simp [expectedWins, games] <;> grind
  | cons t ts ih =>
    have := L.lt_one (s - t)
    simp only [expectedWins, games]; grind

/-- **An unbeaten song has no finite best-fit score.** The log-likelihood's
slope in the song's own score is (games − expected wins), which is positive
at every score, so the likelihood keeps improving as the score grows. -/
theorem undefeated_gradient_pos (L : Link α) (s : α) (ts : List α) (hne : ts ≠ []) :
    0 < games ts - expectedWins L s ts := by
  cases ts with
  | nil => exact absurd rfl hne
  | cons t ts =>
    have h1 := L.lt_one (s - t)
    have h2 := expectedWins_le_games L s ts
    simp only [expectedWins, games]; grind

/-- The same fact stated as the maximum-likelihood equation: for a song that
won all its games, "expected wins = actual wins" has no solution. -/
theorem undefeated_no_mle (L : Link α) (ts : List α) (hne : ts ≠ []) :
    ¬ ∃ s, expectedWins L s ts = games ts := by
  rintro ⟨s, hs⟩
  have := undefeated_gradient_pos L s ts hne
  grind

/-- Expected wins never go down when the song's score goes up. -/
theorem expectedWins_mono (L : Link α) (ts : List α) {s₁ s₂ : α} (h : s₁ ≤ s₂) :
    expectedWins L s₁ ts ≤ expectedWins L s₂ ts := by
  induction ts with
  | nil => simp [expectedWins] <;> grind
  | cons t ts ih =>
    simp only [expectedWins]
    have : L.σ (s₁ - t) ≤ L.σ (s₂ - t) := by
      rcases lt_or_eq_of_le' h with hlt | heq
      · have := L.strictMono (s₁ - t) (s₂ - t) (by grind); grind
      · rw [heq]; grind
    grind

/-- **The prior caps a one-vote song.** With prior precision `lam = 1/τ²`, the
fitted score `d` of a new song after one win over a song held at 0 satisfies
`1 − σ(d) = lam · d` (slope of the log-posterior is zero). Then `0 < d` and
`lam · d < 1`, i.e. `d` is strictly between 0 and `1/lam`. -/
theorem map_one_win_bounded (L : Link α) {lam d : α} (hlam : 0 < lam)
    (hstat : 1 - L.σ d = lam * d) : 0 < d ∧ lam * d < 1 := by
  have h0 := L.pos d
  have h1 := L.lt_one d
  have hpos : 0 < lam * d := by grind
  refine ⟨?_, by grind⟩
  rcases lt_or_ge' 0 d with h | h
  · exact h
  · exfalso
    rcases lt_or_eq_of_le' h with hlt | heq
    · have := Lean.Grind.OrderedRing.mul_lt_mul_of_pos_left hlt hlam
      grind
    · rw [heq] at hpos; grind

/-- **The fitted score is unique.** For one song with opponents held fixed,
the zero-slope equation of the log-posterior is
`expected wins + lam · s = actual wins`. Its left side strictly increases in
`s`, so it has at most one solution. -/
theorem map_unique (L : Link α) (ts : List α) {W lam s₁ s₂ : α} (hlam : 0 < lam)
    (h₁ : expectedWins L s₁ ts + lam * s₁ = W)
    (h₂ : expectedWins L s₂ ts + lam * s₂ = W) : s₁ = s₂ := by
  rcases lt_or_ge' s₁ s₂ with h | h
  · have e := expectedWins_mono L ts (Std.le_of_lt h)
    have m := Lean.Grind.OrderedRing.mul_lt_mul_of_pos_left h hlam
    grind
  · rcases lt_or_eq_of_le' h with h' | h'
    · have e := expectedWins_mono L ts (Std.le_of_lt h')
      have m := Lean.Grind.OrderedRing.mul_lt_mul_of_pos_left h' hlam
      grind
    · exact h'.symm

/-- Squares are non-negative in an ordered field. -/
theorem sq_nonneg' (x : α) : 0 ≤ x * x := by
  rcases lt_or_ge' 0 x with h | h
  · have := Lean.Grind.OrderedRing.mul_lt_mul_of_pos_left h h; grind
  · rcases lt_or_eq_of_le' h with h' | h'
    · have hn : 0 < -x := by grind
      have := Lean.Grind.OrderedRing.mul_lt_mul_of_pos_left hn hn; grind
    · rw [h']; grind

/-- **A coin-flip pair teaches the most.** The information one vote gives about
a pair, p(1 − p), is at most 1/4, and reaches 1/4 only at p = 1/2. -/
theorem coinflip_most_informative (p : α) :
    4 * (p * (1 - p)) ≤ 1 ∧ (4 * (p * (1 - p)) = 1 → 2 * p = 1) := by
  have hsq := sq_nonneg' (2 * p - 1)
  refine ⟨by grind, fun heq => ?_⟩
  have hz : (2 * p - 1) * (2 * p - 1) = 0 := by grind
  rcases lt_or_ge' 0 (2 * p - 1) with h | h
  · have := Lean.Grind.OrderedRing.mul_lt_mul_of_pos_left h h; grind
  · rcases lt_or_eq_of_le' h with h' | h'
    · have hn : 0 < -(2 * p - 1) := by grind
      have := Lean.Grind.OrderedRing.mul_lt_mul_of_pos_left hn hn; grind
    · grind

end Model

end SongRank

/-! ## Checks -/

-- The model theorems apply to the rationals.
example (L : SongRank.Link Rat) : ¬ ∃ s, SongRank.expectedWins L s [0] = SongRank.games [0] :=
  SongRank.undefeated_no_mle L [0] (by simp)

#print axioms SongRank.best_rank_le_true_rank
#print axioms SongRank.true_rank_le_worst_rank
#print axioms SongRank.best_le_worst
#print axioms SongRank.separated_ranks_strict
#print axioms SongRank.bt_input_order_invariant
#print axioms SongRank.elo_order_dependent
#print axioms SongRank.elo_zero_sum
#print axioms SongRank.bt_complement
#print axioms SongRank.undefeated_no_mle
#print axioms SongRank.map_one_win_bounded
#print axioms SongRank.map_unique
#print axioms SongRank.coinflip_most_informative
