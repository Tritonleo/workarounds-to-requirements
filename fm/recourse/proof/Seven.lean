import Std
/- Exact phase boundary in the prefix-chain interval game. L..U-1 are the
   remaining possible targets whose answers are still ambiguous. A test at k
   leaves either L..k-1 or k+1..U-1. A question splits WITHOUT removing k.
   q=true means one question is available. mix=false disables it after a read. -/
namespace Seven
def tariff (t w i : Nat) : Nat :=
  if i=0 ∨ i=3 ∨ i=6 then 4*t else w

inductive Win (mix : Bool) (t w a M : Nat) : Nat → Nat → Nat → Bool → Prop where
 | stop {l u z q} : z ≤ M → (∀ i, l ≤ i → i < u → z + tariff t w i ≤ M) →
    Win mix t w a M l u z q
 | read {l u z q} (k : Nat) : l ≤ k → k < u →
    Win mix t w a M l k (z+t) (q && mix) →
    Win mix t w a M (k+1) u (z+t) (q && mix) → Win mix t w a M l u z q
 | ask {l u z} (k : Nat) : l < k → k < u →
    Win mix t w a M l k (z+a) false →
    Win mix t w a M k u (z+a) false → Win mix t w a M l u z true

variable {m q : Bool} {t w a M l u z : Nat}
theorem paid (g : Win m t w a M l u z q) : z ≤ M := by
  induction g with
  | stop h _ => exact h
  | read _ _ _ _ _ ih _ => omega
  | ask _ _ _ _ _ ih _ => omega

theorem one (lo : t ≤ w) (g : Win m t w a M l u z q) (size : l < u) :
    z+t ≤ M := by
  induction g with
  | @stop l u z q _ h =>
    have ok := h l (Nat.le_refl _) size
    unfold tariff at ok
    split at ok <;> omega
  | read _ _ _ left _ _ _ => exact paid left
  | ask _ lt _ _ _ ih _ => have := ih lt; omega

theorem two (lo : t ≤ w) (g : Win m t w a M l u z false) (size : l+2 ≤ u) :
    z+min w (2*t) ≤ M := by
  cases g with
  | stop _ h =>
    have ok := h l (Nat.le_refl _) (by omega)
    unfold tariff at ok
    split at ok <;> omega
  | read k _ _ left right =>
    by_cases h : l < k
    · have := one lo left h; omega
    · have := one lo right (by omega); omega

theorem endpoint (lo : t ≤ w) (g : Win m t w a M l u z false)
    (size : l+2 ≤ u) (i : Nat) (il : l ≤ i) (iu : i < u)
    (big : tariff t w i = 4*t) : z+2*t ≤ M := by
  cases g with
  | stop _ h =>
    have ok := h i il iu
    rw [big] at ok
    omega
  | read k _ _ left right =>
    by_cases h : l < k
    · have := one lo left h; omega
    · have := one lo right (by omega); omega

/-- With no question left, one contiguous block spanning two expensive
    endpoints three positions apart forces three early-test units. -/
theorem block (lo : t ≤ w) (g : Win m t w a M l u z false)
    (i : Nat) (il : l ≤ i) (iu : i+3 < u)
    (leftHigh : tariff t w i = 4*t) (rightHigh : tariff t w (i+3) = 4*t) :
    z+3*t ≤ M := by
  cases g with
  | stop _ h =>
    have ok := h i il (by omega)
    rw [leftHigh] at ok
    omega
  | read k _ _ left right =>
    by_cases h : i+2 ≤ k
    · have := endpoint lo left (by omega) i il (by omega) leftHigh; omega
    · have := endpoint lo right (by omega) (i+3) (by omega) iu rightHigh; omega

theorem triple (lo : t ≤ w) (g : Win m t w a M l u z true)
    (size : l+3 ≤ u) (i : Nat) (il : l ≤ i) (iu : i < u)
    (big : tariff t w i = 4*t) : z+min (2*t) (a+w) ≤ M := by
  cases g with
  | stop _ h =>
    have ok := h i il iu
    rw [big] at ok
    omega
  | read k _ _ left right =>
    by_cases h : l < k
    · have := one lo left h; omega
    · have := one lo right (by omega); omega
  | ask k _ _ left right =>
    by_cases h : l+2 ≤ k
    · have := two lo left h; omega
    · have := two lo right (by omega); omega

theorem lower (lo : t ≤ w) (g : Win m t w a M 0 7 z true) :
    z+(if m then min (3*t) (t+a+w) else 3*t) ≤ M := by
  cases g with
  | stop _ h =>
    have ok := h 0 (by decide) (by decide)
    rw [show tariff t w 0 = 4*t from rfl] at ok
    split <;> omega
  | ask k _ _ left right =>
    by_cases h : 4 ≤ k
    · have := block lo left 0 (by decide) (by omega) rfl rfl
      split <;> omega
    · have := block lo right 3 (by omega) (by decide) rfl rfl
      split <;> omega
  | read k _ _ left right =>
    by_cases h : 3 ≤ k
    · cases m
      · have := endpoint lo left (by omega) 0 (by decide) (by omega) rfl
        simp; omega
      · have := triple lo left (by omega) 0 (by decide) (by omega) rfl
        simp; omega
    · cases m
      · have := endpoint lo right (by omega) 6 (by omega) (by decide) rfl
        simp; omega
      · have := triple lo right (by omega) 6 (by omega) (by decide) rfl
        simp; omega

theorem empty (h : z ≤ M) : Win m t w a M l l z q :=
  .stop h (fun _ g b => by omega)

theorem single (size : l+1=u) (h : z+t ≤ M) : Win m t w a M l u z q := by
  subst u
  exact .read l (by omega) (by omega) (empty h) (empty h)

theorem three (size : l+3=u) (h : z+2*t ≤ M) : Win m t w a M l u z q :=
  .read (l+1) (by omega) (by omega) (single (by omega) (by omega))
    (single (by omega) (by omega))

theorem bisect (h : z+3*t ≤ M) : Win m t w a M 0 7 z true :=
  .read 3 (by decide) (by decide) (three rfl (by omega)) (three rfl (by omega))

theorem side (lo : t ≤ w) (h : z+t+a+w ≤ M) : Win true t w a M 0 7 z true := by
  apply Win.read 3 (by decide) (by decide)
  · apply Win.ask 1 (by decide) (by decide)
    · exact single rfl (by omega)
    · apply Win.stop (by omega)
      intro i il iu
      unfold tariff
      split <;> omega
  · apply Win.ask 6 (by decide) (by decide)
    · apply Win.stop (by omega)
      intro i il iu
      unfold tariff
      split <;> omega
    · exact single rfl (by omega)

theorem exactPhase (lo : t ≤ w) :
    Win m t w a M 0 7 z true ↔
    z+(if m then min (3*t) (t+a+w) else 3*t) ≤ M := by
  refine ⟨lower lo,?_⟩
  cases m
  · exact bisect
  · intro h
    simp at h
    by_cases enough : z+3*t ≤ M
    · exact bisect enough
    · exact side lo (by omega)

theorem strict (lo : t ≤ w) :
    (∃ M, Win true t w a M 0 7 z true ∧ ¬Win false t w a M 0 7 z true) ↔ a+w < 2*t := by
  simp only [exactPhase lo, if_true, Bool.false_eq_true, if_false]
  constructor
  · rintro ⟨M,yes,no⟩
    omega
  · intro h
    exact ⟨z+t+a+w,by omega,by omega⟩
end Seven
