import Paid
namespace Paid
open Field
variable {A B : Type}

/-- One hidden program, with an independently switchable cell in each row.
    The model need not be a product order if this can be shown directly. -/
def Joint (F : World A B → Prop) :=
  ∃ D, F D ∧ ∀ i, ∃ b E, F E ∧ (E i b ↔ ¬D i b) ∧
    ∀ x y, (x ≠ i ∨ y ≠ b) → (E x y ↔ D x y)

/-- No test feedback. Each leaf names a cap on the final repair bill. -/
inductive Plan (Q : (A → Bool) → Prop) (fee : (A → Bool) → Nat)
    (T : Region A → Nat) (K : Region A) (p : A → Nat) (M : Nat) :
    Region A → Nat → Nat → Prop where
 | leaf {X z q} (h : Nat) : Sub (Expensive X p h) K →
     (∀ i, X i → z+T (Expensive X p h)+h ≤ M) → Plan Q fee T K p M X z q
 | fork {X z q} (f : A → Bool) : Q f →
     (∀ v, Plan Q fee T K p M (Part X f v) (z+fee f) q) →
     Plan Q fee T K p M X z (q+1)

variable {F : World A B → Prop} {p : A → Nat} {M z q : Nat}
    {X K : Region A} {Q : (A → Bool) → Prop} {fee : (A → Bool) → Nat}
    {T : Region A → Nat}

theorem extract (mon : MonoPrice T) (w : Joint F)
    (run : Game true Q fee T K p M X F (EmptyR A) z q) :
    Plan Q fee T K p M X z q := by
  obtain ⟨D,hd,switch⟩ := w
  suffices aux : ∀ X W P z q, Game true Q fee T K p M X W P z q →
      Sub P K → (∀ E, F E → Agree P E D → W E) → Plan Q fee T K p M X z q from
    aux _ _ _ _ _ run (fun _ h => False.elim h) (fun _ h _ => h)
  intro X W P z q tree
  induction tree with
  | @finish X W P z q complete =>
    intro kept inv
    have live := inv D hd (fun _ _ _ => Iff.rfl)
    let h := M-(z+T P)
    have required : Sub (Expensive X p h) P := by
      rintro i ⟨hi,large⟩
      apply Classical.byContradiction
      intro missing
      obtain ⟨b,E,he,diff,same⟩ := switch i
      have other := inv E he (fun a ha y => same a y
        (.inl (fun e => missing (e ▸ ha))))
      have bound := mustBuy (complete i hi b) live other diff same
      unfold h at large
      omega
    apply Plan.leaf h (fun i hi => kept i (required i hi))
    intro i hi
    obtain ⟨b,_⟩ := switch i
    have budget := sunk (complete i hi b) live
    have smaller := mon _ _ required
    unfold h at *
    omega
  | @test X W P z q Y valid _ ih =>
    intro kept inv
    have live := inv D hd (fun _ _ _ => Iff.rfl)
    apply ih D live (fun i hi => hi.elim (kept i) (valid i))
    intro E he agree
    exact ⟨inv E he (fun i h => agree i (.inl h)),fun i h => agree i (.inr h)⟩
  | ask f ok _ ih =>
    intro kept inv
    exact .fork f ok (fun v => ih v kept inv)

theorem realize (plan : Plan Q fee T K p M X z q) (F : World A B → Prop) :
    Game true Q fee T K p M X F (EmptyR A) z q := by
  induction plan with
  | @leaf X z q h valid price =>
    apply Game.test (Expensive X p h) valid
    intro D _
    have eq : (fun i => EmptyR A i ∨ Expensive X p h i) = Expensive X p h := by
      funext i
      simp [EmptyR]
    rw [eq]
    apply Game.finish
    intro a ha b
    have ok := price a ha
    by_cases big : h < p a
    · exact .done (fun _ _ => by omega) (fun _ _ e g =>
        (e.2 a ⟨ha,big⟩ b).trans (g.2 a ⟨ha,big⟩ b).symm)
    · exact direct (by omega)
  | fork f ok _ ih => exact .ask f ok ih

theorem normalForm (mon : MonoPrice T) (w : Joint F) :
    Game true Q fee T K p M X F (EmptyR A) z q ↔ Plan Q fee T K p M X z q :=
  ⟨extract mon w, fun plan => realize plan _⟩

theorem onProduct {R : A → A → Prop} {S : B → B → Prop}
    (cert : Presentation R S r s) (height : r ≤ 2*s) (mon : MonoPrice T) :
    Game true Q fee T K p M X (Closed R S) (EmptyR A) z q ↔
    Plan Q fee T K p M X z q :=
  normalForm mon (show Joint (Closed R S) from heightSuffices cert height)

open Classical in
noncomputable def priceAt (K : Region A) (warm cold : A → Nat) (a : A) :=
  if K a then warm a else cold a

def Hereditary (allowed : Region A → Prop) :=
  ∀ U V, Sub U V → allowed V → allowed U

/-- With no questions after retention the same scalar chooses BOTH sets.
    No additivity is needed. R and T may have independent shared resources. -/
theorem oneCut (w : Joint F) (nonempty : ∃ i, X i)
    (mon : MonoPrice T) {R : Region A → Nat} (rmon : MonoPrice R)
    {warm cold : A → Nat} (order : ∀ i, warm i ≤ cold i)
    {allowed : Region A → Prop} (down : Hereditary allowed) :
    (∃ K, allowed K ∧ Game true Q fee T K (priceAt K warm cold) M X F
      (EmptyR A) (z+R K) 0) ↔
    ∃ h, allowed (Expensive X cold h) ∧
      z+R (Expensive X cold h)+T (Expensive X warm h)+h ≤ M := by
  classical
  constructor
  · rintro ⟨K,valid,game⟩
    cases extract mon w game with
    | leaf h sub budget =>
      have keep : Sub (Expensive X cold h) K := by
        rintro i ⟨hi,hc⟩
        by_cases hk : K i
        · exact hk
        · exact sub i ⟨hi,by simpa [priceAt,hk] using hc⟩
      have early : Sub (Expensive X warm h) (Expensive X (priceAt K warm cold) h) := by
        rintro i ⟨hi,hw⟩
        refine ⟨hi,?_⟩
        unfold priceAt
        have := order i
        split <;> omega
      refine ⟨h,down _ _ keep valid,?_⟩
      obtain ⟨i,hi⟩ := nonempty
      have := budget i hi
      have hR := rmon _ _ keep
      have hT := mon _ _ early
      omega
  · rintro ⟨h,valid,ok⟩
    let K := Expensive X cold h
    have incl : Sub (Expensive X warm h) K :=
      fun i hi => ⟨hi.1,Nat.lt_of_lt_of_le hi.2 (order i)⟩
    have eq : Expensive X (priceAt K warm cold) h = Expensive X warm h := by
      funext i
      apply propext
      by_cases hi : K i
      · simp [Expensive,priceAt,hi]
      · have no : ¬ Expensive X warm h i := fun e => hi (incl i e)
        have no' : ¬ (X i ∧ h < cold i) := hi
        simp only [Expensive,priceAt,if_neg hi] at *
        simp [no,no']
    refine ⟨K,valid,realize (.leaf h ?_ ?_) F⟩
    · rw [eq]
      exact incl
    · rw [eq]
      exact fun _ _ => ok
end Paid
