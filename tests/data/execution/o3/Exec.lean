/-! O3 fixture for the execution-correspondence control, from Velvet 001A control C16.
`stuck` never returns and its value is unused by `unused`. Core Lean only. -/

def O3.stuck (i : Nat) : Option Nat := do
  if i ≥ 0 then O3.stuck (i + 1) else pure i
partial_fixpoint

def O3.unused : Option Nat := do
  let _ ← O3.stuck 0
  pure 0

def O3.used : Option Nat := do
  let r ← O3.stuck 0
  pure r

theorem O3.stuck_eq (i : Nat) : O3.stuck i = none := by
  cases h : O3.stuck i with
  | none => rfl
  | some r =>
    exact False.elim (O3.stuck.partial_correctness (fun _ _ => False)
      (fun f ih i r h => by simp at h; exact ih _ _ h) i r h)

theorem O3.unused_eq : O3.unused = none := by simp [O3.unused, O3.stuck_eq]
theorem O3.used_eq : O3.used = none := by simp [O3.used, O3.stuck_eq]

/-- Terminating twin. -/
def O3.count : Nat → Option Nat
  | 0 => some 0
  | n + 1 => (O3.count n).map (· + 1)

theorem O3.count_eq (n : Nat) : O3.count n = some n := by
  induction n with
  | zero => rfl
  | succ n ih => simp [O3.count, ih]

theorem O3.count_five : O3.count 5 = some 5 := O3.count_eq 5

def main (args : List String) : IO Unit := do
  let out ← IO.getStdout
  out.putStrLn "started"
  out.flush
  match args with
  | ["unused"] => out.putStrLn s!"returned {repr O3.unused}"
  | ["used"] => out.putStrLn s!"returned {repr O3.used}"
  | ["count_five"] => out.putStrLn s!"returned {repr (O3.count 5)}"
  | _ => throw (IO.userError "unknown case")
