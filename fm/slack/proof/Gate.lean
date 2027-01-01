import Star
namespace Gate
open Evidence Reserve

structure Menu (P Q : Type) where
  ask : Q → P → Nat
  on : P → Bool
  fee : Nat

variable {P Q : Type} (c : Menu P Q)
abbrev W (P : Type) := P × Bool × Bool

def game : Game (W P) Q Bool where
  answer i w := c.ask i w.1
  result i w := (if i then w.2.2 else w.2.1).toNat
  goal w := w.2.1 && (!c.on w.1 || w.2.2)
  fee i := if i then c.fee else 1

def allow (q : P → Nat) (r : Nat) (w : W P) :=
  (if w.2.1 && !w.2.2 then q w.1 else 0) + r

def base (w : W P) :=
  if w.2.1 && c.on w.1 then c.fee + w.2.2.toNat else 1

inductive Talk (Q : Type)
  | stop (y : Bool)
  | ask (i : Q) (k : Nat → Talk Q)

def play (b : P) : Talk Q → Nat × Bool
  | .stop y => (0,y)
  | .ask i k =>
    let z := play b (k (c.ask i b))
    (z.1+1,z.2)

def Decide (bound : P → Nat) :=
  ∃ t, ∀ b, (play c b t).2 = c.on b ∧ (play c b t).1 ≤ bound b

def thenDo (k : Bool → Plan Q Bool) : Talk Q → Plan Q Bool
  | .stop y => k y
  | .ask i z => .ask i (fun a => thenDo k (z a))

theorem then_spec (w : W P) (k : Bool → Plan Q Bool) (t : Talk Q) :
    let a := run (game c) w (thenDo k t)
    let b := run (game c) w (k (play c w.1 t).2)
    a.y = b.y ∧ a.s = b.s ∧ a.a.length = (play c w.1 t).1 + b.a.length := by
  induction t with
  | stop => simp [play,thenDo]
  | ask i k ih =>
    have h := ih (c.ask i w.1)
    simp only [run,play,thenDo,game,List.length_cons] at h ⊢
    exact ⟨h.1,h.2.1,by omega⟩

def before (t : Talk Q) : Plan Q Bool :=
  .test false fun a => if a = 0 then .done false
    else thenDo (fun y => if y then .test true (fun b => .done (b==1)) else .done true) t

def after (t : Talk Q) : Plan Q Bool :=
  .test false fun a => if a = 0 then .done false
    else .test true (fun x => if x = 1 then .done true else thenDo (fun y => .done (!y)) t)

variable {q : P → Nat} {r e : Nat}

theorem one (ok : Decide c (fun _ => r)) :
    Feasible (game c) (allow q r) (base c) 1 := by
  obtain ⟨t,ht⟩ := ok
  refine ⟨before t,?_⟩
  rintro ⟨b,a,x⟩
  obtain ⟨on,h⟩ := ht b
  dsimp only at h
  have s := then_spec c (b,a,x)
    (fun y => if y then .test true (fun z => .done (z==1)) else .done true) t
  simp only [on] at s
  cases a <;> cases x <;> cases u : c.on b <;>
    simp [before,run,game,base,allow,u,price] at s ⊢ <;> simp [s.1,s.2.1,s.2.2] <;> omega

theorem fee (pos : 1 ≤ c.fee) (ok : Decide c (fun b => q b+r)) :
    Feasible (game c) (allow q r) (base c) c.fee := by
  obtain ⟨t,ht⟩ := ok
  refine ⟨after t,?_⟩
  rintro ⟨b,a,x⟩
  obtain ⟨on,h⟩ := ht b
  dsimp only at h
  have s := then_spec c (b,a,x) (fun y => .done (!y)) t
  simp only [on] at s
  cases a <;> cases x <;> cases u : c.on b <;>
    simp [after,run,game,base,allow,u,price] at s ⊢ <;> simp [s.1,s.2.1,s.2.2] <;> omega

/-- Simulate the two checks with fixed answers. The resulting talk can also
    classify the trace, not just return its verdict. -/
def simulate (x : Bool) (p : Plan Q Bool) (f : List Bool → Bool → Bool) : Talk Q :=
  match p with
  | .done y => .stop (f [] y)
  | .ask i k => .ask i (fun j => simulate x (k j) f)
  | .test i k => simulate x (k (if i then x.toNat else 1)) (fun s => f (i::s))

theorem simulation (b : P) (x : Bool) (p : Plan Q Bool) (f : List Bool → Bool → Bool) :
    let z := run (game c) (b,true,x) p
    play c b (simulate x p f) = (z.a.length,f z.s z.y) := by
  induction p generalizing f with
  | done => rfl
  | ask i k ih =>
    simp only [run,simulate,play,ih,game,List.length_cons]
  | test i k ih =>
    cases i
    · exact ih 1 (fun s => f (false :: s))
    · exact ih x.toNat (fun s => f (true :: s))

