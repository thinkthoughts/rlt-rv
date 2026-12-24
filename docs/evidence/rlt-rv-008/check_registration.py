"""Check that the RLT-RV-008 registration agrees with itself. It is no checker of observations, and implements nothing in RLT-RV.

    python3 check_registration.py [--write]      needs jsonschema

Rules, controls and mutants; schemas against the case records and fixtures; missing items and origins of the cases; words
shared with other registers; dependencies; frozen digests of the texts that Dan would approve (STATUS.json).
"""
import copy, hashlib, itertools, json, sys
from pathlib import Path
import jsonschema

H = Path(__file__).resolve().parent; REPO = H.parents[2]; bad = []
load = lambda p: json.loads((H / p).read_text(encoding="utf-8")); sha = lambda p: hashlib.sha256((H / p).read_bytes()).hexdigest()
D = load("controls.json"); REP = "MEASUREMENT_REPORTED"


def need(ok, text):
    if not ok: bad.append(text)


def decide(case, rules):
    return next(((r["result"], r["id"]) for r in rules if all(case[k] in v for k, v in r["when"].items())), (None, None))


def space(inputs): return [dict(zip(inputs, v)) for v in itertools.product(*inputs.values())]


# 1. rules
grid = space(D["inputs"]); hits = [decide(c, D["rules"]) for c in grid]
need(all(h[0] for h in hits), "a combination is undecided"); need({r["id"] for r in D["rules"]} == {h[1] for h in hits}, "a rule never decides")
for c, (res, _) in zip(grid, hits):
    if c["origin"] == "NONPHYSICAL": need(res == "REFUSED:NOT_AN_OBSERVATION", f"nonphysical data get {res}")
    if c["purpose"] == "fixture": need(res == "FIXTURE_ONLY" or res.startswith("REFUSED"), f"a fixture gets {res}")
    if res in ("MEASUREMENT_DOCUMENTED", "MEASUREMENT_CORROBORATED", "MEASUREMENT_CONFLICTING"):
        need((c["origin"], c["record"], c["raw"], c["recomputation"]) == ("MEASURED", "COMPLETE", "INSPECTED", "MATCHES"), f"{res} from {c}")
g2 = space(D["need_inputs"]); h2 = [decide(c, D["need_rules"]) for c in g2]
need(all(h[0] for h in h2) and {r["id"] for r in D["need_rules"]} == {h[1] for h in h2}, "need rules: a gap or an idle rule")
for c, (res, _) in zip(g2, h2):
    need(res != "VERIFIED" or c["accepted"] == "VERIFIED", "a need creates VERIFIED"); need((res == "FAIL") == (c["accepted"] == "FAIL"), "a need creates or removes FAIL")

# 2. controls and mutants
C = D["controls"]; ids = [x["id"] for x in C + D["mutants"]]; need(len(ids) == len(set(ids)), "duplicate id")
for x in (x for x in C if "inputs" in x): need(decide(x["inputs"], D["rules"])[0] == x["expect"], f"{x['id']}: rules give {decide(x['inputs'], D['rules'])[0]}")
need({decide(x["inputs"], D["rules"])[1] for x in C if "inputs" in x} == {r["id"] for r in D["rules"]}, "a rule without a control")
used = {x["expect"].split(":", 1)[1].split(",")[0].split(";")[0].strip() for x in C if x["expect"].startswith("REFUSED:")}
need(used == set(D["refusal_codes"]), f"refusal codes and controls differ: {used ^ set(D['refusal_codes'])}")
rule_mutants = 0
for m in D["mutants"]:
    need(m["detected_by"] and set(m["detected_by"]) <= {x["id"] for x in C}, f"{m['id']}: no known control"); ch = m["change"]
    if "code" in ch: continue
    rules = [{**r, "when": ch["when"]} if r["id"] == ch.get("rule") else r for r in D["rules"] if r["id"] != ch.get("drop")]
    if "first" in ch: rules.sort(key=lambda r: r["id"] != ch["first"])
    rule_mutants += 1; found = [x["id"] for x in C if "inputs" in x and decide(x["inputs"], rules)[0] != x["expect"]]
    need(found == m["detected_by"], f"{m['id']}: changes {found}, registered {m['detected_by']}")

