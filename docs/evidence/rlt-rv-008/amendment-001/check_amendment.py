"""Check amendment 001 of RLT-RV-008 against itself. It reads documents and implements nothing in RLT-RV.

    python3 check_amendment.py [--write]        needs jsonschema
"""
import copy, hashlib, itertools, json, subprocess, sys
from fractions import Fraction as Q
from pathlib import Path

H = Path(__file__).resolve().parent; REG = H.parent
WRONG = ("shared causes ignored", "unknown correlation taken as 0", "unknown correlation taken as 1", "covariance added in place of subtracted", "only the first uncertainty used", "at most in place of below")


def decide(case, rules): return next(((r["result"], r["id"]) for r in rules if all(case[k] in v for k, v in r["when"].items())), (None, None))
def space(i): return [dict(zip(i, v)) for v in itertools.product(*i.values())]


def compare(n, wrong=None):
    d, k, a, b = (Q(n[x]) for x in ("difference", "multiple", "first", "second")); s = [] if wrong == WRONG[0] else n["shared"]
    if any(sum(Q(x[side]) ** 2 for x in s) > whole ** 2 for side, whole in (("first", a), ("second", b))): return "REFUSED:UNCERTAINTY_INCONSISTENT"
    lo = hi = a * a + (0 if wrong == WRONG[4] else b * b)
    for x in s:
        c = 2 * Q(x["first"]) * Q(x["second"]); r = x["correlation"]
        if r is None and wrong in WRONG[1:3]: r = "0" if wrong == WRONG[1] else "1"
        ends = (Q(1), Q(-1)) if r is None else (Q(r), Q(r)); sign = 1 if wrong == WRONG[3] else -1
        v = sorted(sign * e * c for e in ends); lo, hi = lo + v[0], hi + v[1]
    if hi <= 0: return "DISAGREES" if d else "UNDECIDED"
    lim = lambda v: d * d <= k * k * v if wrong == WRONG[5] else d * d < k * k * v
    return "AGREES" if lim(lo) else "UNDECIDED" if lim(hi) else "DISAGREES"


def altered(ch, rules):
    rules = [{**r, "when": ch["when"]} if r["id"] == ch.get("rule") else r for r in rules if r["id"] != ch.get("drop")]
    return sorted(rules, key=lambda r: r["id"] != ch["first"]) if "first" in ch else rules


def caught(m, D):
    ch, C = m["change"], D["controls"]
    if "boundary_drop" in ch: return [c["id"] for c in C if "boundary" in c and decide(c["boundary"], [r for r in D["boundary_rules"] if r["id"] != ch["boundary_drop"]])[0] != decide(c["boundary"], D["boundary_rules"])[0]]
    if "comparison" in ch: return [c["id"] for c in C if "numbers" in c and compare(c["numbers"], ch["comparison"]) != c["expect"]]
    if "code" in ch: return None
    return [c["id"] for c in C if "inputs" in c and decide(c["inputs"], altered(ch, D["rules"]))[0] != c["expect"]]


def derive_mutants(D):
    for m in D["mutants"]:
        got = caught(m, D)
        if got is not None: m["detected_by"] = got


