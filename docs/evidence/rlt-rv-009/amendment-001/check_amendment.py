"""Self-check of RLT-RV-009 amendment 001. Reads JSON, and steps through a small model of the write order.   python -I check_amendment.py

The model is part of the registration. It is no implementation: it touches no file and no RLT-RV code."""
import itertools, json, sys
from pathlib import Path
H = Path(__file__).resolve().parent
load = lambda p: json.loads((H / p).read_text(encoding="utf-8"))
N, R, O, bad = load("amendment.json"), load("../controls.json"), load("../inputs/006c-amendment-001.json"), []
space = lambda i: [dict(zip(i, v)) for v in itertools.product(*i.values())]


def first(rules, x, key, drop=None):
    return next(r[key] for r in rules if r["id"] != drop and all(x[k] in v for k, v in r["when"].items()))


def judge(c, ds=None, dv=None):
    st = first(N["state"]["rules"], c["facts"], "state", ds)
    return st, first(N["overall"]["rules"], {"base": "VERIFIED", "pinned": True, "contradicted": c["contradicted"], "contradiction_open": False, "blocked": False, "open_mandatory": False, "history_state": st, "orphan_unresolved": False}, "result", dv)


facts = space(N["state"]["inputs"])
anchored = [x for x in facts if first(N["state"]["rules"], x, "state") == "ANCHORED"]
for x in anchored:
    if x["marker"] or x["history"] != "INTACT" or x["anchor"] != "EQUAL" or x["relatives"] not in ("NONE", "NAMED_CLEAN") or x["origin"] != "GENESIS" or x["interruption"] == "UNACKNOWLEDGED":
        bad.append(f"anchored: {x}")
rows = space(N["overall"]["inputs"])
for x in rows:
    old, new = first(O["overall"]["rules"], {k: x[k] for k in O["overall"]["inputs"]}, "result"), first(N["overall"]["rules"], x, "result")
    if x["history_state"] == "ANCHORED" and not x["orphan_unresolved"] and old != new or old == "FAIL" != new or new == "VERIFIED" and x["history_state"] != "ANCHORED":
        bad.append(f"overall: {x}")
was = {"PINNED": "ANCHORED", "UNPINNED": "UNANCHORED", "BROKEN": "BROKEN"}
for x in space(R["overall"]["inputs"]):
    if first(R["overall"]["rules"], x, "result") != first(N["overall"]["rules"], {**x, "history_state": was[x["history_state"]]}, "result"):
        bad.append(f"differs from proposal 001: {x}")
bad += [f"{c['id']}: {judge(c)}" for c in N["table_controls"] if judge(c) != (c["state"], c["overall"])]

# ---- the write order: stop after every step, recover, stop the recovery after every step, recover again
RUN = {"registered": ["marker", "withdraw", "outcome", "evidence", "record", "reports", "unmark"], "record_last": ["marker", "withdraw", "outcome", "evidence", "reports", "unmark", "record"],
       "marker_first": ["marker", "withdraw", "outcome", "evidence", "unmark", "record", "reports"], "reports_kept": ["outcome", "marker", "evidence", "record", "reports", "unmark"]}


def step(d, s, truth):
    d = dict(d)
    if s == "marker": d["marker"] = True
    elif s == "withdraw": d["shown"] = None
    elif s == "outcome": d["outcome"] = truth
    elif s == "record": d["records"] += truth == "CONTRADICTED" and not d["records"]
    elif s == "reports": d["shown"] = "VERIFIED" if truth == "CONSISTENT" else "FAIL"
    elif s == "note": d["interruptions"] += 1
    elif s == "unmark": d["marker"] = False
    elif s == "convert": d["records"] += d["outcome"] == "CONTRADICTED" and not d["records"]
    return d


def explore(order="registered", recover="convert"):
    problems, n = set(), 0
    start = {"marker": False, "outcome": None, "records": 0, "shown": "VERIFIED", "interruptions": 0}
    for truth in ("CONSISTENT", "CONTRADICTED"):
        for cut in range(len(RUN[order]) + 1):
            d = start
            for s in RUN[order][:cut]:
                d = step(d, s, truth)
            begun, done = cut > 0, cut == len(RUN[order])
            n += 1
            if truth == "CONTRADICTED" and d["outcome"] and not d["marker"] and not d["records"]:
                problems.add("a stored contradiction is neither recorded nor marked")
            if begun and not done and not d["marker"] and d["shown"] == "VERIFIED":
                problems.add("an unfinished run leaves VERIFIED readable")
            if truth == "CONTRADICTED" and d["outcome"] and not d["marker"] and d["shown"] == "VERIFIED":
                problems.add("VERIFIED stands beside a stored contradiction")
            if not d["marker"]:
                continue
            REC = [recover, "note", "unmark"]
            for stop in range(len(REC) + 1):
                e = d
                for s in REC[:stop]:
                    e = step(e, s, truth)
                if e["marker"]:
                    for s in REC:
                        e = step(e, s, truth)
                n += 1
                if d["outcome"] == "CONTRADICTED" and e["records"] != 1:
                    problems.add("recovery loses or doubles a contradiction")
                if not e["interruptions"]:
                    problems.add("an interruption leaves no trace")
    return n, sorted(problems)


stops, found = explore()
bad += [f"write order: {p}" for p in found]
ids = [c["id"] for c in N["table_controls"] + N["behaviour_controls"]]
old = [c["id"] for g in ("table_controls", "behaviour_controls", "mutants") for c in R[g]]
for m in N["mutants"]:
    ch = m["change"]
    if "drop_state" in ch or "drop_overall" in ch:
        got = [c["id"] for c in N["table_controls"] if judge(c, ch.get("drop_state"), ch.get("drop_overall")) != (c["state"], c["overall"])]
        if got != m["detected_by"]:
            bad.append(f"{m['id']}: changes {got}")
    if ("order" in ch or "recover" in ch) and not explore(ch.get("order", "registered"), ch.get("recover", "convert"))[1]:
        bad.append(f"{m['id']}: the model finds nothing wrong")
    bad += [f"{m['id']}: unknown {i}" for i in m["detected_by"] if i not in ids]
if len(set(ids + old + [m["id"] for m in N["mutants"]])) != len(ids + old) + len(N["mutants"]) or set(N["replaces"]) - set(old):
    bad.append("ids")
print(json.dumps({"added_controls": len(ids), "added_mutants": len(N["mutants"]), "all_controls": len(ids) + len(R["table_controls"] + R["behaviour_controls"]), "all_mutants": len(N["mutants"]) + len(R["mutants"]),
                  "state_inputs": len(facts), "anchored": len(anchored), "overall_inputs": len(rows), "interruption_points": stops, "problems": bad}, indent=1))
sys.exit(bool(bad))
