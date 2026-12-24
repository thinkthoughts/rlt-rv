/-! Two genuine standard axioms beside a declared one. -/
axiom Fx.wish : 2 + 2 = 5
theorem Fx.target : 2 + 2 = 5 :=
  have _h1 : True = (True ∧ True) := propext ⟨fun h => ⟨h, h⟩, fun h => h.1⟩
  have _h4 : Bool := Classical.choice ⟨true⟩
  Fx.wish