def main():
    import jsonschema
    bad = []; need = lambda ok, t: ok or bad.append(t); load = lambda p: json.loads((H / p).read_text(encoding="utf-8")); sha = lambda p: hashlib.sha256((H / p).read_bytes()).hexdigest()
    D, base, delta = load("effective.json"), json.loads((REG / "controls.json").read_text()), load("controls-001.json"); C = {c["id"]: c for c in D["controls"]}
    # registration 001 untouched, nothing lost
    need(subprocess.run(["sha256sum", "-c", "--quiet", "SHA256SUMS"], cwd=REG, capture_output=True).returncode == 0, "a file of the registration changed")
    need(len(C) == len(D["controls"]), "duplicate id"); need({c["id"] for c in base["controls"]} <= set(C), "a registered control is gone")
    rep = {r["id"]: r["registered"] for r in delta["replaced"]}
    for c in (c for c in base["controls"] if c["id"] in C): need(C[c["id"]] == c if c["id"] not in rep else rep[c["id"]] == c and C[c["id"]] != c, f"{c['id']}: changed without record")
    need(set(C) - {c["id"] for c in base["controls"]} == set(delta["added"]), "added controls differ from the record")
    # grades
    G = space(D["inputs"]); need({decide(c, D["rules"])[1] for c in G} == {r["id"] for r in D["rules"]}, "an idle grading rule")
    for c in G:
        r = decide(c, D["rules"])[0]
        if c["origin"] == "NONPHYSICAL": need(r == "REFUSED:NOT_AN_OBSERVATION", "nonphysical data graded")
        if c["purpose"] == "fixture": need(r == "FIXTURE_ONLY" or r.startswith("REFUSED"), "a fixture graded")
        if r in ("MEASUREMENT_DOCUMENTED", "MEASUREMENT_CORROBORATED", "MEASUREMENT_CONFLICTING"): need((c["origin"], c["record"], c["raw"], c["recomputation"]) == ("MEASURED", "COMPLETE", "INSPECTED", "MATCHES"), f"{r} too early")
        if r == "MEASUREMENT_CORROBORATED": need(c["second"] == "AGREES", "corroborated without agreement")
    for c in (c for c in D["controls"] if "inputs" in c): need(decide(c["inputs"], D["rules"])[0] == c["expect"], f"{c['id']}: {decide(c['inputs'], D['rules'])[0]}")
    # boundary
    B = space(D["boundary_inputs"]); need({decide(c, D["boundary_rules"])[1] for c in B} == {r["id"] for r in D["boundary_rules"]}, "an idle boundary rule")
    for c in B:
        r = decide(c, D["boundary_rules"])[0]; math = r in ("MATHEMATICAL", "CONDITIONAL_ON_MEASUREMENT", "CONDITIONAL_ON_SIMULATION")
        need(not math or c["claim_kind"] == "MATHEMATICAL", "a physical claim passes as mathematics"); need(r != "MATHEMATICAL" or c["number_from"] in ("DERIVED", "STIPULATED"), "a measured or simulated number passes unmarked")
        need(c["claim_kind"] != "MATHEMATICAL" or c["number_from"] not in ("DERIVED", "STIPULATED") or r == "MATHEMATICAL", "legitimate mathematics is held back")
    for c in (c for c in D["controls"] if "boundary" in c): need(c["expect"].split(",")[0].split(";")[0] == decide(c["boundary"], D["boundary_rules"])[0], f"{c['id']}: boundary")
    # comparison: literal cases, then the interval rule against a grid of correlations
    for c in (c for c in D["controls"] if "numbers" in c): need(compare(c["numbers"]) == c["expect"], f"{c['id']}: {compare(c['numbers'])}")
    tried = 0
    for a, b, k, d in itertools.product((1, 2, 3), (1, 2, 4), (1, 2), range(0, 16)):
        for p, q in ((Q(1, 2), 1), (1, 1), (1, Q(1, 2))):
            if p > a or q > b: continue
            n = dict(difference=str(Q(d, 2)), multiple=str(k), first=str(a), second=str(b)); one = lambda r: compare({**n, "shared": [dict(first=str(p), second=str(q), correlation=r)]})
            each = {one(str(Q(r, 8))) for r in range(-8, 9)}; got = one(None); tried += 1
            need(got == (each.pop() if len(each) == 1 else "UNDECIDED"), f"unknown correlation: {n} gives {got}")
    # mutants
    rule = 0
    for m in D["mutants"]:
        got = caught(m, D); rule += got is not None; need(m["detected_by"] and set(m["detected_by"]) <= set(C) and got in (None, m["detected_by"]), f"{m['id']}: {got}")
    used = {c["expect"].split(":", 1)[1].split(",")[0].split(";")[0].split(" ")[0].strip() for c in D["controls"] if c["expect"].startswith("REFUSED:")}; need(used == set(D["refusal_codes"]), f"refusal codes: {used ^ set(D['refusal_codes'])}")
    # schemas and examples
    S = {p.name.rsplit("-", 2)[0]: json.loads(p.read_text()) for p in sorted((H / "schemas").glob("*.json"))}; ok = lambda k, d: jsonschema.Draft202012Validator(S[k]).is_valid(d)
    for s in S.values(): jsonschema.Draft202012Validator.check_schema(s)
    kinds = {"cases/*.json": "observation", "fixtures/fixture-complete.json": "observation", "fixtures/note-*.json": "observation-note", "fixtures/set-*.json": "observation-set", "fixtures/fitted-parameter.json": "fitted-parameter", "boundary/*.boundary.json": "evidence-boundary"}; files = 0
    for g, k in kinds.items():
        for p in sorted(H.glob(g)): files += 1; need(ok(k, json.loads(p.read_text())), f"{p.name}: outside {k}")
    need(ok("nonphysical", json.loads((REG / "cases/nonphysical.json").read_text())), "nonphysical list")
    fx = load("fixtures/fixture-complete.json"); variants = 0

    def refuse(kind, doc, change, text):
        nonlocal variants
        d = copy.deepcopy(doc); change(d); variants += 1; need(not ok(kind, d), f"valid, and should not be: {text}")
    for k in S["observation"]["required"]: refuse("observation", fx, lambda d: d.pop(k), f"no {k}")
    refuse("observation", fx, lambda d: d["calibration"].update(state="MANUFACTURER_STATED"), "a datasheet as calibration")
    for k in ("reference", "date"): refuse("observation", fx, lambda d: d["calibration"].update({k: None}), f"calibration without {k}")
    refuse("observation", fx, lambda d: d["values"][0].update(covers="all-trials"), "a value for all trials"); refuse("observation", fx, lambda d: d["artifacts"][0].pop("acquisition"), "no acquisition"); refuse("observation", fx, lambda d: d["artifacts"][0]["acquisition"].update(path=[]), "empty path")
    com, fit = load("fixtures/note-comparison.json"), load("fixtures/fitted-parameter.json")
    refuse("observation-note", com, lambda d: d["shared_causes"][0].update(correlation="1.5"), "correlation above 1"); refuse("observation-note", com, lambda d: d["shared_causes"][0].pop("second"), "half a shared cause"); refuse("observation-note", com, lambda d: d.pop("shared_causes"), "shared causes left out")
    refuse("fitted-parameter", fit, lambda d: d.update(lane="observation"), "a fit in the observation lane"); refuse("fitted-parameter", fit, lambda d: d.update(grade="MEASUREMENT_DOCUMENTED"), "a fit with a grade")
    # examples keep what was registered
    sys.path.insert(0, str(H)); one, two = load("fixtures/set-1.json"), load("fixtures/set-2.json"); need(set(one["notes"]) < set(two["notes"]) and two["previous_set_sha256"] == sha("fixtures/set-1.json"), "sets: the later one must only add")
    need({sha(f"fixtures/{p.name}") for p in (H / "fixtures").glob("note-*.json")} - {sha("fixtures/note-decision.json")} == set(two["notes"]), "sets: a note is missing")
    for n in ("ees-socket-run", "ees-photo-run", "marqov-simulator", "sdk-spoke-count"):
        a, b = json.loads((REG / f"cases/{n}.json").read_text()), load(f"cases/{n}.json")
        for k in ("statement", "measurer", "measurand", "event", "calibration", "conditions", "uncertainty", "attribution"): need(a[k] == b[k], f"{n}: {k} changed")
        need([(v["value"], v["unit"]) for v in a["values"]] == [(v["value"], v["unit"]) for v in b["values"]] and [x["sha256"] for x in a["artifacts"]] == [x["sha256"] for x in b["artifacts"]], f"{n}: values or digests changed"); need(b["manufacturer_accuracy"] is None, f"{n}: an accuracy nobody published")
        need((b["artifacts"][0]["acquisition"]["mode"] == "live") == n.startswith("ees"), f"{n}: mode")
    for p in sorted((H / "boundary").glob("*.boundary.json")):
        b = json.loads(p.read_text()); x = b["numbers"][0]; name = p.name.split(".")[0]; need(b["strength_record_sha256"] == sha(f"boundary/{name}.record.json"), f"{name}: digest")
        c = dict(claim_kind=b["claim_kind"], claim_form=b["claim_form"], number_from=x["from"], linked=x["observation_sha256"] is not None); need(next(k["expect"] for k in D["controls"] if k["case"] == f"boundary/{name}") == decide(c, D["boundary_rules"])[0], f"{name}: result")
        need(x["observation_sha256"] in (None, sha("cases/ees-socket-run.json")), f"{name}: link")
    # words
    foreign = set("CONSISTENT CONTRADICTED NOT_ESTABLISHED FAITHFUL FAITHFUL_IN_PART UNFAITHFUL DISPUTED UNREVIEWED REPORTED RECEIVED INSPECTED KERNEL_CHECKED CERTIFICATE_CHECKED REVIEWED_ARGUMENT REPORTED_BY_SOURCE OBSERVED STATED SUFFICIENT INSUFFICIENT EXCLUDED CONFLICTING CONTRADICTION_OPEN REPRODUCED TIMEOUT INCONCLUSIVE UNSUPPORTED PASS FAIL BLOCKED INCOMPLETE NOT_RUN VERIFIED".split())
    mine = set(D["words"]["grades"]) | {r["result"] for r in D["boundary_rules"]} | set(D["link_words"]) | set(D["comparison_words"]); need(not mine & foreign, f"two meanings: {mine & foreign}")
    st = {"format": "rlt-rv-008/status/2", "state": "PROVISIONAL. Dan approved the semantics conditionally on 2026-12-24. Nothing is frozen until he approves these exact bytes.", "replaces": "../STATUS.json for approval; the registered files stay",
          "files": [{"path": p, "bytes": (H / p).stat().st_size, "sha256": sha(p)} for p in ["AMENDMENT-001.md", "effective.json", *sorted(f"schemas/{q.name}" for q in (H / "schemas").glob("*.json"))]]}
    res = {"grading_combinations": len(G), "boundary_combinations": len(B), "comparison_grid_cases": tried, "controls": len(C), "registered_before": len(base["controls"]), "added": len(delta["added"]), "replaced": len(delta["replaced"]), "removed": 0, "stage": {s: sum(c["stage"] == s for c in D["controls"]) for s in "ABM"},
           "mandatory": sum(c["mandatory"] for c in D["controls"]), "mutants": len(D["mutants"]), "mutants_checked_here": rule, "mutants_waiting_for_code": len(D["mutants"]) - rule, "schemas": len(S), "example_files_valid": files, "bad_variants_refused": variants, "observations_held_by_rlt": 0, "problems": bad}
    if "--write" in sys.argv:
        for n, d in (("STATUS.json", st), ("check-result.json", res)): (H / n).write_text(json.dumps(d, indent=1) + "\n")
    elif load("STATUS.json") != st or load("check-result.json") != res: bad.append("STATUS.json or check-result.json differs")
    print(json.dumps(res, indent=1)); return bool(bad)


if __name__ == "__main__": sys.exit(main())
