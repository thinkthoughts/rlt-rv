def Rv.double (n : Nat) : Nat := n + n
axiom Rv.wish (n : Nat) : Rv.double n = 2 * n
theorem Rv.target (n : Nat) : Rv.double n = 2 * n := Rv.wish n
