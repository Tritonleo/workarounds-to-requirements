import Upper
namespace Multi

variable {t p b : Nat → Nat} {l u z M q h j T d : Nat}

theorem offAux (g : Win false t p b M l u z q) (off : q=0) :
    Chain.Dry t p l u (M-z) := by
  induction g with
  | stop _ f => exact .stop (fun i x y => by have := f i x y; omega)
  | test k x y left _ L R =>
    have := paid left
    exact .read k x y (by omega) ((L rfl).more (by omega)) ((R rfl).more (by omega))
  | ask => omega

theorem firstCases (g : Win false t p b M l u z q) :
    Chain.Dry t p l u (M-z) ∨ ∃ k r, l < k ∧ k < u ∧ q=r+1 ∧
      Win false t p b M l k (z+b k) r ∧ Win false t p b M k u (z+b k) r := by
  cases g with
  | stop _ ok => exact .inl (.stop (fun i x y => by have := ok i x y; omega))
  | test k x y left right =>
    have := paid left
    exact .inl (.read k x y (by omega)
      ((offAux left rfl).more (by omega)) ((offAux right rfl).more (by omega)))
  | ask k x y L R => exact .inr ⟨k,_,x,y,rfl,L,R⟩

/-- A run of at least 2^h costly rows with a sufficiently expensive
    fallback forces h+1 tests in the worst case without questions. -/
theorem depth (tree : Chain.Dry t p l u d) (long : l+2^h ≤ u)
    (tests : ∀ i, l ≤ i → i < u → t i = T)
    (late : ∀ i, l ≤ i → i < u → (h+1)*T ≤ p i) : (h+1)*T ≤ d := by
  induction h generalizing l u d with
  | zero =>
    simp at long late ⊢
    cases tree with
    | stop pay => exact Nat.le_trans (late l (by omega) long) (pay l (by omega) long)
    | read k x y price _ _ => rw [← tests k x y]; exact price
  | succ h ih =>
    rw [Nat.pow_succ] at long
    have pos : 0 < 2^h := Nat.two_pow_pos _
    cases tree with
    | stop pay => exact Nat.le_trans (late l (by omega) (by omega)) (pay l (by omega) (by omega))
    | read k x y price left right =>
      have cost := tests k x y
      have lower (i) (li : l ≤ i) (iu : i < u) : (h+1)*T ≤ p i := by
        have := late i li iu
        rw [Nat.succ_mul] at this; omega
      rw [Nat.succ_mul]
      by_cases big : l+2^h ≤ k
      · have := ih left big (fun i a b => tests i a (by omega)) (fun i a b => lower i a (by omega))
        omega
      · have := ih right (by omega) (fun i a b => tests i (by omega) b) (fun i a b => lower i (by omega) b)
        omega

namespace Family
def start (h j : Nat) := j*(2^h+1)
def size (h s : Nat) := start h (2^s) - 1

/- 2^h rows per block. A separator follows each block except the last. -/
open Classical in
noncomputable def early (h T m i : Nat) :=
  if ∃ j, i = start h j + 2^h then m else T

def flat (w : Nat) := fun (_ : Nat) => w
variable {m a s : Nat}

theorem step (h j : Nat) : start h (j+1) = start h j + 2^h + 1 := by
  unfold start
  rw [Nat.succ_mul]; omega

theorem ordered {i k : Nat} (le : i ≤ k) : start h i ≤ start h k :=
  Nat.mul_le_mul_right _ le

theorem sep (h j T m : Nat) : early h T m (start h j + 2^h) = m := by
  unfold early
  exact if_pos ⟨j,rfl⟩

theorem regular {i : Nat} (lo : start h j ≤ i) (hi : i < start h j+2^h) :
    early h T m i = T := by
  unfold early
  apply if_neg
  rintro ⟨k,hk⟩
  by_cases ge : j ≤ k
  · have := ordered (h:=h) ge; omega
  · have := ordered (h:=h) (show k+1 ≤ j by omega)
    rw [step] at this; omega

