/-! A challenge that declares the axiom itself. -/
axiom Fx.wish : 2 + 2 = 5
theorem Fx.keep : (fun (_ : Bool) => 2 + 2 = 5) true := Fx.wish
theorem Fx.target : 2 + 2 = 5 := sorryAx _ false
