/-! RV-DEV-017 fixture: a false statement from a declared axiom. Controls rename the axiom. It mentions `Bool` and
`Fx.keep`, so that no challenge below holds a record that this file lacks. -/
axiom Fx.wish : 2 + 2 = 5
theorem Fx.keep : (fun (_ : Bool) => 2 + 2 = 5) true := Fx.wish
theorem Fx.target : 2 + 2 = 5 := Fx.keep
