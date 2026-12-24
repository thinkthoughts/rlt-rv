def Rv.double (n : Nat) : Nat := n + n
theorem Rv.target' (n : Nat) : Rv.double n = 2 * n := by unfold Rv.double; omega
