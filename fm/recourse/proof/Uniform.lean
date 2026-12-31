import Threshold
namespace Paid
open Field
variable {A B : Type}

def Each (F : World A B → Prop) :=
  ∀ i, ∃ D E b, F D ∧ F E ∧ (E i b ↔ ¬D i b) ∧
    ∀ x y, (x ≠ i ∨ y ≠ b) → (E x y ↔ D x y)

theorem fromJoint {F : World A B → Prop} (w : Joint F) : Each F := by
  obtain ⟨D,h,sw⟩ := w
  intro i
  obtain ⟨b,E,e,diff,rest⟩ := sw i
  exact ⟨D,E,b,h,e,diff,rest⟩

variable {F : World A B → Prop} {p : A → Nat} {M z q : Nat}
    {X K P : Region A} {Q : (A → Bool) → Prop} {fee : (A → Bool) → Nat}
    {T : Region A → Nat}

/-- Separate witnesses suffice to force retention, before the first test. -/
theorem unkept (tree : Game true Q fee T K p M X F P z q)
    (i : A) (want : X i) (absent : ¬ K i)
    {D E : World A B} {b : B} (d : F D) (e : F E) (diff : E i b ↔ ¬ D i b)
    (rest : ∀ x y, (x ≠ i ∨ y ≠ b) → (E x y ↔ D x y)) :
    z+p i ≤ M := by
  induction tree with
  | finish h =>
    have := mustBuy (h i want b) d e diff rest
    omega
  | test Y sub _ ih =>
    have same : Agree Y E D := fun x hx y =>
      rest x y (.inl (fun eq => absent (eq ▸ sub x hx)))
    exact ih D d want ⟨d,fun _ _ _ => Iff.rfl⟩ ⟨e,same⟩
  | ask f _ _ ih =>
    have := ih (f i) ⟨want,rfl⟩ d e
    omega

def All (A : Type) : Region A := fun _ => True

/-- All rows possible, uniform warm and cold prices. The hard subgame
    still permits arbitrary interleaving, but no purchases after reveal. -/
theorem threeWays (w : Each F) (live : ∃ D, F D)
    (free : T (EmptyR A) = 0) {R : Region A → Nat}
    (rfree : R (EmptyR A) = 0) {allow : Region A → Prop}
    (noneOK : allow (EmptyR A)) (warm cold : Nat) :
    (∃ K, allow K ∧ Game true Q fee T K
        (priceAt K (fun _ => warm) (fun _ => cold)) M (All A) F
        (EmptyR A) (z+R K) q) ↔
    z+cold ≤ M ∨ (allow (All A) ∧
       (z+R (All A)+warm ≤ M ∨
        Game false Q fee T (All A) (fun _ => warm) M (All A) F
          (EmptyR A) (z+R (All A)) q)) := by
  classical
  have full : priceAt (All A) (fun _ => warm) (fun _ => cold) = fun _ => warm := by
    funext i
    simp [priceAt,All]
  constructor
  · rintro ⟨K,valid,run⟩
    by_cases cheap : z+cold ≤ M
    · exact .inl cheap
    have every (i : A) : K i := by
      apply Classical.byContradiction
      intro miss
      obtain ⟨D,E,b,d,e,diff,same⟩ := w i
      have h := unkept run i trivial miss d e diff same
      simp [priceAt,miss] at h
      omega
    have eq : K = All A := funext fun i => propext ⟨fun _ => trivial,fun _ => every i⟩
    subst K
    rw [full] at run
    exact .inr ⟨valid,(clip live free warm).mp run⟩
  · rintro (cheap | ⟨ok,can⟩)
    · refine ⟨EmptyR A,noneOK,.finish ?_⟩
      intro i _ b
      apply direct
      simpa [priceAt,rfree,free,EmptyR] using cheap
    · refine ⟨All A,ok,?_⟩
      rw [full]
      exact (clip live free warm).mpr can

/-- Strict improvement over BOTH deferral options, when all rows fit. -/
theorem critical (r h warm cold : Nat) :
    r+h < min cold (r+warm) ↔ r+h < cold ∧ h < warm := by omega

/-- The possible gain over an ask-first hard optimum F is clipped twice. -/
theorem strictAfterFees (r a f warm cold : Nat) (ord : a ≤ f) :
    min cold (r+min warm a) < min cold (r+min warm f) ↔
    a < f ∧ a < warm ∧ r+a < cold := by omega
end Paid
