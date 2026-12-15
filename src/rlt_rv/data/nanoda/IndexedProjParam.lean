/-!
RLT-NANODA-001 regression companion: a one-constructor family with a PARAMETER and an INDEX,
projections of both fields (`t.1`, `t.2`; the second field is the one the index equals), and a
theorem that uses them on a constructor application and on a variable. Ordinary Lean.
-/
inductive Tagged (α : Type) : Nat → Type where
  | mk (val : α) (tag : Nat) : Tagged α tag

def Tagged.val {α : Type} {n : Nat} (t : Tagged α n) : α := t.1

def Tagged.tag {α : Type} {n : Nat} (t : Tagged α n) : Nat := t.2

theorem Tagged.proj_mk (b : Nat) (n : Nat) (t : Tagged Nat n) :
    (Tagged.mk b n).val = b ∧ (Tagged.mk b n).tag = n ∧ t.val = t.val :=
  ⟨rfl, rfl, rfl⟩
