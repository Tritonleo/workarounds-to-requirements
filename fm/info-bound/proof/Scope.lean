import Evidence

namespace Evidence

/- A policy chooses one predicate per test. A predicate that is always true disables
   the corresponding obligation. Every combination of observation values is allowed. -/
structure Rules (B Q T : Type) where
  answer : Q → B → Nat
  ok : B → T → Nat → Prop
  fee : T → Nat

variable {B Q T : Type}
abbrev State (B T : Type) := B × (T → Nat)
variable (r : Rules B Q T)

def Pass (b : B) (x : T → Nat) := ∀ i, r.ok b i (x i)

noncomputable def rulesGame : Game (State B T) Q T := by
  classical
  exact ⟨fun q w => r.answer q w.1, fun i w => w.2 i,
    fun w => decide (Pass r w.1 w.2), r.fee⟩

theorem accepts (b : B) (x : T → Nat) :
    (rulesGame r).goal (b,x) = true ↔ Pass r b x := by
  classical
  simp [rulesGame]

def Active (b : B) (i : T) := ∃ v, ¬ r.ok b i v

theorem union_iff {b : B} {x : T → Nat} (p : Pass r b x) (a : List Q) (s : List T) :
    Cert (rulesGame r) (b,x) a s ↔ ∀ c, Agree r.answer a b c →
      Pass r c x ∧ ∀ i, Active r c i → i ∈ s := by
  classical
  have base := (accepts r b x).mpr p
  constructor
  · intro h c same
    refine ⟨(accepts r c x).mp ((h (c,x) same (fun _ _ => rfl)).trans base),?_⟩
    rintro i ⟨v,bad⟩
    by_cases hi : i ∈ s
    · exact hi
    let y := fun j => if j = i then v else x j
    have keep : Agree (rulesGame r).result s (b,x) (c,y) := by
      intro j hj
      change x j = y j
      have diff : j ≠ i := by intro e; exact hi (e ▸ hj)
      simp [y,diff]
    have good := (accepts r c y).mp ((h (c,y) same keep).trans base) i
    exact False.elim (bad (by simpa [y] using good))
  · rintro h ⟨c,y⟩ same keep
    rw [base, accepts]
    obtain ⟨good,subset⟩ := h c same
    intro i
    by_cases act : Active r c i
    · have e : x i = y i := keep i (subset i act)
      rw [← e]
      exact good i
    · exact Classical.byContradiction fun bad => act ⟨_,bad⟩

theorem cover_iff {b : B} {x : T → Nat} (fail : ¬ Pass r b x)
    (possible : ∀ c, ∃ z, Pass r c z) (a : List Q) (s : List T) :
    Cert (rulesGame r) (b,x) a s ↔ ∀ c, Agree r.answer a b c →
      ∃ i, i ∈ s ∧ ¬ r.ok c i (x i) := by
  classical
  have base : (rulesGame r).goal (b,x) ≠ true := fun h => fail ((accepts r b x).mp h)
  constructor
  · intro h c same
    apply Classical.byContradiction
    intro no
    obtain ⟨z,hz⟩ := possible c
    let y := fun i => if i ∈ s then x i else z i
    have keep : Agree (rulesGame r).result s (b,x) (c,y) := by
      intro i hi
      change x i = y i
      simp [y,hi]
    have good : Pass r c y := by
      intro i
      by_cases hi : i ∈ s
      · have pos : r.ok c i (x i) := Classical.byContradiction fun bad => no ⟨i,hi,bad⟩
        simpa [y,hi] using pos
      · simpa [y,hi] using hz i
    exact base ((h (c,y) same keep).symm.trans ((accepts r c y).mpr good))
  · rintro h ⟨c,y⟩ same keep
    obtain ⟨i,hi,bad⟩ := h c same
    have other : (rulesGame r).goal (c,y) ≠ true := by
      intro e
      have eq : x i = y i := keep i hi
      apply bad
      rw [eq]
      exact (accepts r c y).mp e i
    exact (Bool.eq_false_iff.mpr other).trans (Bool.eq_false_iff.mpr base).symm

end Evidence
