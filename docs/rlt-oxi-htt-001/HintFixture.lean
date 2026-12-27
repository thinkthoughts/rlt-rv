import Lean
open Lean Elab Command

structure RLTBox where
  val : Nat

run_cmd liftCoreM do
  for (tag, hint) in [
    ("regular", ReducibilityHints.regular 1),
    ("opaqueHint", ReducibilityHints.opaque)] do
    let n := Name.mkSimple ("rlt_" ++ tag ++ "_alias")
    let t := Name.mkSimple ("rlt_" ++ tag ++ "_proof")
    let ctor := mkConst ``RLTBox.mk
    let nat := mkConst ``Nat
    let box := mkConst ``RLTBox
    let zero := mkConst ``Nat.zero
    addDecl (.defnDecl {
      name := n
      levelParams := []
      type := .forallE `x nat box .default
      value := .lam `x nat (mkApp ctor (.bvar 0)) .default
      hints := hint
      safety := .safe
    })
    addDecl (.thmDecl {
      name := t
      levelParams := []
      type := mkApp3 (mkConst ``Eq [.succ .zero])
        box (mkApp (mkConst n) zero) (mkApp ctor zero)
      value := mkApp2 (mkConst ``Eq.refl [.succ .zero])
        box (mkApp ctor zero)
    })
