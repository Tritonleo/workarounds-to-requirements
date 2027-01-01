import Budget
import Shared

/- Four possible policies after all checks are fixed at Babel #1173's 1100.
   Both optional checks fail. A positive requirement for either forces rejection. -/
namespace Evidence.Obstruction

abbrev Pair := Bool × Bool

def g : Game Pair Bool Unit :=
  ⟨fun i b => (if i then b.2 else b.1).toNat,fun _ _ => 0,
    fun b => !(b.1 || b.2),fun _ => 1⟩

def floorQ (w : Pair) := if g.goal w then 2 else 1

theorem enough (w : Pair) : Can g w (floorQ w) 0 := by
  rcases w with ⟨a,b⟩
  cases a <;> cases b
  · refine ⟨[false,true],[],?_,by decide,by decide⟩
    rintro ⟨x,y⟩ h _
    cases x <;> cases y <;> simp_all [Agree,g]
  · refine ⟨[true],[],?_,by decide,by decide⟩
    rintro ⟨x,y⟩ h _
    cases x <;> cases y <;> simp_all [Agree,g]
  · refine ⟨[false],[],?_,by decide,by decide⟩
    rintro ⟨x,y⟩ h _
    cases x <;> cases y <;> simp_all [Agree,g]
  · refine ⟨[false],[],?_,by decide,by decide⟩
    rintro ⟨x,y⟩ h _
    cases x <;> cases y <;> simp_all [Agree,g]

theorem need (w : Pair) (q t : Nat) (h : Can g w q t) : floorQ w ≤ q := by
  obtain ⟨a,s,c,l,_⟩ := h
  cases a with
  | nil =>
    rcases w with ⟨x,y⟩
    cases x <;> cases y
    · have e := c (true,false) (by simp [Agree]) (fun _ _ => rfl)
      contradiction
    all_goals
      have e := c (false,false) (by simp [Agree]) (fun _ _ => rfl)
      contradiction
  | cons z a =>
    simp only [List.length_cons] at l
    by_cases pass : g.goal w = true
    · have e : w = (false,false) := by
        rcases w with ⟨x,y⟩
        cases x <;> cases y <;> simp_all [g]
      subst w
      cases a with
      | nil =>
        have e := c (z,!z) (by cases z <;> simp [Agree,g]) (fun _ _ => rfl)
        cases z <;> contradiction
      | cons =>
        simp only [List.length_cons] at l
        simp [floorQ,pass]
        omega
    · simp [floorQ,pass]
      omega

theorem pointwise (w : Pair) : Floors g w (floorQ w) 0 ∧ Can g w (floorQ w) 0 :=
  ⟨⟨⟨⟨0,enough w⟩,fun q h => by obtain ⟨t,c⟩ := h; exact need w q t c⟩,
    ⟨⟨_,enough w⟩,fun _ _ => Nat.zero_le _⟩⟩,enough w⟩

theorem impossible (p : Plan Bool Unit) (ok : Sound g p)
    (cap : ∀ w, (run g w p).a.length ≤ floorQ w) : False := by
  induction p with
  | done y =>
    have x := (ok (false,false)).symm.trans (ok (true,false))
    contradiction
  | test i k ih =>
    exact ih 0 ok cap
  | ask i k ih =>
    let w : Pair := (i,!i)
    have bound := cap w
    have one : floorQ w = 1 := by cases i <;> rfl
    rw [one] at bound
    simp only [run,List.length_cons] at bound
    have nil : (run g w (k (g.answer i w))).a = [] := by
      have len : (run g w (k (g.answer i w))).a.length = 0 := by omega
      simpa using len
    have cert := necessity g ok w
    have agree : Agree g.answer (run g w (.ask i k)).a w (false,false) := by
      simp only [run,nil]
      cases i <;> simp [Agree,w,g]
    have e := cert (false,false) agree (fun _ _ => rfl)
    cases i <;> contradiction

end Evidence.Obstruction
