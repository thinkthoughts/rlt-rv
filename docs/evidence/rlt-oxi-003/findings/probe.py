"""Findings G7 and G8 on accepted code. Usage: probe.py CHECKOUT STD_NDJSON

STD_NDJSON is tests/data/axiom_identity/Std.ndjson of branch rv-dev-017-axiom-identity at 8b829cd.
Needs RLT_SDK_OXILEAN_VERIFY and its build record."""
import sys
W, A = sys.argv[1:3]
sys.path[:0] = [W + "/src", W + "/sdk/src"]
from rlt_rv.backends import lean_export
from rlt_sdk.lean_backends import OxiLean, statement_digest
from rlt_sdk.workspace import ops
D = W + "/sdk/src/rlt_sdk/demos/data/lean/"
good, bad = D + "simple_add.solution.ndjson", D + "simple_add.invalid-term.ndjson"
r = OxiLean().verify(good, ["simple_add"], statement_digests={"simple_add": statement_digest(good, "simple_add")})
ob = {"id": "x", "workflow": "RLT-OP-003", "spec": {"action": "verify", "export": "e", "targets": ["simple_add"], "permitted_axioms": []}}
x = ops.interpret(ob, {"kind": "lean-verify", "document": r.report}, {"certificate": lean_export.read(bad).sha256}, "COMPLETED")
print("G7 report on the valid proof, read for the rejected one:", x.native, x.problem, x.dimensions["proof_replay"], x.dimensions["artifact_identity"])
for t in (["Fx.target"], ["trivial"], ["Fx.target", "trivial"]):
    r = OxiLean().verify(A, t, challenge=A)
    print("G8", t, r.assessment, [(d["target"], d["rlt"], d["backend"]) for d in r.report["disagreements"]])
