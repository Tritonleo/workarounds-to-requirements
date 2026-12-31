import Axes

namespace Field
variable {I : Type} [DecidableEq I] {u : Nat}
abbrev Pt (I : Type) := I → Nat
def Below (x y : Pt I) := ∀ k, x k ≤ y k
def Ideal (D : Pt I → Prop) := ∀ x y, Below x y → D y → D x

/-- Reverse axis a and increase along every other axis, in a box with
    lower corner lo. Each point has its own coordinate along every axis. -/
def diag (lo : Pt I) (a : I) (i : Fin u) : Pt I :=
  fun k => lo k + if k = a then u-1-i.val else i.val

theorem diagBox (lo hi : Pt I) (a : I) (len : ∀ k, lo k+u ≤ hi k)
    (i : Fin u) (k : I) :
    lo k ≤ diag lo a i k ∧ diag lo a i k < hi k := by
  have := len k
  unfold diag
  split <;> omega

theorem separate (lo : Pt I) (a : I) (i j : Fin u) (k : I)
    (eq : diag lo a i k = diag lo a j k) : i = j := by
  apply Fin.ext
  unfold diag at eq
  split at eq <;> omega

theorem antiDiag (lo : Pt I) (a b : I) (ne : b ≠ a) (i j : Fin u)
    (le : Below (diag lo a i) (diag lo a j)) : i = j := by
  have ha := le a
  have hb := le b
  simp [diag,ne] at ha hb
  exact opposed i j hb ha

/-- A single down-set works for the whole packing. -/
theorem removable (lo : Pt I) (a b : I) (ne : b ≠ a) (u : Nat) :
    ∃ D : Pt I → Prop, Ideal D ∧ ∀ i : Fin u,
      D (diag lo a i) ∧ Ideal (fun x => D x ∧ x ≠ diag lo a i) := by
  let D (x : Pt I) := ∃ i : Fin u, Below x (diag lo a i)
  have down : Ideal D := by
    rintro x y xy ⟨i,yi⟩
    exact ⟨i,fun k => Nat.le_trans (xy k) (yi k)⟩
  refine ⟨D,down,?_⟩
  intro i
  refine ⟨⟨i,fun _ => Nat.le_refl _⟩,?_⟩
  rintro x y xy ⟨dy,neq⟩
  refine ⟨down x y xy dy,?_⟩
  intro e
  subst x
  obtain ⟨j,le⟩ := dy
  have ij := antiDiag lo a b ne i j (fun k => Nat.le_trans (xy k) (le k))
  subst j
  exact neq (funext fun k => Nat.le_antisymm (le k) (xy k))

/-- A test disjoint from a distinguished point cannot see its deletion.
    If each point can be distinguished somewhere in t*b available slots,
    the number of points is at most t*b. No need for disjoint leaves. -/
theorem packingBound (lo : Pt I) (a : I) {b t : Nat}
    (D : Pt I → Prop) (axis : Fin (t*b) → I) (val : Fin (t*b) → Nat)
    (distinguish : ∀ i : Fin u, ∃ z x, x (axis z) = val z ∧
      ¬ (D x ↔ (D x ∧ x ≠ diag lo a i))) : u ≤ t*b := by
  apply slicePacking (fun i : Fin u => diag lo a i) (separate lo a) axis val
  intro i
  obtain ⟨z,x,cut,diff⟩ := distinguish i
  by_cases e : x = diag lo a i
  · exact ⟨z,e ▸ cut⟩
  · exact False.elim (diff ⟨fun h => ⟨h,e⟩,And.left⟩)
end Field
