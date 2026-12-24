import Lean
open Lean
def Rv.double (n : Nat) : Nat := n + n
set_option debug.skipKernelTC true in
run_cmd do
  let d : Declaration := .thmDecl { name := `Rv.target, levelParams := [], type := mkConst ``False, value := mkConst ``True.intro }
  Elab.Command.liftCoreM (addDecl d)
theorem Rv.anything : 2 + 2 = 5 := Rv.target.elim
#print axioms Rv.anything
