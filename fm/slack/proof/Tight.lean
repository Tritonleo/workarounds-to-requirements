import Star
namespace Reserve.Tight
open Evidence
abbrev Pair := Bool × Bool
abbrev W := Pair × Pair

/-- A is required if both users insist. B is required if either insists. -/
def g : Game W Bool Bool :=
  ⟨fun i w => (if i then w.2.2 else w.2.1).toNat,
   fun i w => (if i then w.1.2 else w.1.1).toNat,
   fun w => (!(w.2.1 && w.2.2) || w.1.1) && (!(w.2.1 || w.2.2) || w.1.2),
   fun _ => 1⟩

def good : Plan Bool Bool :=
  .test true (fun b => .ask false (fun x =>
    if b = 0 then (if x = 0 then .ask true (fun y => .done (y == 0)) else .done false)
    else if x = 0 then .done true else .test false (fun a =>
      if a = 0 then .ask true (fun y => .done (y == 0)) else .done true)))

def late : Plan Bool Bool :=
  .test false (fun a => .test true (fun b =>
    if a = 1 ∧ b = 1 then .done true
    else .ask false (fun x => .ask true (fun y =>
      .done (g.goal ((a==1,b==1),(x==1,y==1)))))))

theorem facts (w : W) :
    (run g w good).y = g.goal w ∧ (run g w late).y = g.goal w ∧
    (run g w good).a.length ≤ 2 ∧ (run g w late).a.length ≤ 2 ∧
    price g (run g w good).s ≤ 2 ∧ price g (run g w late).s ≤ 2 ∧
    (w.1 = (true,true) → (run g w good).a.length ≤ 1 ∧ (run g w late).a.length ≤ 1) ∧
    (w.2 = (false,false) → price g (run g w good).s ≤ 1) := by
  rcases w with ⟨⟨a,b⟩,x,y⟩
  cases a <;> cases b <;> cases x <;> cases y <;> decide

theorem zero_q {w : W} {t : Nat} (c : Can g w 0 t) : w.1 = (true,true) := by
  obtain ⟨a,s,h,le,_⟩ := c
  have e : a=[] := by cases a <;> simp_all
  subst a
  have hi := h (w.1,true,true) (by simp [Agree]) (fun _ _ => rfl)
  have lo := h (w.1,false,false) (by simp [Agree]) (fun _ _ => rfl)
  have e := hi.trans lo.symm
  rcases w with ⟨⟨x,y⟩,b⟩
  cases x <;> cases y <;> first | rfl | contradiction

theorem zero_t {w : W} {q : Nat} (c : Can g w q 0) : w.2 = (false,false) := by
  obtain ⟨a,s,h,_,le⟩ := c
  have e : s=[] := by cases s <;> simp_all [price,g]
  subst s
  have hi := h ((true,true),w.2) (fun _ _ => rfl) (by simp [Agree])
  have lo := h ((false,false),w.2) (fun _ _ => rfl) (by simp [Agree])
  have e := hi.trans lo.symm
  rcases w with ⟨b,x,y⟩
  cases x <;> cases y <;> first | rfl | contradiction

variable {Q T : W → Nat}

theorem attainable (floors : ∀ w, Floors g w (Q w) (T w)) :
    Fits g good (fun w => Q w + 1) (fun w => T w + 1) ∧
    Fits g late (fun w => Q w + 1) (fun w => T w + 2) := by
  suffices h : ∀ w, Good g (fun u => Q u+1) (fun u => T u+1) good w ∧
        Good g (fun u => Q u+1) (fun u => T u+2) late w from ⟨fun w => (h w).1,fun w => (h w).2⟩
  intro w
  have q0 : Q w = 0 → w.1 = (true,true) := by
    intro h
    obtain ⟨t,c⟩ := (floors w).1.1
    rw [h] at c
    exact zero_q c
  have t0 : T w = 0 → w.2 = (false,false) := by
    intro h
    obtain ⟨q,c⟩ := (floors w).2.1
    rw [h] at c
    exact zero_t c
  obtain ⟨a,b,c,d,e,f,x,y⟩ := facts w
  have hq : Q w = 0 → _ := fun he => x (q0 he)
  have ht : T w = 0 → _ := fun he => y (t0 he)
  simp only [Good]
  exact ⟨⟨a,by omega,by omega⟩,⟨b,by omega,by omega⟩⟩

