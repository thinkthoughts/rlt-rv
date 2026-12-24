"""Self-check of the RLT-RV-009 proposal. Reads JSON only.   python -I check_registration.py"""
import itertools, json, sys
from pathlib import Path
H = Path(__file__).resolve().parent
load = lambda p: json.loads((H / p).read_text(encoding="utf-8"))
N, K, O, S, bad = load("controls.json"), load("inputs/006c-amendment-005.json"), load("inputs/006c-amendment-001.json"), load("inputs/sdk-013-amendment-001.json"), []
EXIT = {"VERIFIED": 0, "FAIL": 1, "INCOMPLETE": 3}


def first(rules, x):
    return next(r for r in rules if all(x[k] in v for k, v in r["when"].items()))["result"]


def judge(c, er, vr):
    res = [first(er, e) for e in c["entries"]]
    v = first(vr, {**{k: c[k] for k in ("base", "pinned", "history_state", "orphan_unresolved")}, "contradicted": "CONTRADICTED" in res, "contradiction_open": "CONTRADICTION_OPEN" in res,
                   "blocked": "BLOCKED" in res, "open_mandatory": any(r == "NOT_ESTABLISHED" and e["mandatory"] for r, e in zip(res, c["entries"]))})
    return res, v, EXIT[v]


def space(i):
    return [dict(zip(i, v)) for v in itertools.product(*i.values())]


er, vr, same = N["entry"]["rules"], N["overall"]["rules"], 0
entries, overall = space(N["entry"]["inputs"]), space(N["overall"]["inputs"])
for x in entries:
    old, new = first(K["entry"]["rules"], {k: v for k, v in x.items() if k != "history"}), first(er, x)
    if x["history"] != "UNRESOLVED":
        same += 1
        if old != new:
            bad.append(f"changes without an unresolved history: {x}")
    elif new in ("CONSISTENT", "NOT_ESTABLISHED") or old == "CONTRADICTED" != new:
        bad.append(f"an unresolved contradiction is lost: {x}")
for x in overall:
    old, new = first(O["overall"]["rules"], {k: x[k] for k in O["overall"]["inputs"]}), first(vr, x)
    if x["history_state"] == "PINNED" and not x["orphan_unresolved"] and old != new:
        bad.append(f"overall changes with a clean history: {x}")
    if new != old and new != "INCOMPLETE" or old == "FAIL" != new:
        bad.append(f"history improves or hides a verdict: {x}")
    if new == "VERIFIED" and (x["history_state"] != "PINNED" or x["orphan_unresolved"]):
        bad.append(f"VERIFIED over a history problem: {x}")
want = lambda c: (c["entry_results"], c["overall"], c["exit"])
bad += [f"{c['id']}: {judge(c, er, vr)}" for c in N["table_controls"] if judge(c, er, vr) != want(c)]
ids = [c["id"] for c in N["table_controls"] + N["behaviour_controls"]]
for m in N["mutants"]:
    if "drop" in m["change"]:
        a, b = ([r for r in rs if r["id"] != m["change"]["drop"]] for rs in (er, vr))
        got = [c["id"] for c in N["table_controls"] if judge(c, a, b) != want(c)]
        if got != m["detected_by"]:
            bad.append(f"{m['id']}: changes {got}")
    bad += [f"{m['id']}: unknown {i}" for i in m["detected_by"] if i not in ids]
if len(set(ids)) != len(ids):
    bad.append("an id is used twice")
R = N["resolution"]
if set(R["corresponds_to_sdk"].values()) != set(S["resolution"]["inputs"]) or set(R["corresponds_to_sdk"]) != set(R["inputs"]) or R["rule"] != S["resolution"]["rule"]:
    bad.append("the resolution rule differs from RLT-SDK-013")
print(json.dumps({"controls": len(ids), "mutants": len(N["mutants"]), "entry_inputs": len(entries), "unchanged_from_006c": same, "overall_inputs": len(overall),
                  "resolution_combinations": len(space(R["inputs"])), "problems": bad}, indent=1))
sys.exit(bool(bad))
