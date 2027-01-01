import Gate
namespace Gate
open Evidence Reserve
variable {P Q : Type} (c : Menu P Q)

def scope (b : P) (a : List Q) :=
  ∀ d, Agree c.ask a b d → c.on d = c.on b

theorem q_form (b : P) (g x : Bool) (a : List Q) :
    Qonly (game c) (b,g,x) a ↔ (g = true → x = false → scope c b a) := by
  constructor
  · rintro h rfl rfl d agree
    have z := h (d,true,false) agree (fun _ => rfl)
    simpa [game] using z
  · rintro h ⟨d,u,v⟩ agree same
    have r := same false
    have s := same true
    change Bool.toNat g = Bool.toNat u at r
    change Bool.toNat x = Bool.toNat v at s
    have gu : g = u := by cases g <;> cases u <;> first | rfl | contradiction
    have xv : x = v := by cases x <;> cases v <;> first | rfl | contradiction
    subst u v
    cases g <;> cases x <;> simp [game]
    exact h rfl rfl d agree

theorem q_first (b : P) (g x : Bool) (j : Nat)
    (minq : First (fun n => ∃ a, scope c b a ∧ a.length ≤ n) j) :
    First (fun n => ∃ u, Can (game c) (b,g,x) n u) (if g && !x then j else 0) := by
  simp only [q_projection (game c) (b,g,x) _ [false,true] (by intro i; cases i <;> simp),
    q_form]
  cases g <;> cases x <;> simp
  all_goals first | exact minq | exact ⟨⟨[],Nat.le_refl _⟩,fun _ _ => Nat.zero_le _⟩

def witness (b : P) (g x : Bool) : List Bool :=
  if g && c.on b then (if x then [false,true] else [true]) else [false]

theorem t_upper (b : P) (g x : Bool) (qs : List Q)
    (sep : ∀ b d, Agree c.ask qs b d → c.on d = c.on b) :
    ∃ q, Can (game c) (b,g,x) q (base c (b,g,x)) := by
  refine ⟨_,qs,witness c b g x,?_,Nat.le_refl _,?_⟩
  · rintro ⟨d,u,v⟩ same tests
    have eq := sep b d same
    cases on : c.on b <;> cases g <;> cases x <;> cases u <;> cases v <;>
      simp [Agree,game,witness,eq,on] at tests ⊢
  · cases on : c.on b <;> cases g <;> cases x <;> simp [game,base,price,witness,on,Nat.add_comm]

theorem t_lower (pos : 1 ≤ c.fee) (b : P) (g x : Bool) (s : List Bool)
    (h : Tonly (game c) (b,g,x) s) : base c (b,g,x) ≤ price (game c) s := by
  have ne : s ≠ [] := by
    intro nil
    subst s
    have e := h (b,true,true) (fun _ => rfl) (by simp [Agree])
    have z := h (b,false,true) (fun _ => rfl) (by simp [Agree])
    have bad := e.trans z.symm
    simp [game] at bad
  by_cases act : g && c.on b
  · obtain ⟨rfl,on⟩ := Bool.and_eq_true _ _ |>.mp act
    have hx : true ∈ s := by
      apply Classical.byContradiction
      intro no
      have z := h (b,true,!x) (fun _ => rfl) (by
        rintro (_|_) hi
        · rfl
        · exact False.elim (no hi))
      cases x <;> simp [game,on] at z
    cases x with
    | false =>
      have z := erase_price (game c) hx
      simp [game,base,on] at z ⊢
      omega
    | true =>
      have core : false ∈ s := by
        apply Classical.byContradiction
        intro no
        have z := h (b,false,true) (fun _ => rfl) (by
          rintro (_|_) hi
          · exact False.elim (no hi)
          · rfl)
        simp [game,on] at z
      have z := both_cost c s core hx
      simp [base,on]
      omega
  · simp only [base,act,if_false]
    cases s with
    | nil => contradiction
    | cons i s => cases i <;> simp [price,game] <;> omega

theorem floors (pos : 1 ≤ c.fee) (qs : List Q)
    (sep : ∀ b d, Agree c.ask qs b d → c.on d = c.on b)
    (q : P → Nat) (minq : ∀ b, First (fun n => ∃ a, scope c b a ∧ a.length ≤ n) (q b))
    (w : W P) : Floors (game c) w (allow q 0 w) (base c w) := by
  rcases w with ⟨b,g,x⟩
  refine ⟨q_first c b g x (q b) (minq b),t_upper c b g x qs sep,?_⟩
  rintro _ ⟨_,a,s,h,_,le⟩
  exact Nat.le_trans (t_lower c pos b g x s ((split_rivals (game c) _ a s).mp h).2.1) le

end Gate
