import Evidence

namespace Evidence
variable {W Q T : Type} (g : Game W Q T)

def First (p : Nat → Prop) (x : Nat) := p x ∧ ∀ n, p n → x ≤ n

private theorem least {p : Nat → Prop} (e : ∃ n, p n) : ∃ x, First p x := by
  obtain ⟨n,h⟩ := e
  induction n using Nat.strongRecOn with
  | ind n ih =>
    by_cases prev : ∃ m, m < n ∧ p m
    · obtain ⟨m,sm,hm⟩ := prev
      exact ih m sm hm
    · exact ⟨n,h,fun m hm => Nat.le_of_not_gt fun lt => prev ⟨m,lt,hm⟩⟩

def Floors (w : W) (q t : Nat) :=
  First (fun n => ∃ u, Can g w n u) q ∧ First (fun n => ∃ u, Can g w u n) t

theorem exists_floors (solvable : ∃ p, Sound g p) (w : W) :
    ∃ q t, Floors g w q t := by
  obtain ⟨p,ok⟩ := solvable
  have e : Can g w (run g w p).a.length (price g (run g w p).s) :=
    ⟨_,_,necessity g ok w, Nat.le_refl _, Nat.le_refl _⟩
  obtain ⟨q,qm⟩ := least (p := fun n => ∃ u, Can g w n u) ⟨_,_,e⟩
  obtain ⟨t,tm⟩ := least (p := fun n => ∃ u, Can g w u n) ⟨_,_,e⟩
  exact ⟨q,t,qm,tm⟩

/-- Exact least extra test price at the question floor. -/
theorem penalty {w : W} {q t : Nat} (floors : Floors g w q t) :
    ∃ d, (∀ k, Can g w q (t+k) ↔ d ≤ k) ∧
      (d = 0 ↔ ∃ a s, Qonly g w a ∧ a.length ≤ q ∧ Tonly g w s ∧
        price g s ≤ t ∧ Mixed g w a s) := by
  obtain ⟨v,hv,small⟩ := least (p := Can g w q) floors.1.1
  have low := floors.2.2 v ⟨q,hv⟩
  have formula : ∀ k, Can g w q (t+k) ↔ v-t ≤ k := by
    intro k
    constructor
    · intro h
      have := small _ h
      omega
    · intro h
      obtain ⟨a,s,c,qa,fs⟩ := hv
      exact ⟨a,s,c,qa,by omega⟩
  refine ⟨v-t,formula,?_⟩
  have hz := formula 0
  rw [Nat.add_zero, joint_iff, Nat.le_zero] at hz
  simpa only [and_assoc] using hz.symm

/-- The best permissible test price cannot increase with a larger question limit. -/
theorem antitone {w : W} {a b x y : Nat} (h : a ≤ b)
    (l : First (Can g w a) x) (r : First (Can g w b) y) : y ≤ x := by
  obtain ⟨i,s,c,hi,hs⟩ := l.1
  exact r.2 x ⟨i,s,c,Nat.le_trans hi h,hs⟩

/-- Reading a finite separating catalogue is a fallback tree. -/
theorem read_all (a : List Q) (s : List T) (S : W → Prop)
    (sep : ∀ w v, S w → S v → Agree g.answer a w v → Agree g.result s w v →
      g.goal v = g.goal w) :
    ∃ p, ∀ w, S w → (run g w p).y = g.goal w := by
  induction a generalizing S with
  | nil =>
    induction s generalizing S with
    | nil =>
      by_cases h : ∃ w, S w
      · obtain ⟨w,hw⟩ := h
        exact ⟨.done (g.goal w),fun v hv =>
          (sep w v hw hv (by simp [Agree]) (by simp [Agree])).symm⟩
      · exact ⟨.done false,fun v hv => False.elim (h ⟨v,hv⟩)⟩
    | cons i s ih =>
      have next := fun z : Nat => ih (fun w => S w ∧ g.result i w = z) (by
        intro w v hw hv x y
        exact sep w v hw.1 hv.1 x (cons_agree.mpr ⟨hw.2.trans hv.2.symm,y⟩))
      exact ⟨.test i (fun z => Classical.choose (next z)),fun w hw =>
        Classical.choose_spec (next (g.result i w)) w ⟨hw,rfl⟩⟩
  | cons i a ih =>
    have next := fun z : Nat => ih (fun w => S w ∧ g.answer i w = z) (by
      intro w v hw hv x y
      exact sep w v hw.1 hv.1 (cons_agree.mpr ⟨hw.2.trans hv.2.symm,x⟩) y)
    exact ⟨.ask i (fun z => Classical.choose (next z)),fun w hw =>
      Classical.choose_spec (next (g.answer i w)) w ⟨hw,rfl⟩⟩

end Evidence

namespace Evidence
variable {W Q T : Type} (g : Game W Q T)

theorem q_projection (w : W) (q : Nat) (tests : List T) (full : ∀ i, i ∈ tests) :
    (∃ t, Can g w q t) ↔ ∃ a, Qonly g w a ∧ a.length ≤ q := by
  constructor
  · rintro ⟨_,a,s,c,l,_⟩
    exact ⟨a,((split_rivals g w a s).mp c).1,l⟩
  · rintro ⟨a,h,l⟩
    exact ⟨_,a,tests,fun v u e => h v u (fun i => e i (full i)),l,Nat.le_refl _⟩

theorem t_projection (w : W) (t : Nat) (asks : List Q) (full : ∀ i, i ∈ asks) :
    (∃ q, Can g w q t) ↔ ∃ s, Tonly g w s ∧ price g s ≤ t := by
  constructor
  · rintro ⟨_,a,s,c,_,l⟩
    exact ⟨s,((split_rivals g w a s).mp c).2.1,l⟩
  · rintro ⟨s,h,l⟩
    exact ⟨_,asks,s,fun v u e => h v (fun i => u i (full i)) e,Nat.le_refl _,l⟩

/-- An execution's excess splits exactly at the best price for its actual question count. -/
theorem account {w : W} {q t j : Nat} {p : Plan Q T} (ok : Sound g p)
    (base : Floors g w q t)
    (curve : First (Can g w (run g w p).a.length) j) :
    t ≤ j ∧ j ≤ price g (run g w p).s ∧
    price g (run g w p).s - t = (j-t) + (price g (run g w p).s-j) := by
  have lower := base.2.2 _ ⟨_,curve.1⟩
  have upper := curve.2 _ ⟨_,_,necessity g ok w,Nat.le_refl _,Nat.le_refl _⟩
  omega

end Evidence