theorem fullBlock (tree : Chain.Dry (early h T m) p l u d)
    (lo : l ≤ start h j) (hi : start h (j+1) ≤ u+1)
    (late : ∀ i, (h+1)*T ≤ p i) : (h+1)*T ≤ d := by
  rw [step] at hi
  have cut := tree.crop lo (show start h j+2^h ≤ u by omega)
  exact depth cut (Nat.le_refl _) (fun _ x y => regular x y) (fun i _ _ => late i)

/-- If at least 2^q whole blocks remain, one child of any threshold cut
    contains 2^(q-1) whole blocks. Thus a question-first tree cannot
    avoid a complete block on every path. -/
theorem intact (g : Win false (early h T m) p b M l u z q)
    (lo : l ≤ start h j) (hi : start h (j+2^q) ≤ u+1)
    (late : ∀ i, (h+1)*T ≤ p i) : z+(h+1)*T ≤ M := by
  induction q generalizing l u j z with
  | zero =>
    rw [Nat.pow_zero] at hi
    have := fullBlock (offAux g rfl) lo hi late
    have := paid g; omega
  | succ q ih =>
    have pos := Nat.two_pow_pos q
    rw [Nat.pow_succ] at hi
    have pay := paid g
    rcases firstCases g with dry|⟨k,r,x,y,eq,L,R⟩
    · have last := ordered (h:=h) (show j+1 ≤ j+2^q*2 by omega)
      have := fullBlock dry lo (by omega) late
      omega
    · have same : r = q := by omega
      subst r
      by_cases cut : start h (j+2^q) ≤ k+1
      · have := ih L lo cut; omega
      · have hi' : start h (j+2^q+2^q) ≤ u+1 := by
          rw [show j+2^q+2^q = j+2^q*2 by omega]; exact hi
        have := ih (j:=j+2^q) R (by omega) hi'; omega

theorem firstLower (late : ∀ i, (h+1)*T ≤ p i) :
    (h+1)*T ≤ val false (early h T m) p b 0 (size h q) q := by
  have := intact (j:=0) (m:=m) (b:=b) (q:=q) (u:=size h q) (l:=0)
    optimal (Nat.zero_le _) (by unfold size; rw [Nat.zero_add]; omega) late
  simpa using this

theorem identify (high : ∀ i, t i ≤ T) (len : u = l+2^q)
    (price : z+q*a+T ≤ M) : Win true t p (flat a) M l u z q := by
  induction q generalizing l u z with
  | zero =>
    simp at len price
    have := high l
    exact .test l (by omega) (by omega)
      (.stop (by omega) (fun _ _ _ => by omega)) (.stop (by omega) (fun _ _ _ => by omega))
  | succ q ih =>
    rw [Nat.pow_succ] at len
    rw [Nat.succ_mul] at price
    have := Nat.two_pow_pos q
    apply Win.ask (l+2^q) (by omega) (by omega)
    · exact ih (by omega) (by unfold flat; omega)
    · exact ih (by omega) (by unfold flat; omega)

/-- s balanced separator tests isolate a block of 2^h unresolved rows.
    h questions then suffice, followed by a single early test. -/
theorem locate (small : m ≤ T)
    (price : z+s*m+h*a+T ≤ M) :
    Win true (early h T m) p (flat a) M (start h j)
      (start h (j+2^s)-1) z h := by
  induction s generalizing j z with
  | zero =>
    simp only [Nat.pow_zero, step,Nat.add_sub_cancel]
    refine identify (T:=T) ?_ rfl (by simp at price; omega)
    intro i
    unfold early; split <;> omega
  | succ s ih =>
    let mid := j+2^s
    let k := start h mid-1
    have pos := Nat.two_pow_pos s
    have sz := Nat.two_pow_pos h
    have L := ordered (h:=h) (show j+1 ≤ mid by unfold mid; omega)
    have R := ordered (h:=h) (show mid+1 ≤ j+2^(s+1) by unfold mid; rw [Nat.pow_succ]; omega)
    rw [step] at L R
    have ck : early h T m k = m := by
      have eq : mid-1+1=mid := by unfold mid; omega
      have w := step h (mid-1)
      rw [eq] at w
      rw [show k=start h (mid-1)+2^h by unfold k; omega]
      exact sep _ _ _ _
    rw [Nat.succ_mul] at price
    apply Win.test k (by unfold k; omega) (by unfold k; omega)
    · exact ih (by omega)
    · have right := ih (j:=mid) (z:=z+early h T m k) (by omega)
      rw [show mid+2^s = j+2^(s+1) by unfold mid; rw [Nat.pow_succ]; omega] at right
      rw [show k+1=start h mid by unfold k; omega]
      exact right

