"""RV-DEV-018 amendment 002 probe: how the unmodified reporting treats constants behind literals.   python -I probe.py TREE

TREE is a checkout whose src/ is under test. The engine rows are stand-ins: they accept every record except the one named.
"""
import json, sys
from pathlib import Path
P = Path(__file__).resolve().parent.parent / "probe"
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / "src"))
sys.dont_write_bytecode = True
from rlt_rv.backends import engines as E, lean_export as L
from rlt_rv.correspondence import correspond
from rlt_rv.correspondence.compare import compare
T, lit, bad, out = "Fx.target", P / "Lit.ndjson", P / "LitSorry.ndjson", {}
for profile in ("strict", "kernel"):
    d = correspond(lit, bad, profile=profile, targets=[T])
    out[f"correspondence-result/1, {profile}: genuine against sorryAx behind the literal"] = {"status": d["status"], "exit": d["exit"], "closure": d["declarations"][0]["levels"]["closure"], "axioms": d["declarations"][0]["axioms"]}
d = compare(lit, bad, targets=[T])
out["declaration-correspondence/1: the same pair"] = {"class": d["diagnosis"]["class"], "axioms": d["declarations"][0]["axioms"]}


def run(x, name, **odd):
    return E.EngineRun(name, "completed", "", {n: odd.get(n.replace(".", "_"), E.cell("PASS")) for n, _ in x.records}, {})


x = L.read(lit)
good, reject = run(x, "oxilean"), run(x, "nanoda", String_ofList=E.cell("FAIL"))
a, b = E.closure_outcomes(x, good)[T], E.closure_outcomes(x, reject)[T]
out["engine comparison: one engine rejects String.ofList"] = {"closure of the theorem": b["outcome"], "row class": E.classify({"oxilean": good.records[T], "nanoda": reject.records[T]}, {"oxilean": a, "nanoda": b})}
y = L.read(bad)
out["engine comparison: String.ofList by sorryAx"] = {"closure of the theorem": E.closure_outcomes(y, run(y, "oxilean"))[T]["outcome"], "field for axioms or dependencies in the row": False}
print(json.dumps(out, indent=1))
