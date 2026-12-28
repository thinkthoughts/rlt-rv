set_option warningAsError true
theorem cpfsGoal : (29 : Nat) % 30 = 29 := rfl
#print axioms cpfsGoal
example : (29 : Nat) % 30 = 29 := cpfsGoal
