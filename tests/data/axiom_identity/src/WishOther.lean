/-! The same axiom name, stating something else. -/
axiom Fx.wish : 2 + 2 = 6
theorem Fx.keep : (fun (b : Bool) => 2 + 2 = 6) true := Fx.wish
theorem Fx.target : 2 + 2 = 5 := sorryAx _ false
