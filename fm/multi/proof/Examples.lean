import Checker
namespace Multi.Examples
open Family
set_option maxRecDepth 8000
set_option maxHeartbeats 3000000

def five (i : Nat) := if i=2 then 0 else 1
def six (i : Nat) := if i=2 ∨ i=4 then 1 else 2

/-- A fixed price table can lose its separation with one more allowed question. -/
theorem hump :
    (val false five (flat 3) (flat 0) 0 5 0 = 2 ∧ val true five (flat 3) (flat 0) 0 5 0 = 2) ∧
    (val false five (flat 3) (flat 0) 0 5 1 = 2 ∧ val true five (flat 3) (flat 0) 0 5 1 = 1) ∧
    (val false five (flat 3) (flat 0) 0 5 2 = 1 ∧ val true five (flat 3) (flat 0) 0 5 2 = 1) :=
  ⟨pairSpec (by decide),pairSpec (by decide),pairSpec (by decide)⟩

/-- With positive fees, even unlimited question rights need not equalize the modes. -/
theorem plateau {q : Nat} (h : 5 ≤ q) :
    val false six (flat 6) (flat 1) 0 6 q = 5 ∧ val true six (flat 6) (flat 1) 0 6 q = 4 := by
  rw [saturation (q:=5) (by decide) h,saturation (m:=true) (q:=5) (by decide) h]
  exact pairSpec (by decide)
end Multi.Examples
