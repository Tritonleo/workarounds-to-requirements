import Boundary
namespace Counts
open Evidence

abbrev Rule := Nat → Bool
def flat (f : Rule) (l u : Nat) := ∀ i, l ≤ i → i ≤ u → f i = f l
def sym (s : List Nat) (f : Rule) := ballot (fun x => f (s.countP x))

/-- Quantifying over every sufficient list is equivalent to comparing against
    its minimum length. All tests in this restricted class have fixed output. -/
def Within (s : List Nat) (f : Rule) (r : Nat) :=
  ∃ p, Sound (sym s f) p ∧ ∀ x a, Qonly (sym s f) x a →
     (run (sym s f) x p).a.length ≤ a.length + r

def allPlan (s : List Nat) (f : Rule) : Plan Nat Unit :=
  match s with
  | [] => .done (f 0)
  | i :: rest => .ask i (fun a => allPlan rest (fun n => f (n+a)))

theorem counts_all (s : List Nat) (f : Rule) (h : Bits → Bool) (x : Bits) :
    (run (ballot h) x (allPlan s f)).a.length = s.length ∧
    (run (ballot h) x (allPlan s f)).y = f (s.countP x) := by
  induction s generalizing f with
  | nil => simp [allPlan,run]
  | cons i s ih =>
    have e := ih (fun n => f (n+(x i).toNat))
    simp only [allPlan,run,ballot,List.length_cons,List.countP_cons] at e ⊢
    have h' : (if x i then 1 else 0) = (x i).toNat := by cases x i <;> rfl
    rw [h']
    exact ⟨by rw [e.1],e.2⟩

theorem upper {f : Rule} {s : List Nat} {r : Nat} (nd : s.Nodup)
    (longest : ∀ a b, a ≤ b → b ≤ s.length → flat f a b → b ≤ a+r) :
    Within s f r := by
  refine ⟨allPlan s f,fun x => (counts_all s f (fun x => f (s.countP x)) x).2,?_⟩
  intro x a cert
  have e : (run (sym s f) x (allPlan s f)).a.length = s.length :=
    (counts_all s f (fun v => f (s.countP v)) x).1
  rw [e]
  let lo := s.countP (yes a x)
  let no := s.countP (yes a (flip x))
  have small : lo+no ≤ a.length := known _ _ _ nd
  by_cases enough : a.length ≥ s.length
  · omega
  have uniform : ∀ k, lo ≤ k → k ≤ s.length-no → f k = f (s.countP x) := by
    intro k left right
    obtain ⟨z,ek,same⟩ := extend s a x nd k left (by change k+no ≤ _; omega)
    have eq : f (s.countP z) = f (s.countP x) :=
      cert z (fun i hi => congrArg Bool.toNat (same i hi)) (fun _ => rfl)
    rw [ek] at eq
    exact eq
  have lim := longest lo (s.length-no) (by omega) (by omega) (by
    intro i hi le
    exact (uniform i hi le).trans (uniform lo (by omega) (by omega)).symm)
  omega

theorem compact {s : List Nat} (nd : s.Nodup) {f : Rule} {l u : Nat}
    (hf : flat f l u) (x : Bits) (lo : l ≤ s.countP x) (hi : s.countP x ≤ u)
    (le : u ≤ s.length) :
    ∃ a, Qonly (sym s f) x a ∧ a.length + (u-l) ≤ s.length := by
  let a := (s.filter x).take l
  let b := (s.filter (flip x)).take (s.length-u)
  refine ⟨a++b,?_,?_⟩
  · intro z same _
    have hz : ∀ i, i ∈ a++b → x i = z i := by
      intro i h
      have e : (x i).toNat = (z i).toNat := same i h
      cases e1 : x i <;> cases e2 : z i <;> simp_all
    have lower := count_take (z:=z) nd lo (fun i h => hz i (List.mem_append.mpr (Or.inl h)))
    have fit : s.length-u ≤ s.countP (flip x) := by have := split_count x s; omega
    have neg := count_take (z:=flip z) nd fit (fun i h =>
      congrArg Bool.not (hz i (List.mem_append.mpr (Or.inr h))))
    have top : s.countP z ≤ u := by have := split_count z s; omega
    exact (hf _ lower top).trans (hf _ lo hi).symm
  · simp only [a,b,List.length_append,List.length_take]
    omega

theorem lower {f : Rule} {s : List Nat} {r l u j : Nat} (nd : s.Nodup)
    (span : flat f l u) (le : u ≤ s.length)
    (cut : j < s.length) (changeAt : f j ≠ f (j+1))
    (touch : (l ≤ j ∧ j ≤ u) ∨ (l ≤ j+1 ∧ j+1 ≤ u))
    (ok : Within s f r) : u-l ≤ r := by
  obtain ⟨p,hp,cap⟩ := ok
  obtain ⟨y,z,_,_,ey,ez,e⟩ := boundary (fun v => f (s.countP v)) p s nd (fun _ => false) j cut
  have full : s.length ≤ (run (sym s f) y p).a.length ∧
      s.length ≤ (run (sym s f) z p).a.length := by
    rcases e with e | both
    · change (run (sym s f) y p).y = (run (sym s f) z p).y at e
      rw [hp,hp] at e
      change f (s.countP y) = f (s.countP z) at e
      rw [ey,ez] at e
      exact False.elim (changeAt e)
    · exact both
  rcases touch with h | h
  · obtain ⟨a,c,short⟩ := compact nd span y (by omega) (by omega) le
    have bound := cap y a c
    omega
  · obtain ⟨a,c,short⟩ := compact nd span z (by omega) (by omega) le
    have bound := cap z a c
    omega

theorem exact_span {f : Rule} {s : List Nat} {r l u : Nat} (nd : s.Nodup)
    (span : flat f l u) (lu : l ≤ u) (le : u ≤ s.length)
    (longest : ∀ a b, a ≤ b → b ≤ s.length → flat f a b → b ≤ a+(u-l))
    (nonconstant : ¬flat f 0 s.length) : Within s f r ↔ u-l ≤ r := by
  constructor
  · intro ok
    by_cases e : u < s.length
    · have ch : f u ≠ f (u+1) := by
        intro he
        have big := longest l (u+1) (by omega) e (by
          intro i left right
          by_cases hi : i ≤ u
          · exact span i left hi
          · rw [show i=u+1 by omega,← he,span u lu (by omega)])
        omega
      exact lower nd span le e ch (Or.inl ⟨lu,by omega⟩) ok
    · have pos : l > 0 := by
        apply Classical.byContradiction
        intro h
        have hl : l = 0 := by omega
        have hu : u = s.length := by omega
        exact nonconstant (hl ▸ hu ▸ span)
      have ch : f (l-1) ≠ f (l-1+1) := by
        intro he
        rw [show l-1+1=l by omega] at he
        have big := longest (l-1) u (by omega) le (by
          intro i left right
          by_cases hi : l ≤ i
          · exact (span i hi right).trans he.symm
          · rw [show i=l-1 by omega])
        omega
      exact lower nd span le (by omega) ch (Or.inr ⟨by omega,by omega⟩) ok
  · intro hr
    exact upper nd (fun a b ab bm h => Nat.le_trans (longest a b ab bm h) (by omega))

end Counts
