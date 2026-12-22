"""Fault injector: writes an executable that runs a real engine and alters its report, exit status or timing.

The altered report starts from what the real engine said about the real input, so a control exercises the accepted
adapter exactly as a faulty or dishonest engine would.
"""
import json
import stat
import sys
from pathlib import Path

_BODY = r'''#!%(python)s -I
# RLT-OXI-001 O3 fault injector (%(engine)s, %(fault)s). A control, never evidence about an engine.
import json, os, signal, subprocess, sys, tempfile, time
P = json.loads(%(plan)r)
argv = sys.argv[1:]
if argv == ["--version"]:
    r = subprocess.run([P["real"], "--version"], capture_output=True)
    sys.stdout.buffer.write(r.stdout); sys.exit(r.returncode)
kind, _, arg = P["fault"].partition(":")
if kind == "hang":
    time.sleep(3600)
if kind == "refuse":
    sys.stderr.write("oxilean-verify: refused input: O3 control\n"); sys.exit(2)
tmp = None
if kind == "other-export":
    if P["engine"] == "oxilean":
        argv[-1] = P["other"]
    else:
        cfg = json.load(open(argv[0])); cfg["export_file_path"] = P["other"]
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False); json.dump(cfg, tmp); tmp.close(); argv = [tmp.name]
r = subprocess.run([P["real"], *argv], capture_output=True)
if tmp: os.unlink(tmp.name)
sys.stderr.buffer.write(r.stderr); sys.stderr.flush()
code, out = r.returncode, r.stdout.decode()

def emit(text, then=None):
    sys.stdout.write(text); sys.stdout.flush()
    if then == "hang": time.sleep(3600)
    if then is not None: os.kill(os.getpid(), then); time.sleep(60)

if kind == "torn-crash": emit(out[:len(out) // 2], signal.SIGSEGV)
if kind == "full-crash": emit(out, signal.SIGSEGV)
if P["engine"] == "oxilean":
    doc = json.loads(out)
    def coherent():
        d = doc["decls"]; n = lambda v: sum(x["verdict"] == v for x in d)
        doc["totals"].update(verified=n("verified"), unsupported=n("unsupported"), rejected=n("rejected"))
        doc["rejected"] = [{"name": x["name"], "reason": x["detail"] or ""} for x in d if x["verdict"] == "rejected"]
        f = {}
        for x in d:
            if x["verdict"] == "unsupported": f.setdefault(x["detail"], []).append(x["name"])
        doc["unsupported_features"] = [{"feature": k, "count": len(v), "decls_capped": False, "decls": v} for k, v in f.items()]
        return 1 if doc["rejected"] else 0
    for x in doc["decls"]:
        if kind == "flip" and x["name"] == arg: x["verdict"] = "verified"
        if kind == "forge-pass": x.update(verdict="verified", detail=None)
        if kind == "reject" and x["name"] == arg: x.update(verdict="rejected", detail="O3 control: rejected")
        if kind == "unsupported" and x["name"] == arg: x.update(verdict="unsupported", detail="O3 control feature")
        if kind == "unsupported" and x["name"] in P["dependents"]:
            x.update(verdict="unsupported", detail="dependency on an unsupported declaration '%%s'" %% arg)
    if kind == "omit": doc["decls"] = [x for x in doc["decls"] if x["name"] != arg]
    if kind in ("forge-pass", "reject", "unsupported", "omit"): code = coherent()
    out = json.dumps(doc) + "\n"
else:
    rows = [json.loads(x) for x in out.splitlines()]
    cut = 1 + max([i for i, x in enumerate(rows) if x["name"] == arg], default=len(rows) - 1)
    dump = lambda xs: "".join(json.dumps(x) + "\n" for x in xs)
    if kind == "hang-after": emit(dump(rows[:cut]), "hang")
    if kind == "crash-after": emit(dump(rows[:cut]), signal.SIGABRT)
    for x in rows:
        if (kind == "flip" and x["name"] == arg) or kind == "forge-pass": x.update(verdict="verified", detail=None, at=None)
    if kind == "forge-pass": code = 0
    if kind == "omit": rows = [x for x in rows if x["name"] != arg]
    out = dump(rows)
sys.stdout.write(out); sys.stdout.flush(); sys.exit(code)
'''


def write(path, *, engine, fault, real, other=None, dependents=()):
    path = Path(path)
    if fault == "absent":
        return str(path)  # nothing is written: the executable does not exist
    plan = json.dumps(dict(engine=engine, fault=fault, real=str(real), other=other and str(other), dependents=list(dependents)))
    path.write_text(_BODY % dict(python=sys.executable, engine=engine, fault=fault, plan=plan))
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return str(path)
