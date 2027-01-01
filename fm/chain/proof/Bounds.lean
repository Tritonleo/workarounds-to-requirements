import Window
namespace Chain
variable {t p b : Nat → Nat} {l u k a M z d e r s m T : Nat} {q : Bool}

/-- Intersection with a subinterval does not increase the required budget. -/
theorem Dry.crop (g : Dry t p l u d) (lo : l ≤ r) (hi : s ≤ u) :
    Dry t p r s d := by
  induction g generalizing r s with
  | stop ok => exact .stop (fun i i₁ i₂ => ok i (by omega) (by omega))
  | read j _ _ _ _ _ left right =>
    by_cases low : r ≤ j
    · by_cases high : j < s
      · exact .read j low high (by omega) (left lo (by omega)) (right (by omega) hi)
      · exact (left lo (by omega)).more (by omega)
    · exact (right (by omega) hi).more (by omega)

/-- A left segment of affordable fallback prices can simply wait. -/
theorem Dry.pad (g : Dry t p k u e) (lk : l ≤ k)
    (cheap : ∀ i, l ≤ i → i < k → p i ≤ d) : Dry t p l u (d+e) := by
  induction g generalizing l with
  | @stop k u e ok =>
    apply Dry.stop
    intro i h₁ h₂
    by_cases le : i < k
    · have := cheap i h₁ le; omega
    · have := ok i (by omega) h₂; omega
  | read j _ _ _ _ second left _ =>
    exact .read j (by omega) (by omega) (by omega)
      ((left lk cheap).more (by omega)) (second.more (by omega))

/-- Resolve adjacent segments consecutively. -/
theorem Dry.join (g : Dry t p l k d) (h : Dry t p k u e)
    (lk : l ≤ k) (ku : k ≤ u) : Dry t p l u (d+e) := by
  induction g generalizing u with
  | stop ok => exact h.pad lk ok
  | read j _ _ _ first _ _ right =>
    exact .read j (by omega) (by omega) (by omega)
      (first.more (by omega)) ((right h (by omega) ku).more (by omega))

/-- One can replace each possible policy cut by either bordering test.
    The alternative budget condition uses consecutive resolution. -/
def Edge (t b : Nat → Nat) (a e l u : Nat) :=
  ∀ k, l < k → k < u → min (t (k-1)) (t k) ≤ a+b k+e

theorem erase (g : Win true t p b a M l u z q)
    (safe : Edge t b a e l u ∨ M ≤ z+2*a+e) :
    Dry t p l u (M-z+e) := by
  induction g with
  | stop _ pay => exact .stop (fun i i₁ i₂ => by have := pay i i₁ i₂; omega)
  | read j i₁ i₂ left _ il ir =>
    have := paid left
    apply Dry.read j i₁ i₂ (by omega)
    · apply Dry.more (il ?_) (by omega)
      rcases safe with ed|h
      · exact .inl fun k x y => ed k x (by omega)
      · exact .inr (by omega)
    · apply Dry.more (ir ?_) (by omega)
      rcases safe with ed|h
      · exact .inl fun k x y => ed k (by omega) y
      · exact .inr (by omega)
  | @ask l u z j i₁ i₂ left right _ _ =>
    have := paid left
    have dl := dry left
    have dr := dry right
    rcases safe with ed|h
    · have fee := ed j i₁ i₂
      by_cases cheap : t j ≤ a+b j+e
      · exact .read j (by omega) i₂ (by omega)
          (dl.more (by omega)) ((dr.crop (by omega) (by omega)).more (by omega))
      · apply Dry.read (j-1) (by omega) (by omega) (by omega)
        · exact (dl.crop (by omega) (by omega)).more (by omega)
        · exact (dr.crop (by omega) (by omega)).more (by omega)
    · exact (dl.join dr (by omega) (by omega)).more (by omega)

/-- If a question was asked at the root, the comparator can copy it.
    Otherwise we have already spent at least m before any useful question. -/
