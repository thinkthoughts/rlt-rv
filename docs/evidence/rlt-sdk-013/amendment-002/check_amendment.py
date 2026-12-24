"""Self-check of RLT-SDK-013 amendment 002. Reads JSON only.   python -I check_amendment.py"""
import itertools, json, sys
from pathlib import Path
H = Path(__file__).resolve().parent
load = lambda p: json.loads((H / p).read_text(encoding="utf-8"))
N, A, R0, D, bad = load("amendment.json"), load("../amendment-001/amendment.json"), load("../controls.json"), load("dependencies.json"), []
X = N["strict_exit"]["verification_exit"]
space = lambda i: [dict(zip(i, v)) for v in itertools.product(*i.values())]


def word(x, drop=None):
    return next(r["verification"] for r in N["verification"]["rules"] if r["id"] != drop and all(x[k] in v for k, v in r["when"].items()))


def facts(x):
    sides = (x["developer"], x["reviewer"])
    return next(r["facts"] for r in N["replay"]["rules"] if all((x["replay"] in v if k == "replay" else any(s in v for s in sides)) for k, v in r["when"].items()))


ex, vs, zero = lambda w: 2 if w == "REFUSED" else X[w], space(N["verification"]["inputs"]), []
for x in vs:
    w = word(x)
    if ex(w) == 0:
        zero.append((x["format"], w))
        if x["facts"] != "SATISFIED" or not x["pinned"] or x["format"] == "1_or_2" and not x["exclude_correspondence"]:
            bad.append(f"exit 0 for {x}")
    if (w == "SATISFIED") != (x == {"format": "3", "facts": "SATISFIED", "pinned": True, "exclude_correspondence": False}):
        bad.append(f"plain SATISFIED for {x}")
    if (ex(w) == 1) != (w == "CONTRADICTED"):
        bad.append(f"exit 1 for {x}")
n = 0
for x in space(N["replay"]["inputs"]):
    f, contradicted = facts(x), "CONTRADICTED" in (x["developer"], x["reviewer"])
    for v in vs:
        if v["facts"] != "SATISFIED":
            continue
        n += 1
        w = word({**v, "facts": f})
        if w == "REFUSED":
            continue
        if contradicted != (ex(w) == 1) or ex(w) == 0 and (x["replay"], x["developer"], x["reviewer"]) != ("REPRODUCED", "SATISFIED", "SATISFIED"):
            bad.append(f"replay {x}, {v}: {w}")
# where amendment 001 and this one differ in a replay: only a differing or invalid replay without a contradiction, from 1 to 3
moved = set()
for x in space(N["replay"]["inputs"]):
    sides = (x["developer"], x["reviewer"])
    old = next(r for r in A["replay"]["rules"] if all({"any_side": any(s in v for s in sides), "replay": x["replay"] in v, "pinned": True in v}[k] for k, v in r["when"].items()))["exit"]
    new = ex(word({"format": "3", "facts": facts(x), "pinned": True, "exclude_correspondence": False}))
    if old != new:
        moved.add((x["replay"], old, new))
if moved != {("DIFFERS", 1, 3), ("INVALID", 1, 3)}:
    bad.append(f"other replay exits moved: {moved}")
ids, old = [c["id"] for c in N["controls"]], {c["id"] for d in (A, R0) for g in ("table_controls", "behaviour_controls", "mutants") for c in d[g]}
for m in N["mutants"]:
    bad += [f"{m['id']}: unknown {i}" for i in m["detected_by"] if i not in ids]
    if "drop" in m["change"] and all(word(x) == word(x, m["change"]["drop"]) for x in vs):
        bad.append(f"{m['id']} changes nothing")
if set(ids) & old or len(set(ids)) != len(ids) or set(N["replaces"]) - old:
    bad.append("ids")
items, done = {i["id"]: i for i in D["items"]}, []
while len(done) < len(items):
    ready = [i for i in items if i not in done and all(k in done for k in items[i]["needs"])]
    if not ready:
        bad.append("dependency cycle or unknown item"); break
    done += ready
count = lambda *g: sum(len(d[k]) for d in (A, R0) for k in g)
print(json.dumps({"added_controls": len(ids), "added_mutants": len(N["mutants"]), "all_controls": count("table_controls", "behaviour_controls") + len(ids), "all_mutants": count("mutants") + len(N["mutants"]),
                  "verification_inputs": len(vs), "exit_0": sorted(zero), "replay_cases": n, "replay_exits_changed": sorted(moved), "order": done, "problems": bad}, indent=1))
sys.exit(bool(bad))
