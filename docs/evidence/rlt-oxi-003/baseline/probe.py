import copy, json, os, sys, subprocess, tempfile, stat
from pathlib import Path
W=Path(sys.argv[1]); sys.path[:0]=[str(W/"src"),str(W/"sdk/src")]
from rlt_sdk import lean_backends as LB
from rlt_sdk.workspace import ops
from rlt_rv.backends import engines
D=W/"sdk/src/rlt_sdk/demos/data/lean"
ob=lambda e=("oxilean","nanoda"),t=("simple_add",):{"id":"x","workflow":"RLT-OP-003","spec":{"action":"compare","export":"e","engines":list(e),"targets":list(t)}}
def read(doc,o=None,refs=None):
    r=ops.interpret(o or ob(),{"kind":"lean-compare","document":doc},refs or {},"COMPLETED"); return r
def show(n,r): print(n,"| native",r.native,"| problem",r.problem,"|",{k:v for k,v in r.stable.items()},"|",r.dimensions.get("proof_replay"))
sol=LB.compare_engines(D/"simple_add.solution.ndjson"); inv=LB.compare_engines(D/"simple_add.invalid-term.ndjson"); adm=LB.compare_engines(D/"simple_add.admitted.ndjson")
import hashlib
refs={"e":hashlib.sha256((D/"simple_add.invalid-term.ndjson").read_bytes()).hexdigest()}
show("genuine-invalid",read(inv,refs=refs))
show("P1 document of another export",read(sol,refs=refs))
d=copy.deepcopy(inv)
for r in d["rows"]:
    for e in r["cells"]:
        r["closure"][e]={"outcome":"PASS"}
show("P2 closures edited, cells say",read(d)); print("   cells",[(r["record"],r["cells"]) for r in d["rows"] if r["record"]=="simple_add"][0][1])
d=copy.deepcopy(sol)
for e in d["engines"]: e["status"]="timeout"
show("P4 engine status timeout, cells PASS",read(d))
print("P9 admitted proof class:",[ (r["class"],r["cells"]["oxilean"]["outcome"]) for r in adm["rows"] if r["record"]=="simple_add"], "axiom fields:",[k for k in adm if "axiom" in k])
# P8
out=engines.declaration_outcomes(inv,"oxilean"); print("P8 outcomes doc keys",sorted(out))
# P5 unidentified stand-in that accepts everything
with tempfile.TemporaryDirectory() as t:
    x=Path(t)/"rlt-oxi-nanoda-perdecl"
    x.write_text(f"#!{sys.executable}\nimport json,sys\nsys.path.insert(0,{str(W/'src')!r})\nfrom rlt_rv.backends import lean_export as L\nfor n in L.read(json.load(open(sys.argv[1]))['export_file_path']).declarations: print(json.dumps(dict(name=n,kind='thm',verdict='verified',detail=None,at=None)))\n"); x.chmod(0o755)
    m=LB.compare_engines(D/"simple_add.solution.ndjson",nanoda=str(x))
    show("P5 fake nanoda",read(m)); print("   classes",m["classes"],[ (e["engine"],e["identity"].get("variant")) for e in m["engines"]])
    env=dict(os.environ,PYTHONPATH=f"{W}/src:{W}/sdk/src")
    y=Path(t)/"hang"; y.write_text("#!/bin/sh\necho broken >&2\nexit 9\n"); y.chmod(0o755)
    env2={k:v for k,v in env.items() if not k.startswith("RLT_SDK_OXI")}; env2["RLT_SDK_NANODA_PERDECL"]=str(y); env2["PATH"]="/usr/bin:/bin"
    for lab,en,f in (("rejected proof",env,"simple_add.invalid-term.ndjson"),("only engine crashes",env2,"simple_add.solution.ndjson")):
        cp=subprocess.run([sys.executable,"-m","rlt_sdk","lean","compare",str(D/f)],env=en,capture_output=True,text=True)
        print("P6",lab,"exit",cp.returncode,"|",cp.stdout.splitlines()[1:2],cp.stderr[-200:])
