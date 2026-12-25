"""RLT-SDK-018 probe: how the accepted SDK presents a report whose dependencies are unresolved.   python -I probe.py TREE REPORT.json

REPORT is an adapter report with VERIFIED_PASS. The probe sets its dependency_closure to UNRESOLVED, as the plan of RV-DEV-018
does for NOT_ASSESSED, and renews the digest, so that the document is consistent. Nothing is executed or written.
"""
import hashlib, json, sys
from pathlib import Path
R = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(R / "src"), str(R / "sdk/src")]
sys.dont_write_bytecode = True
from rlt_rv.backends import oxilean as ox
from rlt_sdk.lean_backends import LeanBackendResult
from rlt_sdk.workspace import model, ops
doc = json.loads(Path(sys.argv[2]).read_text())
(t, reqs), = doc["targets"].items()


def show(d):
    d["assessment"] = ox.assess(d)
    d["report_sha256"] = hashlib.sha256(ox.canonical({k: v for k, v in d.items() if k not in ("resources", "report_sha256")})).hexdigest()
    r, v = ops._read_verify({"spec": {"targets": [t]}}, d), LeanBackendResult(d)
    return {"assessment": d["assessment"], "passed": v.passed, "problem": r.problem, "proof_replay": r.dimensions["proof_replay"],
            "closure": r.stable[f"closure:{t}"], "axiom_policy": r.dimensions["axiom_policy"], "a dimension for dependencies": "dependencies" in r.dimensions, "open": r.open}


out = {"complete": show(doc)}
reqs["dependency_closure"].update(status="UNRESOLVED", detail="dependencies NOT_ASSESSED for this Lean version")
out["dependencies unresolved"] = show(doc)
out["what a comparison claim registers as success"] = model.POSITIVE["RLT-OP-003-compare"]
print(json.dumps(out, indent=1))
