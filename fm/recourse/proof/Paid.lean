import Protocol
/- Exact paid post-revelation model. The completion tree can read ANY row.
   Earlier measurements are deterministic. Budgets are pathwise, in Nat. -/
namespace Paid
open Field
variable {A B : Type}

def Sub (X Y : Region A) := ∀ a, X a → Y a
def EmptyR (A : Type) : Region A := fun _ => False
def Expensive (X : Region A) (p : A → Nat) (h : Nat) : Region A :=
  fun a => X a ∧ h < p a
def Narrow (W : World A B → Prop) (Y : Region A) (D : World A B) :=
  fun E => W E ∧ Agree Y E D

/-- After the exact cell (a,b) is revealed, observations are still allowed,
    at row-specific prices, starting with sunk expenditure z. -/
inductive Post (on : Bool) (p : A → Nat) (M : Nat) (a : A) (b : B) :
    (World A B → Prop) → Nat → Prop where
 | done {W z} : (∀ D, W D → z ≤ M) →
     (∀ D E, W D → W E → (D a b ↔ E a b)) → Post on p M a b W z
 | buy {W z} (j : A) : on = true →
     (∀ D, W D → Post on p M a b (Narrow W (fun x => x = j) D) (z+p j)) →
     Post on p M a b W z

/-- Interleaving phase after K was chosen. X, W, P, z, q denote candidate
    rows, version space, rows read so far, sunk charges excluding T, query cap. -/
inductive Game (on : Bool) (Q : (A → Bool) → Prop) (fee : (A → Bool) → Nat)
    (T : Region A → Nat) (K : Region A) (p : A → Nat) (M : Nat) :
    Region A → (World A B → Prop) → Region A → Nat → Nat → Prop where
 | finish {X W P z q} :
     (∀ a, X a → ∀ b, Post on p M a b W (z+T P)) → Game on Q fee T K p M X W P z q
 | test {X W P z q} (Y : Region A) : Sub Y K →
     (∀ D, W D → Game on Q fee T K p M X (Narrow W Y D)
       (fun a => P a ∨ Y a) z q) → Game on Q fee T K p M X W P z q
 | ask {X W P z q} (f : A → Bool) : Q f →
     (∀ v, Game on Q fee T K p M (Part X f v) W P (z+fee f) q) →
     Game on Q fee T K p M X W P z (q+1)

variable {on : Bool} {p : A → Nat} {M z q : Nat} {a : A} {b : B}
    {W : World A B → Prop} {X K P : Region A} {D E : World A B}
    {Q : (A → Bool) → Prop} {fee : (A → Bool) → Nat} {T : Region A → Nat}

theorem sunk (run : Post on p M a b W z) (live : W D) : z ≤ M := by
  induction run with
  | done h _ => exact h D live
  | buy j _ _ ih =>
    have h := ih D live (show Narrow _ _ D D from ⟨live, fun _ _ _ => Iff.rfl⟩)
    omega

/-- Even an arbitrary sequence of paid tests must eventually buy row a. -/
theorem mustBuy (run : Post on p M a b W z) (d : W D) (e : W E)
    (diff : E a b ↔ ¬ D a b)
    (rest : ∀ x y, (x ≠ a ∨ y ≠ b) → (E x y ↔ D x y)) :
    z+p a ≤ M := by
  induction run with
  | done _ know => exact False.elim (iff_not_self ((know D E d e).trans diff))
  | buy j _ next ih =>
    have dd : Agree (fun x => x = j) D D := fun _ _ _ => Iff.rfl
    by_cases eq : j = a
    · subst j
      exact sunk (next D d) (D:=D) ⟨d,dd⟩
    · have ed : Agree (fun x => x = j) E D := by
        intro x hx y
        subst x
        exact rest j y (.inl eq)
      have h := ih D d ⟨d,dd⟩ ⟨e,ed⟩
      omega

theorem direct (ok : z+p a ≤ M) : Post true p M a b W z := by
  refine .buy a rfl ?_
  intro O _
  exact .done (fun _ _ => ok) (fun _ _ d e =>
    (d.2 a rfl b).trans (e.2 a rfl b).symm)

