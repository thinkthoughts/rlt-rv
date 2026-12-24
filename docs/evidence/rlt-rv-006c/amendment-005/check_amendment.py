"""Self-check of 006C amendment 005. Reads JSON only.   python -I check_amendment.py"""
import itertools, json, sys
from pathlib import Path
H = Path(__file__).resolve().parent
N = json.loads((H / "amendment.json").read_text(encoding="utf-8"))
O = {n: json.loads((H.parent / f"amendment-{n}/amendment.json").read_text(encoding="utf-8")) for n in ("001", "003", "004")}
R = json.loads((H.parent / "controls.json").read_text(encoding="utf-8"))
OLD, bad = O["001"], []


def first(rules, x):
    return next(r for r in rules if all(x[k] in v for k, v in r["when"].items()))


def judge(c, rules):
    res = [first(rules, e)["result"] for e in c["entries"]]
    x = {"base": c["base"], "pinned": c["pinned"], "contradicted": "CONTRADICTED" in res, "contradiction_open": "CONTRADICTION_OPEN" in res, "blocked": "BLOCKED" in res,
         "open_mandatory": any(r == "NOT_ESTABLISHED" and e["mandatory"] for r, e in zip(res, c["entries"]))}
    v = first(OLD["overall"]["rules"], x)["result"]
    return res, v, {"VERIFIED": 0, "FAIL": 1, "INCOMPLETE": 3}[v]


def want(c):
    return c["entry_results"], c["overall"], c["exit"]


I, rules = N["entry"]["inputs"], N["entry"]["rules"]
space = [dict(zip(I, v)) for v in itertools.product(*I.values())]
same = 0
for x in space:
    r = first(rules, x)["result"]
    if x["identity"] == "MEASURED_MATCH" and x["checker"] != "EXECUTION_FAILURE":
        same += 1
        if r != first(OLD["entry"]["rules"], {k: v for k, v in x.items() if k != "identity"})["result"]:
            bad.append(f"measured identity changes an answer: {x}")
    if x["identity"] != "MEASURED_MATCH" and r not in ("BLOCKED", "CONTRADICTION_OPEN"):
        bad.append(f"settled or left harmless without a measured identity: {x}")
    if x["checker"] == "CONTRADICTED" and r in ("CONSISTENT", "NOT_ESTABLISHED"):
        bad.append(f"a contradiction disappears: {x}")
old = 0
for c in OLD["table_controls"]:
    old += 1
    if judge({**c, "entries": [{**e, "identity": "MEASURED_MATCH"} for e in c["entries"]]}, rules) != want(c):
        bad.append(f"{c['id']} of amendment 001 changes")
bad += [f"{c['id']}: {judge(c, rules)}" for c in N["table_controls"] if judge(c, rules) != want(c)]
ids = [c["id"] for c in N["table_controls"] + N["behaviour_controls"]]
for m in N["mutants"]:
    if "drop" in m["change"]:
        got = [c["id"] for c in N["table_controls"] if judge(c, [r for r in rules if r["id"] != m["change"]["drop"]]) != want(c)]
        if got != m["detected_by"]:
            bad.append(f"{m['id']}: changes {got}")
    bad += [f"{m['id']}: unknown {i}" for i in m["detected_by"] if i not in ids]
bad += [f"gate: unknown {i}" for i in N["mandatory_gate"]["controls"] if i not in ids]
earlier_c = {c["id"] for g, v in R.items() if isinstance(v, list) and g != "mutants" for c in v if isinstance(c, dict) and "id" in c}
earlier_m = {m["id"] for m in R["mutants"]}
for d in O.values():
    earlier_c |= {c["id"] for g in ("table_controls", "behaviour_controls", "controls") for c in d.get(g, [])}
    earlier_m |= {m["id"] for m in d.get("mutants", [])}
if (earlier_c | earlier_m) & (set(ids) | {m["id"] for m in N["mutants"]}) or len(set(ids)) != len(ids):
    bad.append("an id is used twice")
print(json.dumps({"added_controls": len(ids), "added_mutants": len(N["mutants"]), "all_controls": len(earlier_c) + len(ids), "all_mutants": len(earlier_m) + len(N["mutants"]), "entry_inputs": len(space),
                  "inputs_unchanged_from_amendment_001": same, "earlier_table_controls_kept": old, "problems": bad}, indent=1))
sys.exit(bool(bad))