theorem must_decide (h : Feasible (game c) (allow q r) (base c) e) :
    Decide c (fun b => q b + r) := by
  obtain ⟨p,hp⟩ := h
  refine ⟨simulate false p (fun _ y => !y),?_⟩
  intro b
  rw [simulation]
  obtain ⟨a,l,_⟩ := hp (b,true,false)
  simp [game,allow] at a l ⊢
  exact ⟨a,l⟩

theorem both_cost (s : List Bool) (a : false ∈ s) (x : true ∈ s) :
    1 + c.fee ≤ price (game c) s := by
  have y := erase_price (game c) a
  have z := erase_price (game c)
    (show true ∈ s.erase false by simpa using x)
  rw [y,z]
  change 1 + c.fee ≤ 1 + (c.fee + _)
  omega

theorem must_pay (h : Feasible (game c) (allow q r) (base c) e) (lt : e < c.fee) :
    Decide c (fun _ => r) := by
  obtain ⟨p,hp⟩ := h
  refine ⟨simulate true p (fun s _ => decide (true ∈ s)),?_⟩
  intro b
  rw [simulation]
  let z := run (game c) (b,true,true) p
  obtain ⟨_,l,cost⟩ := hp (b,true,true)
  refine ⟨?_,by simpa [allow] using l⟩
  have cert : Cert (game c) (b,true,true) z.a z.s :=
    necessity (game c) (p:=p) (fun w => (hp w).1) _
  have core : false ∈ z.s := by
    apply Classical.byContradiction
    intro no
    have u := cert (b,false,true) (fun _ _ => rfl) (by
      rintro (_|_) hi
      · exact False.elim (no hi)
      · rfl)
    simp [game] at u
  change decide (true ∈ z.s) = c.on b
  cases on : c.on b with
  | false =>
    apply decide_eq_false
    intro yes
    have low := both_cost c z.s core yes
    change price (game c) z.s ≤ base c (b,true,true) + e at cost
    simp only [base,on,Bool.and_false,Bool.false_eq_true,if_false] at cost
    omega
  | true =>
    apply decide_eq_true
    apply Classical.byContradiction
    intro no
    have u := cert (b,true,false) (fun _ _ => rfl) (by
      rintro (_|_) hi
      · rfl
      · exact False.elim (no hi))
    simp [game,on] at u

theorem positive (pos : 1 ≤ c.fee) (active : ∃ b, c.on b = true)
    (h : Feasible (game c) (allow q r) (base c) e) : 1 ≤ e := by
  obtain ⟨b,on⟩ := active
  let miss := fun i : Bool => (b,i,!i)
  have st : Star (game c) (b,true,true) miss [false,true] := by
    constructor
    · intro i _; cases i <;> simp [miss,game,on]
    · intro i _ j; rfl
    · intro i _ j ne; cases i <;> cases j <;> first | rfl | contradiction
  have lim : ∀ i, i ∈ [false,true] → (game c).fee i ≤ c.fee := by
    intro i _; cases i <;> simp [game,pos]
  have wt : ∀ i, i ∈ [false,true] → base c (miss i) ≤ (game c).fee i := by
    intro i _; cases i <;> simp [game,base,miss,on]
  have z := unavoidable (game c) (by decide) (by decide) st lim wt h
  simp [price,game] at z
  omega

/-- The full question/price frontier. q can be any policy-specific allowance
    in the one test class that still depends on the policy. -/
theorem frontier (pos : 1 ≤ c.fee) (active : ∃ b, c.on b = true) :
    Feasible (game c) (allow q r) (base c) e ↔
      Decide c (fun b => q b + r) ∧ 1 ≤ e ∧ (c.fee ≤ e ∨ Decide c (fun _ => r)) := by
  constructor
  · intro h
    exact ⟨must_decide c h,positive c pos active h,
      if le : c.fee ≤ e then Or.inl le else Or.inr (must_pay c h (by omega))⟩
  · rintro ⟨h,le,cheap|small⟩
    · obtain ⟨p,hp⟩ := fee c pos h
      exact ⟨p,fun w => ⟨(hp w).1,(hp w).2.1,
        Nat.le_trans (hp w).2.2 (Nat.add_le_add_left cheap _)⟩⟩
    · obtain ⟨p,hp⟩ := one c (q:=q) small
      exact ⟨p,fun w => ⟨(hp w).1,(hp w).2.1,
        Nat.le_trans (hp w).2.2 (Nat.add_le_add_left le _)⟩⟩

end Gate
