import Shared
import Budget

namespace Reserve
open Evidence
variable {W Q T : Type} (g : Game W Q T)

/-- Delete observations already fixed by the prefix. Other actions, including
    questions, keep the order of the original strategy. -/
noncomputable def restrict (s : List T) (u : W) : Plan Q T → Plan Q T := by
  classical
  exact fun p => Plan.rec (motive := fun _ => Plan Q T)
    (fun y => .done y)
    (fun i _ k => .ask i k)
    (fun i _ k => if i ∈ s then k (g.result i u) else .test i k) p

def Good (a b : W → Nat) (p : Plan Q T) (w : W) :=
  (run g w p).y = g.goal w ∧ (run g w p).a.length ≤ a w ∧ price g (run g w p).s ≤ b w

def Tail (s : List T) (a b : W → Nat) (u : W) :=
  ∃ p, ∀ w, Agree g.result s u w →
    Good g a b p w ∧ ∀ i, i ∈ (run g w p).s → i ∉ s

theorem skip (s : List T) (u w : W) (h : Agree g.result s u w) (p : Plan Q T) :
    let z := run g w (restrict g s u p)
    let old := run g w p
    z.y = old.y ∧ z.a = old.a ∧ price g z.s ≤ price g old.s ∧ ∀ i, i ∈ z.s → i ∉ s := by
  classical
  induction p with
  | done => simp [restrict,run]
  | ask i k ih =>
    have e := ih (g.answer i w)
    simp only [restrict,run] at e ⊢
    exact ⟨e.1,congrArg (List.cons i) e.2.1,e.2.2⟩
  | test i k ih =>
    have e := ih (g.result i w)
    simp only [restrict,run,price] at e ⊢
    by_cases mem : i ∈ s
    · simp only [if_pos mem,h i mem,List.map_cons,List.sum_cons]
      exact ⟨e.1,e.2.1,Nat.le_trans e.2.2.1 (Nat.le_add_left _ _),e.2.2.2⟩
    · simp only [if_neg mem,run,List.map_cons,List.sum_cons]
      refine ⟨e.1,e.2.1,Nat.add_le_add_left e.2.2.1 _,?_⟩
      intro j hj
      rcases List.mem_cons.mp hj with rfl|rest
      · exact mem
      · exact e.2.2.2 j rest

theorem project (s : List T) (a b : W → Nat)
    (ok : ∃ p, Fits g p a b) : ∀ u, Tail g s a b u := by
  obtain ⟨p,hp⟩ := ok
  intro u
  refine ⟨restrict g s u p,?_⟩
  intro w hw
  obtain ⟨y,qs,fee,dis⟩ := skip g s u w hw p
  obtain ⟨label,q,t⟩ := hp w
  exact ⟨⟨y.trans label,qs.symm ▸ q,Nat.le_trans fee t⟩,dis⟩

theorem assemble (s : List T) (a b : W → Nat) (S : W → Prop)
    (pieces : ∀ u, S u → ∃ p, ∀ w, S w → Agree g.result s u w → Good g a b p w) :
    ∃ p, ∀ w, S w → Good g a (fun v => b v + price g s) p w := by
  induction s generalizing S with
  | nil =>
    by_cases e : ∃ u, S u
    · obtain ⟨u,hu⟩ := e
      obtain ⟨p,hp⟩ := pieces u hu
      exact ⟨p,fun w hw => hp w hw (by simp [Agree])⟩
    · exact ⟨.done false,fun w hw => False.elim (e ⟨w,hw⟩)⟩
  | cons i s ih =>
    have branch := fun z : Nat => ih (fun w => S w ∧ g.result i w = z) (by
      rintro u ⟨su,hu⟩
      obtain ⟨p,hp⟩ := pieces u su
      exact ⟨p,fun w hw same => hp w hw.1 (cons_agree.mpr ⟨hu.trans hw.2.symm,same⟩)⟩)
    refine ⟨.test i (fun z => Classical.choose (branch z)),?_⟩
    intro w hw
    have e := Classical.choose_spec (branch (g.result i w)) w ⟨hw,rfl⟩
    simp only [Good,run,price,List.map_cons,List.sum_cons] at e ⊢
    exact ⟨e.1,e.2.1,by have := e.2.2; omega⟩

def Feasible (a base : W → Nat) (e : Nat) :=
  ∃ p, Fits g p a (fun w => base w + e)

def Reduced (s : List T) (a base : W → Nat) (e : Nat) :=
  ∀ u, Tail g s a (fun w => base w + e) u

theorem lift_bound (s : List T) (a base : W → Nat) {d : Nat}
    (ok : Reduced g s a base d) : Feasible g a base (d + price g s) := by
  obtain ⟨p,hp⟩ := assemble g s a (fun w => base w + d) (fun _ => True) (by
    intro u _
    obtain ⟨p,hp⟩ := ok u
    exact ⟨p,fun w _ h => (hp w h).1⟩)
  refine ⟨p,?_⟩
  intro w
  have e := hp w trivial
  exact ⟨e.1,e.2.1,by simpa only [Nat.add_assoc] using e.2.2⟩

theorem sandwich (s : List T) (a base : W → Nat) {d opt : Nat}
    (localBest : First (Reduced g s a base) d)
    (globalBest : First (Feasible g a base) opt) :
    d ≤ opt ∧ opt ≤ d + price g s ∧ Feasible g a base (opt + price g s) := by
  have le := localBest.2 opt (project g s a _ globalBest.1)
  exact ⟨le,globalBest.2 _ (lift_bound g s a base localBest.1),
    lift_bound g s a base (project g s a _ globalBest.1)⟩

end Reserve
