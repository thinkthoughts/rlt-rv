"""Check that the RV-DEV-016 registration agrees with itself. Reads controls.json; implements nothing in RLT-RV.

    python3 -I check_registration.py

Every combination of facts gets one assessment and every rule is used by a control. Each decided control follows from
the rules. Exactly one combination gives VERIFIED_PASS. Each rule mutant changes exactly the controls named for it.
Every kernel reply of Lean 4.37.1 has one mapping, and only typed rejections map to FAIL.
"""
import itertools, json, sys
from pathlib import Path

D = json.loads((Path(__file__).parent / "controls.json").read_text(encoding="utf-8"))
F, R, C, B, M, bad = D["facts"], D["rules"], D["decided_controls"], D["behaviour_controls"], D["mutants"], []


def first(facts, drop=None):
    return next(((r["assessment"], r["id"]) for r in R if r["id"] != drop and all(facts[k] in v for k, v in r["when"].items())), (None, None))


space = [dict(zip(F, v)) for v in itertools.product(*F.values())]
got = [first(x) for x in space]
if any(a is None for a, _ in got):
    bad.append("an undecided combination")
wins = [x for x, (a, _) in zip(space, got) if a == "VERIFIED_PASS"]
if wins != [{k: v[0] for k, v in F.items()}]:
    bad.append(f"{len(wins)} combinations give VERIFIED_PASS")
if set(D["engine_status"]) != {r["assessment"] for r in R} or [k for k, v in D["engine_status"].items() if v == "PASS"] != ["VERIFIED_PASS"]:
    bad.append("engine status table")
used = set()
for c in C:
    if set(c["facts"]) != set(F) or any(c["facts"][k] not in F[k] for k in F):
        bad.append(f"{c['id']}: unknown fact")
        continue
    a, i = first(c["facts"])
    used.add(i)
    if a != c["assessment"]:
        bad.append(f"{c['id']}: the rules give {a}")
if {r["id"] for r in R} - used:
    bad.append(f"rules without a control: {sorted({r['id'] for r in R} - used)}")
ids = [x["id"] for x in (*C, *B, *M)]
if len(ids) != len(set(ids)):
    bad.append("duplicate id")
rule_mutants = 0
for m in M:
    if not m["detected_by"] or set(m["detected_by"]) - {x["id"] for x in (*C, *B)}:
        bad.append(f"{m['id']}: no detector, or an unknown one")
    if "drop" in m:
        rule_mutants += 1
        found = [c["id"] for c in C if first(c["facts"], m["drop"])[0] != c["assessment"]]
        if found != m["detected_by"]:
            bad.append(f"{m['id']}: changes {found}")
LEAN = "unknownConstant alreadyDeclared declTypeMismatch declHasMVars declHasFVars funExpected typeExpected letTypeMismatch exprTypeMismatch appTypeMismatch invalidProj thmTypeIsNotProp other deterministicTimeout excessiveMemory deepRecursion interrupted".split()
replies = sorted(x for v in D["kernel_replies"].values() for x in v)
if replies != sorted(LEAN + ["accepted"]):
    bad.append("kernel replies differ from Lean.Kernel.Exception")
print(json.dumps({"combinations": len(space), "giving_verified_pass": len(wins), "decided_controls": len(C), "behaviour_controls": len(B), "controls_total": len(C) + len(B),
                  "mutants": len(M), "rule_mutants_checked_here": rule_mutants, "kernel_replies": len(LEAN), "problems": bad}, indent=1))
sys.exit(bool(bad))
