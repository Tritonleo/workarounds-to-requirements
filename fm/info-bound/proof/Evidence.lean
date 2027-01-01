import Std

/- A world can contain arbitrary correlations. Actions return categorical observations.
   Lists charge per use, so repeated actions never give a discount. -/
namespace Evidence

structure Game (W Q T : Type) where
  answer : Q → W → Nat
  result : T → W → Nat
  goal : W → Bool
  fee : T → Nat

variable {W Q T I : Type}

def Agree (o : I → W → Nat) (is : List I) (w v : W) :=
  ∀ i, i ∈ is → o i w = o i v

theorem cons_agree {o : I → W → Nat} {is : List I} {i : I} {w v : W} :
    Agree o (i :: is) w v ↔ o i w = o i v ∧ Agree o is w v := by
  simp [Agree]

def price (g : Game W Q T) (ts : List T) := (ts.map g.fee).sum

def Cert (g : Game W Q T) (w : W) (a : List Q) (s : List T) :=
  ∀ v, Agree g.answer a w v → Agree g.result s w v → g.goal v = g.goal w

def Can (g : Game W Q T) (w : W) (q t : Nat) :=
  ∃ a s, Cert g w a s ∧ a.length ≤ q ∧ price g s ≤ t

inductive Plan (Q T : Type) where
  | done (label : Bool)
  | ask (i : Q) (k : Nat → Plan Q T)
  | test (i : T) (k : Nat → Plan Q T)

structure Log (Q T : Type) where
  a : List Q
  s : List T
  y : Bool

variable (g : Game W Q T)

def run (w : W) : Plan Q T → Log Q T
  | .done y => ⟨[], [], y⟩
  | .ask i k =>
    let z := run w (k (g.answer i w))
    ⟨i :: z.a, z.s, z.y⟩
  | .test i k =>
    let z := run w (k (g.result i w))
    ⟨z.a, i :: z.s, z.y⟩

def Sound (p : Plan Q T) := ∀ w, (run g w p).y = g.goal w

theorem samePath (p : Plan Q T) (w v : W)
    (a : Agree g.answer (run g w p).a w v)
    (s : Agree g.result (run g w p).s w v) :
    (run g v p).y = (run g w p).y := by
  induction p with
  | done => rfl
  | ask i k ih =>
    simp only [run, cons_agree] at a s ⊢
    rw [← a.1]
    exact ih _ a.2 s
  | test i k ih =>
    simp only [run, cons_agree] at a s ⊢
    rw [← s.1]
    exact ih _ a s.2

theorem necessity {p : Plan Q T} (hp : Sound g p) (w : W) :
    Cert g w (run g w p).a (run g w p).s := by
  intro v a s
  rw [← hp w, ← hp v]
  exact samePath g p w v a s

/-- Probe a proposed certificate first. Fall back to a correct tree on any mismatch. -/
theorem realize {fallback : Plan Q T} (ok : Sound g fallback)
    (w : W) (a : List Q) (s : List T) :
    ∃ p, run g w p = ⟨a, s, g.goal w⟩ ∧
      ∀ v, (Agree g.answer a w v → Agree g.result s w v → g.goal v = g.goal w) →
        (run g v p).y = g.goal v := by
  induction a with
  | nil =>
    induction s with
    | nil =>
      refine ⟨.done (g.goal w), rfl, ?_⟩
      intro v h
      exact (h (by simp [Agree]) (by simp [Agree])).symm
    | cons i s ih =>
      obtain ⟨p, e, good⟩ := ih
      refine ⟨.test i (fun j => if g.result i w = j then p else fallback), ?_, ?_⟩
      · simp [run, e]
      intro v h
      simp only [run]
      split
      · rename_i he
        exact good v (fun x y => h x (cons_agree.mpr ⟨he,y⟩))
      · exact ok v
  | cons i a ih =>
    obtain ⟨p, e, good⟩ := ih
    refine ⟨.ask i (fun j => if g.answer i w = j then p else fallback), ?_, ?_⟩
    · simp [run, e]
    intro v h
    simp only [run]
    split
    · rename_i he
      exact good v (fun x y => h (cons_agree.mpr ⟨he,x⟩) y)
    · exact ok v

theorem path_iff (solvable : ∃ p, Sound g p) (w : W) (q t : Nat) :
    Can g w q t ↔ ∃ p, Sound g p ∧ (run g w p).a.length ≤ q ∧
      price g (run g w p).s ≤ t := by
  constructor
  · rintro ⟨a,s,c,h,l⟩
    obtain ⟨_,ok⟩ := solvable
    obtain ⟨p,e,good⟩ := realize g ok w a s
    exact ⟨p, fun v => good v (c v), by rw [e]; exact h, by rw [e]; exact l⟩
  · rintro ⟨p,ok,h,l⟩
    exact ⟨_,_,necessity g ok w,h,l⟩

/-- Marginal problems release the complete transcript of the other kind for free. -/
def Qonly (w : W) (a : List Q) :=
  ∀ v, Agree g.answer a w v → (∀ i, g.result i w = g.result i v) → g.goal v = g.goal w

def Tonly (w : W) (s : List T) :=
  ∀ v, (∀ i, g.answer i w = g.answer i v) → Agree g.result s w v → g.goal v = g.goal w

def Mixed (w : W) (a : List Q) (s : List T) :=
  ∀ v, (∃ i, g.answer i w ≠ g.answer i v) → (∃ j, g.result j w ≠ g.result j v) →
    Agree g.answer a w v → Agree g.result s w v → g.goal v = g.goal w

theorem split_rivals (w : W) (a : List Q) (s : List T) :
    Cert g w a s ↔ Qonly g w a ∧ Tonly g w s ∧ Mixed g w a s := by
  constructor
  · intro c
    exact ⟨fun v x y => c v x (fun j _ => y j),
      fun v x y => c v (fun i _ => x i) y, fun v _ _ => c v⟩
  · rintro ⟨h,k,m⟩ v x y
    by_cases b : ∃ i, g.answer i w ≠ g.answer i v
    · by_cases d : ∃ i, g.result i w ≠ g.result i v
      · exact m v b d x y
      · exact h v x (fun i => Classical.byContradiction fun e => d ⟨i,e⟩)
    · exact k v (fun i => Classical.byContradiction fun e => b ⟨i,e⟩) y

theorem joint_iff (w : W) (q t : Nat) :
    Can g w q t ↔ ∃ a s, (Qonly g w a ∧ a.length ≤ q) ∧
      (Tonly g w s ∧ price g s ≤ t) ∧ Mixed g w a s := by
  constructor
  · rintro ⟨a,s,c,h,l⟩
    obtain ⟨x,y,z⟩ := (split_rivals g w a s).mp c
    exact ⟨a,s,⟨x,h⟩,⟨y,l⟩,z⟩
  · rintro ⟨a,s,⟨x,h⟩,⟨y,l⟩,z⟩
    exact ⟨a,s,(split_rivals g w a s).mpr ⟨x,y,z⟩,h,l⟩

end Evidence
