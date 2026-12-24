"""Check that the RLT-RV-006C registration agrees with itself. Reads controls.json; implements nothing in RLT-RV.

    python3 -I check_registration.py

Both tables are total and every rule is used by a control. Every integration control follows from the tables. Over all
inputs: a contradiction excludes VERIFIED, an entry never raises a verdict, FAIL stays FAIL, and CONSISTENT needs both
links. Each table mutant changes exactly the controls registered as detecting it.
"""
import itertools, json, sys
from pathlib import Path

D = json.loads((Path(__file__).parent / "controls.json").read_text(encoding="utf-8"))
ENTRY, OVERALL, bad = D["entry"], D["overall"], []
RANK = {"FAIL": 0, "INCOMPLETE": 1, "VERIFIED": 2}


def first(rules, env):
    return next(((r["result"], r["id"]) for r in rules if all(env[k] in v for k, v in r["when"].items())), (None, None))


def evaluate(c, entry=ENTRY["rules"], total=OVERALL["rules"], optional="counted"):
    lanes = [first(entry, e) for e in c["entries"]]
    seen = [(x[0], e["mandatory"]) for x, e in zip(lanes, c["entries"]) if optional == "counted" or e["mandatory"]]
    env = {"base": c["base"], "contradicted": any(r == "CONTRADICTED" for r, _ in seen), "contradiction_open": any(r == "CONTRADICTION_OPEN" for r, _ in seen),
           "blocked": any(r == "BLOCKED" for r, _ in seen), "open_mandatory": any(m and r == "NOT_ESTABLISHED" for r, m in seen)}
    o = first(total, env)
    return [x[0] for x in lanes], o[0], {x[1] for x in lanes} | {o[1]}


def space(t):
    return [dict(zip(t["inputs"], v)) for v in itertools.product(*t["inputs"].values())]


for name, t in (("entry", ENTRY), ("overall", OVERALL)):
    got = [first(t["rules"], x) for x in space(t)]
    if any(r is None for r, _ in got):
        bad.append(f"{name}: undecided input")
    if {r["id"] for r in t["rules"]} - {i for _, i in got}:
        bad.append(f"{name}: a rule never decides")
for x in space(ENTRY):
    if first(ENTRY["rules"], x)[0] == "CONSISTENT" and (x["checker"], x["proof_link"], x["termination_link"]) != ("CONSISTENT", "INDEPENDENT", "INDEPENDENT"):
        bad.append(f"CONSISTENT without both links: {x}")
for x in space(OVERALL):
    r = first(OVERALL["rules"], x)[0]
    if RANK[r] > RANK[x["base"]] or (x["base"] == "FAIL") and r != "FAIL":
        bad.append(f"verdict raised: {x}")
    if r == "VERIFIED" and (x["contradicted"] or x["contradiction_open"] or x["blocked"] or x["open_mandatory"]):
        bad.append(f"VERIFIED despite an entry: {x}")
# end to end, over every base, every single entry and every pair: a contradicted checker result excludes VERIFIED, optional or not
one = [{**e, "mandatory": m} for e in space(ENTRY) for m in (True, False)]
pairs = 0
for base in OVERALL["inputs"]["base"]:
    for es in itertools.chain(((e,) for e in one), itertools.product(one, one)):
        pairs += 1
        if any(e["checker"] in ("CONTRADICTED", "REFUSED") for e in es) and evaluate({"base": base, "entries": es})[1] == "VERIFIED":
            bad.append(f"VERIFIED beside a contradiction or a refused record: {base} {es}")
used, C = set(), D["integration"]
for c in C:
    lanes, o, rules = evaluate(c)
    used |= rules
    if (lanes, o) != (c["entry_results"], c["overall"]) or c["exit"] != {"VERIFIED": 0, "FAIL": 1, "INCOMPLETE": 3}[o]:
        bad.append(f"{c['id']}: the tables give {lanes} {o}")
if {r["id"] for t in (ENTRY, OVERALL) for r in t["rules"]} - used:
    bad.append(f"rules without a control: {sorted({r['id'] for t in (ENTRY, OVERALL) for r in t['rules']} - used)}")
tables = 0
for m in D["mutants"]:
    ch = m["change"]
    if "code" in ch:
        continue
    tables += 1
    keep = lambda t: [r for r in t["rules"] if r["id"] != ch.get("drop")]
    found = [c["id"] for c in C if evaluate(c, keep(ENTRY), keep(OVERALL), "ignored" if "optional" in ch else "counted")[:2] != (c["entry_results"], c["overall"])]
    if found != m["detected_by"]:
        bad.append(f"{m['id']}: changes {found}, registered {m['detected_by']}")
groups = ("integration", "fields", "compatibility", "adversarial", "reading")
ids = [x["id"] for g in (*groups, "mutants") for x in D[g]]
if len(ids) != len(set(ids)):
    bad.append("duplicate id")
bad += [f"{m['id']}: unknown control {i}" for m in D["mutants"] for i in m["detected_by"] if i not in ids]
print(json.dumps({"entry_inputs": len(space(ENTRY)), "overall_inputs": len(space(OVERALL)), "end_to_end_cases": pairs, "controls": {g: len(D[g]) for g in groups},
                  "controls_total": sum(len(D[g]) for g in groups), "mutants": len(D["mutants"]), "table_mutants_checked_here": tables, "problems": bad}, indent=1))
sys.exit(bool(bad))
