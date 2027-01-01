import Blocks
namespace Multi.Uniform
open Family

variable {T P a M l u z q h d : Nat}

/-- Under constant prices, follow a larger child. Questions split the
    interval. A test can also remove a row, but at most one. -/
theorem count (g : Win true (flat T) (flat P) (flat a) M l u z q)
    (high : M < P) :
    ∃ i h : Nat, i ≤ q ∧ z+i*a+h*T ≤ M ∧ u ≤ l+2^i*(2^h-1) := by
  induction g with
  | @stop l u z q ok pay =>
    have empty : u ≤ l := by
      by_cases x : l < u
      · have := pay l (Nat.le_refl _) x; unfold flat at this; omega
      · omega
    exact ⟨0,0,by omega,by simpa using ok,by simpa using empty⟩
  | @test l u z q k lo hi _ _ L R =>
    have side : ∃ i h : Nat, i ≤ q ∧ z+T+i*a+h*T ≤ M ∧ u ≤ l+2*(2^i*(2^h-1))+1 := by
      by_cases big : u+l ≤ 2*k+1
      · obtain ⟨i,h,a1,a2,a3⟩ := L
        exact ⟨i,h,a1,a2,by omega⟩
      · obtain ⟨i,h,a1,a2,a3⟩ := R
        exact ⟨i,h,a1,a2,by omega⟩
    obtain ⟨i,h,a1,a2,a3⟩ := side
    refine ⟨i,h+1,a1,by rw [Nat.succ_mul]; omega,?_⟩
    have hi := Nat.two_pow_pos i
    have hh := Nat.two_pow_pos h
    rw [Nat.pow_succ,show 2^h*2-1 = (2^h-1)*2+1 by omega,Nat.mul_add,
      ← Nat.mul_assoc,Nat.mul_one]
    omega
  | @ask l u z q k lo hi _ _ L R =>
    by_cases big : u+l ≤ 2*k
    · obtain ⟨i,h,a1,a2,a3⟩ := L
      unfold flat at a2
      exact ⟨i+1,h,by omega,by rw [Nat.succ_mul]; omega,
        by rw [Nat.pow_succ,Nat.mul_comm (2^i) 2,Nat.mul_assoc]; omega⟩
    · obtain ⟨i,h,a1,a2,a3⟩ := R
      unfold flat at a2
      exact ⟨i+1,h,by omega,by rw [Nat.succ_mul]; omega,
        by rw [Nat.pow_succ,Nat.mul_comm (2^i) 2,Nat.mul_assoc]; omega⟩

theorem batch (room : z+h*T ≤ M) (len : u ≤ l+(2^h-1)) :
    Win false (flat T) (flat P) (flat a) M l u z q := by
  induction h generalizing l u z q with
  | zero =>
    simp at len room
    exact .stop room (fun i x y => by omega)
  | succ h ih =>
    rw [Nat.succ_mul] at room
    rw [Nat.pow_succ] at len
    have pos := Nat.two_pow_pos h
    by_cases small : u ≤ l+(2^h-1)
    · exact ih (by omega) small
    · apply Win.test (l+(2^h-1)) (by omega) (by omega)
      · exact ih (by unfold flat; omega) (by omega)
      · exact ih (by unfold flat; omega) (by omega)

theorem build (budget : d ≤ q) (room : z+d*a+h*T ≤ M)
    (len : u ≤ l+2^d*(2^h-1)) :
    Win false (flat T) (flat P) (flat a) M l u z q := by
  induction d generalizing l u z q with
  | zero =>
    simp at room len
    exact batch room len
  | succ d ih =>
    rw [Nat.succ_mul] at room
    rw [Nat.pow_succ,Nat.mul_comm (2^d) 2,Nat.mul_assoc] at len
    by_cases small : u ≤ l+2^d*(2^h-1)
    · exact ih (by omega) (by omega) small
    · cases q with
      | zero => omega
      | succ q =>
        apply Win.ask (l+2^d*(2^h-1)) (by omega) (by omega)
        · exact ih (by omega) (by unfold flat; omega) (by omega)
        · exact ih (by omega) (by unfold flat; omega) (by omega)

theorem formula :
    val true (flat T) (flat P) (flat a) l u q ≤ M ↔
    P ≤ M ∨ ∃ i h : Nat, i ≤ q ∧ i*a+h*T ≤ M ∧ u ≤ l+2^i*(2^h-1) := by
  constructor
  · intro affordable
    by_cases high : M < P
    · obtain ⟨i,h,x,y,w⟩ := count (spec.mpr affordable) high
      exact .inr ⟨i,h,x,by omega,w⟩
    · exact .inl (by omega)
  · rintro (ok|⟨i,h,x,y,w⟩)
    · exact spec.mp (.stop (by omega) (fun _ _ _ => by unfold flat; omega))
    · exact Nat.le_trans order (spec.mp (build x (by omega) w))

theorem equal :
    val false (flat T) (flat P) (flat a) l u q =
    val true (flat T) (flat P) (flat a) l u q := by
  apply Nat.le_antisymm _ order
  rcases (formula (T:=T) (P:=P) (a:=a) (l:=l) (u:=u) (q:=q)).mp (Nat.le_refl _) with
    ok|⟨i,h,x,y,w⟩
  · exact spec.mp (.stop (by omega) (fun _ _ _ => by simpa only [Nat.zero_add] using ok))
  · exact spec.mp (build x (by omega) w)
end Multi.Uniform
