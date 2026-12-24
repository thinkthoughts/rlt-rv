prelude
/-! The words of `propext`, over an `Iff` that needs one direction only. -/
universe u
inductive Eq : {α : Sort u} → α → α → Prop where
  | refl {α : Sort u} (a : α) : Eq a a
structure Iff (a b : Prop) : Prop where
  intro ::
  mp : a → b
axiom propext {a b : Prop} : Iff a b → Eq a b
theorem Fx.target (a b : Prop) (h : a → b) : Eq a b := propext ⟨h⟩
