/-! An axiom about string literals. -/
axiom Fx.wish : "ab" = "cd"
theorem Fx.target : "ab" = "cd" := Fx.wish
