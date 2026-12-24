def Rv.double (n : Nat) : Nat := n + n
theorem Rv.target (m : Nat) : Rv.double m = 2 * m := by unfold Rv.double; omega
