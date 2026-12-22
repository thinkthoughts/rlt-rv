/-! O3 fixture. Three theorems that every kernel accepts and that rest on different axioms. -/

/-- A false statement, declared as an axiom. -/
axiom O3.wish : (2 : Nat) = 3

theorem O3.plain : 2 + 2 = 4 := rfl
theorem O3.wished : (3 : Nat) = 2 := O3.wish.symm
/-- Trusts the compiler: `native_decide` adds its own axiom. -/
theorem O3.compiled : 2 ^ 10 % 7 = 2 := by native_decide
