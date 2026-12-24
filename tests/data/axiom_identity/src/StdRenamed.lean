/-! RV-DEV-017 fixture: `Std` after exporting other terms first, so that shared binder names come from them. -/
theorem Fx.other : ∀ (zz ww : Prop), Iff zz ww → Iff ww zz := fun _ _ h => ⟨h.2, h.1⟩
theorem Fx.target : 2 + 2 = 4 :=
  have _h1 : True = (True ∧ True) := propext ⟨fun h => ⟨h, h⟩, fun h => h.1⟩
  have _h2 : Nonempty Bool := ⟨true⟩
  have _h3 : Quot.mk (fun _ _ : Bool => True) true = Quot.mk _ false := Quot.sound trivial
  have _h4 : Bool := Classical.choice _h2
  rfl
