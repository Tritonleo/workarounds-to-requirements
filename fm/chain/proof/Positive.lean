import Tight
namespace Chain
variable {l u z M a d T c : Nat} {m q : Bool} {t p b p' : Nat → Nat}

/-- Pay at most d more on a stopping path. An arbitrary number of late
    probes is already accounted for by the interval reduction. -/
theorem lateChange (g : Win m t p b a M l u z q) (inc : ∀ i, p' i ≤ p i + d) :
    Win m t p' b a (M+d) l u z q := by
  induction g with
  | stop _ pay =>
    exact .stop (by omega) (fun i x y => by have := pay i x y; have := inc i; omega)
  | read k i j _ _ left right => exact .read k i j left right
  | ask k i j _ _ left right => exact .ask k i j left right

theorem valueChange (inc : ∀ i, p' i ≤ p i + d) :
    val m t p' b a l u true ≤ val m t p b a l u true + d :=
  spec.mp (lateChange optimal inc)

namespace Example
def premium (T c i : Nat) := late T c i + 1

theorem allPositive (nonzero : 1 ≤ T) (i : Nat) :
    0 < early 1 T i ∧ early 1 T i < premium T c i := by
  have := limits nonzero i
  unfold premium late
  split <;> omega

/-- With all test and question prices positive and every late purchase
    dearer than its early counterpart, the factor two is still a supremum. -/
theorem near (len : 6 ≤ c) (nonzero : 1 ≤ T) :
    let F := first (early 1 T) (premium T c) zero 1 0 (c+1)
    let A := mix (early 1 T) (premium T c) zero 1 0 (c+1)
    1+2*T ≤ F ∧ F ≤ 2+2*T ∧ T+2 ≤ A ∧ A ≤ T+3 ∧ 2*A ≤ F+5 := by
  have bounds (m : Bool) :
      val m (early 1 T) (late T c) zero 1 0 (c+1) true ≤
      val m (early 1 T) (premium T c) zero 1 0 (c+1) true ∧
      val m (early 1 T) (premium T c) zero 1 0 (c+1) true ≤
      val m (early 1 T) (late T c) zero 1 0 (c+1) true + 1 :=
    ⟨valueChange (d:=0) (fun i => by unfold premium; omega),
      valueChange (fun i => Nat.le_refl _)⟩
  have f := firstExact (a:=1) len nonzero
  have g := mixExact (a:=1) len nonzero
  have L := bounds false
  have R := bounds true
  dsimp only [first,mix] at f g ⊢
  omega
end Example
end Chain
