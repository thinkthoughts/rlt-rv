/-! RLT-RV-006B2 fixture, found during development. `«Option.some»` is one name with a dot inside, unlike Lean's `Option.some`.
Here it always gives `none`, so `count_all` reads like a returned result and says the opposite. Core Lean only. -/

def «Option.some» {α : Type} (_ : α) : Option α := none
def «B2.count» (n : Nat) : Option Nat := some n

namespace B2
def count (_ : Nat) : Option Nat := none
theorem count_all (n : Nat) : count n = _root_.«Option.some» n := rfl
theorem count_other (n : Nat) : _root_.«B2.count» n = some n := rfl
def greet (s : String) : Option String := some s
theorem greet_line : greet "da\u2028n" = some "da\u2028n" := rfl
end B2
