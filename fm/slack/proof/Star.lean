import Prefix

namespace Reserve
open Evidence
variable {W Q T : Type} (g : Game W Q T)

/-- Each indicated test is the only action separating a passing input from
    its corresponding failing input. -/
structure Star (u : W) (v : T → W) (s : List T) : Prop where
  diff : ∀ i, i ∈ s → g.goal u ≠ g.goal (v i)
  q : ∀ i, i ∈ s → ∀ j, g.answer j u = g.answer j (v i)
  t : ∀ i, i ∈ s → ∀ j, j ≠ i → g.result j u = g.result j (v i)

theorem erase_price [DecidableEq T] {i : T} {s : List T} (hi : i ∈ s) :
    price g s = g.fee i + price g (s.erase i) := by
  induction s with
  | nil => contradiction
  | cons j s ih =>
    by_cases h : j = i
    · subst j
      simp [price]
    · rw [List.erase_cons_tail (by simpa using h)]
      have eq := ih ((List.mem_cons.mp hi).resolve_left (Ne.symm h))
      simp only [price,List.map_cons,List.sum_cons] at eq ⊢
      omega

/-- Follow the central path until the last separating test. A one-change
    alternative also pays for all earlier tests. Repetitions are allowed. -/
theorem star_lower {u : W} {v : T → W} {M E : Nat} (p : Plan Q T)
    (s : List T) (seen : Nat) (nonempty : s ≠ []) (nd : s.Nodup) (star : Star g u v s)
    (top : ∀ i, i ∈ s → g.fee i ≤ M)
    (separates : ∀ i, i ∈ s → (run g u p).y ≠ (run g (v i) p).y)
    (bound : ∀ i, i ∈ s → seen + price g (run g (v i) p).s ≤ g.fee i + E) :
    seen + price g s ≤ M + E := by
  classical
  induction p generalizing s seen with
  | done y =>
    cases s with
    | nil => contradiction
    | cons i s => exact False.elim (separates i (by simp) rfl)
  | ask j k ih =>
    apply ih (g.answer j u) s seen nonempty nd star top
    · intro i hi
      simpa only [run,← star.q i hi j] using separates i hi
    · intro i hi
      simpa only [run,← star.q i hi j] using bound i hi
  | test j k ih =>
    by_cases hj : j ∈ s
    · have e := erase_price g hj
      by_cases empty : s.erase j = []
      · have last := bound j hj
        have cap := top j hj
        rw [empty] at e
        simp only [run,price,List.map_cons,List.sum_cons,List.map_nil,List.sum_nil] at e last ⊢
        omega
      have sub : ∀ i, i ∈ s.erase j → i ∈ s := fun _ h => List.erase_subset j s h
      have ne : ∀ i, i ∈ s.erase j → j ≠ i := by
        intro i hi eq
        subst i
        exact nd.not_mem_erase hi
      rw [e,← Nat.add_assoc]
      refine ih (g.result j u) (s.erase j) (seen+g.fee j) empty (nd.erase j)
        ⟨fun i h => star.diff i (sub i h),fun i h => star.q i (sub i h),
          fun i h => star.t i (sub i h)⟩ (fun i h => top i (sub i h)) ?_ ?_
      · intro i hi
        simpa only [run,← star.t i (sub i hi) j (ne i hi)] using separates i (sub i hi)
      · intro i hi
        simpa only [run,price,List.map_cons,List.sum_cons,Nat.add_assoc,
          ← star.t i (sub i hi) j (ne i hi)] using bound i (sub i hi)
    · have ne : ∀ i, i ∈ s → j ≠ i := fun _ hi eq => hj (eq.symm ▸ hi)
      apply ih (g.result j u) s seen nonempty nd star top
      · intro i hi
        simpa only [run,← star.t i hi j (ne i hi)] using separates i hi
      · intro i hi
        have b := bound i hi
        simp only [run,price,List.map_cons,List.sum_cons,← star.t i hi j (ne i hi)] at b
        unfold price
        omega

theorem unavoidable {u : W} {v : T → W} {s : List T} {a base : W → Nat} {M E : Nat}
    (nonempty : s ≠ []) (nd : s.Nodup) (star : Star g u v s)
    (top : ∀ i, i ∈ s → g.fee i ≤ M)
    (witness : ∀ i, i ∈ s → base (v i) ≤ g.fee i)
    (feas : Feasible g a base E) : price g s ≤ M + E := by
  obtain ⟨p,hp⟩ := feas
  have sep : ∀ i, i ∈ s → (run g u p).y ≠ (run g (v i) p).y := by
    intro i hi
    rw [(hp u).1,(hp (v i)).1]
    exact star.diff i hi
  have e := star_lower g (M:=M) (E:=E) p s 0 nonempty nd star top sep (by
    intro i hi
    rw [Nat.zero_add]
    exact Nat.le_trans (hp (v i)).2.2 (Nat.add_le_add_right (witness i hi) E))
  simpa using e

theorem twice {u : W} {v : T → W} {s cheap : List T} {a base : W → Nat} {M d opt : Nat}
    (nonempty : s ≠ []) (nd : s.Nodup) (star : Star g u v s)
    (top : ∀ i, i ∈ s → g.fee i ≤ M)
    (witness : ∀ i, i ∈ s → base (v i) ≤ g.fee i)
    (cap : price g cheap + M ≤ price g s)
    (localBest : First (Reduced g cheap a base) d)
    (globalBest : First (Feasible g a base) opt) :
    d + price g cheap ≤ 2 * opt ∧ Feasible g a base (d + price g cheap) := by
  have l := unavoidable g nonempty nd star top witness globalBest.1
  have h := (sandwich g cheap a base localBest globalBest).1
  exact ⟨by omega, lift_bound g cheap a base localBest.1⟩

end Reserve