theorem simulate (g : Win true t p b a M l u 0 true)
    (low : ∀ i, l ≤ i → i < u → m ≤ t i)
    (safe : Edge t b a e l u ∨ M ≤ m+2*a+e) :
    Win false t p b a (M+e) l u 0 true := by
  cases g with
  | stop h ok => exact .stop (by omega) (fun i x y => by have := ok i x y; omega)
  | ask k i j left right =>
    have := paid left
    exact .ask k i j ((dry left).play (by omega)) ((dry right).play (by omega))
  | read k i j left right =>
    have := low k i j
    have := paid left
    apply Win.read k i j
    · apply (erase left (e:=e) ?_).play (by omega)
      rcases safe with ed|h
      · exact .inl fun s x y => ed s x (by omega)
      · exact .inr (by omega)
    · apply (erase right (e:=e) ?_).play (by omega)
      rcases safe with ed|h
      · exact .inl fun s x y => ed s (by omega) y
      · exact .inr (by omega)

theorem edgeBound (h : Edge t b a e l u) : gap t p b a l u ≤ e := by
  have v : first t p b a l u ≤ mix t p b a l u + e :=
    spec.mp (simulate optimal (m:=0) (fun _ _ _ => Nat.zero_le _) (.inl h))
  unfold gap; omega

theorem earlyBound (high : ∀ i, l ≤ i → i < u → t i ≤ T) :
    gap t p b a l u ≤ T-a := by
  apply edgeBound
  intro k i j
  have := high k (by omega) j
  omega

theorem residualBound (low : ∀ i, l ≤ i → i < u → m ≤ t i) :
    gap t p b a l u ≤ mix t p b a l u - (m+2*a) := by
  let e := mix t p b a l u - (m+2*a)
  have v : first t p b a l u ≤ mix t p b a l u + e :=
    spec.mp (simulate optimal low (.inr (by unfold e; omega)))
  unfold gap; unfold e at v; omega

theorem twice : first t p b a l u ≤ 2 * mix t p b a l u := by
  have h := residualBound (t:=t) (p:=p) (b:=b) (a:=a) (l:=l) (u:=u)
    (m:=0) (fun _ _ _ => Nat.zero_le _)
  unfold gap at h
  omega

/-- Cross-multiplied ratio. No division by the optimum or by zero. -/
theorem ratio (low : ∀ i, l ≤ i → i < u → m ≤ t i)
    (high : ∀ i, l ≤ i → i < u → t i ≤ T) (cheap : a ≤ T) :
    (m+T+a) * first t p b a l u ≤ (m+2*T) * mix t p b a l u := by
  have he := earlyBound (p:=p) (b:=b) (a:=a) high
  have hr := residualBound (p:=p) (b:=b) (a:=a) low
  unfold gap at he hr
  let A := mix t p b a l u
  let F := first t p b a l u
  let G := F - A
  have le : A ≤ F := order
  change (m+T+a) * F ≤ (m+2*T) * A
  have gg : G ≤ T - a := he
  have gr : G ≤ A - (m + 2*a) := hr
  have aux : (m+T+a) * G ≤ (T-a) * A := by
    by_cases h : G = 0
    · simp [h]
    · have a1 := Nat.mul_le_mul_right G (show m+T+a ≤ A+(T-a-G) by omega)
      have a2 := Nat.mul_le_mul_left (T-a-G) (show G ≤ A by omega)
      rw [Nat.add_mul A (T-a-G) G,Nat.mul_comm A G] at a1
      have eq := Nat.add_mul G (T-a-G) A
      rw [show G+(T-a-G) = T-a by omega] at eq
      omega
  have eq := Nat.add_mul (m+T+a) (T-a) A
  rw [show m+T+a+(T-a) = m+2*T by omega] at eq
  rw [show F = A+G by unfold G; omega,Nat.mul_add,eq]
  omega
end Chain
