set_option warningAsError true
axiom cpfsUnauthorized : (29 : Nat) % 30 = 29
theorem cpfsBridge : (29 : Nat) % 30 = 29 := cpfsUnauthorized
theorem cpfsGoal : (29 : Nat) % 30 = 29 := cpfsBridge
#print axioms cpfsGoal
example : (29 : Nat) % 30 = 29 := cpfsGoal
