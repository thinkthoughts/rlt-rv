"""Check that the RLT-RV-006B registration agrees with itself. Reads controls.json; implements nothing in RLT-RV.

    python3 -I check_registration.py

1. every combination of inputs is decided, and every rule decides at least one combination;
2. every control's registered result follows from the registered rules;
3. every rule decides at least one control;
4. every rule mutant changes exactly the controls registered as detecting it;
5. ids are unique, exit codes follow the results, and named controls exist.
"""
import itertools, json, sys
from pathlib import Path

D = json.loads((Path(__file__).parent / "controls.json").read_text(encoding="utf-8"))
EXIT = {"CONSISTENT": 0, "CONTRADICTED": 1, "NOT_ESTABLISHED": 3, "REFUSED": 2}
bad = []


def decide(case, rules):
    for r in rules:
        if all(case[k] in v for k, v in r["when"].items()):
            return r["result"], r["id"]
    return None, None


def result(control, rules=D["rules"], aggregate="any"):
    got = [decide(c, rules)[0] for c in control["cases"]]
    return got[0] if aggregate == "first" else next(x for x in D["aggregate"]["order"] if x in got)


names = list(D["inputs"])
space = [dict(zip(names, v)) for v in itertools.product(*D["inputs"].values())]
hits = [decide(c, D["rules"]) for c in space]
if any(h[0] is None for h in hits):
    bad.append("the rules leave a combination undecided")
ids = {r["id"] for r in D["rules"]}
if ids - {h[1] for h in hits}:
    bad.append(f"rules that never decide: {ids - {h[1] for h in hits}}")
used = set()
for c in D["controls"]:
    for case in c["cases"]:
        if any(case[k] not in D["inputs"][k] for k in names):
            bad.append(f"{c['id']}: input outside its domain")
        used.add(decide(case, D["rules"])[1])
    if result(c) != c["expect"]:
        bad.append(f"{c['id']}: rules give {result(c)}, registered {c['expect']}")
if ids - used:
    bad.append(f"rules without a control: {ids - used}")
checked = 0
for m in D["mutants"]:
    ch = m["change"]
    if "code" in ch:
        continue
    rules = [r for r in D["rules"] if r["id"] != ch.get("drop")]
    rules = [{**r, "when": ch["when"]} if r["id"] == ch.get("rule") else r for r in rules]
    found = [c["id"] for c in D["controls"] if result(c, rules, ch.get("aggregate", "any")) != c["expect"]]
    checked += 1
    if found != m["detected_by"]:
        bad.append(f"{m['id']}: changes {found}, registered {m['detected_by']}")
every = [x for k in ("controls", "refusals", "axioms", "separation", "mutants") for x in D[k]]
known = [x["id"] for x in every]
if len(known) != len(set(known)):
    bad.append("duplicate id")
bad += [f"{x['id']}: exit {x['exit']}" for x in every if "exit" in x and EXIT[x["expect"]] != x["exit"]]
bad += [f"{m['id']}: unknown control {i}" for m in D["mutants"] for i in m["detected_by"] if i not in known]
print(json.dumps({"combinations": len(space), "rules": len(ids), "controls": len(known) - len(D["mutants"]), "mutants": len(D["mutants"]),
                  "rule_mutants_checked_here": checked, "problems": bad}, indent=1))
sys.exit(bool(bad))
