import Short
import Tight
import Bridge
namespace Chain
variable {t p b : Nat → Nat} {a M z l u f : Nat} {m q : Bool}

/-- Finite budget decision procedure, independent of the Python tables.
    One unit of fuel per split or test. -/
def check (m : Bool) (t p b : Nat → Nat) (a M : Nat) :
    Nat → Nat → Nat → Nat → Bool → Bool
  | 0, _, _, _, _ => false
  | f+1, l, u, z, q =>
    decide (z ≤ M) && (
      (List.range u).all (fun i => decide (l ≤ i → z+p i ≤ M)) ||
      (List.range u).any (fun k => decide (l ≤ k) &&
        check m t p b a M f l k (z+t k) (q && m) &&
        check m t p b a M f (k+1) u (z+t k) (q && m)) ||
      (q && (List.range u).any (fun k => decide (l < k) &&
        check m t p b a M f l k (z+a+b k) false &&
        check m t p b a M f k u (z+a+b k) false)))

theorem checked (fuel : u-l < f) :
    check m t p b a M f l u z q = true ↔ Win m t p b a M l u z q := by
  induction f generalizing l u z q with
  | zero => omega
  | succ f ih =>
    simp only [check,Bool.and_eq_true,Bool.or_eq_true,List.all_eq_true,
      List.any_eq_true,List.mem_range,decide_eq_true_eq]
    constructor
    · rintro ⟨pay,(ok|⟨k,hi,⟨lo,L⟩,R⟩)|⟨eq,k,hi,⟨lo,L⟩,R⟩⟩
      · exact .stop pay (fun i x y => ok i y x)
      · exact .read k lo hi ((ih (by omega)).mp L) ((ih (by omega)).mp R)
      · subst q
        exact .ask k lo hi ((ih (by omega)).mp L) ((ih (by omega)).mp R)
    · intro g
      refine ⟨paid g,?_⟩
      cases g with
      | stop _ pay => exact .inl (.inl (fun i x y => pay i y x))
      | read k lo hi L R =>
        exact .inl (.inr ⟨k,hi,⟨lo,(ih (by omega)).mpr L⟩,(ih (by omega)).mpr R⟩)
      | ask k lo hi L R =>
        exact .inr ⟨rfl,k,hi,⟨lo,(ih (by omega)).mpr L⟩,(ih (by omega)).mpr R⟩

theorem rawCheck {n : Nat} :
    check m t p b a M (n+1) 0 n 0 true = true ↔ root m t p b a M n 0 true :=
  (checked (by omega)).trans reduce.symm

def pairOK (t p b : Nat → Nat) (a n F A : Nat) :=
  check false t p b a F (n+1) 0 n 0 true &&
  !check false t p b a (F-1) (n+1) 0 n 0 true &&
  check true t p b a A (n+1) 0 n 0 true &&
  !check true t p b a (A-1) (n+1) 0 n 0 true

theorem pairSpec {n F A : Nat} (ok : pairOK t p b a n F A = true) :
    first t p b a 0 n = F ∧ mix t p b a 0 n = A := by
  simp only [pairOK,Bool.and_eq_true,Bool.not_eq_true'] at ok
  obtain ⟨⟨⟨g,h⟩,j⟩,k⟩ := ok
  have lem (m : Bool) (c : Nat) :
      check m t p b a c (n+1) 0 n 0 true = true ↔ val m t p b a 0 n true ≤ c :=
    (checked (by omega)).trans spec
  rw [lem] at g j
  have x := mt (lem false (F-1)).mpr (by simp [h])
  have y := mt (lem true (A-1)).mpr (by simp [k])
  unfold first mix
  omega
end Chain
