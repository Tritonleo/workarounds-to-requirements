import Many
namespace Multi
/- A dry (no-question) tree whose individual tests cost at most H.
   d bounds the total cost, and may exceed H. -/
inductive Cap (t p : Nat → Nat) (H : Nat) : Nat → Nat → Nat → Prop where
 | stop {l u d} : (∀ i, l ≤ i → i < u → p i ≤ d) → Cap t p H l u d
 | test {l u d} (k : Nat) : l ≤ k → k < u → t k ≤ H → t k ≤ d →
    Cap t p H l k (d-t k) → Cap t p H (k+1) u (d-t k) → Cap t p H l u d

variable {t p : Nat → Nat} {H l u d r s k e : Nat}

theorem Cap.forget (g : Cap t p H l u d) : Chain.Dry t p l u d := by
  induction g with
  | stop h => exact .stop h
  | test i x y _ z _ _ L R => exact .read i x y z L R

theorem Cap.more (g : Cap t p H l u d) (le : d ≤ e) : Cap t p H l u e := by
  induction g generalizing e with
  | stop h => exact .stop (fun i x y => Nat.le_trans (h i x y) le)
  | test i x y z _ _ _ L R => exact .test i x y z (by omega) (L (by omega)) (R (by omega))

theorem Cap.crop (g : Cap t p H l u d) (lo : l ≤ r) (hi : s ≤ u) :
    Cap t p H r s d := by
  induction g generalizing r s with
  | stop ok => exact .stop (fun i i₁ i₂ => ok i (by omega) (by omega))
  | test j _ _ small _ _ _ left right =>
    by_cases low : r ≤ j
    · by_cases high : j < s
      · exact .test j low high small (by omega) (left lo (by omega)) (right (by omega) hi)
      · exact (left lo (by omega)).more (by omega)
    · exact (right (by omega) hi).more (by omega)

/-- The rightmost leaf has a residual budget w. Extend that leaf by
    any suffix whose individual fallback prices fit. -/
theorem Cap.rightRim (g : Cap t p H l u d) (ok : l ≤ u) :
    ∃ i w, l ≤ i ∧ i ≤ u ∧ (i=l ∨ t (i-1) ≤ H) ∧
    (∀ j, i ≤ j → j < u → p j ≤ w) ∧
    ∀ v, u ≤ v → (∀ j, u ≤ j → j < v → p j ≤ w) → Cap t p H l v d := by
  induction g with
  | @stop l u d f =>
    refine ⟨l,d,by omega,ok,.inl rfl,f,?_⟩
    intro v _ h
    apply Cap.stop
    intro j x y
    by_cases z : j < u
    · exact f j x z
    · exact h j (by omega) y
  | test j x y cheap pay L _ _ ih =>
    obtain ⟨i,w,a,b,c,f,ext⟩ := ih (by omega)
    refine ⟨i,w,by omega,b,.inr ?_,f,?_⟩
    · rcases c with eq|le
      · simpa [eq] using (show t j ≤ H from cheap)
      · exact le
    · intro v uv h
      exact .test j x (by omega) cheap pay L (ext v uv h)

theorem Cap.leftRim (g : Cap t p H l u d) (ok : l ≤ u) :
    ∃ i w, l ≤ i ∧ i ≤ u ∧ (i=u ∨ t i ≤ H) ∧
    (∀ j, l ≤ j → j < i → p j ≤ w) ∧
    ∀ v, v ≤ l → (∀ j, v ≤ j → j < l → p j ≤ w) → Cap t p H v u d := by
  induction g with
  | @stop l u d f =>
    refine ⟨u,d,ok,by omega,.inl rfl,f,?_⟩
    intro v _ h
    apply Cap.stop
    intro j x y
    by_cases z : j < l
    · exact h j x z
    · exact f j (by omega) y
  | test j x y cheap pay _ R ih _ =>
    obtain ⟨i,w,a,b,c,f,ext⟩ := ih (by omega)
    refine ⟨i,w,a,by omega,.inr ?_,f,?_⟩
    · rcases c with eq|le
      · rw [eq]; exact cheap
      · exact le
    · intro v uv h
      exact .test j (by omega) y cheap pay (ext v uv h) R

/-- A threshold question can be removed for at most one extra test cap.
    This even works if neither test next to the cut is affordable. -/
theorem join (L : Cap t p H l k d) (R : Cap t p H k u d) (x : l ≤ k) (y : k ≤ u) :
    Cap t p H l u (d+H) := by
  obtain ⟨i,w,li,ik,ci,tailL,extendL⟩ := L.rightRim x
  obtain ⟨j,v,kj,ju,cj,tailR,extendR⟩ := R.leftRim y
  by_cases left : w ≤ v
  · have sub := extendR i ik (fun a h g => Nat.le_trans (tailL a h g) left)
    rcases ci with eq|cheap
    · subst i; exact sub.more (by omega)
    · by_cases empty : i=l
      · subst i; exact sub.more (by omega)
      · exact .test (i-1) (by omega) (by omega) cheap (by omega)
          ((L.crop (by omega) (by omega)).more (by omega))
          ((sub.crop (by omega) (by omega)).more (by omega))
  · have sub := extendL j kj (fun a h g => Nat.le_trans (tailR a h g) (by omega))
    rcases cj with eq|cheap
    · subst j; exact sub.more (by omega)
    · by_cases empty : j=u
      · subst j; exact sub.more (by omega)
      · exact .test j (by omega) (by omega) cheap (by omega) (sub.more (by omega))
          ((R.crop (by omega) (by omega)).more (by omega))
end Multi
