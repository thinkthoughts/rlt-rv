"""Self-check of RLT-SDK-013 amendment 001. Reads JSON only.   python -I check_amendment.py"""
import itertools, json, sys
from pathlib import Path
H = Path(__file__).resolve().parent
load = lambda p: json.loads((H / p).read_text(encoding="utf-8"))
N, R, C, D, bad = load("amendment.json"), load("../controls.json"), load("006c-amendment-005.json"), load("dependencies.json"), []


def first(rules, x):
    return next(r for r in rules if all(x[k] in v for k, v in r["when"].items()))


def judge(c, rules):
    res = [first(rules, e)["result"] for e in c["entries"]]
    r = first(R["overall"]["rules"], {"base": c["base"], "pinned": c["pinned"], "contradicted": "CONTRADICTED" in res, "contradiction_open": "CONTRADICTION_OPEN" in res, "blocked": "BLOCKED" in res,
                                      "open_required": any(a == "NOT_ESTABLISHED" and e["required"] for a, e in zip(res, c["entries"]))})
    return res, r["result"], r["exit"]


def want(c):
    return c["entry_results"], c["status"], c["exit"]


rules, I = N["entry"]["rules"], N["entry"]["inputs"]
space, cases, zero = [dict(zip(I, v)) for v in itertools.product(*I.values())], 0, 0
for x in space:
    r = first(rules, x)["result"]
    if x["identity"] == "MEASURED_MATCH":  # registration 001 keeps its answers; a valid resolution counts like no history
        o = {k: v for k, v in x.items() if k not in ("history", "identity")} | {"earlier_contradiction": x["history"] == "UNRESOLVED"}
        if r != first(R["entry"]["rules"], o)["result"]:
            bad.append(f"differs from registration 001: {x}")
    if x["readback"] == "INTACT" and x["history"] != "UNRESOLVED" and x["outcome"] != "ABSENT":
        y = {"checker": x["outcome"], "origin": {"RERUN": "REPRODUCED"}.get(x["origin"], x["origin"]), **{k: x[k] for k in ("proof_link", "termination", "identity")}}
        if r != first(C["entry"]["rules"], y)["result"]:
            bad.append(f"differs from 006C amendment 005: {x}")
    for q, base, pin in itertools.product((True, False), R["overall"]["inputs"]["base"], (True, False)):
        cases += 1
        code = judge({"base": base, "pinned": pin, "entries": [{**x, "required": q}]}, rules)[2]
        zero += code == 0
        if code == 0 and (x["outcome"] == "CONTRADICTED" or x["history"] == "UNRESOLVED" or x["identity"] != "MEASURED_MATCH" or not pin):
            bad.append(f"exit 0 for {x}")
        if r != "NOT_ESTABLISHED" and code != judge({"base": base, "pinned": pin, "entries": [{**x, "required": not q}]}, rules)[2]:
            bad.append(f"optional changes the effect of {r}")
for c in R["table_controls"]:
    e = [{k: v for k, v in x.items() if k != "earlier_contradiction"} | {"history": "UNRESOLVED" if x["earlier_contradiction"] else "NONE", "identity": "MEASURED_MATCH"} for x in c["entries"]]
    if judge({**c, "entries": e}, rules) != want(c):
        bad.append(f"{c['id']} of registration 001 changes")
bad += [f"{c['id']}: {judge(c, rules)}" for c in N["table_controls"] if judge(c, rules) != want(c)]
S = N["strict"]
exits = {(o, v): next(x[2] for x in S["exit"] if x[0] == o and x[1] in ("*", v)) for o in S["operation"] for v in S["verification"]}
if [k for k, v in exits.items() if v == 0] != [("COMPLETED", "SATISFIED")] or exits["COMPLETED", "CONTRADICTED"] != 1:
    bad.append("strict exits")
P, replays = N["replay"], 0
for s, a, b, pin in itertools.product(P["replay"], P["side"], P["side"], (True, False)):
    replays += 1
    r = next(r for r in P["rules"] if all({"any_side": a in v or b in v, "replay": s in v, "pinned": pin in v}[k] for k, v in r["when"].items()))
    if "CONTRADICTED" in (a, b) and (r["verification"], r["exit"]) != ("CONTRADICTED", 1) or r["exit"] == 0 and (s, a, b, pin) != ("REPRODUCED", "SATISFIED", "SATISFIED", True):
        bad.append(f"replay {s}, {a}, {b}, {pin}")
ids = [c["id"] for c in N["table_controls"] + N["behaviour_controls"]]
old = [c["id"] for c in R["table_controls"] + R["behaviour_controls"]] + [m["id"] for m in R["mutants"]]
for m in N["mutants"]:
    if "drop" in m["change"]:
        got = [c["id"] for c in N["table_controls"] if judge(c, [r for r in rules if r["id"] != m["change"]["drop"]]) != want(c)]
        if got != m["detected_by"]:
            bad.append(f"{m['id']}: changes {got}")
    bad += [f"{m['id']}: unknown {i}" for i in m["detected_by"] if i not in ids]
if len(set(ids + old + [m["id"] for m in N["mutants"]])) != len(ids + old) + len(N["mutants"]):
    bad.append("an id is used twice")
bad += [f"replaces unknown {i}" for i in N["replaces"] if i not in old]
if {c["condition"] for c in N["table_controls"] + N["behaviour_controls"]} != {2, 3, 4, 5, 6, 8}:
    bad.append("a condition has no control")
items, done = {i["id"]: i for i in D["items"]}, []
while len(done) < len(items):
    ready = [i for i in items if i not in done and all(n in done for n in items[i]["needs"])]
    if not ready:
        bad.append("dependency cycle or unknown item"); break
    done += ready
print(json.dumps({"added_controls": len(ids), "added_mutants": len(N["mutants"]), "all_controls": len(ids) + len(R["table_controls"] + R["behaviour_controls"]), "all_mutants": len(N["mutants"]) + len(R["mutants"]),
                  "entry_inputs": len(space), "single_entry_cases": cases, "of_them_exit_0": zero, "strict_combinations": len(exits), "replay_combinations": replays, "order": done, "problems": bad}, indent=1))
sys.exit(bool(bad))
