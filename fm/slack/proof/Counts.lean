import Evidence
namespace Counts
open Evidence

abbrev Bits := Nat → Bool

def flip (x : Bits) := fun i => !(x i)

theorem split_count (x : Bits) (s : List Nat) :
    s.countP x + s.countP (flip x) = s.length := by
  induction s with
  | nil => rfl
  | cons i s ih =>
    simp only [List.countP_cons,List.length_cons]
    have := show flip x i = !(x i) from rfl
    rw [this]
    cases x i <;> simp <;> omega

theorem shorter {a b : List Nat} (ha : a.Nodup) (sub : ∀ i, i ∈ a → i ∈ b) :
    a.length ≤ b.length := by
  induction a generalizing b with
  | nil => simp
  | cons x xs ih =>
    obtain ⟨notin,rest⟩ := List.nodup_cons.mp ha
    have hx := sub x (by simp)
    have lower := ih (b := b.erase x) rest (by
      intro i hi
      have ne : i ≠ x := fun e => notin (e ▸ hi)
      exact (List.mem_erase_of_ne ne).mpr (sub i (by simp [hi])))
    rw [List.length_erase_of_mem hx] at lower
    have pos : 0 < b.length := by cases b <;> simp_all
    simp only [List.length_cons]
    omega

def mark (a : List Nat) (i : Nat) := decide (i ∈ a)
def yes (a : List Nat) (x : Bits) := fun i => mark a i && x i

theorem known (s a : List Nat) (x : Bits) (nd : s.Nodup) :
    s.countP (yes a x) + s.countP (yes a (flip x)) ≤ a.length := by
  have eq : s.countP (yes a x) + s.countP (yes a (flip x)) = s.countP (mark a) := by
    induction s with
    | nil => rfl
    | cons i s ih =>
      have h := ih (List.nodup_cons.mp nd).2
      simp only [List.countP_cons]
      have e : yes a x i = (mark a i && x i) := rfl
      have d : yes a (flip x) i = (mark a i && !(x i)) := rfl
      rw [e,d]
      cases mark a i <;> cases x i <;> simp <;> omega
  rw [eq,List.countP_eq_length_filter]
  apply shorter ((List.filter_sublist _).nodup nd)
  intro i hi
  simpa [mark] using (List.mem_filter.mp hi).2

theorem extend (s a : List Nat) (x : Bits) (nd : s.Nodup) (k : Nat)
    (lo : s.countP (yes a x) ≤ k) (hi : k + s.countP (yes a (flip x)) ≤ s.length) :
    ∃ z : Bits, s.countP z = k ∧ ∀ i, i ∈ a → x i = z i := by
  induction s generalizing k with
  | nil =>
    have hk : k = 0 := by simpa using hi
    subst k
    exact ⟨x,rfl,fun _ _ => rfl⟩
  | cons i s ih =>
    obtain ⟨miss,rest⟩ := List.nodup_cons.mp nd
    simp only [List.countP_cons,List.length_cons] at lo hi
    have select : ∃ b : Bool, ∃ l : Nat, (i ∈ a → x i = b) ∧
        l + (if b then 1 else 0) = k ∧
        s.countP (yes a x) ≤ l ∧ l + s.countP (yes a (flip x)) ≤ s.length := by
      by_cases h : i ∈ a
      · cases e : x i
        · refine ⟨false,k,fun _ => rfl,rfl,?_⟩
          simp [yes,mark,h,flip,e] at lo hi ⊢
          omega
        · refine ⟨true,k-1,fun _ => rfl,?_⟩
          simp [yes,mark,h,flip,e] at lo hi ⊢
          omega
      · simp only [yes,mark,decide_eq_false h,Bool.false_and] at lo hi
        by_cases he : s.countP (yes a x) = k
        · refine ⟨false,k,fun z => False.elim (h z),rfl,Nat.le_of_eq he,?_⟩
          have len : s.countP (yes a x) + s.countP (yes a (flip x)) ≤ s.length := by
            have m := known s (s.filter (mark a)) x rest
            have tr : ∀ y, s.countP (yes (s.filter (mark a)) y) = s.countP (yes a y) := by
              intro y
              apply List.countP_congr
              intro j hj
              simp [yes,mark,hj]
            rw [tr,tr] at m
            exact Nat.le_trans m (List.length_filter_le _ _)
          omega
        · refine ⟨true,k-1,fun z => False.elim (h z),?_⟩
          change s.countP (yes a x) + _ ≤ k at lo
          change k + (s.countP (yes a (flip x)) + _) ≤ s.length + 1 at hi
          simp at lo hi ⊢
          omega
    obtain ⟨b,l,copy,total,low,high⟩ := select
    obtain ⟨z,value,keep⟩ := ih rest l low high
    let v := fun j => if j=i then b else z j
    have eq : s.countP v = s.countP z := by
      apply List.countP_congr
      intro j hj
      have ne : j ≠ i := by intro e; exact miss (e ▸ hj)
      simp [v,ne]
    refine ⟨v,?_,?_⟩
    · rw [List.countP_cons,eq,value]
      simpa [v] using total
    · intro j hj
      by_cases e : j=i
      · subst j
        simpa [v] using copy hj
      · simpa [v,e] using keep j hj

theorem count_take {s : List Nat} {x z : Bits} {k : Nat} (nd : s.Nodup)
    (le : k ≤ s.countP x)
    (same : ∀ i, i ∈ (s.filter x).take k → x i = z i) : k ≤ s.countP z := by
  have e : ((s.filter x).take k).length = k := by
    rw [List.countP_eq_length_filter] at le
    exact (List.length_take _ _).trans (Nat.min_eq_left le)
  have sub : ∀ i, i ∈ (s.filter x).take k → i ∈ s.filter z := by
    intro i hi
    obtain ⟨m,t⟩ := List.mem_filter.mp (List.mem_of_mem_take hi)
    exact List.mem_filter.mpr ⟨m,(same i hi).symm.trans t⟩
  rw [List.countP_eq_length_filter,← e]
  exact shorter ((List.take_sublist _ _).nodup ((List.filter_sublist _).nodup nd)) sub

end Counts