theorem mixUpper (small : m ≤ T) :
    val true (early h T m) p (flat a) 0 (size h s) h ≤ s*m+h*a+T := by
  apply spec.mp
  have g := locate (p:=p) (s:=s) (a:=a) (j:=0) (h:=h)
    (M:=s*m+h*a+T) (z:=0) small (by omega)
  simpa [size,start] using g

theorem tight (q T : Nat) :
    let t := early q T 0
    let P := flat ((q+1)*T+1)
    let n := size q q
    val false t P (flat 0) 0 n q = (q+1)*T ∧
    val true t P (flat 0) 0 n q = T := by
  dsimp only
  have low := firstLower (p:=flat ((q+1)*T+1)) (b:=flat 0) (m:=0) (T:=T)
    (h:=q) (q:=q) (fun _ => by unfold flat; omega)
  have high := mixUpper (p:=flat ((q+1)*T+1)) (s:=q) (h:=q) (a:=0) (Nat.zero_le T)
  simp only [Nat.mul_zero,Nat.zero_add] at high
  have upper := factor (t:=early q T 0) (p:=flat ((q+1)*T+1)) (b:=flat 0)
    (l:=0) (u:=size q q) (q:=q)
  have le := Nat.mul_le_mul_left (q+1) high
  refine ⟨by omega,Nat.le_antisymm high ?_⟩
  exact Nat.le_of_mul_le_mul_left (Nat.le_trans low upper) (Nat.succ_pos _)

/-- Strictly positive prices, all late prices strictly above every
    early price. The deficit from the factor q+1 is at most 2q(q+1),
    independent of the scale T. -/
theorem positive (q T : Nat) (pos : 1 ≤ T) :
    let t := early q T 1
    let P := flat ((q+1)*T+1)
    let n := size q q
    let F := val false t P (flat 1) 0 n q
    let A := val true t P (flat 1) 0 n q
    (∀ i, 0 < t i ∧ t i < P i) ∧ T ≤ A ∧ A ≤ 2*q+T ∧
      (q+1)*T ≤ F ∧ (q+1)*A ≤ F + (q+1)*(2*q) := by
  dsimp only
  have low := firstLower (p:=flat ((q+1)*T+1)) (b:=flat 1) (m:=1) (T:=T)
    (h:=q) (q:=q) (fun _ => by unfold flat; omega)
  have high := mixUpper (p:=flat ((q+1)*T+1)) (s:=q) (h:=q) (a:=1) pos
  rw [Nat.mul_one,show q+q=2*q by omega] at high
  have upper := factor (t:=early q T 1) (p:=flat ((q+1)*T+1)) (b:=flat 1)
    (l:=0) (u:=size q q) (q:=q)
  have le := Nat.mul_le_mul_left (q+1) high
  rw [Nat.mul_add] at le
  refine ⟨?_,Nat.le_of_mul_le_mul_left (Nat.le_trans low upper) (Nat.succ_pos _),high,low,by omega⟩
  intro i
  unfold early flat
  rw [Nat.succ_mul]
  split <;> omega

end Family
end Multi

namespace Multi.Family
/-- Even fixed early and query prices (ordinary test 10, separator and cut 1,
    final fallback chosen high) suffices to refute a factor of two
    for every question budget >= 2. -/
theorem breaks (q : Nat) (h : 2 ≤ q) :
    let t := early q 10 1
    let p := flat ((q+1)*10+1)
    let n := size q q
    2 * val true t p (flat 1) 0 n q < val false t p (flat 1) 0 n q := by
  have b := positive q 10 (by decide)
  dsimp only at b ⊢
  omega
end Multi.Family
