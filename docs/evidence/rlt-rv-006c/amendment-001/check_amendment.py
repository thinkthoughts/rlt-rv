"""Check amendment 001 of RLT-RV-006C against itself and against the unchanged registration. Implements nothing in RLT-RV.

    python3 -I check_amendment.py

The amended tables are total and every rule is used by a control. All 25 original integration controls keep their
registered results, read with a reproduced run and pinned registries. Over all inputs, VERIFIED needs pinned registries,
no contradiction, no blocked entry and no mandatory unresolved entry; CONSISTENT needs a checked theorem, bound
termination and a reproduced run; no result is stronger than under the original tables.
"""
import itertools, json, sys
from collections import Counter
from pathlib import Path

H = Path(__file__).resolve().parent
A, O = (json.loads(p.read_text(encoding="utf-8")) for p in (H / "amendment.json", H.parent / "controls.json"))
ENTRY, OVERALL, bad = A["entry"], A["overall"], []
RANK, EXIT = {"FAIL": 0, "INCOMPLETE": 1, "VERIFIED": 2}, {"VERIFIED": 0, "FAIL": 1, "INCOMPLETE": 3}


def first(rules, env):
    return next(((r["result"], r["id"]) for r in rules if all(env[k] in v for k, v in r["when"].items())), (None, None))


def evaluate(c, entry=ENTRY["rules"], total=OVERALL["rules"]):
    lanes = [first(entry, e) for e in c["entries"]]
    got = [r for r, _ in lanes]
    env = {"base": c["base"], "pinned": c.get("pinned", True), "contradicted": "CONTRADICTED" in got, "contradiction_open": "CONTRADICTION_OPEN" in got,
           "blocked": "BLOCKED" in got, "open_mandatory": any(r == "NOT_ESTABLISHED" and e["mandatory"] for r, e in zip(got, c["entries"]))}
    o = first(total, env)
    return got, o[0], {i for _, i in lanes} | {o[1]}


def space(t):
    return [dict(zip(t["inputs"], v)) for v in itertools.product(*t["inputs"].values())]


for name, t in (("entry", ENTRY), ("overall", OVERALL)):
    got = [first(t["rules"], x) for x in space(t)]
    if any(r is None for r, _ in got) or {r["id"] for r in t["rules"]} - {i for _, i in got}:
        bad.append(f"{name}: incomplete, or a rule never decides")
for x in space(ENTRY):
    r = first(ENTRY["rules"], x)[0]
    if r == "CONSISTENT" and [x[k] for k in ("checker", "proof_link", "termination", "origin")] != ["CONSISTENT", "INDEPENDENT", "BOUND", "REPRODUCED"]:
        bad.append(f"CONSISTENT too easily: {x}")
    if r == "CONTRADICTED" and (x["proof_link"], x["origin"]) != ("INDEPENDENT", "REPRODUCED"):
        bad.append(f"contradiction established too easily: {x}")
for x in space(OVERALL):
    r = first(OVERALL["rules"], x)[0]
    if r == "VERIFIED" and (x["base"] != "VERIFIED" or not x["pinned"] or x["contradicted"] or x["contradiction_open"] or x["blocked"] or x["open_mandatory"]):
        bad.append(f"VERIFIED too easily: {x}")
    if RANK[r] > RANK[x["base"]] or x["base"] == "FAIL" and r != "FAIL":
        bad.append(f"verdict raised: {x}")
# against the original tables, for every base, pin and pair of entries
back = {"BOUND": "INDEPENDENT", "UNBOUND": "UNLINKED"}
one, pairs = [{**e, "mandatory": m} for e in space(ENTRY) for m in (True, False)], 0
old_entry, old_total = O["entry"]["rules"], O["overall"]["rules"]
old = {json.dumps(e, sort_keys=True): {**{k: e[k] for k in ("checker", "proof_link", "mandatory")}, "termination_link": back[e["termination"]]} for e in one}
for base, pinned in itertools.product(OVERALL["inputs"]["base"], (True, False)):
    for es in itertools.chain(((e,) for e in one), itertools.product(one, one)):
        pairs += 1
        new = evaluate({"base": base, "pinned": pinned, "entries": es})[1]
        was = evaluate({"base": base, "entries": [old[json.dumps(e, sort_keys=True)] for e in es]}, old_entry, old_total)[1]
        if new == "VERIFIED" and (was != "VERIFIED" or any(e["checker"] in ("CONTRADICTED", "REFUSED") or e["origin"] == "DIFFERS" for e in es)):
            bad.append(f"VERIFIED where it should be withheld: {base} {pinned} {es}")
        if new == "FAIL" and was != "FAIL":
            bad.append(f"FAIL where the original gave {was}: {es}")
kept, fwd = 0, A["reads_original_controls_with"]["termination_link"]
for c in O["integration"]:
    es = [{**{k: e[k] for k in ("checker", "proof_link", "mandatory")}, "termination": fwd[e["termination_link"]], "origin": "REPRODUCED"} for e in c["entries"]]
    if evaluate({"base": c["base"], "entries": es})[:2] != (c["entry_results"], c["overall"]):
        bad.append(f"original {c['id']} changes")
    kept += 1
used, C = set(), A["table_controls"]
for c in C:
    got, o, rules = evaluate(c)
    used |= rules
    if (got, o) != (c["entry_results"], c["overall"]) or c["exit"] != EXIT[o]:
        bad.append(f"{c['id']}: the tables give {got} {o}")
for c in O["integration"]:
    es = [{**{k: e[k] for k in ("checker", "proof_link", "mandatory")}, "termination": fwd[e["termination_link"]], "origin": "REPRODUCED"} for e in c["entries"]]
    used |= evaluate({"base": c["base"], "entries": es})[2]
if {r["id"] for t in (ENTRY, OVERALL) for r in t["rules"]} - used:
    bad.append(f"rules without a control: {sorted({r['id'] for t in (ENTRY, OVERALL) for r in t['rules']} - used)}")
tables = 0
for m in A["mutants"]:
    ch = m["change"]
    if "code" in ch:
        continue
    tables += 1
    alter = lambda t: [{**r, "when": ch["when"]} if r["id"] == ch.get("rule") else r for r in t["rules"] if r["id"] != ch.get("drop")]
    found = [c["id"] for c in C if evaluate(c, alter(ENTRY), alter(OVERALL))[:2] != (c["entry_results"], c["overall"])]
    if found != m["detected_by"]:
        bad.append(f"{m['id']}: changes {found}, registered {m['detected_by']}")
new = [x["id"] for x in [*C, *A["behaviour_controls"], *A["mutants"]]]
old_ids = [x["id"] for g in ("integration", "fields", "compatibility", "adversarial", "reading", "mutants") for x in O[g]]
if len(set(new + old_ids)) != len(new) + len(old_ids):
    bad.append("an id is used twice")
bad += [f"{m['id']}: unknown control {i}" for m in A["mutants"] for i in m["detected_by"] if i not in new]
controls = [i for i in new if not i.startswith("MA")]
print(json.dumps({"entry_inputs": len(space(ENTRY)), "overall_inputs": len(space(OVERALL)), "end_to_end_cases": pairs, "original_integration_controls_kept": kept,
                  "added_controls": dict(sorted(Counter(i[:2] for i in controls).items())), "added_controls_total": len(controls),
                  "all_controls": len(controls) + len(old_ids) - len(O["mutants"]), "added_mutants": len(A["mutants"]), "all_mutants": len(A["mutants"]) + len(O["mutants"]),
                  "table_mutants_checked_here": tables, "problems": bad}, indent=1))
sys.exit(bool(bad))
