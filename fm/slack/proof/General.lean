import Shared
import Budget

namespace Reserve
open Evidence
variable {W Q T : Type} (g : Game W Q T)

/-- Query a fixed list within an observation class, output a label if it is
    determined, and never buy a test. -/
theorem route (a : List Q) (S : W → Prop)
    (ok : ∀ u v, S u → S v → Agree g.answer a u v → g.goal u = g.goal v) :
    ∃ p, ∀ w, S w → (run g w p).y = g.goal w ∧
      (run g w p).a.length = a.length ∧ (run g w p).s = [] := by
  induction a generalizing S with
  | nil =>
    by_cases nonempty : ∃ u, S u
    · obtain ⟨u,hu⟩ := nonempty
      exact ⟨.done (g.goal u),fun w hw => ⟨ok u w hu hw (by simp [Agree]),rfl,rfl⟩⟩
    · exact ⟨.done false,fun w hw => False.elim (nonempty ⟨w,hw⟩)⟩
  | cons i a ih =>
    have piece := fun z : Nat => ih (fun w => S w ∧ g.answer i w = z) (by
      intro u v hu hv same
      exact ok u v hu.1 hv.1 (cons_agree.mpr ⟨hu.2.trans hv.2.symm,same⟩))
    refine ⟨.ask i (fun z => Classical.choose (piece z)),?_⟩
    intro w hw
    have good := Classical.choose_spec (piece (g.answer i w)) w ⟨hw,rfl⟩
    exact ⟨good.1,congrArg Nat.succ good.2.1,good.2.2⟩

def Cell (u v : W) := ∀ i, g.result i u = g.result i v

/-- The list of relevant questions may vary with the completed tests. -/
theorem width_bound (ts : List T) (complete : ∀ i, i ∈ ts) (m : Nat)
    (width : ∀ u, ∃ a : List Q, a.length ≤ m ∧
      ∀ v w, Cell g u v → Cell g u w → Agree g.answer a v w → g.goal v = g.goal w)
    (floorT floorQ : W → Nat) (floors : ∀ w, Floors g w (floorQ w) (floorT w)) :
    ∃ p, Sound g p ∧ ∀ w, (run g w p).a.length ≤ floorQ w + (m-1) := by
  apply (question_classes g (fun w => floorQ w + (m-1)) ts complete).mpr
  intro u
  by_cases same : ∀ w, Cell g u w → g.goal u = g.goal w
  · exact ⟨.done (g.goal u),fun w hw => ⟨same w hw,Nat.zero_le _,rfl⟩⟩
  obtain ⟨a,lim,decides⟩ := width u
  obtain ⟨p,hp⟩ := route g a (Cell g u) decides
  refine ⟨p,?_⟩
  intro w hw
  obtain ⟨label,len,none⟩ := hp w hw
  refine ⟨label,?_,none⟩
  have pos : 0 < floorQ w := by
    apply Nat.pos_of_ne_zero
    intro z
    obtain ⟨_,b,s,cert,hb,_⟩ := (floors w).1.1
    rw [z] at hb
    have nil : b=[] := by cases b <;> simp_all
    subst b
    have common : ∀ v, Cell g u v → g.goal v = g.goal w := by
      intro v hv
      exact cert v (by simp [Agree]) (fun i _ => (hw i).symm.trans (hv i))
    exact same (fun v hv => (common u (fun _ => rfl)).trans (common v hv).symm)
  change (run g w p).a.length ≤ floorQ w + (m-1)
  omega

end Reserve
