def Rv.double (n : Nat) : Nat := n + n
theorem Rv.target (n : Nat) : Rv.double n = n + n := rfl
