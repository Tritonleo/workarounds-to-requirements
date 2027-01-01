import Shapes
import Budget

namespace Evidence.Shapes

variable {k : Nat} {h : Nat → Nat}

theorem local_need (d : Decr k h) {b c : Nat → Bool}
    (eq : ∀ j, j ≤ k → b j = c j) {i : Nat} (n : Need k h b i) :
    Need k h c i ∧ i ≤ h 0 := by
  rcases n with ⟨hi,off⟩ | hi | ⟨j,hj,off,hi⟩
  · exact ⟨Or.inl ⟨hi,(eq 0 (by omega)).symm.trans off⟩,by omega⟩
  · have := under d k (by omega)
    exact ⟨Or.inr (Or.inl hi),by omega⟩
  · have := under d j (by omega)
    exact ⟨Or.inr (Or.inr ⟨j,hj,(eq _ hj).symm.trans off,hi⟩),by omega⟩

theorem local_pass (d : Decr k h) {b c : Nat → Bool} {u v : Nat → Nat}
    (eq : ∀ j, j ≤ k → b j = c j) (et : ∀ i, i ≤ h 0 → u i = v i)
    (p : Pass (rules k h) b u) : Pass (rules k h) c v := by
  intro i need
  obtain ⟨n,hi⟩ := local_need d (b:=c) (c:=b) (fun j hj => (eq j hj).symm) need
  rw [← et i hi]
  exact p i n

theorem solvable (d : Decr k h) : ∃ p, Sound (rulesGame (rules k h)) p := by
  have sep : ∀ w v : State (Nat → Bool) Nat,
      True → True → Agree (rulesGame (rules k h)).answer (List.range (k+1)) w v →
      Agree (rulesGame (rules k h)).result (List.range (h 0+1)) w v →
      (rulesGame (rules k h)).goal v = (rulesGame (rules k h)).goal w := by
    rintro ⟨b,u⟩ ⟨c,v⟩ _ _ a t
    have eq : ∀ j, j ≤ k → b j = c j := by
      intro j hj
      have z : ans j b = ans j c := a j (List.mem_range.mpr (by omega))
      unfold ans at z
      cases hb : b j <;> cases hc : c j <;> simp_all
    have et : ∀ i, i ≤ h 0 → u i = v i := fun i hi => t i (List.mem_range.mpr (by omega))
    apply Bool.eq_iff_iff.mpr
    rw [accepts,accepts]
    exact ⟨local_pass d (fun j hj => (eq j hj).symm) (fun i hi => (et i hi).symm),
      local_pass d eq et⟩
  obtain ⟨p,hp⟩ := read_all _ _ _ _ sep
  exact ⟨p,fun w => hp w trivial⟩

theorem floors (d : Decr k h) :
    Floors (rulesGame (rules k h)) (yes,x h) 1 (h k) := by
  constructor
  · refine ⟨⟨h 0, (frontier d (Nat.zero_le k) _).mpr (Nat.le_refl _)⟩,?_⟩
    rintro q ⟨t,c⟩
    cases q with
    | zero => exact False.elim (at_least_one d t c)
    | succ => omega
  · refine ⟨⟨k+1,(frontier d (Nat.le_refl k) _).mpr (Nat.le_refl _)⟩,?_⟩
    rintro t ⟨q,a,s,c,_,le⟩
    have pl := (union_iff _ (base d) a s).mp c
    rw [cost] at le
    apply Nat.le_trans _ le
    apply many
    intro i hi
    exact (pl yes (fun _ _ => rfl)).2 i ⟨0,fun good => good (Or.inr (Or.inl hi)) rfl⟩

theorem tree_frontier (d : Decr k h) {j : Nat} (hj : j ≤ k) (t : Nat) :
    (∃ p, Sound (rulesGame (rules k h)) p ∧
      (run (rulesGame (rules k h)) (yes,x h) p).a.length ≤ j+1 ∧
      (run (rulesGame (rules k h)) (yes,x h) p).s.length ≤ t) ↔ h j ≤ t := by
  have e := path_iff _ (solvable d) (yes,x h) (j+1) t
  simp only [cost] at e
  exact e.symm.trans (frontier d hj t)

/-- Even with both marginal floors one, the exact extra test count is arbitrary. -/
theorem arbitrary_gap (n : Nat) :
    ∃ (g : Game (State (Nat → Bool) Nat) Nat Nat) (w : State (Nat → Bool) Nat),
      (∃ p, Sound g p) ∧ Floors g w 1 1 ∧ (∀ t, Can g w 1 t ↔ n+1 ≤ t) := by
  let u := fun j : Nat => if j = 0 then n+1 else 1
  have d : Decr 1 u := by
    intro i j l _
    unfold u
    split <;> split <;> omega
  exact ⟨_,_,solvable d,floors d,frontier d (Nat.zero_le 1)⟩

end Evidence.Shapes
