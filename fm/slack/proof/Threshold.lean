import Symmetric

namespace Counts
open Evidence

def atLeast (t n : Nat) := decide (t ≤ n)

theorem threshold {s : List Nat} {r t : Nat}
    (nd : s.Nodup) (pos : 1 ≤ t) (le : t ≤ s.length) :
    Within s (atLeast t) r ↔ max (t-1) (s.length-t) ≤ r := by
  have first : flat (atLeast t) 0 (t-1) := by
    intro i _ hi
    simp [atLeast,show ¬ t ≤ i by omega,show ¬ t ≤ 0 by omega]
  have last : flat (atLeast t) t s.length := by
    intro i hi _
    simp [atLeast,hi]
  have upperBound : ∀ a b, a ≤ b → b ≤ s.length → flat (atLeast t) a b →
      b ≤ a + max (t-1) (s.length-t) := by
    intro a b _ _ h
    have same := h b (by omega) (by omega)
    by_cases lt : b < t
    · omega
    · have ha : t ≤ a := by
        simpa [atLeast,show t ≤ b by omega] using same.symm
      omega
  have cut : atLeast t (t-1) ≠ atLeast t (t-1+1) := by
    simp [atLeast,show ¬ t ≤ t-1 by omega,show t ≤ t-1+1 by omega]
  constructor
  · intro ok
    have l := lower nd first (by omega) (by omega) cut (Or.inl ⟨by omega,by omega⟩) ok
    have u := lower nd last (Nat.le_refl _) (by omega) cut (Or.inr ⟨by omega,by omega⟩) ok
    omega
  · intro hr
    exact upper nd (fun a b ab bm h => Nat.le_trans (upperBound a b ab bm h) (by omega))

theorem one_veto (m r : Nat) : Within (List.range (m+1)) (atLeast 1) r ↔ m ≤ r := by
  rw [threshold (List.nodup_range _) (by omega) (by simp),List.length_range]
  omega

theorem extra_one_fails : ¬ Within (List.range 3) (atLeast 1) 1 := by
  intro h
  have := (one_veto 2 1).mp h
  omega

end Counts
