def Rv.structural : Nat → Nat
  | 0 => 0
  | n + 1 => Rv.structural n + 1
def Rv.wf (n : Nat) : Nat := if h : n < 2 then n else Rv.wf (n / 2)
termination_by n
decreasing_by omega
def Rv.fixpoint (n : Nat) : Option Nat := if n = 0 then some 0 else Rv.fixpoint (n + 1)
partial_fixpoint
partial def Rv.part (n : Nat) : Nat := Rv.part (n + 1)
unsafe def Rv.uns (n : Nat) : Nat := Rv.uns (n + 1)
def Rv.fast (_ : Nat) : Nat := 1
@[implemented_by Rv.fast] def Rv.slow (n : Nat) : Nat := n - n
theorem Rv.structural_eq (n : Nat) : Rv.structural n = n := by induction n <;> simp_all [Rv.structural]
theorem Rv.slow_eq (n : Nat) : Rv.slow n = 0 := by simp [Rv.slow]
theorem Rv.part_self (n : Nat) : Rv.part n = Rv.part n := rfl
theorem Rv.wf_self (n : Nat) : Rv.wf n = Rv.wf n := rfl
theorem Rv.fix_self (n : Nat) : Rv.fixpoint n = Rv.fixpoint n := rfl
#eval Rv.slow 3
