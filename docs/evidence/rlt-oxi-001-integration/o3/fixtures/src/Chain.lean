prelude
/-! O3 fixture. A self-contained chain: `base` is used by `mid`, `mid` by `top`; `side` is apart from it. -/
set_option autoImplicit false

inductive O3.N : Type where
  | z : O3.N
  | s : O3.N → O3.N

inductive O3.Same {α : Type} (a : α) : α → Prop where
  | rfl : O3.Same a a

namespace O3

noncomputable def add (a b : N) : N := N.rec a (fun _ r => N.s r) b

theorem base (a : N) : Same (add a N.z) a := Same.rfl
theorem mid (a : N) : Same (add (N.s a) N.z) (N.s a) := base (N.s a)
theorem top : Same (add (N.s N.z) N.z) (N.s N.z) := mid N.z
theorem side : Same (add N.z (N.s N.z)) (N.s N.z) := Same.rfl

end O3
