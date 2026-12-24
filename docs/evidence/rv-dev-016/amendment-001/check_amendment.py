"""Check amendment 001 of RV-DEV-016 against the registered controls. Implements nothing.   python3 -I check_amendment.py"""
import itertools, json, sys
from pathlib import Path

H = Path(__file__).resolve().parent
D, A, bad = json.loads((H.parent / "controls.json").read_text()), json.loads((H / "amendment.json").read_text()), []
facts = {k: v + A["facts_added"].get(k, []) for k, v in D["facts"].items()}
rule = lambda rules, f: next(r["assessment"] for r in rules if all(f[k] in v for k, v in r["when"].items()))
space = [dict(zip(facts, v)) for v in itertools.product(*facts.values())]
wins = [f for f in space if rule(A["rules"], f) == "VERIFIED_PASS"]
if wins != [{k: v[0] for k, v in facts.items()}]:
    bad.append(f"{len(wins)} combinations pass")
change = {c["id"]: c for c in A["changed_controls"]}
differ = []
for c in D["decided_controls"]:
    f, want = {**c["facts"], **change.get(c["id"], {}).get("facts", {})}, change.get(c["id"], c)["assessment"]
    if rule(A["rules"], f) != want:
        bad.append(f"{c['id']}: {rule(A['rules'], f)}")
    if want != c["assessment"]:
        differ.append(c["id"])
if any(rule(A["rules"], f) in ("NOT_ESTABLISHED", "PROOF_REJECTED") for f in space if f["identity"] != "MATCH" or f["build"] != "DONE" or f["export"] != "READ"):
    bad.append("a FAIL without a readable export of the registered inputs")
raised = [f for f in space if all(f[k] in D["facts"][k] for k in f) and rule(D["rules"], f) != "VERIFIED_PASS" and rule(A["rules"], f) == "VERIFIED_PASS"]
if raised:
    bad.append("a combination now passes that did not before")
total = len(D["decided_controls"]) + len(D["behaviour_controls"]) + len(A["legacy_controls"])
print(json.dumps({"combinations": len(space), "giving_verified_pass": len(wins), "controls_changed": differ, "controls_total": total, "mutants_total": len(D["mutants"]) + len(A["mutants"]), "problems": bad}, indent=1))
sys.exit(bool(bad))
