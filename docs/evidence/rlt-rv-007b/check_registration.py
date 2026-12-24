"""Check that the RLT-RV-007B registration agrees with itself. Implements nothing in RLT-RV.

    python3 -I check_registration.py > check-result.json

1. Every control follows from the rules in model.py. 2. Every wrong rule changes exactly the controls named for it.
3. Every registered counterexample has a control that withholds SUFFICIENT, and accepted RLT-RV gave it VERIFIED.
4. Over all small cases, the rules agree with plain meaning, worked out separately here by trying every possible value.
"""
import itertools, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
from model import evaluate

D, X = json.loads((HERE / "controls.json").read_text()), json.loads((HERE / "counterexamples/cases.json").read_text())
SEEN = {r["id"]: r for r in json.loads((HERE / "counterexamples/results.json").read_text())["cases"]}
bad, by = [], {c["id"]: c for c in D["controls"]}
if len(by) != len(D["controls"]): bad.append("duplicate control id")
bad += [f"{c['id']}: the rules give {evaluate(c['record'])}" for c in D["controls"] if evaluate(c["record"]) != c["expected"]]
for m in D["mutants"]:
    found = [c["id"] for c in D["controls"] if evaluate(c["record"], m["wrong_rule"]) != c["expected"]]
    if not found or found != m["detected_by"]: bad.append(f"{m['id']}: changes {found}, registered {m['detected_by']}")
for c in X["false_claims"] + X["open_claims"]:
    k = by.get(c["control"])
    if not k or f"({c['id']})" not in k["case"] or k["expected"]["result"] == "SUFFICIENT": bad.append(f"{c['id']}: no matching control")
    if SEEN[c["id"]]["accepted_code"] != ["VERIFIED", "VERIFIED_PASS"]: bad.append(f"{c['id']}: accepted code did not verify it")

MEANS = {"eq": lambda x, v: x == v, "le": lambda x, v: x <= v, "lt": lambda x, v: x < v, "ge": lambda x, v: x >= v, "gt": lambda x, v: x > v}
RANK = {"REVIEWED_ARGUMENT": 0, "CERTIFICATE_CHECKED": 1}
BASIS = {"REVIEWED_ARGUMENT": {"kind": "argument", "reviewed_by": "x"}, "CERTIFICATE_CHECKED": {"kind": "certificate"}}
tried, tally = 0, {}
for kind, domain in (("value", "integer"), ("value", "real"), ("minimum", "integer")):
    worlds = [x / 2 for x in range(-2, 9) if domain == "real" or x % 2 == 0] + ([None] if kind == "minimum" else [])   # None: the quantity does not exist
    atoms = [(r, v) for r in MEANS for v in range(1, 3)]
    for (e1, s1), (e2, s2) in itertools.product(itertools.product(atoms, RANK), repeat=2):
        for shown in ((None, *RANK) if kind == "minimum" else (None,)):
            ev = [(e1, s1), (e2, s2)] + ([("exists", shown)] if shown else [])
            items = [{"id": str(n), "about": "q", "states": {"rel": e} if e == "exists" else {"rel": e[0], "value": str(e[1])}, "strength": s, "basis": BASIS[s], "premises": []} for n, (e, s) in enumerate(ev)]
            def fits(w, floor):   # does this value agree with all evidence of at least this strength? A bound says nothing where the quantity is missing
                return all(w is not None if e == "exists" else w is None or MEANS[e[0]](w, e[1]) for e, s in ev if RANK[s] >= floor)
            for goal, need in itertools.product(atoms, RANK):
                tried += 1
                holds = lambda w: w is not None and MEANS[goal[0]](w, goal[1])
                entailed = lambda f: all(holds(w) for w in worlds if fits(w, f))
                possible = [w for w in worlds if w is not None and fits(w, 0)]
                want = ("CONFLICTING" if not possible else "EXCLUDED" if not any(map(holds, possible)) else "SUFFICIENT" if entailed(RANK[need]) else "INSUFFICIENT")
                got = evaluate({"subjects": {"q": {"kind": kind, "domain": domain}}, "claim": {"about": "q", "states": {"rel": goal[0], "value": str(goal[1])}, "required": need}, "evidence": items})
                tally[got["result"]] = tally.get(got["result"], 0) + 1
                best = next((s for s, f in sorted(RANK.items(), key=lambda x: -x[1]) if entailed(f)), None)
                if got["result"] != want or want in ("SUFFICIENT", "INSUFFICIENT") and got["strength"] != best:
                    bad.append(f"{kind} {domain} {ev} {goal} {need}: meaning gives {want} {best}, rules give {got}")
print(json.dumps({"controls": len(by), "expected": {r: sum(c["expected"]["result"] == r for c in by.values()) for r in ("SUFFICIENT", "INSUFFICIENT", "EXCLUDED", "CONFLICTING", "REFUSED")},
                  "interface_controls_not_run": len(D["interface_controls"]), "mutants": len(D["mutants"]), "counterexamples": len(X["false_claims"]), "open_claims": len(X["open_claims"]),
                  "small_cases_against_plain_meaning": tried, "small_case_results": tally, "problems_found": len(bad), "problems": bad[:20]}, indent=1))
sys.exit(bool(bad))
