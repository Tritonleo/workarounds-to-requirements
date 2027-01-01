import Join
import Bounds
import Raw
namespace Multi
variable {t p b : Nat → Nat} {M l u z q H e a : Nat}

/-- Reproduce every test. Spend at most H extra at each eliminated
    question, less the price saved on that question. -/
theorem erase (g : Win true t p b M l u z q)
    (room : M ≤ z+H) (fees : ∀ k, l < k → k < u → H ≤ b k + e) :
    Cap t p H l u (M-z + q*e) := by
  induction g with
  | stop _ pay => exact .stop (fun i x y => by have := pay i x y; omega)
  | test k lo hi left _ L R =>
    have := paid left
    specialize L (by omega) (fun i x y => fees i x (by omega))
    specialize R (by omega) (fun i x y => fees i (by omega) y)
    simp only [leftQ, if_true] at L R
    exact .test k lo hi (by omega) (by omega) (L.more (by omega)) (R.more (by omega))
  | @ask l u z q k lo hi left _ L R =>
    have := paid left
    have := fees k lo hi
    specialize L (by omega) (fun i x y => fees i x (by omega))
    specialize R (by omega) (fun i x y => fees i (by omega) y)
    rw [Nat.succ_mul]
    exact (join L R (by omega) (by omega)).more (by omega)

theorem factor :
    val false t p b l u q ≤ (q+1)*val true t p b l u q := by
  let A := val true t p b l u q
  have g : Win true t p b A l u 0 q := optimal
  have h := erase (H:=A) (e:=A) g (by omega) (fun _ _ _ => by omega)
  apply spec.mp
  rw [Nat.succ_mul]
  exact dry (h.forget.more (by unfold A at *; omega)) _

theorem rawFactor {n : Nat} (g : root true t p b M n 0 q) :
    root false t p b ((q+1)*M) n 0 q := by
  apply reduce.mpr
  apply spec.mpr
  exact Nat.le_trans factor (Nat.mul_le_mul_left _ (spec.mp (reduce.mp g)))

/-- Each query can alternatively be replaced by a neighboring test,
    even when the two subpolicies themselves use further questions. -/
theorem adjacent (g : Win true t p b M l u z q)
    (localFee : ∀ k, l < k → k < u → min (t (k-1)) (t k) ≤ b k+e) :
    Chain.Dry t p l u (M-z + q*e) := by
  induction g with
  | stop _ pay => exact .stop (fun i x y => by have := pay i x y; omega)
  | test k lo hi left _ L R =>
    have := paid left
    specialize L (fun i x y => localFee i x (by omega))
    specialize R (fun i x y => localFee i (by omega) y)
    simp only [leftQ,if_true] at L R
    exact .read k lo hi (by omega) (L.more (by omega)) (R.more (by omega))
  | @ask l u z q k lo hi left _ L R =>
    have := paid left
    have := localFee k lo hi
    specialize L (fun i x y => localFee i x (by omega))
    specialize R (fun i x y => localFee i (by omega) y)
    rw [Nat.succ_mul]
    by_cases le : t k ≤ b k + e
    · exact .read k (by omega) hi (by omega) (L.more (by omega))
        ((R.crop (by omega) (by omega)).more (by omega))
    · exact .read (k-1) (by omega) (by omega) (by omega)
        ((L.crop (by omega) (by omega)).more (by omega))
        ((R.crop (by omega) (by omega)).more (by omega))

theorem localBound (localFee : ∀ k, l < k → k < u → min (t (k-1)) (t k) ≤ b k+e) :
    val false t p b l u q ≤ val true t p b l u q + q*e := by
  apply spec.mp
  exact dry (adjacent optimal localFee) _

theorem dominated (cost : ∀ k, l < k → k < u → min (t (k-1)) (t k) ≤ b k) :
    val false t p b l u q = val true t p b l u q := by
  apply Nat.le_antisymm _ order
  simpa using (localBound (p:=p) (q:=q) (e:=0) cost)
end Multi
