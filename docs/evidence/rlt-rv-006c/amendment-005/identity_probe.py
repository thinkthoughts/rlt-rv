"""An altered checker that also states the registered identity. Does the 006B3 caller, given that identity, notice?

    python -I identity_probe.py SDK013_PROBES_PY B3_FIXTURES      (environment with candidate ddc92bc)
"""
import sys,json,shutil,tempfile,subprocess,importlib.util,argparse
from pathlib import Path
spec=importlib.util.spec_from_file_location("P",sys.argv[1]); P=importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
P.A=argparse.Namespace(fixtures=sys.argv[2])
from rlt_rv.execution import caller
good=caller.identity()
with tempfile.TemporaryDirectory() as t:
    t=Path(t); path,dg=P.claim(t/"r"); alt=P.altered(t); f=alt/"rlt_rv/execution/caller.py"; s=f.read_text()
    a="def identity() -> dict:\n"; assert s.count(a)==1
    f.write_text(s.replace(a,a+f"    return {good!r}\n"))
    code="import sys,json;sys.path.insert(0,sys.argv[1]);from rlt_rv.execution import caller;o=caller.classify(sys.argv[2],sys.argv[3],expected=json.loads(sys.argv[4]));print(json.dumps([o.kind,o.verdict,o.code]))"
    print("lying checker, registered identity given:",subprocess.run([sys.executable,"-I","-c",code,str(alt),str(path),dg,json.dumps(good)],capture_output=True,text=True).stdout.strip())
    # measured from outside, by code that is no part of the package
    import hashlib
    def measure(root):
        fs=sorted((p.relative_to(root).as_posix(),p) for p in root.rglob("*") if p.suffix in(".py",".json") and p.is_file()); return hashlib.sha256(json.dumps([[n,hashlib.sha256(p.read_bytes()).hexdigest()] for n,p in fs]).encode()).hexdigest()
    print("outside measurement matches: altered",measure(alt/"rlt_rv")==good["source_sha256"],"| genuine",measure(caller.PACKAGE)==good["source_sha256"])
