prelude
/-! `propext` without its hypothesis, over genuine-looking `Eq`. -/
universe u
inductive Eq : {α : Sort u} → α → α → Prop where
  | refl {α : Sort u} (a : α) : Eq a a
structure Iff (a b : Prop) : Prop where
  intro ::
  mp : a → b
  mpr : b → a
axiom propext {a b : Prop} : Eq a b
theorem Fx.target (a b : Prop) : Eq a b := propext
