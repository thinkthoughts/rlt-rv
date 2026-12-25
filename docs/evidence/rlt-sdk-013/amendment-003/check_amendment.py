"""Self-check of RLT-SDK-013 amendment 003: the strict exits with dependency states, and the dependency graph. Implements nothing.   python -I check_amendment.py"""
import itertools, json, sys
from pathlib import Path
H = Path(__file__).resolve().parent
A, D = json.loads((H / "amendment.json").read_text()), json.loads((H / "dependencies.json").read_text())
EXIT = {"SATISFIED": 0, "SATISFIED_EXCLUDING_CORRESPONDENCE": 0, "CONTRADICTED": 1}


def word(fmt, exclude, obligation, pinned, deps, wrong=None):
    if fmt == 4 and exclude:
        return "REFUSED"
    order = [obligation == "contradicted" and "CONTRADICTED", deps in ("INCOMPLETE", "NOT_ASSESSED") and "UNRESOLVED"]
    if wrong == "DX03":
        order.reverse()
    if wrong == "DX02" and exclude:
        order.pop()
    for w in order:
        if w:
            return "DEPENDENCIES_NOT_ASSESSED" if w == "UNRESOLVED" and fmt < 3 and obligation == "satisfied" and pinned else w
    if obligation == "unresolved":
        return "UNRESOLVED"
    if not pinned:
        return "PIN_REQUIRED"
    if fmt < 4 and wrong != "DX04" or fmt < 3:
        return "SATISFIED_EXCLUDING_CORRESPONDENCE" if exclude else "CORRESPONDENCE_NOT_ASSESSED"
    return "SATISFIED"


bad = []
cases = [c for c in itertools.product((1, 2, 3, 4), (False, True), ("satisfied", "unresolved", "contradicted"), (True, False), A["dependency_states"])
         if not (c[0] < 3 and c[4] in ("COMPLETE", "INCOMPLETE"))]  # formats 1 and 2 carry no state of their own
ex = lambda w: 2 if w == "REFUSED" else EXIT.get(w, 3)
got = {c: word(*c) for c in cases}
for c, w in got.items():
    fmt, exclude, obligation, pinned, deps = c
    if ex(w) == 0 and (deps not in ("COMPLETE", "NOT_APPLICABLE") or obligation != "satisfied" or not pinned):
        bad.append(f"{c}: success")
    if (ex(w) == 1) != (obligation == "contradicted" and w != "REFUSED"):
        bad.append(f"{c}: exit 1")
    if w == "SATISFIED" and fmt != 4:
        bad.append(f"{c}: plain SATISFIED")
want = {"DE03": ((4, False, "satisfied", True, "NOT_ASSESSED"), "UNRESOLVED"), "DE04": ((2, True, "satisfied", True, "NOT_ASSESSED"), "DEPENDENCIES_NOT_ASSESSED"),
        "DE05": ((2, True, "satisfied", True, "NOT_APPLICABLE"), "SATISFIED_EXCLUDING_CORRESPONDENCE"), "DE06": ((3, False, "satisfied", True, "COMPLETE"), "CORRESPONDENCE_NOT_ASSESSED"),
        "DE07": ((3, True, "satisfied", True, "COMPLETE"), "SATISFIED_EXCLUDING_CORRESPONDENCE"), "DE09": ((3, False, "contradicted", True, "NOT_ASSESSED"), "CONTRADICTED")}
bad += [f"{i}: {got[c]}" for i, (c, w) in want.items() if got[c] != w]
for m in ("DX02", "DX03", "DX04"):  # DX01 and DX05 need code
    named = next(x["detected_by"] for x in A["mutants"] if x["id"] == m)
    if [i for i, (c, w) in want.items() if word(*c, wrong=m) != w and i in named] != named:
        bad.append(f"{m} is missed")
ids = {x["id"] for x in A["controls"]}
bad += [x["id"] for x in A["mutants"] if set(x["detected_by"]) - ids]
g = {x["id"]: x["needs"] for x in D["items"]}
bad += [f"{k} needs unknown {n}" for k, v in g.items() for n in v if n not in g]


def reach(k, seen=()):
    if k in seen:
        bad.append(f"cycle at {k}"); return set()
    return {k}.union(*(reach(n, (*seen, k)) for n in g[k]))


if not {"D10", "D12", "D14", "D01"} <= reach("SDK-013"):
    bad.append("the order is missing")
print(json.dumps({"strict_cases": len(cases), "exit_0": sum(ex(w) == 0 for w in got.values()), "controls": len(ids), "mutants": len(A["mutants"]), "problems": bad}, indent=1))
sys.exit(bool(bad))
