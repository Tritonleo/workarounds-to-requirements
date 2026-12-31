import Std

namespace Drift
/-- Zero-based thresholds. A provisional leaf [l,u) expands to
    [l-d, min r (u+d)) under symmetric rank drift, clipping on both sides. -/
def span (r d l u : Nat) := min r (u+d) - (l-d)

theorem reachable (r d l u j : Nat) (ne : l < u) (_bd : u ≤ r) :
    (l-d ≤ j ∧ j < min r (u+d)) ↔
    (j < r ∧ ∃ i, l ≤ i ∧ i < u ∧ i ≤ j+d ∧ j ≤ i+d) := by
  constructor
  · intro h
    refine ⟨by omega, max l (min j (u-1)), ?_⟩
    omega
  · rintro ⟨_,i,_⟩
    omega

/-- Executable semantics for interval decision trees, at most q questions. -/
def Fits (r d C : Nat) : Nat → Nat → Nat → Prop
  | 0,l,u => span r d l u ≤ C
  | q+1,l,u => span r d l u ≤ C ∨
      ∃ k, l < k ∧ k < u ∧ Fits r d C q l k ∧ Fits r d C q k u

def capacity (d C : Nat) : Nat → Nat
  | 0 => C
  | q+1 => capacity d C q + (capacity d C q - 2*d)

theorem atLeast (d C q : Nat) : C ≤ capacity d C q := by
  induction q with
  | zero => simp [capacity]
  | succ q ih => rw [capacity]; omega

theorem interval (r d C q l u : Nat) (ne : l < u) (bd : u ≤ r) :
    Fits r d C q l u ↔ span r d l u ≤ capacity d C q := by
  induction q generalizing l u with
  | zero => simp [Fits, capacity]
  | succ q ih =>
    rw [Fits, capacity]
    have floor := atLeast d C q
    constructor
    · rintro (done|⟨k,lk,ku,left,right⟩)
      · omega
      have hl := (ih l k lk (by omega)).mp left
      have hr := (ih k u ku bd).mp right
      unfold span at *
      omega
    · intro feasible
      by_cases done : span r d l u ≤ C
      · exact .inl done
      by_cases small : span r d l u ≤ capacity d C q
      · rw [← ih l u ne bd] at small
        right
        -- A shallower strategy can stop or be padded. We can also make
        -- any nonempty cut if at least two provisional values remain.
        by_cases wide : l+1 < u
        · refine ⟨l+1,by omega,wide,?_,?_⟩
          · apply (ih _ _ (by omega) (by omega)).mpr
            have := (ih l u ne bd).mp small
            unfold span at *
            omega
          · apply (ih _ _ wide bd).mpr
            have := (ih l u ne bd).mp small
            unfold span at *
            omega
        · have len : span r d l u ≤ 1 + 2*d := by unfold span; omega
          have hc : C ≤ 2*d := by omega
          have stable (n : Nat) : capacity d C n = C := by
            induction n with
            | zero => rfl
            | succ n prev => rw [capacity, prev]; omega
          rw [stable] at feasible
          omega
      · let k := l-d + capacity d C q - d
        unfold span at small feasible
        have lk : l < k := by unfold k; omega
        have ku : k < u := by unfold k; omega
        right
        refine ⟨k,lk,ku,?_,?_⟩
        · apply (ih _ _ lk (by omega)).mpr
          unfold span k
          omega
        · apply (ih _ _ ku bd).mpr
          unfold span k
          omega

theorem formula (d C q : Nat) :
    capacity d C q = C + (2^q-1)*(C-2*d) := by
  induction q with
  | zero => simp [capacity]
  | succ q ih =>
    rw [capacity,ih]
    have hp : 0 < 2^q := Nat.pow_pos (by decide)
    have eq : 2^(q+1)-1 = (2^q-1)+(2^q-1)+1 := by rw [Nat.pow_succ]; omega
    rw [eq, Nat.add_mul,Nat.add_mul,Nat.one_mul]
    by_cases h : C ≤ 2*d
    · rw [Nat.sub_eq_zero_of_le h,Nat.mul_zero]; omega
    · omega

theorem late (r b q l u : Nat) (ne : l < u) (bd : u ≤ r) :
    Fits r 0 b q l u ↔ u-l ≤ 2^q*b := by
  have hp : 0 < 2^q := Nat.pow_pos (by decide)
  have aux := Nat.add_mul (2^q-1) 1 b
  rw [show 2^q-1+1=2^q by omega,Nat.one_mul] at aux
  rw [interval r 0 b q l u ne bd,formula]
  simp only [span,Nat.add_zero,Nat.sub_zero,Nat.mul_zero,Nat.min_eq_right bd]
  omega

/-- Direct two-phase formulation: each early leaf must fit in k retained
    rows AND support a separate late comparison tree with b rows per leaf. -/
def Two (r d k b q₁ : Nat) : Nat → Nat → Nat → Prop
  | 0,l,u => span r d l u ≤ k ∧ Fits r 0 b q₁ (l-d) (min r (u+d))
  | q+1,l,u => (span r d l u ≤ k ∧ Fits r 0 b q₁ (l-d) (min r (u+d))) ∨
      ∃ t, l < t ∧ t < u ∧ Two r d k b q₁ q l t ∧ Two r d k b q₁ q t u

theorem reduction (r d k b q₁ q l u : Nat) (ne : l < u) (bd : u ≤ r) :
    Two r d k b q₁ q l u ↔ Fits r d (min k (2^q₁*b)) q l u := by
  induction q generalizing l u with
  | zero =>
    rw [Two,Fits,late r b q₁ _ _ (by omega) (by omega)]
    unfold span
    omega
  | succ q ih =>
    rw [Two,Fits,late r b q₁ _ _ (by omega) (by omega)]
    apply or_congr
    · unfold span; omega
    · apply exists_congr
      intro t
      by_cases ok : l < t ∧ t < u
      · rw [ih l t ok.1 (by omega),ih t u ok.2 bd]
      · simp only [← and_assoc]
        constructor <;> intro <;> omega

theorem driftBound (r d k b q₁ q₀ : Nat) (hr : 0 < r) :
    Two r d k b q₁ q₀ 0 r ↔
    let C := min k (2^q₁*b)
    r ≤ C + (2^q₀-1)*(C-2*d) := by
  rw [reduction _ _ _ _ _ _ _ _ hr (Nat.le_refl _),
      interval _ _ _ _ _ _ hr (Nat.le_refl _), formula]
  dsimp [span]
  omega
end Drift
