"""Check that the RLT-RV-006B2 registration agrees with itself, with 006B and with the fixtures. Implements no checker.

    python3 -I check_registration.py
"""
import hashlib, json, re, sys
from pathlib import Path

H = Path(__file__).resolve().parent
ROOT = H.parents[2]
D = json.loads((H / "controls.json").read_text(encoding="utf-8"))
OLD = json.loads((H.parent / "rlt-rv-006b/controls.json").read_text(encoding="utf-8"))
AMD = json.loads((H.parent / "rlt-rv-006b/amendment-001.json").read_text(encoding="utf-8"))
FX = ROOT / "tests/data/execution/b2"
bad, src = [], {n: (FX / f"{n}.lean").read_text(encoding="utf-8") for n in ("Shapes", "Counterfeit")}
rows = {n: {r["record"]: r for r in json.loads((FX / f"{n}.comparison.json").read_text())["rows"]} for n in src}
for c in D["positive"] + D["negative"]:
    for t in (c["theorem"], c["termination_theorem"]):
        if not re.search(rf"^theorem (B2\.)?{t[3:]}\b", src[c["export"]], re.M):
            bad.append(f"{c['id']}: {t} is absent from {c['export']}.lean")
        elif {o["outcome"] for e, o in rows[c["export"]][t]["closure"].items() if e != "lean"} != {"PASS"}:
            bad.append(f"{c['id']}: {t} is not accepted by both kernels")
    # the registered rules, given only whether termination is established
    agrees = c["returned"] == c["theorem_says"]["value"]
    env = dict(same_program=True, proof="ACCEPTED", run="RETURNED", relation="SATISFIED" if agrees else "VIOLATED",
               contract="partial", termination=c["expect"] == "CONSISTENT")
    got = next(r["result"] for r in OLD["rules"] if all(env[k] in v for k, v in r["when"].items()))
    if got != c["expect"] or c["exit"] != {"CONSISTENT": 0, "CONTRADICTED": 1, "NOT_ESTABLISHED": 3}[got]:
        bad.append(f"{c['id']}: the 006B rules give {got}")
if {c["expect"] for c in D["positive"]} != {"CONSISTENT"} or any(c["expect"] == "CONSISTENT" for c in D["negative"]):
    bad.append("a positive control withholds or a negative control grants CONSISTENT")
unused = set(re.findall(r"^theorem (\w+)", src["Shapes"], re.M)) - {t[3:] for c in D["positive"] + D["negative"] for t in (c["theorem"], c["termination_theorem"])}
if unused:
    bad.append(f"fixture theorems without a control: {sorted(unused)}")
consistent = sorted(c["id"] for c in OLD["controls"] + AMD["controls"] if c["expect"] == "CONSISTENT")
if consistent != ["C04", "C07", "C15", "L03"] or not all(i in D["compatibility"][0]["expect"] for i in consistent):
    bad.append(f"K01 must name every CONSISTENT control of 006B: {consistent}")
groups = ("positive", "negative", "further", "refusals", "result", "compatibility")
ids = [x["id"] for g in (*groups, "mutants") for x in D[g]]
taken = {x["id"] for d in (OLD, AMD) for v in d.values() if isinstance(v, list) for x in v if isinstance(x, dict) and "id" in x}
if len(ids) != len(set(ids)) or set(ids) & taken:
    bad.append("an id is used twice")
bad += [f"{m['id']}: unknown control {i}" for m in D["mutants"] for i in m["detected_by"] if i not in ids]
loose = {c["id"] for c in D["negative"]} - {i for m in D["mutants"] for i in m["detected_by"]}
for line in (FX / "SHA256SUMS").read_text().splitlines():
    digest, name = line.split("  ")
    if hashlib.sha256((FX / name).read_bytes()).hexdigest() != digest:
        bad.append(f"fixture changed: {name}")
print(json.dumps({"controls": {g: len(D[g]) for g in groups}, "controls_total": sum(len(D[g]) for g in groups), "mutants": len(D["mutants"]),
                  "negative_controls_without_a_mutant": sorted(loose), "problems": bad}, indent=1))
sys.exit(bool(bad))
