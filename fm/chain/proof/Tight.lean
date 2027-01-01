import Bounds
namespace Chain.Example
open Chain
/- For n >= 7, c is the last index and 3 is the cheap test.
   Extend only the cheap-to-defer portion of the right arm. -/
def early (m T i : Nat) := if i=3 then m else T
def late (T c i : Nat) := if i=0 ∨ i=3 ∨ i=c then 4*T else T
def flat (T : Nat) := fun (_ : Nat) => T
def zero := flat 0
variable {l u d i j m T a c : Nat} {p : Nat → Nat}

theorem limits (h : m ≤ T) (k : Nat) : m ≤ early m T k ∧ early m T k ≤ T := by
  unfold early; split <;> omega

/-- Charging T for the exceptional row incurs the difference at most once. -/
theorem inflate (h : m ≤ T) (g : Dry (early m T) p l u d) :
    Dry (flat T) p l u (d + if l ≤ 3 ∧ 3 < u then T-m else 0) := by
  induction g with
  | stop ok => exact .stop (fun i x y => by have := ok i x y; omega)
  | @read l u d k x y can _ _ left right =>
    unfold early at can
    apply Dry.read k x y
    · unfold flat; repeat' first | split | split at can <;> omega
    · apply left.more
      unfold flat early; repeat' first | split | split at can <;> omega
    · apply right.more
      unfold flat early; repeat' first | split | split at can <;> omega

theorem raiseCost (h : m ≤ T) (g : Dry (early m T) p l u d) :
    Dry (flat T) p l u (d+(T-m)) := (inflate h g).more (by split <;> omega)

theorem one (g : Dry (flat T) (late T c) l u d) (len : l < u) : T ≤ d := by
  cases g with
  | stop pay =>
    have := pay l (by omega) len
    unfold late at this; split at this <;> omega
  | read _ _ _ can _ _ => exact can

theorem two (g : Dry (flat T) (late T c) l u d) (len : l+2 ≤ u)
    (ix : l ≤ i) (iy : i < u) (top : late T c i = 4*T) : 2*T ≤ d := by
  cases g with
  | stop pay => have := pay i ix iy; omega
  | read k _ _ _ left right =>
    by_cases h : l < k
    · have r := one left h; unfold flat at r; omega
    · have r := one right (by omega); unfold flat at r; omega

theorem span (g : Dry (flat T) (late T c) l u d)
    (ix : l ≤ i) (ij : i+3 ≤ j) (jy : j < u)
    (fst : late T c i = 4*T) (snd : late T c j = 4*T) : 3*T ≤ d := by
  cases g with
  | stop pay => have := pay i ix (by omega); omega
  | read k _ _ _ left right =>
    by_cases h : i+2 ≤ k
    · have r := two left (by omega) ix (by omega) fst
      unfold flat at r; omega
    · have r := two right (by omega) (by omega) jy snd
      unfold flat at r; omega

theorem firstLower (len : 6 ≤ c) (h : m ≤ T) :
    m+2*T ≤ first (early m T) (late T c) zero a 0 (c+1) := by
  have g : Win false (early m T) (late T c) zero a
      (first (early m T) (late T c) zero a 0 (c+1)) 0 (c+1) 0 true := optimal
  have l : late T c 0 = 4*T := by simp [late]
  have r : late T c 3 = 4*T := by simp [late]
  have f : late T c c = 4*T := by simp [late]
  rcases firstCases g with no|⟨k,v,lo,hi,fee,left,right⟩
  · have := span (raiseCost h no) (by omega) (by omega) (by omega) l r
    omega
  · by_cases cut : 3 < k
    · have := span (raiseCost h left) (by omega) (by omega) cut l r
      omega
    · have := span (raiseCost h right) (by omega) (by omega) (by omega) r f
      omega

theorem firstExact (len : 6 ≤ c) (h : m ≤ T) :
    first (early m T) (late T c) zero a 0 (c+1) = m+2*T := by
  apply Nat.le_antisymm _ (firstLower len h)
  apply spec.mp
  apply Win.read 3 (by decide) (by omega)
  · apply Win.read 0 (by decide) (by decide)
    · exact .stop (by simp [early]; omega) (fun i x y => by omega)
    · refine .stop (by simp [early]; omega) ?_
      intro i lo hi
      simp [early,late,show i ≠ 0 by omega,show i ≠ 3 by omega,show i ≠ c by omega]
      omega
  · apply Win.read c (by omega) (by omega)
    · refine .stop (by simp [early,show c ≠ 3 by omega]; omega) ?_
      intro i lo hi
      simp [early,late,show i ≠ 0 by omega,show i ≠ 3 by omega,
        show i ≠ c by omega,show c ≠ 3 by omega]
      omega
    · exact .stop (by simp [early,show c ≠ 3 by omega]; omega) (fun i x y => by omega)

theorem isolate (len : 6 ≤ c) :
    mix (early m T) (late T c) zero a 0 (c+1) ≤ m+T+a := by
  apply spec.mp
  apply Win.read 3 (by decide) (by omega)
  · apply Win.ask 1 (by decide) (by decide)
    · apply Win.read 0 (by decide) (by decide)
      · exact .stop (by simp [early,zero,flat]; omega) (fun i x y => by omega)
      · exact .stop (by simp [early,zero,flat]; omega) (fun i x y => by omega)
    · refine .stop (by simp [early,zero,flat]) ?_
      intro i lo hi
      simp [early,late,zero,flat,show i ≠ 0 by omega,show i ≠ 3 by omega,show i ≠ c by omega]
      omega
  · apply Win.ask c (by omega) (by omega)
    · refine .stop (by simp [early,zero,flat]) ?_
      intro i lo hi
      simp [early,late,zero,flat,show i ≠ 0 by omega,show i ≠ 3 by omega,show i ≠ c by omega]
      omega
    · apply Win.read c (by omega) (by omega)
      · exact .stop (by simp [early,zero,flat,show c ≠ 3 by omega]; omega)
          (fun i x y => by omega)
      · exact .stop (by simp [early,zero,flat,show c ≠ 3 by omega]; omega)
          (fun i x y => by omega)

theorem mixExact (len : 6 ≤ c) (h : m ≤ T) :
    mix (early m T) (late T c) zero a 0 (c+1) = m+T+min a T := by
  have f := firstExact (a:=a) len h
  have i := isolate (m:=m) (T:=T) (a:=a) len
  have o := order (l:=0) (u:=c+1) (t:=early m T) (p:=late T c) (b:=zero) (a:=a)
  have e := earlyBound (l:=0) (u:=c+1) (t:=early m T) (p:=late T c) (b:=zero) (a:=a)
    (fun j _ _ => (limits h j).2)
  unfold gap at e
  omega

theorem tight (len : 6 ≤ c) (h : m ≤ T) :
    gap (early m T) (late T c) zero a 0 (c+1) = T-a := by
  unfold gap
  rw [firstExact len h,mixExact len h]
  omega

theorem tightRatio (len : 6 ≤ c) (h : m ≤ T) (cheap : a ≤ T) :
    (m+T+a) * first (early m T) (late T c) zero a 0 (c+1) =
    (m+2*T) * mix (early m T) (late T c) zero a 0 (c+1) := by
  rw [firstExact len h,mixExact len h,Nat.min_eq_left cheap,Nat.mul_comm]

end Chain.Example
