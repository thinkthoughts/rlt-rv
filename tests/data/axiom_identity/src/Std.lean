/-! RV-DEV-017 fixture: one theorem that rests on all three standard axioms, and mentions `Bool`. -/
theorem Fx.target : 2 + 2 = 4 :=
  have _h1 : True = (True ∧ True) := propext ⟨fun h => ⟨h, h⟩, fun h => h.1⟩
  have _h2 : Nonempty Bool := ⟨true⟩
  have _h3 : Quot.mk (fun _ _ : Bool => True) true = Quot.mk _ false := Quot.sound trivial
  have _h4 : Bool := Classical.choice _h2
  rfl
