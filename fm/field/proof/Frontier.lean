import Std

/- Certificates for a finite presentation: h levels, a chain of size h, and
   a linear extension enumerating all s columns. Indices start at zero. -/
namespace Field
variable {A B : Type}
def Closed (R : A → A → Prop) (S : B → B → Prop) (D : A → B → Prop) :=
  ∀ {x y u v}, R x y → S u v → D y v → D x u

def Witness (R : A → A → Prop) (S : B → B → Prop) :=
  ∃ D : A → B → Prop, Closed R S D ∧ ∀ a, ∃ b E,
    Closed R S E ∧ (E a b ↔ ¬D a b) ∧
    ∀ x y, (x ≠ a ∨ y ≠ b) → (E x y ↔ D x y)

structure Presentation (R : A → A → Prop) (S : B → B → Prop) (h s : Nat) where
  level : A → Nat
  ltH : ∀ a, level a < h
  rank : ∀ {x y}, R x y → x ≠ y → level x < level y
  chain : Fin h → A
  along : ∀ {i j}, i.val < j.val → R (chain i) (chain j)
  strict : ∀ {i j}, i.val < j.val → chain i ≠ chain j
  col : B → Nat
  bound : ∀ b, col b < s
  onto : ∀ k, k < s → ∃ b, col b = k
  inj : ∀ {u v}, col u = col v → u = v
  increasing : ∀ {u v}, S u v → u ≠ v → col u < col v
  refl : ∀ b, S b b

/-- Injection into m codes, without any finite-set library. -/
theorem countCodes {n m : Nat} (f : Fin n → Nat) (bd : ∀ i, f i < m)
    (inj : ∀ i j, f i = f j → i = j) : n ≤ m := by
  induction n generalizing m with
  | zero => omega
  | succ n ih =>
    let z : Fin (n+1) := ⟨n, by omega⟩
    have hp := bd z
    let g (i : Fin n) := if f i.castSucc < f z then f i.castSucc else f i.castSucc - 1
    have hn (i : Fin n) : f i.castSucc ≠ f z := by
      intro e
      have eq := congrArg Fin.val (inj _ _ e)
      simp [z] at eq
      omega
    have hb (i : Fin n) : g i < m-1 := by
      have := bd i.castSucc
      have hn0 := hn i
      unfold g
      split <;> omega
    have hi (i j : Fin n) (e : g i = g j) : i = j := by
      have h1 := hn i
      have h2 := hn j
      have eq : f i.castSucc = f j.castSucc := by
        unfold g at e
        split at e <;> split at e <;> omega
      have hh := congrArg Fin.val (inj _ _ eq)
      exact Fin.ext hh
    have := ih g hb hi
    omega

variable {R : A → A → Prop} {S : B → B → Prop} {h s : Nat}

theorem heightNeeded (p : Presentation R S h s) (hw : Witness R S) : h ≤ 2*s := by
  classical
  obtain ⟨D, hd, w⟩ := hw
  let b (i : Fin h) := Classical.choose (w (p.chain i))
  have ok (i : Fin h) := Classical.choose_spec (w (p.chain i))
  let bit (i : Fin h) := if D (p.chain i) (b i) then 1 else 0
  let code (i : Fin h) := 2*p.col (b i) + bit i
  have distinct (i j : Fin h) (lt : i.val < j.val) (e : code i = code j) : False := by
    have bc : b i = b j := by
      apply p.inj
      unfold code bit at e
      split at e <;> split at e <;> omega
    have same : D (p.chain i) (b i) ↔ D (p.chain j) (b j) := by
      unfold code bit at e
      split at e <;> split at e <;> simp_all only [iff_self, not_false_eq_true] <;> omega
    have ne := p.strict lt
    by_cases t : D (p.chain j) (b j)
    · obtain ⟨E,he,flip,rest⟩ := ok i
      have e1 : E (p.chain j) (b j) := (rest _ _ (.inl (Ne.symm ne))).mpr t
      have e2 := he (p.along lt) (p.refl _) e1
      rw [← bc] at e2
      exact (flip.mp e2) (same.mpr t)
    · obtain ⟨E,he,flip,rest⟩ := ok j
      have e1 : E (p.chain j) (b j) := flip.mpr t
      have d1 := (rest (p.chain i) (b j) (.inl ne)).mp (he (p.along lt) (p.refl _) e1)
      exact t (same.mp (bc.symm ▸ d1))
  apply countCodes code
  · intro i
    have := p.bound (b i)
    unfold code bit
    split <;> omega
  · intro i j e
    rcases Nat.lt_trichotomy i.val j.val with lt|eq|gt
    · exact False.elim (distinct i j lt e)
    · exact Fin.ext eq
    · exact False.elim (distinct j i gt e.symm)

/-- Each row has one switchable cell on the diagonal bands 2s-2 and 2s-1. -/
theorem heightSuffices (p : Presentation R S h s) (cap : h ≤ 2*s) : Witness R S := by
  classical
  let score (x : A) (u : B) := p.level x + 2*p.col u
  have mono {x y u v} (a : R x y) (b : S u v) (ne : x ≠ y ∨ u ≠ v) :
      score x u < score y v := by
    unfold score
    by_cases hx : x = y
    · subst y
      have := p.increasing b (ne.resolve_left (by simp))
      omega
    · have := p.rank a hx
      by_cases hu : u = v
      · subst v; omega
      · have := p.increasing b hu
        omega
  let D (x : A) (u : B) := score x u + 2 ≤ 2*s
  have hd : Closed R S D := by
    intro x y u v a b dy
    by_cases ne : x ≠ y ∨ u ≠ v
    · have := mono a b ne
      unfold D at *
      omega
    · simp at ne
      rw [ne.1,ne.2]; exact dy
  refine ⟨D,hd,?_⟩
  intro x
  have := p.ltH x
  obtain ⟨u,hu⟩ := p.onto (s-1-p.level x/2) (by omega)
  have band : score x u + 2 ≥ 2*s ∧ score x u + 1 ≤ 2*s := by
    unfold score
    omega
  let E (y : A) (v : B) := if y = x ∧ v = u then ¬ D y v else D y v
  refine ⟨u,E,?_,by simp [E],?_⟩
  · intro a b c d ab cd eb
    by_cases ne : a ≠ b ∨ c ≠ d
    · have lt := mono ab cd ne
      have le : score b d + 1 ≤ 2*s := by
        unfold E at eb
        split at eb
        · rename_i hit
          rw [hit.1,hit.2]; exact band.2
        · unfold D at eb
          omega
      unfold E
      split
      · rename_i hit
        rw [hit.1,hit.2] at lt
        unfold E at eb
        split at eb
        · rename_i hb
          rw [hb.1,hb.2] at lt; omega
        · unfold D at eb; omega
      · unfold D
        omega
    · simp at ne
      rw [ne.1,ne.2]; exact eb
  · intro y v ne
    have no : ¬ (y = x ∧ v = u) := by simp only [not_and]; exact fun e => ne.resolve_left (fun n => n e)
    simp [E,no]

theorem heightCriterion (p : Presentation R S h s) : Witness R S ↔ h ≤ 2*s :=
  ⟨heightNeeded p, heightSuffices p⟩
end Field
