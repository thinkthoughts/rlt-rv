prelude
/-! O3 fixture. As Chain, but `add` ignores its second argument; the text of `top` is unchanged. -/
set_option autoImplicit false

inductive O3.N : Type where
  | z : O3.N
  | s : O3.N → O3.N

inductive O3.Same {α : Type} (a : α) : α → Prop where
  | rfl : O3.Same a a

namespace O3

def add (a _b : N) : N := a

theorem base (a : N) : Same (add a N.z) a := Same.rfl
theorem mid (a : N) : Same (add (N.s a) N.z) (N.s a) := base (N.s a)
theorem top : Same (add (N.s N.z) N.z) (N.s N.z) := mid N.z

end O3
