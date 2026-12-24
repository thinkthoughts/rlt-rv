"""Check that the ten approved files still have their approved bytes, at the approved commit and in this checkout.   python3 -I check_approval.py"""
import hashlib, json, subprocess, sys
from pathlib import Path

H = Path(__file__).resolve().parent; D = json.loads((H / "approval.json").read_text(encoding="utf-8")); K = json.loads((H / "clarification.json").read_text(encoding="utf-8")); bad = []
ROOT = Path(subprocess.run(["git", "-C", str(H), "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip())
for f in D["approval"]["files"]:
    p = D["folder"] + f["path"]; want = (f["bytes"], f["sha256"])
    for where, b in (("commit", subprocess.run(["git", "-C", str(ROOT), "show", f"{D['commit']}:{p}"], capture_output=True, check=True).stdout), ("checkout", (ROOT / p).read_bytes())):
        if (len(b), hashlib.sha256(b).hexdigest()) != want: bad.append(f"{where}: {p}")
if len(D["approval"]["files"]) != 10: bad.append("ten files are expected")
eff = {c["id"] for x in ("controls", "mutants") for c in json.loads((ROOT / D["folder"] / "effective.json").read_text(encoding="utf-8"))[x]}; own = [c["id"] for c in K["controls"]]
if eff & {*own, *(m["id"] for m in K["mutants"])}: bad.append("an id is taken")
if {i for m in K["mutants"] for i in m["detected_by"]} - set(own): bad.append("a mutant names an unknown control")
print(json.dumps({"files": len(D["approval"]["files"]), "places": 2, "problems": bad})); sys.exit(bool(bad))
