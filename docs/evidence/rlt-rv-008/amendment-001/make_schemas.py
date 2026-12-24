"""Write the revised draft schemas of RLT-RV-008 amendment 001. It starts from the registered generator's output, which stays unchanged."""
import copy, json
from pathlib import Path

H = Path(__file__).resolve().parent; OLD, OUT = H.parent / "schemas", H / "schemas"; OUT.mkdir(exist_ok=True)
old = {p.name.split("-1-draft")[0]: json.loads(p.read_text(encoding="utf-8")) for p in OLD.glob("*.json")}
ob = old["observation"]["properties"]
ID, SHA, T, UNIT, DEC = ob["id"], ob["artifacts"]["items"]["properties"]["sha256"]["anyOf"][1], ob["statement"], ob["measurand"]["properties"]["unit"], ob["values"]["items"]["properties"]["value"]
POS, DAY, WHO = ob["values"]["items"]["properties"]["tolerance"], ob["recorded_on"], ob["recorded_by"]
SIGNED1 = {"type": "string", "pattern": r"^-?(0(\.\d{1,30})?|1(\.0{1,30})?)$", "description": "a decimal from -1 to 1"}


def null(s, note=None): return {"anyOf": [{"type": "null"}, s], **({"description": note} if note else {})}
def obj(p, **kw): return {"type": "object", "additionalProperties": False, "required": list(p), "properties": p, **kw}
def arr(s, lo=0, hi=2000): return {"type": "array", "items": s, "minItems": lo, "maxItems": hi}
def fmt(name, v): return {"const": f"rlt-rv/{name}/{v}-draft"}


new = {}
# ---- observation /2
o = copy.deepcopy(old["observation"]); p = o["properties"]; p["format"] = fmt("observation", 2)
p["manufacturer_accuracy"] = null(obj({"form": {"enum": ["absolute", "relative-to-reading", "relative-to-range"]}, "value": POS, "unit": null(UNIT, "null for a relative form"), "stated_conditions": null(T), "source": T}),
                                  "what the maker states about the model. It is no calibration of this device and no uncertainty of this result")
cal = lambda states, ref, date: obj({"state": {"enum": states}, "reference": ref, "date": date, "basis": T})
p["calibration"] = {"anyOf": [{"type": "null"}, cal(["CALIBRATED", "CHECKED_AGAINST_REFERENCE"], T, DAY), cal(["NOT_APPLICABLE"], {"type": "null"}, {"type": "null"})],
                    "description": "of this device, against a named reference, on a date; null when not known. A datasheet belongs in manufacturer_accuracy"}
a = p["artifacts"]["items"]; ap = a["properties"]
ap["acquisition"] = obj({"mode": {"enum": ["live", "replay", "simulation", "self-test", "unknown"]}, "mode_basis": T,
                         "path": arr(obj({"component": T, "role": {"enum": ["sensor", "observer", "converter", "firmware", "acquisition-software", "program", "simulator"]}, "version": null(T), "processing": null(T, "null when not known; 'none' is a statement")}), 1)},
                        description="how the numbers came into the file, from the first component to the last. A digital log is raw when a sensor or an observer stands at the start and the mode is live")
a["required"].append("acquisition")
tk = p["transformations"]["items"]["properties"]; tk["kind"]["enum"] = ["calculation", "unit-conversion", "calibration-function", "transcription", "selection", "model-fit"]
tk["environment"] = null(T, "what is needed to run the step again; null when not pinned"); p["transformations"]["items"]["required"].append("environment")
v = p["values"]["items"]; v["properties"]["covers"] = {"const": "recorded-trials", "description": "a value speaks about the trials in this record, and about no other"}; v["required"].append("covers")
u = p["uncertainty"]["anyOf"][1]; u["properties"]["distribution"] = {"enum": ["normal", "rectangular", "triangular", None], "description": "needed to use limits in a comparison"}; u["required"].append("distribution")
c = p["uncertainty_contributions"]["items"]; c["properties"]["from"] = {"enum": ["resolution", "manufacturer-accuracy", "calibration", "repeatability", "environment", "other"]}
c["properties"]["effect"] = {"enum": ["random", "systematic", "unknown"]}; c["properties"]["kind"] = {"enum": ["standard", "limits"]}; c["required"] += ["from", "effect", "kind"]
o["required"].append("manufacturer_accuracy"); p["supersedes"] = null(obj({"record_sha256": SHA, "reason": T}), "a corrected record names the one it corrects; both stay"); o["required"].append("supersedes"); new["observation", 2] = o

# ---- notes /2
base = {"format": fmt("observation-note", 2), "id": ID, "record_sha256": SHA, "by": WHO, "date": DAY}
rel = {"relation": {"enum": ["measurer", "developer", "independent"]}, "relation_basis": T}
shared = obj({"cause": T, "effect": {"enum": ["random", "systematic", "unknown"]}, "first": POS, "second": POS, "correlation": null(SIGNED1, "null when not known: the result must then hold for every value from -1 to 1")})
new["observation-note", 2] = {"title": old["observation-note"]["title"], "oneOf": [
    obj({**base, "kind": {"const": "inspection"}, **rel, "artifact": ID, "sha256_seen": SHA, "origin_basis": T, "acquisition_agrees": {"type": "boolean"}, "markers_explained": arr(obj({"marker": T, "explanation": T}))}),
    obj({**base, "kind": {"const": "recomputation"}, **rel, "value": ID, "started_from": {"enum": ["raw", "table"]}, "inputs": arr(obj({"artifact": ID, "sha256": SHA}), 1), "program_sha256": SHA, "environment": T,
         "output": null(DEC, "null when the run gave no value; it is kept all the same"), "unit": UNIT, "log_sha256": SHA}),
    obj({**base, "kind": {"const": "comparison"}, "second_record_sha256": SHA, "value": ID, "second_value": ID, "independence": obj({"independent": {"enum": [True, False, None]}, "basis": T}),
         "shared_causes": null(arr(shared), "standard uncertainties in the unit of the first value. An empty list states that none is shared; null: not examined"), "shared_causes_basis": T,
         "criterion": obj({"multiple": POS, "registered_on": DAY, "registration": T}), "result": {"enum": ["AGREES", "DISAGREES", "UNDECIDED", "NOT_COUNTED"]}}),
    obj({**base, "kind": {"const": "resolution"}, **rel, "of_note_sha256": SHA, "cause": T, "evidence_sha256": SHA}, description="explains a recomputation that differed. The differing run stays listed for good"),
    obj({**base, "kind": {"const": "decision"}, "decision": {"enum": ["ACCEPTED", "DECLINED"]}, "scope": T, "grade": T, "set_sha256": SHA})]}

