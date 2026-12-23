prelude
/-! F1 fixture: a well-formed `Eq` of the wrong shape. Its constructor relates any two elements. -/
universe u
inductive Eq {α : Sort u} : α → α → Prop where
  | any (a b : α) : Eq a b
