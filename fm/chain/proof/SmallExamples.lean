import Check
namespace Chain.Small
open Example
def a4 (i : Nat) := if i=0 then 3 else if i=1 then 0 else 2
def a5 (i : Nat) := if i=2 then 0 else 1
def p6 (i : Nat) := if i < 4 then 4 else 1
def feeExample (i : Nat) := if i=2 ∨ i=4 then 1 else 2

set_option maxRecDepth 8000
set_option maxHeartbeats 3000000

theorem tight4 :
    first a4 (flat 9) zero 1 0 4 = 4 ∧ mix a4 (flat 9) zero 1 0 4 = 3 :=
  pairSpec (by decide)

theorem tight5 :
    first a5 (flat 4) zero 0 0 5 = 2 ∧ mix a5 (flat 4) zero 0 0 5 = 1 :=
  pairSpec (by decide)

theorem tight6 :
    first a5 p6 zero 0 0 6 = 2 ∧ mix a5 p6 zero 0 0 6 = 1 :=
  pairSpec (by decide)

theorem rising :
    gap feeExample (flat 6) zero 0 0 6 = 0 ∧ gap feeExample (flat 6) zero 1 0 6 = 1 ∧
    gap feeExample (flat 6) zero 2 0 6 = 0 := by
  have x := pairSpec (show pairOK feeExample (flat 6) zero 0 6 4 4 = true by decide)
  have y := pairSpec (show pairOK feeExample (flat 6) zero 1 6 5 4 = true by decide)
  have z := pairSpec (show pairOK feeExample (flat 6) zero 2 6 5 5 = true by decide)
  unfold gap; omega
end Chain.Small
