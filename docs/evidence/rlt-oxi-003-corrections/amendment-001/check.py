"""Self-check of the registration files: ids, references, states, dependency order and format names. Runs no kernel."""
import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent
bad, seen = [], set()
for f in sorted(H.parent.glob("*-controls.json")) + sorted(H.glob("*-amendment-001.json")) + sorted(H.glob("i1-*.json")):
    d = json.loads(f.read_text()); ids = [c["id"] for c in d["controls"]]
    for i in ids + [m["id"] for m in d["mutants"]]:
        if i in seen: bad.append(f"id twice: {i}")
        seen.add(i)
    bad += [f"{m['id']} names unknown control {c}" for m in d["mutants"] for c in m["caught_by"] if c not in ids]
    bad += [f"{x['id']} is not NOT_RUN" for x in d["controls"] + d["mutants"] if x["state"] != "NOT_RUN"]
    print(d["id"], len(ids), "controls,", len(d["mutants"]), "mutants")
g = json.loads((H / "dependencies.json").read_text()); n = g["nodes"]
def up(x, path=()):
    if x in path: bad.append(f"cycle at {x}"); return set()
    if x not in n: bad.append(f"unknown node {x}"); return set()
    return set(n[x]).union(*(up(y, path + (x,)) for y in n[x])) if n[x] else set()
for x in ("RLT-SDK-013", "RLT-OXI-003-G3", "RLT-OXI-003-G6", "RLT-OXI-003-G7", "full verification"):
    miss = {"RV-DEV-017", "RV-DEV-018", "RLT-SDK-018"} - up(x)
    if miss: bad.append(f"{x} lacks {sorted(miss)}")
if set(g["formats"]["reserved elsewhere"]) & set(g["formats"]["reserved here"]): bad.append("format name reserved twice")
print("problems:", bad or "none"); sys.exit(bool(bad))
