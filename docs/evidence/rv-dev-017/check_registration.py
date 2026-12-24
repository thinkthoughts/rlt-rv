"""Check that the RV-DEV-017 registration agrees with itself. Implements nothing.   python3 -I check_registration.py"""
import json, re, sys
from pathlib import Path

H = Path(__file__).resolve().parent
D, T, bad = json.loads((H / "controls.json").read_text()), (H.parents[1] / "RV-DEV-017-REGISTRATION.md").read_text(), []
R, B, M = D["rule_controls"], D["behaviour_controls"], D["mutants"]
ids = [x["id"] for x in (*R, *B, *M)]
if len(set(ids)) != len(ids):
    bad.append("duplicate id")
GOOD, FAIL, OPEN = {"CANONICAL", "REGISTERED", "CHALLENGE"}, {"COUNTERFEIT", "DIFFERS"}, {"NAME_ONLY", "NOT_ESTABLISHED"}
for c in R:
    if c["basis"]:  # the policy follows from the bases: a failure outranks an open one
        s = set(c["basis"].values())
        want = "FAILED" if s & FAIL else "UNRESOLVED" if s & OPEN else "SATISFIED"
        if s - GOOD - FAIL - OPEN or c["axiom_policy"] != want:
            bad.append(f"{c['id']}: bases give {want}")
    if c["assessment"] == "VERIFIED_PASS" and c["axiom_policy"] != "SATISFIED":
        bad.append(f"{c['id']}: a pass without its policy")
bad += [f"{m['id']}: {m['detected_by']}" for m in M if not m["detected_by"] or set(m["detected_by"]) - set(ids)]
bad += [f"pin of {n} missing in the text" for n, h in D["pinned"].items() if f"| `{n}` | `{h}` |" not in T]
count = {g: sum(x["id"].startswith(g) for x in (*R, *B, *M)) for g in ("CA", "NE", "RG", "PR", "KO", "AM")}
for g, n in count.items():
    if not re.search(rf"\| \**{g}\** \| {n} \|", T):
        bad.append(f"{g}: {n} in the file, another number in the text")
print(json.dumps({"counts": count, "controls": len(R) + len(B), "problems": bad}, indent=1))
sys.exit(bool(bad))
