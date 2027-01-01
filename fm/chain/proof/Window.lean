import Model
namespace Chain
variable {t p b : Nat → Nat} {l u a M z x y : Nat}
noncomputable abbrev first (t p b : Nat → Nat) (a l u : Nat) := val false t p b a l u true
noncomputable abbrev mix (t p b : Nat → Nat) (a l u : Nat) := val true t p b a l u true
noncomputable abbrev free (t p b : Nat → Nat) (l u : Nat) := first t p b 0 l u

theorem firstUpper : first t p b a l u ≤ base t p l u :=
  spec.mp ((baseSpec.mpr (Nat.le_refl _)).play (by omega))

theorem order : mix t p b a l u ≤ first t p b a l u := by
  apply spec.mp
  have g : Win false t p b a (first t p b a l u) l u 0 true := optimal
  rcases firstCases g with d|⟨k,v,i,j,h,r,s⟩
  · exact d.play (by omega)
  · exact .ask k i j (r.play h) (s.play h)

theorem firstFormula : first t p b a l u = min (base t p l u) (free t p b l u + a) := by
  have g : Win false t p b a (first t p b a l u) l u 0 true := optimal
  have f : Win false t p b 0 (free t p b l u) l u 0 true := optimal
  have h : first t p b a l u ≤ free t p b l u + a :=
    spec.mp (retariff f (by omega) (by omega))
  have le : first t p b a l u ≤ base t p l u := firstUpper
  rcases firstCases g with d|⟨k,v,i,j,hk,r,s⟩
  · have := baseSpec.mp d; omega
  · have e : free t p b l u ≤ b k + v :=
      spec.mp (.ask k i j (r.play (by omega)) (s.play (by omega)))
    omega

theorem slope (xy : x ≤ y) :
    mix t p b x l u ≤ mix t p b y l u ∧ mix t p b y l u + x ≤ mix t p b x l u + y := by
  have g : Win true t p b x (mix t p b x l u) l u 0 true := optimal
  have h : Win true t p b y (mix t p b y l u) l u 0 true := optimal
  have e : mix t p b y l u ≤ mix t p b x l u + (y-x) :=
    spec.mp (retariff g (by omega) (by omega))
  exact ⟨spec.mp (retariff h (by omega) (by omega)),by omega⟩

noncomputable def gap (t p b : Nat → Nat) (a l u : Nat) :=
  first t p b a l u - mix t p b a l u
noncomputable def peak (t p b : Nat → Nat) (l u : Nat) := base t p l u - free t p b l u

theorem sides (xy : x ≤ y) :
    (y ≤ peak t p b l u → gap t p b x l u ≤ gap t p b y l u) ∧
    (peak t p b l u ≤ x → gap t p b y l u ≤ gap t p b x l u) := by
  have h : free t p b l u ≤ base t p l u := firstUpper
  have s := slope (t:=t) (p:=p) (b:=b) (l:=l) (u:=u) xy
  unfold gap peak
  rw [firstFormula,firstFormula (a:=y)]
  omega

theorem maximum : gap t p b a l u ≤ gap t p b (peak t p b l u) l u := by
  rcases Nat.le_total a (peak t p b l u) with le|le
  · exact (sides le).1 (Nat.le_refl _)
  · exact (sides le).2 (Nat.le_refl _)

theorem interval (hx : x ≤ a) (hy : a ≤ y) :
    min (gap t p b x l u) (gap t p b y l u) ≤ gap t p b a l u := by
  by_cases h : a ≤ peak t p b l u
  · exact Nat.le_trans (Nat.min_le_left _ _) ((sides hx).1 h)
  · exact Nat.le_trans (Nat.min_le_right _ _) ((sides hy).2 (by omega))

/-- Two independent caps, before adding the common question charge.
    Leaves discharge their obligations with no further policy queries. -/
