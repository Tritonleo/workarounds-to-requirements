import Model
import Paid
/- A prefix is the number of initial failing rows. Raw keeps the two hidden
   inputs separate. There is no interval restriction on either choice of probe.
   Nonnegative costs are charged for every probe. Post is the unrestricted
   completion tree of the general model. -/
namespace Chain
open Paid Field

def pref (j : Nat) : World Nat Unit := fun i _ => i < j
def worlds (W : Region Nat) (D : World Nat Unit) := ∃ j, W j ∧ D = pref j
def left (X : Region Nat) (k : Nat) : Region Nat := fun i => X i ∧ i < k
def right (X : Region Nat) (k : Nat) : Region Nat := fun i => X i ∧ k ≤ i

inductive Raw (m : Bool) (t p b : Nat → Nat) (a M : Nat) :
    Region Nat → Region Nat → Nat → Bool → Prop where
 | stop {X W z q} : z ≤ M →
    (∀ i, X i → Post true p M i () (worlds W) z) → Raw m t p b a M X W z q
 | read {X W z q} (k : Nat) :
    Raw m t p b a M X (left W (k+1)) (z+t k) (q && m) →
    Raw m t p b a M X (right W (k+1)) (z+t k) (q && m) → Raw m t p b a M X W z q
 | ask {X W z} (k : Nat) :
    Raw m t p b a M (left X k) W (z+a+b k) false →
    Raw m t p b a M (right X k) W (z+a+b k) false → Raw m t p b a M X W z true

variable {m q : Bool} {t p b : Nat → Nat} {a M z l u : Nat} {X W : Region Nat}

theorem restrictRaw (run : Raw m t p b a M X W z q) :
    ∀ l u c v, l ≤ u → c ≤ z → (q = true → v = true) →
    (∀ i, l ≤ i → i < u → X i) → (∀ j, l ≤ j → j ≤ u → W j) →
    Win m t p b a M l u c v := by
  induction run with
  | @stop X W z q paid post =>
    intro l u c v _ le _ targets ws
    refine .stop (by omega) ?_
    intro i lo hi
    have d : worlds W (pref i) := ⟨i,ws i lo (by omega),rfl⟩
    have e : worlds W (pref (i+1)) := ⟨i+1,ws _ (by omega) hi,rfl⟩
    have need := mustBuy (post i (targets i lo hi)) d e
      (by unfold pref; omega)
      (by intro x y ne; cases y; simp at ne; unfold pref; omega)
    omega
  | @read X W z q k _ _ pl pr =>
    intro l u c v size le free targets ws
    have avail : (q && m) = true → (v && m) = true := by
      simp only [Bool.and_eq_true]; exact fun h => ⟨free h.1,h.2⟩
    by_cases lo : l ≤ k
    · by_cases hi : k < u
      · apply Win.read k lo hi
        · exact pl _ _ _ _ lo (by omega) avail
            (fun i g h => targets i g (by omega)) (fun j g h => ⟨ws j g (by omega),by omega⟩)
        · exact pr _ _ _ _ hi (by omega) avail
            (fun i g h => targets i (by omega) h) (fun j g h => ⟨ws j (by omega) h,g⟩)
      · exact pl _ _ _ _ size (by omega) (fun h => free (Bool.and_eq_true _ _ |>.mp h).1)
          targets (fun j g h => ⟨ws j g h,by omega⟩)
    · exact pr _ _ _ _ size (by omega) (fun h => free (Bool.and_eq_true _ _ |>.mp h).1)
        targets (fun j g h => ⟨ws j g h,by omega⟩)
  | @ask X W z k _ _ pl pr =>
    intro l u c v size le free targets ws
    obtain rfl := free rfl
    by_cases lo : l < k
    · by_cases hi : k < u
      · apply Win.ask k lo hi
        · exact pl _ _ _ _ (by omega) (by omega) (by simp)
            (fun i g h => ⟨targets i g (by omega),h⟩) (fun j g h => ws j g (by omega))
        · exact pr _ _ _ _ (by omega) (by omega) (by simp)
            (fun i g h => ⟨targets i (by omega) h,g⟩) (fun j g h => ws j (by omega) h)
      · exact pl _ _ _ _ size (by omega) (by simp)
          (fun i g h => ⟨targets i g h,by omega⟩) ws
    · exact pr _ _ _ _ size (by omega) (by simp)
        (fun i g h => ⟨targets i g h,by omega⟩) ws

def Inside (X W : Region Nat) (l u : Nat) :=
  ∀ i j k, X i → W j → W k → j ≤ i → i < k → l ≤ i ∧ i < u

theorem expandWin (run : Win m t p b a M l u z q) :
    ∀ X W, Inside X W l u → Raw m t p b a M X W z q := by
  induction run with
  | @stop l u z q paid ok =>
    intro X W inv
    refine .stop paid ?_
    intro i hi
    by_cases mem : l ≤ i ∧ i < u
    · exact direct (ok _ mem.1 mem.2)
    · refine .done (fun _ _ => paid) ?_
      rintro D E ⟨j,hj,rfl⟩ ⟨k,hk,rfl⟩
      unfold pref
      constructor
      · intro a
        exact Nat.lt_of_not_le (fun b => mem (inv _ _ _ hi hk hj b a))
      · intro a
        exact Nat.lt_of_not_le (fun b => mem (inv _ _ _ hi hj hk b a))
  | read x _ _ _ _ pl pr =>
    intro X W inv
    apply Raw.read x
    · apply pl
      rintro i j k xi ⟨wj,_⟩ ⟨wk,hk⟩ hj h
      exact ⟨(inv i j k xi wj wk hj h).1,by omega⟩
    · apply pr
      rintro i j k xi ⟨wj,lo⟩ ⟨wk,_⟩ hj h
      exact ⟨by omega,(inv i j k xi wj wk hj h).2⟩
  | ask x _ _ _ _ pl pr =>
    intro X W inv
    apply Raw.ask x
    · apply pl
      rintro i j k ⟨xi,hx⟩ wj wk hj h
      exact ⟨(inv i j k xi wj wk hj h).1,hx⟩
    · apply pr
      rintro i j k ⟨xi,hx⟩ wj wk hj h
      exact ⟨hx,(inv i j k xi wj wk hj h).2⟩

def root (m : Bool) (t p b : Nat → Nat) (a M n z : Nat) (q : Bool) :=
  Raw m t p b a M (fun i => i < n) (fun j => j ≤ n) z q

theorem reduce {n : Nat} : root m t p b a M n z q ↔ Win m t p b a M 0 n z q := by
  constructor
  · intro h
    exact restrictRaw h _ _ _ _ (by omega) (by omega) id (fun _ _ b => b) (fun _ _ b => b)
  · intro h
    exact expandWin h _ _ (fun i _ _ hi _ _ _ _ => ⟨Nat.zero_le i,hi⟩)

end Chain
