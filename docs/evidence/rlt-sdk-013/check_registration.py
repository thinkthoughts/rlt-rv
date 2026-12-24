"""Self-check of the RLT-SDK-013 registration. Reads JSON only; runs no RLT-RV and no SDK code.   python -I check_registration.py"""
import itertools, json, sys
from collections import Counter
from pathlib import Path

H = Path(__file__).resolve().parent
R, CX, D = (json.loads((H / f"{n}.json").read_text(encoding="utf-8")) for n in ("controls", "counterexamples", "dependencies"))
OLD = json.loads((H.parent / "rlt-rv-006c/amendment-001/amendment.json").read_text(encoding="utf-8"))
KEYS, bad = tuple(R["entry"]["inputs"]), []


def first(rules, x):
    return next(r for r in rules if all(x[k] in v for k, v in r["when"].items()))


def judge(entries, base, pinned, er=None, vr=None, required_only=False):
    res = [first(er or R["entry"]["rules"], e)["result"] for e in entries]
    seen = [r for r, e in zip(res, entries) if e["required"] or not required_only]
    r = first(vr or R["overall"]["rules"], {"base": base, "pinned": pinned, "contradicted": "CONTRADICTED" in seen, "contradiction_open": "CONTRADICTION_OPEN" in seen,
                                            "blocked": "BLOCKED" in seen, "open_required": any(a == "NOT_ESTABLISHED" and e["required"] for a, e in zip(res, entries))})
    return res, r["result"], r["exit"]


def space(inputs):
    return [dict(zip(inputs, v)) for v in itertools.product(*inputs.values())]


def expected(c):
    return c["entry_results"], c["status"], c["exit"]


T, entries = R["table_controls"], [{**e, "required": q} for e in space(R["entry"]["inputs"]) for q in (True, False)]
for c in T:
    if judge(c["entries"], c["base"], c["pinned"]) != expected(c):
        bad.append(f"{c['id']}: the tables give {judge(c['entries'], c['base'], c['pinned'])}")

# exit 0 needs: accepted obligations, a pin, and every entry harmless; a contradiction never gives 0, and 1 needs an established one
single, zero = 0, 0
for e, base, pinned in itertools.product(entries, R["overall"]["inputs"]["base"], (True, False)):
    (res,), status, code = judge([e], base, pinned)
    single, zero = single + 1, zero + (code == 0)
    held = e["outcome"] in ("CONTRADICTED", "EXECUTION_FAILURE", "REFUSED", "ABSENT") or e["readback"] == "BROKEN" or e["earlier_contradiction"] or e["proof_link"] == "DISAGREES" or e["origin"] == "DIFFERS"
    if code == 0 and (held or base != "SATISFIED" or not pinned) or (code == 0) != (status == "OBLIGATIONS_SATISFIED"):
        bad.append(f"exit 0 for {e}, {base}, {pinned}")
    if res == "CONTRADICTED" and code != 1 or code == 1 and base != "CONTRADICTED" and not (res == "CONTRADICTED" and e["origin"] == "RERUN" and e["proof_link"] == "INDEPENDENT"):
        bad.append(f"exit 1 for {e}, {base}, {pinned}")
    if res == "CONSISTENT" and (e["termination"], e["origin"], e["proof_link"], e["outcome"]) != ("BOUND", "RERUN", "INDEPENDENT", "CONSISTENT"):
        bad.append(f"CONSISTENT for {e}")
# one more entry never improves a result
kinds = {}
for e in entries:
    kinds.setdefault((judge([e], "SATISFIED", True)[0][0], e["required"]), e)
rank, combos = {0: 0, 3: 1, 1: 2}, 0
for n in (1, 2, 3):
    for some in itertools.product(kinds.values(), repeat=n):
        for base, pinned in itertools.product(R["overall"]["inputs"]["base"], (True, False)):
            combos += 1
            if rank[judge(list(some), base, pinned)[2]] < rank[judge(list(some[:-1]), base, pinned)[2]]:
                bad.append(f"an added entry improves {some}, {base}")

# the same answers as 006C on every input the two share
WORD, EXIT, BASE, shared = {"REPRODUCED": "RERUN"}, {"VERIFIED": 0, "FAIL": 1, "INCOMPLETE": 3}, {"VERIFIED": "SATISFIED", "FAIL": "CONTRADICTED", "INCOMPLETE": "UNRESOLVED"}, 0
for x in space(OLD["entry"]["inputs"]):
    e = {"outcome": x["checker"], "proof_link": x["proof_link"], "termination": x["termination"], "origin": WORD.get(x["origin"], x["origin"]), "readback": "INTACT", "earlier_contradiction": False}
    shared += 1
    if first(OLD["entry"]["rules"], x)["result"] != first(R["entry"]["rules"], e)["result"]:
        bad.append(f"differs from 006C: {x}")
for x in space(OLD["overall"]["inputs"]):
    y = {**{k: x[k] for k in ("contradicted", "contradiction_open", "blocked", "pinned")}, "open_required": x["open_mandatory"], "base": BASE[x["base"]]}
    shared += 1
    if EXIT[first(OLD["overall"]["rules"], x)["result"]] != first(R["overall"]["rules"], y)["exit"]:
        bad.append(f"overall differs from 006C: {x}")

every, tables = T + R["behaviour_controls"], 0
ids = [c["id"] for c in every]
for m in R["mutants"]:
    ch = m["change"]
    if "code" not in ch:
        tables += 1
        er, vr = ([r for r in R[k]["rules"] if r["id"] != ch.get("drop")] for k in ("entry", "overall"))
        found = [c["id"] for c in T if judge(c["entries"], c["base"], c["pinned"], er, vr, ch.get("required_only", False)) != expected(c)]
        if found != m["detected_by"]:
            bad.append(f"{m['id']}: changes {found}, registered {m['detected_by']}")
    bad += [f"{m['id']}: unknown control {i}" for i in m["detected_by"] if i not in ids] + ([] if m["detected_by"] else [f"{m['id']}: undetected"])
probes = {r["id"]: r["class"] for f in sorted((H / "probes").glob("results-*.json")) for r in json.loads(f.read_text(encoding="utf-8"))["rows"]}
for c in CX["counterexamples"]:
    if not c["controls"]:
        bad.append(f"{c['id']}: no control")
    if "by " not in c["probe"]:
        bad += [f"{c['id']}: unknown probe {p}" for p in c["probe"].split(", ") if p not in probes]
named = {c["counterexample"] for c in every if "counterexample" in c}
bad += [f"unknown counterexample {x}" for x in named - {c["id"] for c in CX["counterexamples"]}]
bad += ["an id is used twice"] * (len(set(ids)) != len(ids)) + [f"probe error {p}" for p, k in probes.items() if k == "PROBE_ERROR"]
items, done = {i["id"]: i for i in D["items"]}, []
while len(done) < len(items):
    ready = [i for i in items if i not in done and all(n in done for n in items[i]["needs"])]
    if not ready:
        bad.append("the dependencies form a cycle, or name an unknown item")
        break
    done += ready
print(json.dumps({"table_controls": len(T), "behaviour_controls": len(R["behaviour_controls"]), "controls": len(every), "mutants": len(R["mutants"]), "table_mutants_checked_here": tables,
                  "entry_inputs": len(entries) // 2, "single_entry_cases": single, "of_them_exit_0": zero, "cases_with_up_to_3_entries": combos, "inputs_compared_with_006c": shared,
                  "counterexamples": len(CX["counterexamples"]), "probes": dict(sorted(Counter(probes.values()).items())), "order": done, "problems": bad}, indent=1))
sys.exit(bool(bad))