/-- A purchase outside the budget can be disabled at no cost. -/
theorem disablePost (run : Post true p M a b W z) (live : W D)
    (high : ∀ i, M < z+p i) : Post false p M a b W z := by
  cases run with
  | done cost know => exact .done cost know
  | buy j _ next =>
    have h := sunk (next D live) (D:=D) ⟨live, fun _ _ _ => Iff.rfl⟩
    exact False.elim (Nat.not_le.mpr (high j) h)

theorem disable (run : Game true Q fee T K p M X W P z q)
    (live : ∃ D, W D) (high : ∀ i, M < z+p i) :
    Game false Q fee T K p M X W P z q := by
  induction run with
  | finish e =>
    obtain ⟨D,h⟩ := live
    exact .finish (fun a ha b => disablePost (e a ha b) h (fun i => by have := high i; omega))
  | test Y sub _ ih =>
    exact .test Y sub (fun D h => ih D h ⟨D,h,fun _ _ _ => Iff.rfl⟩ high)
  | ask f ok _ ih =>
    exact .ask f ok (fun v => ih v live (fun i => by have := high i; omega))

theorem enable (run : Game false Q fee T K p M X W P z q) :
    Game true Q fee T K p M X W P z q := by
  induction run with
  | finish e =>
    apply Game.finish
    intro a ha b
    cases e a ha b with
    | done r l => exact .done r l
    | buy _ h _ => contradiction
  | test Y sub _ ih => exact .test Y sub ih
  | ask f ok _ ih => exact .ask f ok ih

/-- Uniform prices clip the hard problem. No common-witness hypothesis. -/
theorem clip (live : ∃ D, W D) (free : T (EmptyR A) = 0) (L : Nat) :
    Game true Q fee T K (fun _ => L) M X W (EmptyR A) z q ↔
    z+L ≤ M ∨ Game false Q fee T K (fun _ => L) M X W (EmptyR A) z q := by
  constructor
  · intro g
    by_cases ok : z+L ≤ M
    · exact .inl ok
    · exact .inr (disable g live (fun _ => by omega))
  · rintro (cheap|hard)
    · exact .finish (fun _ _ _ => direct (by simp [free,cheap]))
    · exact enable hard

theorem gap (A H L : Nat) (ordered : A ≤ H) :
    min L A < min L H ↔ A < H ∧ A < L := by omega
end Paid

namespace Paid
open Field
variable {A B : Type} {X K : Region A} {W : World A B → Prop}
    {Q : (A → Bool) → Prop} {fee : (A → Bool) → Nat} {T : Region A → Nat}
    {p : A → Nat} {M z q lo hi : Nat}

theorem floorOrHard (live : ∃ D, W D) (floor : ∀ i, lo ≤ p i)
    (g : Game true Q fee T K p M X W (EmptyR A) z q) :
    z + lo ≤ M ∨ Game false Q fee T K p M X W (EmptyR A) z q := by
  by_cases ok : z + lo ≤ M
  · exact .inl ok
  · exact .inr (disable g live (fun i => by have := floor i; omega))

theorem waitOrHard (free : T (EmptyR A) = 0) (ceil : ∀ i, p i ≤ hi)
    (g : z + hi ≤ M ∨ Game false Q fee T K p M X W (EmptyR A) z q) :
    Game true Q fee T K p M X W (EmptyR A) z q := by
  rcases g with ok|h
  · refine .finish ?_
    intro i _ b
    have := ceil i
    exact direct (by omega)
  · exact enable h

/-- Comparison is an arbitrary restricted class, specified only through two
    closure obligations. A nonzero hard gap is allowed. -/
theorem transfer {d : Nat} {comparison : Nat → Prop}
    (live : ∃ D, W D) (floor : ∀ i, lo ≤ p i)
    (wait : ∀ m, z + hi ≤ m → comparison m)
    (simulate : ∀ m, Game false Q fee T K p m X W (EmptyR A) z q →
      ∀ b, m + d ≤ b → comparison b)
    (g : Game true Q fee T K p M X W (EmptyR A) z q) :
    comparison (M + max d (hi-lo)) := by
  rcases floorOrHard live floor g with high|hard
  · exact wait _ (by omega)
  · exact simulate M hard _ (by omega)
end Paid