def center : W := ((true,true),true,true)
def miss (i : Bool) : W := ((i,!i),true,true)

theorem optimum (floors : ∀ w, Floors g w (Q w) (T w)) :
    First (Feasible g (fun w => Q w+1) T) 1 := by
  refine ⟨⟨good,(attainable floors).1⟩,?_⟩
  intro n hn
  have stars : Star g center miss [false,true] := by
    constructor
    · intro i _;cases i <;> decide
    · intro i _ j;cases i <;> cases j <;> rfl
    · intro i _ j ne; cases i <;> cases j <;> first | rfl | contradiction
  have one : ∀ i, i ∈ [false,true] → T (miss i) ≤ g.fee i := by
    intro i _
    apply (floors (miss i)).2.2
    refine ⟨2,[false,true],[i],?_,by decide,by change 1 ≤ 1; decide⟩
    rintro ⟨⟨a,b⟩,x,y⟩ ha hs
    cases i <;> cases a <;> cases b <;> cases x <;> cases y <;> simp [Agree,miss,g] at ha hs ⊢
  have e := unavoidable g (M:=1) (by decide) (by decide) stars (fun _ _ => Nat.le_refl _) one hn
  change 2 ≤ 1+n at e
  omega

def free : W := ((true,true),false,false)

theorem prefix_cost (floors : ∀ w, Floors g w (Q w) (T w)) :
    First (fun n => ∃ k, Fits g (.test false k) (fun w => Q w+1) (fun w => T w+n)) 2 := by
  refine ⟨⟨_,(attainable floors).2⟩,?_⟩
  rintro n ⟨k,hp⟩
  have q0 : Q free ≤ 0 := by
    apply (floors free).1.2
    refine ⟨2,[],[false,true],?_,by decide,by decide⟩
    rintro ⟨⟨a,b⟩,x,y⟩ _ hs
    cases a <;> cases b <;> cases x <;> cases y <;> simp [Agree,free,g] at hs ⊢
  have t0 : T free ≤ 0 := by
    apply (floors free).2.2
    refine ⟨2,[false,true],[],?_,by decide,by decide⟩
    rintro ⟨⟨a,b⟩,x,y⟩ ha _
    cases a <;> cases b <;> cases x <;> cases y <;> simp [Agree,free,g] at ha ⊢
  have cert := necessity g (p:=.test false k) (fun w => (hp w).1) free
  obtain ⟨_,q,t⟩ := hp free
  simp only [run,price,List.map_cons,List.sum_cons] at cert q t
  change 1 + _ ≤ T free + n at t
  cases hs : (run g free (k (g.result false free))).s with
  | cons j s =>
    rw [hs,List.map_cons,List.sum_cons] at t
    change 1+(1+_) ≤ T free+n at t
    omega
  | nil =>
    rw [hs] at cert
    cases ha : (run g free (k (g.result false free))).a with
    | nil =>
      rw [ha] at cert
      have e := cert ((true,false),true,true) (by simp [Agree]) (by simp [Agree,g,free])
      contradiction
    | cons i a =>
      rw [ha,List.length_cons] at q
      have nil : a=[] := by cases a <;> first | rfl | simp only [List.length_cons] at q; omega
      rw [ha,nil] at cert
      have e := cert ((true,false),i,!i) (by cases i <;> simp [Agree,g,free]) (by simp [Agree,g,free])
      cases i <;> contradiction

end Reserve.Tight
