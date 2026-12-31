import Protocol
namespace Field
variable {A B : Type} {Q : (A → Bool) → Prop} {M q e : Nat}
  {X P : Region A} {W : World A B → Prop}
  {c f : Region A → Nat} {R : A → A → Prop} {S : B → B → Prop}

theorem transportCost (close : ∀ Y, f Y ≤ c Y + e) (t : Solve Q c M X W P q) :
    Solve Q f (M+e) X W P q := by
  induction t with
  | done price cert =>
    exact .done (fun a ha D hd =>
      Nat.le_trans (close _) (Nat.add_le_add_right (price a ha D hd) e)) cert
  | readRows Y _ ih => exact .readRows Y ih
  | ask g h _ ih => exact .ask g h ih

theorem transportSplit (close : ∀ Y, f Y ≤ c Y + e) (t : Split Q c M X q) :
    Split Q f (M+e) X q := by
  induction t with
  | leaf pay =>
    exact .leaf (fun a ha => Nat.le_trans (close _) (Nat.add_le_add_right (pay a ha) e))
  | fork g h _ ih => exact .fork g h ih

/-- f can be nonmonotone. The error premise is simultaneous over all subsets.
    No stochastic extrapolation from medians is implicit here. -/
theorem robustGrouping (model : MonoPrice c) (w : Witness R S)
    (over : ∀ Y, c Y ≤ f Y + e) (under : ∀ Y, f Y ≤ c Y + e)
    (feasible : Solve Q f M X (Closed R S) (fun _ => False) q) :
    Split Q f (M+2*e) X q := by
  have approx : Solve Q c (M+e) X (Closed R S) (fun _ => False) q :=
    transportCost over feasible
  have plan := (exactBudget model w).mp approx
  rw [show M+2*e=M+e+e by omega]
  exact transportSplit under plan
end Field