# 3. schemas, cases, fixtures
S = {p.name.split("-1-draft")[0]: json.loads(p.read_text()) for p in sorted((H / "schemas").glob("*.json"))}
for n, s in S.items(): jsonschema.Draft202012Validator.check_schema(s)
ok = lambda kind, doc: jsonschema.Draft202012Validator(S[kind]).is_valid(doc)
cases = {n: load(f"cases/{n}.json") for n in ("ees-socket-run", "ees-photo-run", "marqov-simulator", "sdk-spoke-count")}; fixture = load("fixtures/fixture-complete.json")
for n, d in {**cases, "fixture-complete": fixture}.items(): need(ok("observation", d), f"{n}: outside the schema")
need(ok("nonphysical", load("cases/nonphysical.json")), "nonphysical: outside the schema")
for p in sorted((H / "fixtures").glob("note-*.json")): need(ok("observation-note", load(f"fixtures/{p.name}")) and load(f"fixtures/{p.name}")["record_sha256"] == sha("fixtures/fixture-complete.json"), f"{p.name}: schema or record digest")
variants = 0
for k in S["observation"]["required"]:
    d = copy.deepcopy(fixture); del d[k]; variants += 1; need(not ok("observation", d), f"a record without {k} is valid")
for v in ("NaN", "Infinity", "1e400", 5, "", None, "unknown"):
    d = copy.deepcopy(fixture); d["values"][0]["value"] = v; variants += 1; need(not ok("observation", d), f"value {v!r} is valid")
for k in ("grade", "verified", "accepted"):
    d = copy.deepcopy(fixture); d[k] = "yes"; variants += 1; need(not ok("observation", d), f"a record may carry its own {k}")


def missing(d):
    raw = [a for a in d["artifacts"] if a["holds"] == "raw"]; cal = d["calibration"]
    have = dict(measurer=d["measurer"], subject=d["measurand"]["subject"], date=d["event"]["started"], instrument=d["instrument"]["model"], specimen=d["instrument"]["specimen"], calibration=cal and cal["state"] != "MANUFACTURER_STATED",
                conditions=any(c["value"] is not None for c in d["conditions"]), raw_data=raw and all(a["sha256"] for a in raw), analysis=all(t["procedure"] for t in d["transformations"]), uncertainty=d["uncertainty"])
    return [k for k, v in have.items() if not v]


def origins(d):
    fields = {(a["id"], f["field"]): f["origin"] for a in d["artifacts"] for f in a["fields"]}; steps = {t["id"]: t["inputs"] for t in d["transformations"]}
    walk = lambda i, f: {o for x in steps[i] for o in walk(x["from"], x["field"])} if i in steps else {fields[i, f]}
    return {o for v in d["values"] for o in walk(v["from"], v["field"])}


text = {c["id"]: c["expect"] for c in C}; known = {e["sha256"] for e in load("cases/nonphysical.json")["entries"]}
for n, cid in (("ees-socket-run", "C01"), ("ees-photo-run", "C02")):
    m = missing(cases[n]); need(f"missing: {', '.join(m)};" in text[cid], f"{cid}: the record lacks {m}"); need(origins(cases[n]) == {"MEASURED"} and cases[n]["purpose"] == "research" and "Raphael Fischer" in cases[n]["attribution"], f"{n}: origin or attribution")
    need(not known & {a["sha256"] for a in cases[n]["artifacts"]}, f"{n}: in the nonphysical list")
for n in ("marqov-simulator", "sdk-spoke-count"): need(not origins(cases[n]) & {"MEASURED", "UNKNOWN"} and known >= {a["sha256"] for a in cases[n]["artifacts"]}, f"{n}: must be refused twice over, by declaration and by digest")
need(missing(fixture) == [] and fixture["purpose"] == "fixture" and origins(fixture) == {"SYNTHETIC"} and fixture["artifacts"][0]["sha256"] == sha("fixtures/fixture-raw.csv"), "the fixture must be complete, synthetic and marked")

