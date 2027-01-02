import Reuse

namespace Reuse
open Evidence
variable {W Q T : Type} (g : Game W Q T)

/-- Along some single-change input, a separating tree must execute every
    member of the tier. No independence assumption outside these witnesses. -/
theorem cover (u : W) (alt : T → W) (p : Plan Q T) (s : T → Prop)
    (nonempty : ∃ i, s i)
    (q : ∀ i, s i → ∀ j, g.answer j (alt i) = g.answer j u)
    (t : ∀ i, s i → ∀ j, i ≠ j → g.result j (alt i) = g.result j u)
    (diff : ∀ i, s i → (run g (alt i) p).y ≠ (run g u p).y) :
    ∃ i, s i ∧ ∀ j, s j → j ∈ (run g (alt i) p).s := by
  classical
  induction p generalizing s with
  | done y =>
    obtain ⟨i,hi⟩ := nonempty
    exact False.elim (diff i hi rfl)
  | ask j k ih =>
    obtain ⟨i,m,c⟩ := ih (g.answer j u) s nonempty q t
      (fun i h => by simpa only [run,q i h j] using diff i h)
    exact ⟨i,m,fun l h => by simpa only [run,q i m j] using c l h⟩
  | test j k ih =>
    by_cases more : ∃ i, s i ∧ i ≠ j
    · obtain ⟨i,⟨m,ne⟩,c⟩ := ih (g.result j u) (fun i => s i ∧ i ≠ j) more
        (fun i h => q i h.1) (fun i h => t i h.1)
        (fun i h => by simpa only [run,t i h.1 j h.2] using diff i h.1)
      refine ⟨i,m,?_⟩
      intro l h
      simp only [run,List.mem_cons,t i m j ne]
      by_cases h' : l=j
      · exact Or.inl h'
      · exact Or.inr (c l ⟨h,h'⟩)
    · obtain ⟨i,m⟩ := nonempty
      refine ⟨i,m,?_⟩
      intro l h
      have eq : l=j := Classical.byContradiction (fun n => more ⟨l,h,n⟩)
      simp [run,eq]

theorem monotone (costs : List (Atom T)) (s t : List T)
    (sub : ∀ i, i ∈ s → i ∈ t) : pay costs s ≤ pay costs t := by
  classical
  induction costs with
  | nil => simp [pay]
  | cons a c ih =>
    have one : unitCost a s ≤ unitCost a t := by
      by_cases h : Touch a s
      · have k : Touch a t := by
          obtain ⟨i,m,b⟩ := h
          exact ⟨i,sub i m,b⟩
        simp [unitCost,h,k]
      · simp [unitCost,h]
    simp only [pay,List.map_cons,List.sum_cons] at ih ⊢
    omega

theorem tier_lower (costs : List (Atom T)) (need : T → T → Prop) (cap base : W → Nat)
    (p : Plan Q T) (e z : Nat) (hp : Meets g costs need cap base e p)
    (s : List T) (nonempty : ∃ i, i ∈ s) (u : W) (alt : T → W)
    (q : ∀ i, i ∈ s → ∀ j, g.answer j (alt i) = g.answer j u)
    (t : ∀ i, i ∈ s → ∀ j, i ≠ j → g.result j (alt i) = g.result j u)
    (flip : ∀ i, i ∈ s → g.goal (alt i) ≠ g.goal u)
    (low : ∀ i, i ∈ s → base (alt i) ≤ z) :
    pay costs s ≤ z+e := by
  have diff : ∀ i, i ∈ s → (run g (alt i) p).y ≠ (run g u p).y := by
    intro i h
    rw [(hp (alt i)).1,(hp u).1]
    exact flip i h
  obtain ⟨i,m,c⟩ := cover g u alt p (fun i => i ∈ s) nonempty q t diff
  exact Nat.le_trans (monotone costs s _ c)
    (Nat.le_trans (hp (alt i)).2.2.2 (Nat.add_le_add_right (low i m) _))

end Reuse
