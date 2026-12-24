import Velvet.Examples.Loops
import Velvet.Examples.StateT

/-! Plain readings of the four selected contracts, proved from the generated `.spec` theorems
alone. No program body is unfolded: `isGreater…`, `countState`, `incrementBy` stay opaque here.
Membership is used in place of the contract's index bound, so the two predicates are written
independently. -/

open Velvet.Examples.StateT

namespace RLT.Velvet001A

-- (a) the named theorem has the declared contract as its type
example : isGreaterWithInvariants.spec_triple := isGreaterWithInvariants.spec
example : isGreaterInlineAnnotations.spec_triple := isGreaterInlineAnnotations.spec
example : countState.spec_triple := countState.spec
example : incrementBy.spec_triple := incrementBy.spec

open Lean.Order in
/-- What a triple over `Option` with failure postcondition `False` says about the run. -/
theorem option_total {α : Type} {x : Option α} {P : Prop} {Q : α → Prop}
    (h : Std.WP.Triple x (CompleteLattice.ofProp P : Prop) (fun r => (CompleteLattice.ofProp (Q r) : Prop))
      (fun _ : Unit => (CompleteLattice.ofProp False : Prop))) (hp : P) :
    ∃ r, x = some r ∧ Q r := by
  have hw := h.le_wp
  simp only [ofProp_prop_eq] at hw
  have hw := hw hp
  cases x with
  | none => exact False.elim hw
  | some r => exact ⟨r, rfl, hw⟩

theorem index_iff_mem (n : Int) (a : Array Int) :
    (∀ i : Nat, i < a.size → a[i]! < n) ↔ ∀ x ∈ a.toList, x < n := by
  constructor
  · intro h x hx
    obtain ⟨i, hi, rfl⟩ := List.getElem_of_mem hx
    have hi' : i < a.size := by simpa using hi
    have := h i hi'
    rw [getElem!_pos a i hi'] at this
    simpa using this
  · intro h i hi
    rw [getElem!_pos a i hi]
    exact h _ (by simp)

/-- S1 -/
theorem S1 (n : Int) (a : Array Int) (h : a.size > 0) :
    ∃ r, isGreaterWithInvariants n a = some r ∧ (r = true ↔ ∀ x ∈ a.toList, x < n) := by
  obtain ⟨r, hr, hq⟩ := option_total (isGreaterWithInvariants.spec n a) h
  exact ⟨r, hr, Iff.trans hq (index_iff_mem n a)⟩

/-- S2 -/
theorem S2 (n : Int) (a : Array Int) :
    ∃ r, isGreaterInlineAnnotations n a = some r ∧ (r = true ↔ ∀ x ∈ a.toList, x < n) := by
  obtain ⟨r, hr, hq⟩ := option_total (isGreaterInlineAnnotations.spec n a) trivial
  exact ⟨r, hr, Iff.trans hq (index_iff_mem n a)⟩

/-- S3 -/
theorem S3 (n s : Nat) : (countState n).run s = some (n, n) := by
  have hw := (countState.spec n).le_wp s
  simp only [Named.mk, Lean.Order.ofProp_prop_eq] at hw
  have hw := hw trivial
  rw [Std.WP.StateT.wp_apply_eq] at hw
  generalize (countState n).run s = r at hw ⊢
  cases r with
  | none => exact False.elim hw
  | some p =>
    obtain ⟨a, b⟩ := p
    have h : a = n ∧ b = n := hw
    rw [h.1, h.2]

/-- S4 -/
theorem S4 (x s : Nat) : (incrementBy x).run s = (⟨⟩, s + x) := by
  have hw := (incrementBy.spec x s).le_wp s
  simp only [Named.mk, Lean.Order.ofProp_prop_eq] at hw
  have hw := hw (by trivial)
  rw [Std.WP.StateT.wp_apply_eq] at hw
  have h : ((incrementBy x).run s).2 = s + x := hw
  exact Prod.ext rfl h

end RLT.Velvet001A

#check @isGreaterWithInvariants.spec
#check @isGreaterInlineAnnotations.spec
#check @countState.spec
#check @incrementBy.spec
#print axioms isGreaterWithInvariants.spec
#print axioms isGreaterInlineAnnotations.spec
#print axioms Velvet.Examples.StateT.countState.spec
#print axioms Velvet.Examples.StateT.incrementBy.spec
#print axioms RLT.Velvet001A.S1
#print axioms RLT.Velvet001A.S2
#print axioms RLT.Velvet001A.S3
#print axioms RLT.Velvet001A.S4