# 4. words with one meaning
spec = json.loads((REPO / "spec/verification-outcomes.json").read_text()); foreign = set(spec["outcomes"]) | set(spec["subkind_definitions"])
foreign |= {"CONSISTENT", "CONTRADICTED", "NOT_ESTABLISHED", "ESTABLISHED", "ESTABLISHED_UNDER_ASSUMPTIONS", "NOT_RUN_HERE", "RECORDED_NOT_ESTABLISHED"}                                  # 006B, SDK
foreign |= {"FAITHFUL", "FAITHFUL_IN_PART", "UNFAITHFUL", "DISPUTED", "UNREVIEWED", "REPORTED", "RECEIVED", "INSPECTED", "KERNEL_CHECKED", "CERTIFICATE_CHECKED", "REVIEWED_ARGUMENT", "REPORTED_BY_SOURCE"}  # Studio draft 3
foreign |= {"OBSERVED", "STATED", "PASS", "FAIL", "DEVIATION", "UNSUPPORTED", "TIMEOUT", "INCONCLUSIVE", "BLOCKED", "INCOMPLETE", "NOT_RUN", "VERIFIED", "VERIFIED_PASS", "VERIFIED_FAIL"}                     # QSN-001, RLT-RV
foreign |= {"SUFFICIENT", "INSUFFICIENT", "EXCLUDED", "CONFLICTING", "CONTRADICTION_OPEN", "CORRESPONDENCE_CONTRADICTED", "CORRESPONDENCE_UNRESOLVED", "PIN_REQUIRED", "OBLIGATIONS_SATISFIED", "OBLIGATIONS_CONTRADICTED", "OBLIGATIONS_UNRESOLVED", "REPRODUCED"}  # 007B, SDK-013, SDK
need(not foreign & set(D["words"]["grades"]), f"words with two meanings: {foreign & set(D['words']['grades'])}")
got = S["observation-report"]["oneOf"][0]["properties"]; need(got["grade"]["enum"] == D["words"]["grades"] and got["acceptance"]["enum"] == D["words"]["acceptance"], "report schema and register use other words")

# 5. dependencies
G = {x["id"]: x["needs"] for x in load("dependencies.json")["gates"]}; need(all(set(v) <= set(G) for v in G.values()), "unknown gate"); order = []
while len(order) < len(G):
    step = [k for k in G if k not in order and set(G[k]) <= set(order)]
    if not step: bad.append("the gates form a cycle"); break
    order += step

result = {"combinations": len(grid), "rules": len(D["rules"]), "need_combinations": len(g2), "controls": len(C), "stage_A": sum(x["stage"] == "A" for x in C), "stage_B": sum(x["stage"] == "B" for x in C), "mandatory": sum(x["mandatory"] for x in C),
          "mutants": len(D["mutants"]), "rule_mutants_checked_here": rule_mutants, "code_mutants_waiting_for_code": len(D["mutants"]) - rule_mutants, "schemas": len(S), "record_variants_refused": variants, "observations_held_by_rlt": 0, "problems": bad}
status = {"format": "rlt-rv-008/status/1", "state": "PROVISIONAL. Nothing is frozen until Dan approves these exact bytes.", "files": [{"path": p, "bytes": (H / p).stat().st_size, "sha256": sha(p)} for p in ["controls.json", "cases/nonphysical.json", *(f"schemas/{n}-1-draft.schema.json" for n in S)]]}
if "--write" in sys.argv:
    for n, d in (("check-result.json", result), ("STATUS.json", status)): (H / n).write_text(json.dumps(d, indent=1) + "\n")
elif load("STATUS.json") != status: bad.append("STATUS.json differs from the files")
print(json.dumps(result, indent=1)); sys.exit(bool(bad))
