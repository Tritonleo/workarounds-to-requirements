import Evidence

namespace Evidence
variable {W Q T : Type} (g : Game W Q T)

/-- A single tree must meet a potentially different pair of caps at every world. -/
def Fits (p : Plan Q T) (A B : W → Nat) :=
  ∀ w, (run g w p).y = g.goal w ∧ (run g w p).a.length ≤ A w ∧
    price g (run g w p).s ≤ B w

/-- Remaining information cell, questions already asked, test cost already paid. -/
inductive Win (A B : W → Nat) : (W → Prop) → Nat → Nat → Prop where
  | stop {S q t} (label : Bool) :
    (∀ w, S w → label = g.goal w ∧ q ≤ A w ∧ t ≤ B w) → Win A B S q t
  | ask {S q t} (i : Q) :
    (∀ z, Win A B (fun w => S w ∧ g.answer i w = z) (q+1) t) → Win A B S q t
  | test {S q t} (i : T) :
    (∀ z, Win A B (fun w => S w ∧ g.result i w = z) q (t+g.fee i)) → Win A B S q t

theorem win_iff (A B : W → Nat) (S : W → Prop) (q t : Nat) :
    Win g A B S q t ↔ ∃ p, ∀ w, S w → (run g w p).y = g.goal w ∧
      q + (run g w p).a.length ≤ A w ∧ t + price g (run g w p).s ≤ B w := by
  constructor
  · intro win
    induction win with
    | stop y h => exact ⟨.done y,fun w hw => h w hw⟩
    | ask i _ ih =>
      refine ⟨.ask i (fun z => Classical.choose (ih z)), ?_⟩
      intro w hw
      have h := Classical.choose_spec (ih (g.answer i w)) w ⟨hw,rfl⟩
      simp only [run,List.length_cons]
      exact ⟨h.1,by have := h.2.1; omega,h.2.2⟩
    | test i _ ih =>
      refine ⟨.test i (fun z => Classical.choose (ih z)), ?_⟩
      intro w hw
      have h := Classical.choose_spec (ih (g.result i w)) w ⟨hw,rfl⟩
      simp only [run,price,List.map_cons,List.sum_cons,← Nat.add_assoc]
      exact h
  · rintro ⟨p,h⟩
    induction p generalizing S q t with
    | done y => exact .stop y (fun w hw => h w hw)
    | ask i k ih =>
      apply Win.ask i
      intro z
      apply ih z
      rintro w ⟨hw,rfl⟩
      have e := h w hw
      simp only [run,List.length_cons] at e
      exact ⟨e.1,by have := e.2.1; omega,e.2.2⟩
    | test i k ih =>
      apply Win.test i
      intro z
      apply ih z
      rintro w ⟨hw,rfl⟩
      have e := h w hw
      simp only [run,price,List.map_cons,List.sum_cons,← Nat.add_assoc] at e
      exact e

theorem joint_tree (A B : W → Nat) :
    Win g A B (fun _ => True) 0 0 ↔ ∃ p, Fits g p A B := by
  simp [win_iff, Fits]

/-- Remove all tests by fixing their answers to those of u. -/
def freeze (u : W) : Plan Q T → Plan Q T
  | .done y => .done y
  | .ask i k => .ask i (fun z => freeze u (k z))
  | .test i k => freeze u (k (g.result i u))

theorem frozen (u w : W) (same : ∀ i, g.result i u = g.result i w) (p : Plan Q T) :
    run g w (freeze g u p) = ⟨(run g w p).a, [], (run g w p).y⟩ := by
  induction p with
  | done => rfl
  | ask i k ih => simp only [freeze,run,ih]
  | test i k ih => simp only [freeze,run,same i,ih]

def Local (A : W → Nat) (u : W) :=
  ∃ p, ∀ w, (∀ i, g.result i u = g.result i w) →
    (run g w p).y = g.goal w ∧ (run g w p).a.length ≤ A w ∧ (run g w p).s = []

theorem combine (A : W → Nat) (ts : List T) (S : W → Prop)
    (pieces : ∀ u, S u → ∃ p, ∀ w, S w → Agree g.result ts u w →
      (run g w p).y = g.goal w ∧ (run g w p).a.length ≤ A w ∧ (run g w p).s = []) :
    ∃ p, ∀ w, S w → (run g w p).y = g.goal w ∧ (run g w p).a.length ≤ A w ∧
      (run g w p).s = ts := by
  induction ts generalizing S with
  | nil =>
    by_cases h : ∃ u, S u
    · obtain ⟨u,su⟩ := h
      obtain ⟨p,good⟩ := pieces u su
      exact ⟨p,fun w hw => good w hw (by simp [Agree])⟩
    · exact ⟨.done false,fun w hw => False.elim (h ⟨w,hw⟩)⟩
  | cons i ts ih =>
    have branch := fun z : Nat => ih (fun w => S w ∧ g.result i w = z) (by
      rintro u ⟨su,hu⟩
      obtain ⟨p,good⟩ := pieces u su
      exact ⟨p,fun w hw same => good w hw.1 (cons_agree.mpr ⟨hu.trans hw.2.symm,same⟩)⟩)
    refine ⟨.test i (fun z => Classical.choose (branch z)), ?_⟩
    intro w sw
    have e := Classical.choose_spec (branch (g.result i w)) w ⟨sw,rfl⟩
    exact ⟨e.1,e.2.1,congrArg (List.cons i) e.2.2⟩

/-- A global question cap can be met iff it can be met separately in each
    full test class. The construction never needs more than the test catalogue. -/
theorem question_classes (A : W → Nat) (ts : List T) (full : ∀ i, i ∈ ts) :
    (∃ p, Sound g p ∧ ∀ w, (run g w p).a.length ≤ A w) ↔ ∀ u, Local g A u := by
  constructor
  · rintro ⟨p,ok,cap⟩ u
    refine ⟨freeze g u p,?_⟩
    intro w same
    rw [frozen g u w same]
    exact ⟨ok w,cap w,rfl⟩
  · intro h
    obtain ⟨p,good⟩ := combine g A ts (fun _ => True) (by
      intro u _
      obtain ⟨p,hp⟩ := h u
      exact ⟨p,fun w _ same => hp w (fun i => same i (full i))⟩)
    exact ⟨p,fun w => (good w trivial).1,fun w => (good w trivial).2.1⟩

end Evidence
