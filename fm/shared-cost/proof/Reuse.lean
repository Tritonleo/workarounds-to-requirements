import Evidence

namespace Reuse
open Evidence

variable {W Q T : Type}

-- Each resource has a set of users (tests) and a one-time cost.
abbrev Atom (T : Type) := (T → Prop) × Nat

def Touch (a : Atom T) (s : List T) : Prop := ∃ i, i ∈ s ∧ a.1 i

noncomputable def unitCost (a : Atom T) (s : List T) : Nat := by
  classical
  exact if Touch a s then a.2 else 0

noncomputable def pay (costs : List (Atom T)) (s : List T) : Nat :=
  (costs.map (fun a => unitCost a s)).sum

theorem diminishing (costs : List (Atom T)) (f small big : List T)
    (sub : ∀ i, i ∈ small → i ∈ big) :
    pay costs (f ++ big) + pay costs small ≤ pay costs (f ++ small) + pay costs big := by
  classical
  induction costs with
  | nil => simp [pay]
  | cons h t ih =>
    have mono : Touch h small → Touch h big := by
      rintro ⟨i,hi,u⟩
      exact ⟨i,sub i hi,u⟩
    have app : ∀ s, Touch h (f ++ s) ↔ Touch h f ∨ Touch h s := by
      intro s
      simp only [Touch,List.mem_append,or_and_right,exists_or]
    have per : unitCost h (f ++ big) + unitCost h small ≤
        unitCost h (f ++ small) + unitCost h big := by
      simp only [unitCost,app]
      by_cases a : Touch h small
      · simp [a,mono a]
      · by_cases b : Touch h big <;> by_cases c : Touch h f <;> simp [a,b,c]
    simp only [pay,List.map_cons,List.sum_cons] at ih ⊢
    omega

-- Re-reading a completed test is legal and consults its cached result.
def Legal (need : T → T → Prop) (past : List T) : List T → Prop
  | [] => True
  | i::s => (∀ j, need i j → j ∈ past) ∧ Legal need (i::past) s

theorem more (need : T → T → Prop) (s a b : List T)
    (sub : ∀ i, i ∈ a → i ∈ b) (ok : Legal need a s) : Legal need b s := by
  induction s generalizing a b with
  | nil => trivial
  | cons i s ih =>
    refine ⟨fun j h => sub j (ok.1 j h), ih (i::a) (i::b) ?_ ok.2⟩
    intro k hk
    simp only [List.mem_cons] at hk ⊢
    exact hk.imp_right (sub k)

theorem append (need : T → T → Prop) (f a s : List T)
    (left : Legal need a f) (right : Legal need [] s) : Legal need a (f ++ s) := by
  induction f generalizing a with
  | nil => exact more need s [] a (by simp) right
  | cons i f ih => exact ⟨left.1,ih (i::a) left.2⟩

def warm (p : Plan Q T) : List T → Plan Q T
  | [] => p
  | i::f => .test i (fun _ => warm p f)

variable (g : Game W Q T)
theorem trace (p : Plan Q T) (f : List T) (w : W) :
    run g w (warm p f) = ⟨(run g w p).a, f ++ (run g w p).s, (run g w p).y⟩ := by
  induction f with
  | nil => rfl
  | cons i f ih => simp [warm,run,ih]

def Meets (costs : List (Atom T)) (need : T → T → Prop) (cap base : W → Nat)
    (e : Nat) (p : Plan Q T) :=
  ∀ w, let z := run g w p
       z.y = g.goal w ∧ Legal need [] z.s ∧ z.a.length ≤ cap w ∧ pay costs z.s ≤ base w + e

/-- A witness inside each old trace suffices to control the cost of prefetch.
    Different states may have different witnesses, including the empty list. -/
theorem transfer (costs : List (Atom T)) (need : T → T → Prop) (cap base : W → Nat)
    (f : List T) (ok : Legal need [] f) (e d : Nat) (p : Plan Q T)
    (best : Meets g costs need cap base e p)
    (witness : ∀ w, ∃ u : List T, (∀ j, j ∈ u → j ∈ (run g w p).s) ∧
      pay costs (f ++ u) ≤ pay costs u + d) :
    Meets g costs need cap base (e+d) (warm p f) := by
  intro w
  simp only [trace]
  obtain ⟨label,valid,count,fee⟩ := best w
  refine ⟨label,append need f [] _ ok valid,count,?_⟩
  obtain ⟨u,sub,bound⟩ := witness w
  have inc := diminishing costs f u _ sub
  omega

theorem twice (costs : List (Atom T)) (need : T → T → Prop) (cap base : W → Nat)
    (f : List T) (ok : Legal need [] f) (e d : Nat) (p : Plan Q T)
    (best : Meets g costs need cap base e p)
    (witness : ∀ w, ∃ u : List T, (∀ j, j ∈ u → j ∈ (run g w p).s) ∧
      pay costs (f ++ u) ≤ pay costs u + d) (small : d ≤ e) :
    Meets g costs need cap base (2*e) (warm p f) := by
  intro w
  obtain ⟨a,b,c,h⟩ := transfer g costs need cap base f ok e d p best witness w
  exact ⟨a,b,c,Nat.le_trans h (Nat.add_le_add_left (by omega) _)⟩

end Reuse