inductive Cover (t p b : Nat → Nat) (X Y : Nat) : Nat → Nat → Nat → Prop where
 | close {l u z d} : z+d ≤ X → Dry t p l u d → Cover t p b X Y l u z
 | split {l u z d} (k : Nat) : l < k → k < u → z+b k+d ≤ Y →
    Dry t p l k d → Dry t p k u d → Cover t p b X Y l u z
 | read {l u z} (k : Nat) : l ≤ k → k < u →
    Cover t p b X Y l k (z+t k) → Cover t p b X Y (k+1) u (z+t k) →
    Cover t p b X Y l u z

theorem Cover.play (g : Cover t p b x y l u z) (hx : x ≤ M) (hy : y+a ≤ M) :
    Win true t p b a M l u z true := by
  induction g with
  | close _ d => exact d.play (by omega)
  | split k i j _ r s => exact .ask k i j (r.play (by omega)) (s.play (by omega))
  | read k i j _ _ r s => exact .read k i j r s

theorem profile {q : Bool} (g : Win true t p b a M l u z q) :
    Cover t p b M (M-a) l u z := by
  induction g with
  | @stop l u z q pay ok =>
    exact .close (d:=M-z) (by omega) (.stop fun i j k => by have := ok i j k; omega)
  | read k i j _ _ r s => exact .read k i j r s
  | @ask l u z k i j r s _ _ =>
    have := paid r
    exact .split (d:=M-(z+a+b k)) k i j (by omega) (dry r) (dry s)

theorem expensive {q : Bool} (g : Win true t p b a M l u z q) (high : M < a) :
    Dry t p l u (M-z) := by
  induction g with
  | stop _ ok => exact .stop fun i j k => by have := ok i j k; omega
  | read k i j r _ left right =>
    have := paid r
    exact .read k i j (by omega) (left.more (by omega)) (right.more (by omega))
  | ask _ _ _ r _ _ _ => have := paid r; omega

/-- For any positive requested saving, a certificate entirely independent
    of the interleaved optimum. No optimal-value symbol occurs on the RHS
    except the two non-interleaved reference prices. -/
theorem gainIff {d : Nat} (pos : 0 < d) :
    d ≤ gap t p b a l u ↔ ∃ x y, Cover t p b x y l u 0 ∧
      x+d ≤ base t p l u ∧ y+d ≤ free t p b l u ∧
      x+d ≤ free t p b l u + a ∧ y+a+d ≤ base t p l u := by
  unfold gap
  rw [firstFormula]
  constructor
  · intro h
    have g : Win true t p b a (mix t p b a l u) l u 0 true := optimal
    have low : a ≤ mix t p b a l u := by
      by_cases le : a ≤ mix t p b a l u
      · exact le
      · have := baseSpec.mp (expensive g (by omega)); omega
    exact ⟨_,_,profile g,by omega,by omega,by omega,by omega⟩
  · rintro ⟨x,y,c,h₁,h₂,h₃,h₄⟩
    have : mix t p b a l u ≤ max x (y+a) := spec.mp (c.play (by omega) (by omega))
    omega

theorem strictIff :
    mix t p b a l u < first t p b a l u ↔ ∃ x y, Cover t p b x y l u 0 ∧
      x < base t p l u ∧ y < free t p b l u ∧
      x < free t p b l u + a ∧ y+a < base t p l u := by
  have h : mix t p b a l u < first t p b a l u ↔ 1 ≤ gap t p b a l u := by
    unfold gap; omega
  exact h.trans (gainIff (by decide))

theorem somePrice :
    (∃ a, mix t p b a l u < first t p b a l u) ↔
      ∃ x y, Cover t p b x y l u 0 ∧ x < base t p l u ∧ y < free t p b l u := by
  constructor
  · rintro ⟨a,h⟩
    obtain ⟨x,y,c,i,j,_,_⟩ := strictIff.mp h
    exact ⟨x,y,c,i,j⟩
  · rintro ⟨x,y,c,i,j⟩
    have h : free t p b l u ≤ base t p l u := firstUpper
    exact ⟨base t p l u-free t p b l u,strictIff.mpr ⟨x,y,c,i,j,by omega,by omega⟩⟩
end Chain
