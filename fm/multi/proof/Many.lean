import Model
namespace Multi

def leftQ (m : Bool) (q : Nat) := if m then q else 0

/-- [l,u) unresolved, z already spent, q questions still available.
    In the restricted mode the first test closes the question phase. -/
inductive Win (mix : Bool) (t p b : Nat → Nat) (M : Nat) : Nat → Nat → Nat → Nat → Prop where
 | stop {l u z q} : z ≤ M → (∀ i, l ≤ i → i < u → z + p i ≤ M) →
    Win mix t p b M l u z q
 | test {l u z q} (k : Nat) : l ≤ k → k < u →
    Win mix t p b M l k (z+t k) (leftQ mix q) →
    Win mix t p b M (k+1) u (z+t k) (leftQ mix q) → Win mix t p b M l u z q
 | ask {l u z q} (k : Nat) : l < k → k < u →
    Win mix t p b M l k (z+b k) q →
    Win mix t p b M k u (z+b k) q → Win mix t p b M l u z (q+1)

variable {m : Bool} {t p b : Nat → Nat} {M l u z q : Nat}

theorem paid (g : Win m t p b M l u z q) : z ≤ M := by
  induction g with
  | stop h _ => exact h
  | test _ _ _ _ _ ih _ => omega
  | ask _ _ _ _ _ ih _ => omega

theorem ease {m' : Bool} {d r : Nat} (g : Win m t p b M l u z q)
    (mode : m = true → m' = true) (money : M ≤ d) (space : q ≤ r) :
    Win m' t p b d l u z r := by
  induction g generalizing r with
  | stop _ h => exact .stop (by omega) (fun i x y => by have := h i x y; omega)
  | @test l u z q k lo hi _ _ L R =>
    have free : leftQ m q ≤ leftQ m' r := by
      cases m <;> cases m' <;> simp_all [leftQ]
    exact .test k lo hi (L free) (R free)
  | ask k lo hi _ _ L R =>
    cases r with
    | zero => omega
    | succ r => exact .ask k lo hi (L (by omega)) (R (by omega))

theorem existsValue (m : Bool) (t p b : Nat → Nat) (l u q : Nat) :
    ∃ c, ∀ d, Win m t p b d l u 0 q ↔ c ≤ d := by
  obtain ⟨D,cap⟩ := Chain.bounded p u
  have g : Win m t p b D l u 0 q :=
    .stop (by omega) (fun i _ h => by have := cap i h; omega)
  obtain ⟨v,hv,minimal⟩ := Chain.leastNat (P:=fun d => Win m t p b d l u 0 q) ⟨D,g⟩
  exact ⟨v,fun d => ⟨minimal d,fun h => ease hv id h (Nat.le_refl _)⟩⟩

noncomputable def val (m : Bool) (t p b : Nat → Nat) (l u q : Nat) :=
  Classical.choose (existsValue m t p b l u q)

theorem spec : Win m t p b M l u 0 q ↔ val m t p b l u q ≤ M :=
  Classical.choose_spec (existsValue m t p b l u q) M

theorem optimal : Win m t p b (val m t p b l u q) l u 0 q :=
  spec.mpr (Nat.le_refl _)

theorem order : val true t p b l u q ≤ val false t p b l u q :=
  spec.mp (ease optimal (fun _ => rfl) (Nat.le_refl _) (Nat.le_refl _))

theorem monotone {r : Nat} (le : q ≤ r) : val m t p b l u r ≤ val m t p b l u q :=
  spec.mp (ease optimal id (Nat.le_refl _) le)

theorem trim (g : Win m t p b M l u z q) {r : Nat} (enough : u ≤ l+r+1) :
    Win m t p b M l u z r := by
  induction g generalizing r with
  | stop a h => exact .stop a h
  | test k lo hi L R i j =>
    cases m
    · exact .test k lo hi L R
    · exact .test k lo hi (i (by simp only [leftQ, if_true]; omega))
        (j (by simp only [leftQ, if_true]; omega))
  | ask k lo hi _ _ i j =>
    cases r with
    | zero => omega
    | succ r => exact .ask k lo hi (i (by omega)) (j (by omega))

theorem saturation {r : Nat} (enough : u ≤ l+q+1) (le : q ≤ r) :
    val m t p b l u r = val m t p b l u q :=
  Nat.le_antisymm (monotone le) (spec.mp (trim optimal enough))

theorem dry (g : Chain.Dry t p l u M) (q : Nat) :
    Win m t p b M l u 0 q := by
  suffices aux : ∀ {i j d}, Chain.Dry t p i j d → ∀ z r, z+d ≤ M →
      Win m t p b M i j z r from aux g 0 q (by omega)
  intro i j d h
  induction h with
  | stop ok =>
    intro z r h
    exact .stop (by omega) (fun i x y => by have := ok i x y; omega)
  | read k x y _ _ _ L R =>
    intro z r h
    exact .test k x y (L _ _ (by omega)) (R _ _ (by omega))
end Multi
