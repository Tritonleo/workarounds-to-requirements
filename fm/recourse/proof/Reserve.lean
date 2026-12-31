import Uniform
namespace Paid
open Field
variable {A B : Type}

inductive Questions (A : Type) where
 | leaf
 | split (f : A → Bool) (left right : Questions A)

variable {Q : (A → Bool) → Prop} {fee : (A → Bool) → Nat}
    {T : Region A → Nat} {w l : A → Nat} {K X : Region A} {q z M : Nat}

/-- Test cost and residual charge are shared along a path. Storage cost has
    been set aside. The same K must work on both sides of every question. -/
def Meets (fee : (A → Bool) → Nat) (T : Region A → Nat) (w l : A → Nat)
    (M : Nat) : Questions A → Region A → Nat → Region A → Prop
 | .leaf, X, z, K =>
    ∃ h, h ≤ M ∧ Sub (Expensive X l h) K ∧
      ∀ i, X i → z+T (Expensive X w h)+h ≤ M
 | .split f a b, X, z, K =>
    Meets fee T w l M a (Part X f false) (z+fee f) K ∧
    Meets fee T w l M b (Part X f true) (z+fee f) K

def Legal (Q : (A → Bool) → Prop) : Questions A → Nat → Prop
 | .leaf, _ => True
 | .split _ _ _, 0 => False
 | .split f a b, q+1 => Q f ∧ Legal Q a q ∧ Legal Q b q

theorem warmEq (order : ∀ i, w i ≤ l i) (cover : Sub (Expensive X l h) K) :
    Expensive X (priceAt K w l) h = Expensive X w h := by
  classical
  funext i
  apply propext
  unfold Expensive priceAt
  by_cases ki : K i
  · rw [if_pos ki]
  · rw [if_neg ki]
    constructor
    · intro h
      exact False.elim (ki (cover i h))
    · exact fun h => ⟨h.1,Nat.lt_of_lt_of_le h.2 (order i)⟩

theorem asTree (order : ∀ i, w i ≤ l i) :
    Plan Q fee T K (priceAt K w l) M X z q ↔
    ∃ tree, Legal Q tree q ∧ Meets fee T w l M tree X z K := by
  classical
  constructor
  · intro plan
    induction plan with
    | @leaf X z q h sub price =>
      refine ⟨.leaf,trivial,?_⟩
      rw [Meets]
      by_cases some : ∃ i, X i
      · obtain ⟨i,hi⟩ := some
        have bound := price i hi
        have cover : Sub (Expensive X l h) K := by
          rintro j ⟨hj,high⟩
          by_cases k : K j
          · exact k
          · exact sub j ⟨hj,by simpa [priceAt,k] using high⟩
        rw [warmEq order cover] at price
        exact ⟨h,by omega,cover,price⟩
      · exact ⟨0,Nat.zero_le _,fun i x => False.elim (some ⟨i,x.1⟩),
          fun i x => False.elim (some ⟨i,x⟩)⟩
    | fork f ok _ ih =>
      obtain ⟨a,la,ma⟩ := ih false
      obtain ⟨b,lb,mb⟩ := ih true
      exact ⟨.split f a b,⟨ok,la,lb⟩,ma,mb⟩
  · rintro ⟨tree,leg,ok⟩
    induction tree generalizing X z q with
    | leaf =>
      obtain ⟨h,_,sub,cost⟩ := ok
      apply Plan.leaf h
      · rw [warmEq order sub]
        exact fun i hi => sub i ⟨hi.1,Nat.lt_of_lt_of_le hi.2 (order i)⟩
      · rw [warmEq order sub]
        exact cost
    | split f a b left right =>
      cases q with
      | zero => exact False.elim leg
      | succ n =>
        rw [Legal] at leg
        rw [Meets] at ok
        apply Plan.fork f leg.1
        intro v
        cases v
        · exact left leg.2.1 ok.1
        · exact right leg.2.2 ok.2

theorem largest (p : Nat → Prop) (m : Nat) (ex : ∃ n, n ≤ m ∧ p n) :
    ∃ h, h ≤ m ∧ p h ∧ ∀ n, n ≤ m → p n → n ≤ h := by
  classical
  induction m with
  | zero =>
    obtain ⟨n,le,ok⟩ := ex
    exact ⟨n,le,ok,fun _ _ _ => by omega⟩
  | succ m ih =>
    by_cases top : p (m+1)
    · exact ⟨m+1,Nat.le_refl _,top,fun _ h _ => h⟩
    · have down : ∀ j, j ≤ m+1 → p j → j ≤ m := by
        intro j b h
        have ne : j ≠ m+1 := fun eq => top (eq ▸ h)
        omega
      obtain ⟨n,le,ok⟩ := ex
      obtain ⟨h,b,v,all⟩ := ih ⟨n,down n le ok,ok⟩
      exact ⟨h,by omega,v,fun j l x => all j (down j l x) x⟩

/-- For one fixed question tree and suffix budget, all feasible retention
    choices form a principal filter. The statement even allows overlapping
    subproblems. Neither an additive storage price nor a size bound is needed. -/
theorem principal {tree : Questions A} (ok : Meets fee T w l M tree X z K) :
    ∃ J, ∀ H, Meets fee T w l M tree X z H ↔ Sub J H := by
  induction tree generalizing X z with
  | leaf =>
    obtain ⟨h,b,_,v⟩ := ok
    obtain ⟨u,bd,yes,hi⟩ := largest
      (fun y => ∀ i, X i → z+T (Expensive X w y)+y ≤ M) M ⟨h,b,v⟩
    refine ⟨Expensive X l u,?_⟩
    intro H
    rw [Meets]
    constructor
    · rintro ⟨s,le,sub,paid⟩ i ⟨xi,gt⟩
      have := hi s le paid
      exact sub i ⟨xi,by omega⟩
    · exact fun sub => ⟨u,bd,sub,yes⟩
  | split f a b left right =>
    rw [Meets] at ok
    obtain ⟨L,lft⟩ := left ok.1
    obtain ⟨R,rgt⟩ := right ok.2
    refine ⟨fun i => L i ∨ R i,?_⟩
    intro H
    rw [Meets,lft,rgt]
    exact ⟨fun h i e => e.elim (h.1 i) (h.2 i), fun h =>
      ⟨fun i e => h i (.inl e),fun i e => h i (.inr e)⟩⟩

theorem factor {F : World A B → Prop} (joint : Joint F) (mon : MonoPrice T)
    (order : ∀ i, w i ≤ l i) :
    Game true Q fee T K (priceAt K w l) M X F (EmptyR A) z q ↔
    ∃ tree, Legal Q tree q ∧ Meets fee T w l M tree X z K :=
  (normalForm mon joint).trans (asTree order)
end Paid
