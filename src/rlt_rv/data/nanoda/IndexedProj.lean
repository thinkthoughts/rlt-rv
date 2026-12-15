/-!
RLT-NANODA-001 minimal reproducer: a projection out of a one-constructor inductive family
with an index. Ordinary Lean; nothing is added without kernel checking.

`Idx : Nat → Type` has exactly one constructor, no parameters and one index. The field `v`
precedes the index `n` in the constructor, so Lean keeps `n` an index (it cannot promote it
to a parameter). `Idx.get` reads the field with `t.1`, which Lean elaborates to
`Expr.proj Idx 0 t`; Lean's kernel types it (one constructor; arguments = parameters + indices).
`NoIdx` is the control: the same constructor fields, no index.
-/
inductive Idx : Nat → Type where
  | mk (v : Nat) (n : Nat) : Idx n

def Idx.get {n : Nat} (t : Idx n) : Nat := t.1

inductive NoIdx : Type where
  | mk (v : Nat) (n : Nat) : NoIdx

def NoIdx.get (t : NoIdx) : Nat := t.1
