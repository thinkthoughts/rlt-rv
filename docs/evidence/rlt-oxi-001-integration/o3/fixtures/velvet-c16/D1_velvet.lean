import Velvet
import Velvet.Examples.Loops

/-! Post-registration diagnostic for C16. Exploratory: not one of the registered checks.
The contract is proved, then the same definition is executed. -/

open Velvet.Testing

namespace RLT.Case

set_option velvet.semantics.termination "partial" in
method unused returns (res : Nat)
  requires True
  ensures res = 12345
do
  let mut i := 0
  while i ≥ 0
    invariant True
  do
    i := i + 1
  return 0

prove_correct unused by
  velvet_vcgen [unused] with finish

/-- Plain reading, proved from the contract: no run returns 0. -/
theorem unused_ne : unused ≠ some 0 := by
  intro h
  have hw := unused.spec.le_wp
  simp only [Named.mk, Lean.Order.ofProp_prop_eq] at hw
  have hw := hw trivial
  rw [h] at hw
  exact absurd (show (0 : Nat) = 12345 from hw) (by decide)

#print axioms unused_ne
#derive_tester_for unused

-- the same loop, but the returned value depends on it
set_option velvet.semantics.termination "partial" in
method used returns (res : Nat)
  requires True
  ensures res = 12345
do
  let mut i := 0
  while i ≥ 0
    invariant True
  do
    i := i + 1
  return i

prove_correct used by
  velvet_vcgen [used] with finish

end RLT.Case

def main (args : List String) : IO Unit := do
  let out ← IO.getStdout
  out.putStrLn "started"
  out.flush
  match args with
  | ["unused"] => out.putStrLn s!"returned {RLT.Case.unused}"
  | ["tester"] => out.putStrLn s!"returned {repr RLT.Case.unused.check}"
  | ["upstream-spin"] => out.putStrLn s!"returned {spin}"
  | ["used"] => out.putStrLn s!"returned {RLT.Case.used}"
  | _ => throw (IO.userError "unknown case")
