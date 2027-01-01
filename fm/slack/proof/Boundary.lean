import Counts
namespace Counts
open Evidence

def ballot (f : Bits → Bool) : Game Bits Nat Unit :=
  ⟨fun i x => (x i).toNat, fun _ _ => 0, f, fun _ => 0⟩

def patch (x : Bits) (i : Nat) (b : Bool) : Bits := fun j => if j=i then b else x j

theorem erase_count (x : Bits) {s : List Nat} {i : Nat} (hi : i ∈ s) :
    s.countP x = (s.erase i).countP x + (if x i then 1 else 0) := by
  induction s with
  | nil => contradiction
  | cons j s ih =>
    by_cases e : j=i
    · subst j
      simp [List.countP_cons]
    · rw [List.erase_cons_tail (by simpa using e)]
      have t := ih ((List.mem_cons.mp hi).resolve_left (Ne.symm e))
      rw [List.countP_cons,List.countP_cons]
      omega

def MatchOff (s : List Nat) (x y : Bits) := ∀ i, i ∉ s → y i = x i

private theorem empty (s : List Nat) (x : Bits) : s.countP (yes [] x) = 0 := by
  rw [List.countP_eq_zero]
  simp [yes,mark]

private theorem realize {s : List Nat} (nd : s.Nodup) (x : Bits) : ∀ l, l ≤ s.length → ∃ y, MatchOff s x y ∧ s.countP y = l := by
    intro l hl
    obtain ⟨y,hy,_⟩ := extend s [] x nd l (by simp [empty]) (by simpa [empty])
    let z := fun i => if i ∈ s then y i else x i
    have e : s.countP z = s.countP y := by
      apply List.countP_congr
      intro i hi
      simp [z,hi]
    exact ⟨z,fun i hi => by simp [z,hi],e.trans hy⟩

/-- For any algorithm and adjacent counts j,j+1, choose inputs with those counts
    whose labels coincide unless both paths ask every free bit. -/
theorem boundary (f : Bits → Bool) (p : Plan Nat Unit) (s : List Nat) (nd : s.Nodup)
    (x : Bits) (j : Nat) (limit : j < s.length) :
    ∃ y z : Bits, MatchOff s x y ∧ MatchOff s x z ∧
      s.countP y = j ∧ s.countP z = j+1 ∧
       ((run (ballot f) y p).y = (run (ballot f) z p).y ∨
       (s.length ≤ (run (ballot f) y p).a.length ∧
        s.length ≤ (run (ballot f) z p).a.length)) := by
  induction p generalizing s x j with
  | done label =>
    obtain ⟨y,a,b⟩ := realize nd x j (by omega)
    obtain ⟨z,c,d⟩ := realize nd x (j+1) limit
    exact ⟨y,z,a,c,b,d,Or.inl rfl⟩
  | test i k ih =>
    exact ih 0 s nd x j limit
  | ask i k ih =>
    by_cases small : s.length=1
    · obtain ⟨y,a,b⟩ := realize nd x j (by omega)
      obtain ⟨z,c,d⟩ := realize nd x (j+1) limit
      exact ⟨y,z,a,c,b,d,Or.inr (by simp [run,small])⟩
    by_cases hi : i ∈ s
    · let t := s.erase i
      have ht : t.length+1=s.length := by
        dsimp [t]
        rw [List.length_erase_of_mem hi]
        omega
      have pair : ∃ l, ∃ b : Bool, l<t.length ∧ l + (if b then 1 else 0) = j := by
        by_cases e : j<t.length
        · exact ⟨j,false,e,rfl⟩
        · exact ⟨j-1,true,by omega,by simp;omega⟩
      obtain ⟨l,b,low,sum⟩ := pair
      have ndt : t.Nodup := nd.erase i
      obtain ⟨y,z,a,c,e,d,rest⟩ := ih b.toNat t ndt (patch x i b) l low
      have off : ∀ u, MatchOff t (patch x i b) u → MatchOff s x u := by
        intro u ag h nh
        have ne : h ≠ i := by intro he;exact nh (he.symm ▸ hi)
        rw [ag h (fun h' => nh (List.erase_subset i s h'))]
        simp [patch,ne]
      have ey : y i=b := by simpa [patch] using a i nd.not_mem_erase
      have ez : z i=b := by simpa [patch] using c i nd.not_mem_erase
      refine ⟨y,z,off y a,off z c,?_,?_,?_⟩
      · rw [erase_count y hi,ey,e,sum]
      · rw [erase_count z hi,ez,d]
        omega
      · simp only [run,ballot,ey,ez,List.length_cons] at rest ⊢
        rcases rest with same|both
        · exact Or.inl same
        · exact Or.inr (by omega)
    · obtain ⟨y,z,a,c,e,d,rest⟩ := ih (x i).toNat s nd x j limit
      refine ⟨y,z,a,c,e,d,?_⟩
      simp only [run,ballot,a i hi,c i hi,List.length_cons] at rest ⊢
      rcases rest with same|both
      · exact Or.inl same
      · exact Or.inr (by omega)

end Counts
