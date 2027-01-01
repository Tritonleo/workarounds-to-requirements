import Blocks
import Budget
namespace Multi
variable {t p b : Nat → Nat} {q M z l u f : Nat} {m : Bool}

/-- Finite budget decision procedure, independent of the Python tables.
    One unit of fuel per split or test. -/
def check (m : Bool) (t p b : Nat → Nat) (M : Nat) :
    Nat → Nat → Nat → Nat → Nat → Bool
  | 0, _, _, _, _ => false
  | f+1, l, u, z, q =>
    decide (z ≤ M) && (
      (List.range u).all (fun i => decide (l ≤ i → z+p i ≤ M)) ||
      (List.range u).any (fun k => decide (l ≤ k) &&
        check m t p b M f l k (z+t k) (leftQ m q) &&
        check m t p b M f (k+1) u (z+t k) (leftQ m q)) ||
      (decide (0 < q) && (List.range u).any (fun k => decide (l < k) &&
        check m t p b M f l k (z+b k) (q-1) &&
        check m t p b M f k u (z+b k) (q-1))))

theorem checked (fuel : u-l < f) :
    check m t p b M f l u z q = true ↔ Win m t p b M l u z q := by
  induction f generalizing l u z q with
  | zero => omega
  | succ f ih =>
    simp only [check,Bool.and_eq_true,Bool.or_eq_true,List.all_eq_true,
      List.any_eq_true,List.mem_range,decide_eq_true_eq]
    constructor
    · rintro ⟨pay,(ok|⟨k,hi,⟨lo,L⟩,R⟩)|⟨eq,k,hi,⟨lo,L⟩,R⟩⟩
      · exact .stop pay (fun i x y => ok i y x)
      · exact .test k lo hi ((ih (by omega)).mp L) ((ih (by omega)).mp R)
      · cases q with
        | zero => omega
        | succ q => exact .ask k lo hi ((ih (by omega)).mp L) ((ih (by omega)).mp R)
    · intro g
      refine ⟨paid g,?_⟩
      cases g with
      | stop _ pay => exact .inl (.inl (fun i x y => pay i y x))
      | test k lo hi L R =>
        exact .inl (.inr ⟨k,hi,⟨lo,(ih (by omega)).mpr L⟩,(ih (by omega)).mpr R⟩)
      | ask k lo hi L R =>
        exact .inr ⟨by omega,k,hi,⟨lo,(ih (by omega)).mpr L⟩,(ih (by omega)).mpr R⟩

theorem rawCheck {n : Nat} :
    check m t p b M (n+1) 0 n 0 q = true ↔ root m t p b M n 0 q :=
  (checked (by omega)).trans reduce.symm

def pairOK (t p b : Nat → Nat) (q n F A : Nat) :=
  check false t p b F (n+1) 0 n 0 q &&
  !check false t p b (F-1) (n+1) 0 n 0 q &&
  check true t p b A (n+1) 0 n 0 q &&
  !check true t p b (A-1) (n+1) 0 n 0 q

theorem pairSpec {n F A : Nat} (ok : pairOK t p b q n F A = true) :
    val false t p b 0 n q = F ∧ val true t p b 0 n q = A := by
  simp only [pairOK,Bool.and_eq_true,Bool.not_eq_true'] at ok
  obtain ⟨⟨⟨g,h⟩,j⟩,k⟩ := ok
  have lem (m : Bool) (c : Nat) :
      check m t p b c (n+1) 0 n 0 q = true ↔ val m t p b 0 n q ≤ c :=
    (checked (by omega)).trans spec
  rw [lem] at g j
  have x := mt (lem false (F-1)).mpr (by simp [h])
  have y := mt (lem true (A-1)).mpr (by simp [k])
  omega
end Multi
