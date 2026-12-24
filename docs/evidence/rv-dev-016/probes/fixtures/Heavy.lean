theorem Rv.pow : 3 ^ 5000 % 1000007 = 3 ^ 5000 % 1000007 := rfl
theorem Rv.big : (2 ^ 4000 : Nat) - 1 < 2 ^ 4000 := by decide +kernel
theorem Rv.str : "abc" ++ "d" = "abcd" := by decide +kernel
