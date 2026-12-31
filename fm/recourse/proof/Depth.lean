import Std
/- Homogeneous leaf bill after paid normalisation. The split positions
   correspond to arbitrary threshold cuts within the current interval.
   The two child trees are not required to have equal depth. -/
namespace Paid
inductive Cuts (g : Nat → Nat) (a M : Nat) : Nat → Nat → Nat → Prop where
 | halt {n z q} : z+g n ≤ M → Cuts g a M n z q
 | split {n z q} (k : Nat) : 0 < k → k < n →
    Cuts g a M k (z+a) q → Cuts g a M (n-k) (z+a) q → Cuts g a M n z (q+1)

variable {g : Nat → Nat} {a M n z q : Nat}

theorem bigBranch (plan : Cuts g a M n z q) :
    ∃ d s : Nat, d ≤ q ∧ n ≤ 2^d*s ∧ z+d*a+g s ≤ M := by
  induction plan with
  | @halt n z q ok => exact ⟨0,n,Nat.zero_le _,by simp,by simpa⟩
  | @split n z q k _ _ _ _ l r =>
    by_cases larger : n ≤ 2*k
    · obtain ⟨d,s,hq,len,ok⟩ := l
      refine ⟨d+1,s,by omega,?_,?_⟩
      · rw [Nat.pow_succ,Nat.mul_comm (2^d) 2,Nat.mul_assoc]
        omega
      · rw [Nat.add_mul,Nat.one_mul]; omega
    · obtain ⟨d,s,hq,len,ok⟩ := r
      refine ⟨d+1,s,by omega,?_,?_⟩
      · rw [Nat.pow_succ,Nat.mul_comm (2^d) 2,Nat.mul_assoc]
        omega
      · rw [Nat.add_mul,Nat.one_mul]; omega

theorem buildCuts (mono : ∀ i j, i ≤ j → g i ≤ g j) (d s : Nat)
    (limit : d ≤ q) (len : n ≤ 2^d*s) (ok : z+d*a+g s ≤ M) : Cuts g a M n z q := by
  induction d generalizing n z q with
  | zero =>
    simp at len ok
    have := mono n s len
    exact .halt (by omega)
  | succ d ih =>
    cases q with
    | zero => omega
    | succ q =>
      rw [Nat.pow_succ,Nat.mul_comm (2^d) 2,Nat.mul_assoc] at len
      rw [Nat.add_mul,Nat.one_mul] at ok
      by_cases fits : n ≤ 2^d*s
      · exact ih (by omega) fits (by omega)
      · apply Cuts.split (2^d*s) (by omega) (by omega)
        · apply ih (by omega) (by omega) (by omega)
        · apply ih (by omega) (by omega) (by omega)

theorem depthCriterion (mono : ∀ i j, i ≤ j → g i ≤ g j) :
    Cuts g a M n z q ↔ ∃ d s : Nat, d ≤ q ∧ n ≤ 2^d*s ∧ z+d*a+g s ≤ M := by
  refine ⟨bigBranch,?_⟩
  rintro ⟨d,s,h,l,p⟩
  exact buildCuts mono d s h l p

theorem flatDepth (t fee warm : Nat) :
    Cuts (fun s => min warm (fee+s*t)) a M n z q ↔
    ∃ d s : Nat, d ≤ q ∧ n ≤ 2^d*s ∧ z+d*a+min warm (fee+s*t) ≤ M := by
  apply depthCriterion
  intro i j le
  have := Nat.mul_le_mul_right t le
  omega
end Paid
