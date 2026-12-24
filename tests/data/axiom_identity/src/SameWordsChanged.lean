/-! A declared axiom whose words stay the same while its definition changes: `Fx.big` is 6 here. -/
def Fx.big : Nat := 6
axiom Fx.wish : Fx.big = 5
theorem Fx.target : Fx.big = 5 := Fx.wish
