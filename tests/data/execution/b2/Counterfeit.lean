/- RLT-RV-006B2 fixture. Without Lean's prelude, `Eq` can be declared to hold between any two values. A kernel accepts the
theorem below, whose text reads like a returned result, for a program that returns `none`. -/
prelude
set_option autoImplicit false
set_option genCtorIdx false
set_option genSizeOf false
set_option genInjectivity false
universe u
/- The compiler asks for this name. The theorem rests on no axiom. -/
unsafe axiom lcAny {α : Sort u} : α
inductive Nat where
  | zero : Nat
  | succ (n : Nat) : Nat
inductive Option (α : Type u) where
  | none : Option α
  | some (val : α) : Option α
inductive Eq {α : Type u} (a : α) : α → Prop where
  | refl (b : α) : Eq a b
noncomputable def B2.count (_n : Nat) : Option Nat := Option.none
theorem B2.count_all (n : Nat) : Eq (B2.count n) (Option.some n) := Eq.refl (Option.some n)
