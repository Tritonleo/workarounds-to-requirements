import Scope

namespace Evidence.Shapes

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
    have pos : 0 < b.length := by
      cases b <;> simp_all
    simp only [List.length_cons]
    omega

theorem many {s : List Nat} {n : Nat} (all : ∀ i, i < n → i ∈ s) : n ≤ s.length := by
  simpa using shorter (b := s) (List.nodup_range n) (fun i hi => all i (List.mem_range.mp hi))

def yes : Nat → Bool := fun _ => true
def exceptAt (j i : Nat) := decide (i ≠ j)
def ans (i : Nat) (b : Nat → Bool) := (b i).toNat
def x (h : Nat → Nat) (i : Nat) := if i < h 0 then 1 else 0

/-- Bit zero waives one failed check. Each further yes waives a nested prefix.
    No coordinate beyond question k or test h(0) affects the decision. -/
def Need (k : Nat) (h : Nat → Nat) (b : Nat → Bool) (i : Nat) :=
  (i = h 0 ∧ b 0 = false) ∨ i < h k ∨
    ∃ j, j < k ∧ b (j+1) = false ∧ i < h j

def rules (k : Nat) (h : Nat → Nat) : Rules (Nat → Bool) Nat Nat :=
  ⟨ans,fun b i v => Need k h b i → v ≠ 0,fun _ => 1⟩

variable {k : Nat} {h : Nat → Nat}

def Decr (k : Nat) (h : Nat → Nat) := ∀ i j, i ≤ j → j ≤ k → h j ≤ h i

theorem under (d : Decr k h) (j : Nat) (le : j ≤ k) : h j ≤ h 0 :=
  d 0 j (Nat.zero_le j) le

theorem base (d : Decr k h) : Pass (rules k h) yes (x h) := by
  intro i need
  change Need k h yes i at need
  rcases need with ⟨_,bad⟩ | hi | ⟨_,_,bad,_⟩
  · simp [yes] at bad
  · simp [x,Nat.lt_of_lt_of_le hi (under d k (by omega))]
  · simp [yes] at bad

theorem flip {a : List Nat} {i : Nat} (no : i ∉ a) : Agree ans a yes (exceptAt i) := by
  intro j hj
  have ne : j ≠ i := by intro e; exact no (e ▸ hj)
  simp [ans,yes,exceptAt,ne]

theorem cost (k : Nat) (h : Nat → Nat) (s : List Nat) :
    price (rulesGame (rules k h)) s = s.length := by
  induction s with
  | nil => rfl
  | cons i s ih =>
    change 1 + price (rulesGame (rules k h)) s = _
    rw [ih, List.length_cons, Nat.add_comm]

theorem first (d : Decr k h) {a s : List Nat}
    (c : Cert (rulesGame (rules k h)) (yes,x h) a s) : 0 ∈ a := by
  apply Classical.byContradiction
  intro no
  have pass := ((union_iff _ (base d) a s).mp c _ (flip no)).1
  have need : Need k h (exceptAt 0) (h 0) := Or.inl ⟨rfl, by simp [exceptAt]⟩
  exact pass (h 0) need (by simp [x])

theorem at_least_one (d : Decr k h) (t : Nat) :
    ¬ Can (rulesGame (rules k h)) (yes,x h) 0 t := by
  rintro ⟨a,s,c,l,_⟩
  have hi := first d c
  cases a <;> simp_all

theorem needed (d : Decr k h) {a s : List Nat} (c : Cert (rulesGame (rules k h)) (yes,x h) a s)
    {j : Nat} (hj : j ≤ k) (cap : a.length ≤ j+1) :
    h j ≤ s.length := by
  have pl := (union_iff _ (base d) a s).mp c
  apply many
  intro i hi
  by_cases eq : j = k
  · subst j
    exact (pl yes (fun _ _ => rfl)).2 i ⟨0,fun good => good (Or.inr (Or.inl hi)) rfl⟩
  have miss : ∃ u, u ≤ j ∧ u+1 ∉ a := by
    apply Classical.byContradiction
    intro all
    have lower : j+2 ≤ a.length := by
      apply many
      intro u hu
      cases u with
      | zero => exact first d c
      | succ u => exact Classical.byContradiction fun no => all ⟨u,by omega,no⟩
    omega
  obtain ⟨u,le,no⟩ := miss
  have need : Need k h (exceptAt (u+1)) i := Or.inr (Or.inr
    ⟨u, by omega, by simp [exceptAt], Nat.lt_of_lt_of_le hi (d u j le hj)⟩)
  exact (pl _ (flip no)).2 i ⟨0,fun good => good need rfl⟩

theorem enough (d : Decr k h) {j : Nat} (hj : j ≤ k) :
    Cert (rulesGame (rules k h)) (yes,x h) (List.range (j+1)) (List.range (h j)) := by
  apply (union_iff _ (base d) _ _).mpr
  intro b same
  have yeses : ∀ i, i ≤ j → b i = true := by
    intro i hi
    have eq : ans i yes = ans i b := same i (List.mem_range.mpr (by omega))
    cases hb : b i <;> simp_all [ans,yes]
  have short : ∀ i, Need k h b i → i < h j := by
    intro i need
    rcases need with ⟨_,bad⟩ | hi | ⟨u,lt,bad,hi⟩
    · rw [yeses 0 (by omega)] at bad
      contradiction
    · exact Nat.lt_of_lt_of_le hi (d j k hj (by omega))
    · have le : j ≤ u := by
        apply Classical.byContradiction
        intro no
        rw [yeses (u+1) (by omega)] at bad
        contradiction
      exact Nat.lt_of_lt_of_le hi (d j u le (by omega))
  constructor
  · intro i need
    simp [x,Nat.lt_of_lt_of_le (short i need) (under d j hj)]
  · rintro i ⟨v,bad⟩
    apply List.mem_range.mpr
    exact Classical.byContradiction (fun no => bad (fun need => False.elim (no (short i need))))

/-- Every nonincreasing finite sequence occurs, including plateaux and arbitrary cliffs. -/
theorem frontier (d : Decr k h) {j : Nat} (hj : j ≤ k) (t : Nat) :
    Can (rulesGame (rules k h)) (yes,x h) (j+1) t ↔ h j ≤ t := by
  constructor
  · rintro ⟨a,s,c,l,b⟩
    rw [cost] at b
    exact Nat.le_trans (needed d c hj l) b
  · intro ht
    exact ⟨_,_,enough d hj,by simp,by rw [cost,List.length_range]; exact ht⟩

end Evidence.Shapes