# ---- set /1: nothing gets lost
new["observation-set", 1] = obj({"format": fmt("observation-set", 1), "id": ID, "purpose": {"enum": ["research", "fixture"]}, "records": arr(SHA, 1), "notes": arr(SHA), "fitted_parameters": arr(SHA), "previous_set_sha256": null(SHA)},
    title="Everything on file about one measurement and its comparisons. A later set only adds")

# ---- fitted parameter /1
new["fitted-parameter", 1] = obj({"format": fmt("fitted-parameter", 1), "id": ID, "purpose": {"enum": ["research", "fixture"]}, "lane": {"const": "execution"}, "statement": T, "recorded_by": WHO, "recorded_on": DAY,
    "parameter": obj({"quantity": T, "unit": UNIT, "value": DEC, "uncertainty": null(obj({"value": POS, "unit": UNIT, "basis": T}), "from the fit; it says nothing about the instrument")}),
    "model": obj({"description": T, "assumptions": arr(T, 1), "goodness_of_fit": null(T)}), "procedure": obj({"locator": T, "sha256": SHA, "environment": T}),
    "observations": arr(obj({"record_sha256": SHA, "values": arr(ID, 1)}), 0), "other_inputs": arr(obj({"description": T, "sha256": SHA, "origin": {"enum": ["MODELLED", "SIMULATED", "SYNTHETIC", "EXECUTION", "UNKNOWN"]}}))},
    title="A parameter computed from observations with a model. Computational evidence, linked to the observations below it")

# ---- boundary with 007B /1
new["evidence-boundary", 1] = obj({"format": fmt("evidence-boundary", 1), "strength_record_sha256": SHA, "stated_by": WHO, "claim_kind": {"enum": ["MATHEMATICAL", "PHYSICAL"]}, "claim_form": {"enum": ["SPECIFIC", "UNIVERSAL"]}, "claim_basis": T,
    "numbers": arr(obj({"evidence": ID, "from": {"enum": ["DERIVED", "STIPULATED", "MEASURED", "SIMULATED", "UNSTATED"]}, "observation_sha256": null(SHA), "basis": T}))},
    title="For one RLT-RV-007B record: where its numbers come from. Units play no part")

# ---- need /2 and report /2
n = copy.deepcopy(old["observation-need"]); n["properties"]["set"] = n["properties"].pop("record"); n["properties"].pop("notes"); n["properties"]["checker"] = obj({"version": T, "source_sha256": SHA}, description="the expected checker; never taken from the checker itself")
n["required"] = list(n["properties"]); new["observation-need", 2] = n
r = copy.deepcopy(old["observation-report"]); r["title"] = "What the checker says about one record in its set"
stated = {"enum": ["STATED", "NOT_STATED"]}
for k in (0, 1):
    q = r["oneOf"][k]["properties"]; q["format"] = fmt("observation-report", 2); q.pop("notes_sha256"); q["set_sha256"] = SHA
q = r["oneOf"][0]["properties"]
q["stated"] = obj({"resolution": stated, "manufacturer_accuracy": stated, "calibration": {"enum": ["STATED", "NOT_STATED", "NOT_APPLICABLE"]}, "uncertainty": stated})
q["recomputation"]["items"]["properties"]["result"]["enum"] = ["MATCHES", "SELF_ONLY", "NOT_RUN", "DIFFERS"]
q["second_observations"]["items"] = obj({"note": ID, "result": {"enum": ["AGREES", "DISAGREES", "UNDECIDED", "NOT_COUNTED"]}, "reason": T, "difference": null(DEC), "variance_of_difference": null(arr(T, 2, 2), "lowest and highest, as fractions"), "untested_shared_causes": arr(T)})
q["conflicts"] = arr(SHA); q["differing_recomputations"] = arr(obj({"note": SHA, "resolved_by": null(SHA)})); q["runs_without_a_value"] = arr(SHA); q["fitted_parameters"] = arr(SHA); q["value_scope"] = {"const": "recorded-trials"}
for k in (0, 1): r["oneOf"][k]["required"] = list(r["oneOf"][k]["properties"])
new["observation-report", 2] = r
new["nonphysical", 1] = old["nonphysical"]

for (name, ver), s in new.items():
    if name == "nonphysical": (OUT / "nonphysical-1-draft.schema.json").write_bytes((OLD / "nonphysical-1-draft.schema.json").read_bytes()); continue
    s = {k: x for k, x in s.items() if k not in ("$schema", "$id", "description")}
    s = {"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": f"urn:rlt-rv:{name}:{ver}-draft", "description": "DRAFT, RLT-RV-008 amendment 001, 2026-12-24. Not frozen.", **s}
    (OUT / f"{name}-{ver}-draft.schema.json").write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
