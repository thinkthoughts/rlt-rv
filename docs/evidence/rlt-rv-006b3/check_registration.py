"""Check that the RLT-RV-006B3 registration agrees with itself. Implements no caller and starts no checker.

    python3 -I check_registration.py
"""
import itertools
import json
import sys
from pathlib import Path

D = json.loads((Path(__file__).resolve().parent / "controls.json").read_text(encoding="utf-8"))
COND = [(c["id"], c["failure"]) for c in D["conditions"]]
CODE, bad = dict(COND), []


def judge(violated, dropped=()):
    """The registered decision: the first condition that fails names the failure; None means that the report decides."""
    return next((code for i, code in COND if i in violated and i not in dropped), None)


rows = [c for g in D["controls"].values() for c in g]
ids = [x["id"] for x in rows + D["properties"] + D["compatibility"] + D["mutants"]]
if len(ids) != len(set(ids)):
    bad.append("an id appears twice")
by = {c["id"]: c for c in rows}
for c in rows:
    got = judge(c["violates"])
    if c["violates"] and (c["outcome"], c["detail"]) != ("EXECUTION_FAILURE", got):
        bad.append(f"{c['id']}: the conditions give {got}")
    if not c["violates"] and c["outcome"] == "EXECUTION_FAILURE" and c["detail"] != "CALLER_ERROR":
        bad.append(f"{c['id']}: fails with every condition met")
    if c["outcome"] == "VERDICT" and c["detail"] not in D["outcomes"]["VERDICT"]:
        bad.append(f"{c['id']}: unknown verdict")
grants = sum(judge([i for (i, _), ok in zip(COND, v) if not ok]) is None for v in itertools.product((True, False), repeat=len(COND)))
if grants != 1:
    bad.append(f"{grants} combinations let the report decide")
for i, code in COND:
    if not any(c["detail"] == code for c in rows):
        bad.append(f"{i}: no control ends in {code}")
    if [m["drops"] for m in D["mutants"] if m.get("drops") == i] != [i] and i not in ("B02",):
        bad.append(f"{i}: no mutant, or several")
known, decisive = set(ids), {}
for m in D["mutants"]:
    if not m["detected_by"] or set(m["detected_by"]) - known:
        bad.append(f"{m['id']}: detected by an unknown control, or none")
    if "drops" in m:
        for i in m["detected_by"]:
            if judge(by[i]["violates"], (m["drops"],)) == by[i]["detail"]:
                bad.append(f"{m['id']}: {i} gives the same outcome")
        decisive[m["drops"]] = any(judge(by[i]["violates"], (m["drops"],)) is None for i in m["detected_by"])
if set(D["bound_exit_statuses"]) & {"0", "1", "2", "3"}:
    bad.append("a bound exit status could be read as a verdict")
out = {"controls": {g: len(v) for g, v in D["controls"].items()} | {"properties": len(D["properties"]), "compatibility": len(D["compatibility"])},
       "controls_total": len(rows) + len(D["properties"]) + len(D["compatibility"]), "mutants": len(D["mutants"]),
       "combinations_of_conditions": 2 ** len(COND), "combinations_that_let_the_report_decide": grants,
       "conditions_whose_loss_alone_would_let_a_bad_report_decide": sorted(k for k, v in decisive.items() if v),
       "conditions_backed_by_a_later_one": sorted(k for k, v in decisive.items() if not v), "problems": bad}
print(json.dumps(out, indent=1))
sys.exit(bool(bad))
