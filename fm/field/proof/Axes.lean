import Drift
import Frontier

namespace Drift
/-- Feasibility is monotone in the number of comparisons. -/
theorem pad {r d c q l u : Nat} (ok : Fits r d c q l u) : Fits r d c (q+1) l u := by
  induction q generalizing l u with
  | zero => exact Or.inl ok
  | succ q ih =>
    rw [Fits] at ok ⊢
    rcases ok with h | ⟨t,lt,tu,a,b⟩
    · exact Or.inl h
    · exact Or.inr ⟨t,lt,tu,ih a,ih b⟩

variable {I : Type} [DecidableEq I]
def put (z : I → Nat) (i : I) (v : Nat) := fun j => if j = i then v else z j

/-- Each axis has its own capacity. A leaf succeeds as soon as ONE
    drift-expanded side fits. No distributional assumption is needed. -/
def Box (r d cap : I → Nat) : Nat → (I → Nat) → (I → Nat) → Prop
 | 0,l,u => ∃ i, span (r i) (d i) (l i) (u i) ≤ cap i
 | q+1,l,u => (∃ i, span (r i) (d i) (l i) (u i) ≤ cap i) ∨
     ∃ i t, l i < t ∧ t < u i ∧ Box r d cap q l (put u i t) ∧ Box r d cap q (put l i t) u

theorem collapse (r d cap : I → Nat) (q : Nat) (l u : I → Nat) :
    Box r d cap q l u ↔ ∃ i, Fits (r i) (d i) (cap i) q (l i) (u i) := by
  induction q generalizing l u with
  | zero => simp only [Box,Fits]
  | succ q ih =>
    rw [Box]
    constructor
    · rintro (⟨i,h⟩|⟨i,t,lt,tu,a,b⟩)
      · exact ⟨i,Or.inl h⟩
      obtain ⟨j,ha⟩ := (ih _ _).mp a
      obtain ⟨k,hb⟩ := (ih _ _).mp b
      by_cases x : j = i
      · by_cases y : k = i
        · subst j; subst k
          simp only [put, if_true] at ha hb
          exact ⟨i,Or.inr ⟨t,lt,tu,ha,hb⟩⟩
        · simp [put,y] at hb
          exact ⟨k,pad hb⟩
      · simp [put,x] at ha
        exact ⟨j,pad ha⟩
    · rintro ⟨i,h⟩
      rw [Fits] at h
      rcases h with done | ⟨t,lt,tu,a,b⟩
      · exact .inl ⟨i,done⟩
      · refine .inr ⟨i,t,lt,tu,(ih _ _).mpr ⟨i,?_⟩,(ih _ _).mpr ⟨i,?_⟩⟩
        · simpa [put]
        · simpa [put]

theorem boxBound (r d cap : I → Nat) (pos : ∀ i, 0 < r i) (q : Nat) :
    Box r d cap q (fun _ => 0) r ↔
    ∃ i, r i ≤ cap i + (2^q-1)*(cap i-2*d i) := by
  rw [collapse]
  apply exists_congr
  intro i
  rw [interval _ _ _ _ _ _ (pos i) (Nat.le_refl _), formula]
  simp [span]
end Drift

namespace Field
/-- Packing part of the slice lower bound. Each of u distinguished points is
    covered by a read at one leaf. No read covers two of them. Leaves have at
    most b slots each, indexed in a list padded to t*b. -/
theorem slicePacking {I : Type} {u b t : Nat}
    (points : Fin u → I → Nat)
    (distinct : ∀ i j k, points i k = points j k → i = j)
    (axis : Fin (t*b) → I) (value : Fin (t*b) → Nat)
    (covers : ∀ i, ∃ z, points i (axis z) = value z) : u ≤ t*b := by
  classical
  let f (i : Fin u) := Classical.choose (covers i)
  apply countCodes (fun i => (f i).val) (fun i => (f i).isLt)
  intro i j e
  have same : f i = f j := Fin.ext e
  have a : points i (axis (f i)) = value (f i) := Classical.choose_spec (covers i)
  rw [same] at a
  exact distinct i j _ (a.trans (Classical.choose_spec (covers j)).symm)

/-- The two opposite coordinates rule out domination. -/
theorem opposed {u : Nat} (i j : Fin u)
    (h₁ : i.val ≤ j.val) (h₂ : u-1-i.val ≤ u-1-j.val) : i = j := by
  apply Fin.ext
  omega
end Field
