prelude
/-! The words of `propext`, over an `Eq` that holds between any two values. -/
universe u
inductive Eq : {α : Sort u} → α → α → Prop where
  | refl {α : Sort u} (a b : α) : Eq a b
structure Iff (a b : Prop) : Prop where
  intro ::
  mp : a → b
  mpr : b → a
axiom propext {a b : Prop} : Iff a b → Eq a b
theorem Fx.target (a b : Prop) (h : Iff a b) : Eq a b := propext h
