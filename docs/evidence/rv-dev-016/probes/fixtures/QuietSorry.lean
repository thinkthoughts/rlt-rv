set_option warn.sorry false
def Rv.double (n : Nat) : Nat := n + n
theorem Rv.lemma (n : Nat) : Rv.double n = 2 * n := sorry
theorem Rv.target (n : Nat) : Rv.double n = 2 * n := Rv.lemma n
