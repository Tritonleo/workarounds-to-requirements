import Upper
namespace Multi
variable {t p b : Nat → Nat} {l u M z q a e m : Nat}

/-- At least one direct option must be affordable for every target:
    adjacent prefixes differ nowhere else. -/
theorem point (g : Win true t p b M l u z q) (i : Nat)
    (lo : l ≤ i) (hi : i < u) : z + min (t i) (p i) ≤ M := by
  induction g with
  | stop _ charge => have := charge i lo hi; omega
  | test k x y L _ left right =>
    rcases Nat.lt_trichotomy i k with le|eq|gt
    · have := left lo le; omega
    · subst i; have := paid L; omega
    · have := right gt hi; omega
  | ask k x y _ _ left right =>
    by_cases h : i < k
    · have := left lo h; omega
    · have := right (by omega) hi; omega

/-- A full target-identification tree can stop at singleton leaves. -/
theorem identify (room : z+q*a ≤ M)
    (cheap : ∀ k, l < k → k < u → b k ≤ a)
    (pay : ∀ i, l ≤ i → i < u → z+q*a+min (t i) (p i) ≤ M)
    (len : u ≤ l+2^q) : Win false t p b M l u z q := by
  induction q generalizing l u z with
  | zero =>
    simp at len room pay
    by_cases live : l < u
    · have := pay l (by omega) live
      by_cases defer : z+p l ≤ M
      · exact .stop room (fun i x y => by have e : i=l := (by omega); rw [e]; exact defer)
      · exact .test l (by omega) live (.stop (by omega) (fun _ _ _ => by omega))
          (.stop (by omega) (fun _ _ _ => by omega))
    · exact .stop room (fun _ _ _ => by omega)
  | succ q ih =>
    rw [Nat.succ_mul] at room pay
    rw [Nat.pow_succ] at len
    by_cases short : u ≤ l+2^q
    · have less := ih (l:=l) (u:=u) (z:=z) (by omega) cheap
        (fun i x y => by have := pay i x y; omega) short
      exact ease less id (by omega) (by omega)
    · have pos := Nat.two_pow_pos q
      have := cheap (l+2^q) (by omega) (by omega)
      apply Win.ask (l+2^q) (by omega) (by omega)
      · exact ih (by omega) (fun k x y => cheap k x (by omega))
          (fun i x y => by have := pay i x (by omega); omega) (by omega)
      · exact ih (by omega) (fun k x y => cheap k (by omega) y)
          (fun i x y => by have := pay i (by omega) y; omega) (by omega)

theorem enough {r : Nat} (budget : r ≤ q) (len : u ≤ l+2^r)
    (cheap : ∀ k, l < k → k < u → b k ≤ a) :
    val false t p b l u q ≤ val true t p b l u q + r*a := by
  have g : Win true t p b (val true t p b l u q) l u 0 q := optimal
  apply spec.mp
  apply ease (r:=q) (M:=val true t p b l u q + r*a) _ id (by omega) budget
  exact identify (by omega) cheap
    (fun i x y => by have := point g i x y; omega) len

theorem free (len : u ≤ l+2^q) (cheap : ∀ k, l < k → k < u → b k = 0) :
    val false t p b l u q = val true t p b l u q := by
  have h := enough (t:=t) (q:=q) (p:=p) (a:=0) (Nat.le_refl _) len
    (fun k x y => Nat.le_of_eq (cheap k x y))
  exact Nat.le_antisymm (by simpa using h) order

/-- Once a test has been made, erase the remaining questions. At the
    first subsequent question each child test costs at most M-m-a. -/
theorem afterTest (g : Win true t p b M l u z q)
    (spent : m ≤ z) (fee : ∀ k, l < k → k < u → a ≤ b k)
    (room : M ≤ m+2*a+e) :
    Chain.Dry t p l u (M-z+q*e) := by
  induction g with
  | stop _ ok => exact .stop (fun i x y => by have := ok i x y; omega)
  | test k x y left _ L R =>
    have := paid left
    specialize L (by omega) (fun i r s => fee i r (by omega))
    specialize R (by omega) (fun i r s => fee i (by omega) s)
    simp only [leftQ,if_true] at L R
    exact .read k x y (by omega) (L.more (by omega)) (R.more (by omega))
  | ask k x y left right _ _ =>
    have := paid left
    have := fee k x y
    have A := erase (H:=a+e) (e:=e) left (by omega)
      (fun i r s => by have := fee i r (by omega); omega)
    have B := erase (H:=a+e) (e:=e) right (by omega)
      (fun i r s => by have := fee i (by omega) s; omega)
    rw [Nat.succ_mul]
    exact (join A B (by omega) (by omega)).forget.more (by omega)

theorem plain {d : Nat} (g : Chain.Dry t p l u d) (h : z+d ≤ M) :
    Win false t p b M l u z q := by
  induction g generalizing z q with
  | stop pay => exact .stop (by omega) (fun i x y => by have := pay i x y; omega)
  | read k x y _ _ _ L R => exact .test k x y (L (by omega)) (R (by omega))

theorem simulate (g : Win true t p b M l u z q)
    (testMin : ∀ i, l ≤ i → i < u → m ≤ t i)
    (fee : ∀ k, l < k → k < u → a ≤ b k)
    (room : M ≤ m+2*a+e) :
    Win false t p b (M+q*e) l u z q := by
  induction g with
  | stop _ ok => exact .stop (by omega) (fun i x y => by have := ok i x y; omega)
  | test k x y left right _ _ =>
    have := paid left
    have := testMin k x y
    have A := afterTest left (m:=m) (by omega) (fun i r s => fee i r (by omega)) room
    have B := afterTest right (m:=m) (by omega) (fun i r s => fee i (by omega) s) room
    simp only [leftQ,if_true] at A B
    exact .test k x y (plain A (by omega)) (plain B (by omega))
  | ask k x y _ _ L R =>
    specialize L (fun i r s => testMin i r (by omega)) (fun i r s => fee i r (by omega))
    specialize R (fun i r s => testMin i (by omega) s) (fun i r s => fee i (by omega) s)
    rw [Nat.succ_mul]
    exact .ask k x y (ease L id (by omega) (Nat.le_refl _)) (ease R id (by omega) (Nat.le_refl _))

theorem residual (testMin : ∀ i, l ≤ i → i < u → m ≤ t i)
    (fee : ∀ k, l < k → k < u → a ≤ b k) :
    val false t p b l u q ≤ val true t p b l u q + q*(val true t p b l u q-(m+2*a)) :=
  spec.mp (simulate optimal testMin fee (by omega))
end Multi
