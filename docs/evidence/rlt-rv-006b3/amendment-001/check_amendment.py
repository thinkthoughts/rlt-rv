"""Combine the RLT-RV-006B3 registration with amendment 001 and check the result. Implements no caller.

    python3 -I check_amendment.py [EFFECTIVE.json]      # also writes the combined controls
"""
import itertools
import json
import sys
from pathlib import Path

H = Path(__file__).resolve().parent
D, A = json.loads((H.parent / "controls.json").read_text(encoding="utf-8")), json.loads((H / "amendment.json").read_text(encoding="utf-8"))
gone, bad = {r["id"] for r in A["retires"]}, []


def merge(old, new):
    new = {x["id"]: x for x in new}
    if set(new) - {x["id"] for x in old}:
        bad.append(f"replaces something unregistered: {sorted(set(new) - {x['id'] for x in old})}")
    return [new.get(x["id"], x) for x in old if x["id"] not in gone]


replace = lambda ids: [r for r in A["replaces"] if r["id"] in ids]  # noqa: E731
flat = [c for g in D["controls"].values() for c in g]
rows = merge(flat, replace({c["id"] for c in flat})) + [c for c in A["adds"] if "violates" in c]
props = merge(D["properties"], replace({p["id"] for p in D["properties"]})) + [c for c in A["adds"] if "violates" not in c]
cond, muts = merge(D["conditions"], A["conditions"]), merge(D["mutants"], A["mutants"]["replaces"]) + A["mutants"]["adds"]
if len(replace({x["id"] for x in flat + D["properties"]})) != len(A["replaces"]):
    bad.append("a replacement names no registered control")


def judge(violated, dropped=()):
    return next((c["failure"] for c in cond if c["id"] in violated and c["id"] not in dropped), None)


ids = [x["id"] for x in rows + props + D["compatibility"] + muts]
if len(ids) != len(set(ids)):
    bad.append("an id appears twice")
by, live = {c["id"]: c for c in rows}, {c["id"] for c in cond}
for c in rows:
    if set(c["violates"]) - live:
        bad.append(f"{c['id']}: violates a retired condition")
    if c["violates"] and (c["outcome"], c["detail"]) != ("EXECUTION_FAILURE", judge(c["violates"])):
        bad.append(f"{c['id']}: the conditions give {judge(c['violates'])}")
    if not c["violates"] and c["outcome"] == "EXECUTION_FAILURE" and c["detail"] != "CALLER_ERROR":
        bad.append(f"{c['id']}: fails with every condition met")
for c in cond:
    if not any(r["detail"] == c["failure"] for r in rows):
        bad.append(f"{c['id']}: no control ends in {c['failure']}")
    if sum(m.get("drops") == c["id"] for m in muts) != (c["id"] != "B02"):
        bad.append(f"{c['id']}: no mutant, or several")
decisive = {}
for m in muts:
    if not m["detected_by"] or set(m["detected_by"]) - set(ids):
        bad.append(f"{m['id']}: detected by an unknown control, or none")
    if "drops" in m:
        after = {i: judge(by[i]["violates"], (m["drops"],)) for i in m["detected_by"]}
        bad += [f"{m['id']}: {i} gives the same outcome" for i, x in after.items() if x == by[i]["detail"]]
        decisive[m["drops"]] = None in after.values()
grants = sum(all(v) or judge([c["id"] for c, ok in zip(cond, v) if not ok]) is None for v in itertools.product((True, False), repeat=len(cond)))
if grants != 1:
    bad.append(f"{grants} combinations let the report decide")
total = len(rows) + len(props) + len(D["compatibility"])
print(json.dumps({"replaced_controls": len(A["replaces"]), "added_controls": len(A["adds"]), "controls_total": total, "conditions": len(cond), "mutants_total": len(muts),
                  "combinations_of_conditions": 2 ** len(cond), "combinations_that_let_the_report_decide": grants,
                  "conditions_backed_by_a_later_one": sorted(k for k, v in decisive.items() if not v), "problems": bad}, indent=1))
if len(sys.argv) > 1:
    out = {"format": "rlt-rv-006b3/effective/1", "from": ["controls.json", "amendment-001/amendment.json"], "conditions": cond, "controls": rows, "properties": props, "compatibility": D["compatibility"], "mutants": muts}
    Path(sys.argv[1]).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
sys.exit(bool(bad))
