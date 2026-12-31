import Frontier
namespace Field
variable {A B : Type}

abbrev Region (A : Type) := A → Prop
abbrev World (A B : Type) := A → B → Prop
def Agree (Z : Region A) (E D : World A B) := ∀ a, Z a → ∀ b, E a b ↔ D a b
def Part (X : Region A) (f : A → Bool) (v : Bool) := fun a => X a ∧ f a = v

/-- Finite strategies for the node (X,W,P,q). A batch is just sequential
    acquisition of its rows, with no intervening decisions. P is already paid.
    The stop condition charges only reachable leaves. -/
inductive Solve (Q : (A → Bool) → Prop) (cost : Region A → Nat) (M : Nat) :
    Region A → (World A B → Prop) → Region A → Nat → Prop where
  | done {X W P q} :
      (∀ a, X a → ∀ D, W D → cost P ≤ M) →
      (∀ D E, W D → W E → Agree X D E) → Solve Q cost M X W P q
  | readRows {X W P q} (Y : Region A) :
      (∀ D, W D → Solve Q cost M X (fun E => W E ∧ Agree Y E D)
        (fun a => P a ∨ Y a) q) → Solve Q cost M X W P q
  | ask {X W P q} (f : A → Bool) : Q f →
      (∀ v, Solve Q cost M (Part X f v) W P q) → Solve Q cost M X W P (q+1)

/-- Pure question tree whose nonempty leaves have affordable row sets. -/
inductive Split (Q : (A → Bool) → Prop) (cost : Region A → Nat) (M : Nat) :
    Region A → Nat → Prop where
  | leaf {X q} : (∀ a, X a → cost X ≤ M) → Split Q cost M X q
  | fork {X q} (f : A → Bool) : Q f →
      (∀ v, Split Q cost M (Part X f v) q) → Split Q cost M X (q+1)

def MonoPrice (cost : Region A → Nat) :=
  ∀ X Y, (∀ a, X a → Y a) → cost X ≤ cost Y

variable {Q : (A → Bool) → Prop} {cost : Region A → Nat} {M q : Nat}
  {X P : Region A} {W : World A B → Prop} {R : A → A → Prop} {S : B → B → Prop}

theorem freeze (mon : MonoPrice cost) (wit : Witness R S)
    (t : Solve Q cost M X W P q)
    (all : ∀ D, Closed R S D → W D) : Split Q cost M X q := by
  obtain ⟨D,closed,sw⟩ := wit
  suffices aux : ∀ X W P q, Solve Q cost M X W P q →
      (∀ E, Closed R S E → Agree P E D → W E) → Split Q cost M X q from
    aux X W P q t (fun E h _ => all E h)
  intro X' W' P' q' strategy
  induction strategy with
  | @done X W P q price final =>
    intro inv
    have live := inv D closed (fun _ _ _ => Iff.rfl)
    have sub : ∀ x, X x → P x := by
      intro x hx
      apply Classical.byContradiction
      intro miss
      obtain ⟨b,E,good,diff,same⟩ := sw x
      have ok := inv E good (fun a ha u => same a u (.inl (fun h => miss (h ▸ ha))))
      have eq := final E D ok live x hx b
      exact iff_not_self (eq.symm.trans diff)
    exact .leaf (fun x hx => Nat.le_trans (mon X P sub) (price x hx D live))
  | @readRows X W P q Y _ ih =>
    intro inv
    apply ih D (inv D closed (fun _ _ _ => Iff.rfl))
    intro E h e
    exact ⟨inv E h (fun a h => e a (.inl h)), fun a h => e a (.inr h)⟩
  | ask f hf _ ih =>
    intro inv
    exact .fork f hf (fun v => ih v inv)

theorem compilePlan (plan : Split Q cost M X q) (possible : World A B → Prop) :
    Solve Q cost M X possible (fun _ => False) q := by
  induction plan with
  | @leaf X q price =>
    apply Solve.readRows X
    intro D _
    apply Solve.done
    · intro x hx _ _
      simpa using price x hx
    · intro E F e f x hx b
      exact (e.2 x hx b).trans (f.2 x hx b).symm
  | fork f hf _ ih => exact .ask f hf ih

theorem exactBudget (mon : MonoPrice cost) (w : Witness R S) :
    Solve Q cost M X (Closed R S) (fun _ => False) q ↔ Split Q cost M X q :=
  ⟨fun t => freeze mon w t (fun _ h => h), fun u => compilePlan u _⟩

/- Fixed nonnegative prices for a list of (resource predicate, weight) records.
    Each resource record occurs once, regardless of how many rows need it. -/
open Classical in
noncomputable def price (rs : List (Region A × Nat)) (X : Region A) : Nat :=
  match rs with
  | [] => 0
  | (use,w) :: tail => (if ∃ a, X a ∧ use a then w else 0) + price tail X

theorem sharedMono (rs : List (Region A × Nat)) : MonoPrice (price rs) := by
  classical
  intro X Y sub
  induction rs with
  | nil => simp [price]
  | cons r tail ih =>
    obtain ⟨use,w⟩ := r
    simp only [price]
    apply Nat.add_le_add _ ih
    split
    · rename_i ex
      obtain ⟨a,x,u⟩ := ex
      rw [if_pos (show ∃ b, Y b ∧ use b from ⟨a,sub a x,u⟩)]
      exact Nat.le_refl _
    · exact Nat.zero_le _

theorem grouping (p : Presentation R S h s) (cap : h ≤ 2*s)
    (rs : List (Region A × Nat)) :
    Solve Q (price rs) M X (Closed R S) (fun _ => False) q ↔ Split Q (price rs) M X q :=
  exactBudget (sharedMono rs) (heightSuffices p cap)
end Field
