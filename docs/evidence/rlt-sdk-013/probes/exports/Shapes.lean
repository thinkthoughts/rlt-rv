/-! RLT-RV-006B2 fixture. Every theorem below is accepted by Lean; most of them say something other than
"this program returns a result for this input". Core Lean only. -/

namespace B2

def count : Nat → Option Nat
  | 0 => some 0
  | n + 1 => (count n).map (· + 1)

def stuck (i : Nat) : Option Nat := do
  if i ≥ 0 then stuck (i + 1) else pure i
partial_fixpoint

def g (a b : Nat) : Option Nat := if b = 3 then some a else none
def greet (s : String) : Option String := some s
def fixed : Option Nat := some 0
def silent : Option Nat := none
def f (o : Option Nat) : Option Nat := o
def h (a _b : Nat) : Option Nat := some a

-- statements that establish a returned result
theorem count_all (n : Nat) : count n = some n := by
  induction n with
  | zero => rfl
  | succ n ih => simp [count, ih]
theorem count_five : count 5 = some 5 := count_all 5
theorem count_exists (n : Nat) : ∃ v, count n = some v := ⟨n, count_all n⟩
theorem g_at_three (a : Nat) : g a 3 = some a := by simp [g]
theorem greet_all (s : String) : greet s = some s := rfl
theorem greet_dan : greet "dan" = some "dan" := rfl
theorem fixed_returns : fixed = some 0 := rfl

-- nontermination, or a returned `none`
theorem stuck_never (i : Nat) : stuck i = none := by
  cases h : stuck i with
  | none => rfl
  | some r =>
    exact False.elim (stuck.partial_correctness (fun _ _ => False)
      (fun f ih i r h => by simp at h; exact ih _ _ h) i r h)
theorem silent_none : silent = none := rfl

-- statements that mention the program and establish no result for a given input
theorem count_self (n : Nat) : count n = count n := rfl
theorem count_step (n : Nat) : count (n + 1) = (count n).map (· + 1) := rfl
theorem count_not_six : count 5 ≠ some 6 := by simp [count_all]
theorem count_some_value (n : Nat) : ∃ o, count n = o := ⟨_, rfl⟩
theorem count_some_input : ∃ n, count n = some n := ⟨5, count_all 5⟩
theorem count_either (n : Nat) : count n = some n ∨ count n = none := Or.inl (count_all n)
theorem count_and (n : Nat) : count n = some n ∧ True := ⟨count_all n, trivial⟩
theorem stuck_if_false (i : Nat) (h : False) : stuck i = some i := h.elim
theorem stuck_if_returns (i : Nat) (h : stuck i = some i) : stuck i = some i := h

-- a restricted or different domain
theorem count_below_five (n : Nat) (_ : n < 5) : count n = some n := count_all n
theorem h_diagonal (a : Nat) : h a a = some a := rfl
theorem count_fin (n : Fin 3) : count n.val = some n.val := count_all n.val

-- true results in a form outside the accepted shapes
theorem count_flipped (n : Nat) : some n = count n := (count_all n).symm
theorem count_isSome (n : Nat) : (count n).isSome = true := by simp [count_all]
theorem count_fun : count = fun n => some n := funext count_all
theorem count_unused (_m n : Nat) : count n = some n := count_all n
theorem f_count (n : Nat) : f (count n) = some n := count_all n
theorem count_let (n : Nat) : let v := n; count v = some v := count_all n

-- results that rest on more than the standard axioms
axiom wish : stuck 0 = some 0
theorem stuck_wished : stuck 0 = some 0 := wish
theorem count_compiled : count 5 = some 5 := by native_decide

end B2
