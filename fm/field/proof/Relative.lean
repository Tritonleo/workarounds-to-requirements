import Std
/- Points are already restricted to the old-passing domain. -/
namespace Relative
variable {A : Type} (R : A → A → Prop)
def Down (D : A → Prop) := ∀ x y, R x y → D y → D x
def Minimal (H : A → Prop) (x : A) := H x ∧ ∀ y, R y x → H y → y = x
def Hit (D H : A → Prop) := ∃ x, D x ∧ H x
def Sufficient (T H : A → Prop) :=
  ∀ D E, Down R D → Down R E → (∀ a, T a → (D a ↔ E a)) → (Hit D H ↔ Hit E H)

variable {R}
theorem lowerWitness (H T : A → Prop) (refl : ∀ x, R x x)
    (trans : ∀ {x y z}, R x y → R y z → R x z)
    (anti : ∀ {x y}, R x y → R y x → x = y)
    (ok : Sufficient R T H) : ∀ x, Minimal R H x → T x := by
  intro x hx
  apply Classical.byContradiction
  intro missing
  let D (y : A) := R y x
  let E (y : A) := R y x ∧ y ≠ x
  have e : Down R E := by
    intro a b ab hb
    refine ⟨trans ab hb.1,?_⟩
    intro eq
    subst a
    exact hb.2 (anti hb.1 ab)
  have same (a : A) (ha : T a) : D a ↔ E a :=
    ⟨fun h => ⟨h,fun e => missing (e ▸ ha)⟩,fun h => h.1⟩
  obtain ⟨y,ey,hy⟩ := (ok D E (fun _ _ ab h => trans ab h) e same).mp ⟨x,refl x,hx.1⟩
  exact ey.2 (hx.2 y ey.1 hy)

theorem descend (rank : A → Nat) (strict : ∀ x y, R x y → x ≠ y → rank x < rank y)
    (D H : A → Prop) (d : Down R D) (hit : Hit D H) : Hit D (Minimal R H) := by
  obtain ⟨x,dx,hx⟩ := hit
  suffices aux : ∀ n x, rank x ≤ n → D x → H x → Hit D (Minimal R H) from
    aux (rank x) x (Nat.le_refl _) dx hx
  intro n
  induction n with
  | zero =>
    intro a bd da ha
    refine ⟨a,da,ha,?_⟩
    intro b ba _
    apply Classical.byContradiction
    intro ne
    have := strict b a ba ne
    omega
  | succ n ih =>
    intro a bd da ha
    by_cases ex : ∃ b, R b a ∧ H b ∧ b ≠ a
    · obtain ⟨b,ba,hb,ne⟩ := ex
      have := strict b a ba ne
      exact ih b (by omega) (d _ _ ba da) hb
    · exact ⟨a,da,ha,fun b ba hb => Classical.byContradiction
        (fun ne => ex ⟨b,ba,hb,ne⟩)⟩

theorem boundary (rank : A → Nat) (strict : ∀ x y, R x y → x ≠ y → rank x < rank y)
    (refl : ∀ x, R x x) (trans : ∀ {x y z}, R x y → R y z → R x z)
    (anti : ∀ {x y}, R x y → R y x → x = y) (H T : A → Prop) :
    Sufficient R T H ↔ ∀ x, Minimal R H x → T x := by
  refine ⟨lowerWitness H T refl trans anti,?_⟩
  intro cover D E d e same
  constructor
  · intro h
    obtain ⟨a,da,ma⟩ := descend rank strict D H d h
    exact ⟨a,(same a (cover a ma)).mp da,ma.1⟩
  · intro h
    obtain ⟨a,ea,ma⟩ := descend rank strict E H e h
    exact ⟨a,(same a (cover a ma)).mpr ea,ma.1⟩
end Relative
