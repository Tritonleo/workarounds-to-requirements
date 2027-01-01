import Std
namespace Chain
/- Intervals are half open. t i charges an early test, p i a post-reveal
   purchase. Separating targets < k from the rest costs a + b k. -/
inductive Win (mix : Bool) (t p b : Nat → Nat) (a M : Nat) : Nat → Nat → Nat → Bool → Prop where
 | stop {l u z q} : z ≤ M → (∀ i, l ≤ i → i < u → z + p i ≤ M) →
    Win mix t p b a M l u z q
 | read {l u z q} (k : Nat) : l ≤ k → k < u →
    Win mix t p b a M l k (z+t k) (q && mix) →
    Win mix t p b a M (k+1) u (z+t k) (q && mix) → Win mix t p b a M l u z q
 | ask {l u z} (k : Nat) : l < k → k < u →
    Win mix t p b a M l k (z+a+b k) false →
    Win mix t p b a M k u (z+a+b k) false → Win mix t p b a M l u z true

variable {m q : Bool} {t p b : Nat → Nat} {a M l u z : Nat}
theorem paid (g : Win m t p b a M l u z q) : z ≤ M := by
  induction g with
  | stop h _ => exact h
  | read _ _ _ _ _ ih _ => omega
  | ask _ _ _ _ _ ih _ => omega


/-- No remaining questions. Here the budget is residual. -/
inductive Dry (t p : Nat → Nat) : Nat → Nat → Nat → Prop where
 | stop {l u d} : (∀ i, l ≤ i → i < u → p i ≤ d) → Dry t p l u d
 | read {l u d} (k : Nat) : l ≤ k → k < u → t k ≤ d →
    Dry t p l k (d-t k) → Dry t p (k+1) u (d-t k) → Dry t p l u d

variable {d e : Nat}

theorem Dry.more (g : Dry t p l u d) (h : d ≤ e) : Dry t p l u e := by
  induction g generalizing e with
  | stop pay => exact .stop (fun i h₁ h₂ => Nat.le_trans (pay i h₁ h₂) h)
  | read k g₁ g₂ _ _ _ left right =>
    exact .read k g₁ g₂ (by omega) (left (by omega)) (right (by omega))

theorem Dry.play (g : Dry t p l u d) (h : z+d ≤ M) : Win m t p b a M l u z q := by
  induction g generalizing z q with
  | stop pay =>
    exact .stop (by omega) (fun i g₁ g₂ => by have := pay i g₁ g₂; omega)
  | read k g₁ g₂ _ _ _ left right =>
    exact .read k g₁ g₂ (left (by omega)) (right (by omega))

theorem dryAux (g : Win m t p b a M l u z q) (off : q = false) : Dry t p l u (M-z) := by
  induction g with
  | stop _ pay => exact .stop (fun i h₁ h₂ => by have := pay i h₁ h₂; omega)
  | read k h₁ h₂ g₁ _ left right =>
    have := paid g₁
    exact .read k h₁ h₂ (by omega)
      ((left (by simp [off])).more (by omega)) ((right (by simp [off])).more (by omega))
  | ask => contradiction

theorem dry (g : Win m t p b a M l u z false) : Dry t p l u (M-z) := dryAux g rfl

theorem firstCases (g : Win false t p b a M l u z true) :
    Dry t p l u (M-z) ∨
    ∃ k d, l < k ∧ k < u ∧ z+a+b k+d ≤ M ∧ Dry t p l k d ∧ Dry t p k u d := by
  cases g with
  | stop h pay => exact .inl (.stop (fun i h₁ h₂ => by have := pay i h₁ h₂; omega))
  | read k h₁ h₂ left right =>
    have := paid left
    exact .inl (.read k h₁ h₂ (by omega) ((dry left).more (by omega))
      ((dry right).more (by omega)))
  | ask k h₁ h₂ left right =>
    have := paid left
    exact .inr ⟨k,M-(z+a+b k),h₁,h₂,by omega,dry left,dry right⟩

theorem retariff {a' M' z' : Nat} (g : Win m t p b a M l u z q)
    (run : M + z' ≤ M' + z) (ask : M + z' + a' ≤ M' + z + a) :
    Win m t p b a' M' l u z' q := by
  induction g generalizing z' with
  | stop _ pay => exact .stop (by omega) (fun i h₁ h₂ => by have := pay i h₁ h₂; omega)
  | read k lo hi _ _ left right =>
    exact .read k lo hi (left (by omega) (by omega)) (right (by omega) (by omega))
  | ask k lo hi left right _ _ =>
    have := paid left
    exact .ask k lo hi ((dry left).play (by omega)) ((dry right).play (by omega))

theorem leastNat {P : Nat → Prop} (ex : ∃ i, P i) : ∃ k, P k ∧ ∀ i, P i → k ≤ i := by
  classical
  obtain ⟨i,hi⟩ := ex
  induction i using Nat.strongRecOn with
  | ind i ih =>
    by_cases h : ∃ j, j < i ∧ P j
    · obtain ⟨j,lt,hj⟩ := h
      exact ih j lt hj
    · exact ⟨i,hi,fun j hj => Nat.le_of_not_gt (fun lt => h ⟨j,lt,hj⟩)⟩

theorem bounded (p : Nat → Nat) (u : Nat) : ∃ d, ∀ i, i < u → p i ≤ d := by
  induction u with
  | zero => exact ⟨0,fun i hi => by omega⟩
  | succ n ih =>
    obtain ⟨d,ok⟩ := ih
    refine ⟨max d (p n),?_⟩
    intro i lt
    by_cases eq : i = n
    · subst i; omega
    · have := ok i (by omega); omega

theorem existsValue (m : Bool) (t p b : Nat → Nat) (a l u : Nat) (q : Bool) :
    ∃ c, ∀ d, Win m t p b a d l u 0 q ↔ c ≤ d := by
  obtain ⟨D,cap⟩ := bounded p u
  have g : Win m t p b a D l u 0 q :=
    .stop (by omega) (fun i _ h => by have := cap i h; omega)
  obtain ⟨v,hv,minimal⟩ := leastNat (P:=fun d => Win m t p b a d l u 0 q) ⟨D,g⟩
  exact ⟨v,fun d => ⟨minimal d,fun h => retariff hv (by omega) (by omega)⟩⟩

noncomputable def val (m : Bool) (t p b : Nat → Nat) (a l u : Nat) (q : Bool := true) :=
  Classical.choose (existsValue m t p b a l u q)

theorem spec : Win m t p b a M l u 0 q ↔ val m t p b a l u q ≤ M :=
  Classical.choose_spec (existsValue m t p b a l u q) M

theorem optimal : Win m t p b a (val m t p b a l u q) l u 0 q :=
  spec.mpr (Nat.le_refl _)

noncomputable def base (t p : Nat → Nat) (l u : Nat) :=
  val false t p (fun _ => 0) 0 l u false

theorem baseSpec : Dry t p l u d ↔ base t p l u ≤ d := by
  constructor
  · intro g
    exact spec.mp (g.play (by omega))
  · intro h
    exact dry (spec.mpr h : Win false t p (fun _ => 0) 0 d l u 0 false)

end Chain
