"""Write the five draft schemas of RLT-RV-008. DRAFT: no schema here is frozen, and no RLT package reads one."""
import json
from pathlib import Path

OUT = Path(__file__).parent / "schemas"
ID = {"type": "string", "pattern": r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$"}
SHA = {"type": "string", "pattern": "^[0-9a-f]{64}$"}
DAY = {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}(\.\d{1,6})?Z)?$"}
DEC = {"type": "string", "pattern": r"^-?(0|[1-9]\d{0,30})(\.\d{1,30})?$", "description": "a plain decimal in a string; NaN, infinity and exponents are refused"}
POS = {"type": "string", "pattern": r"^(0|[1-9]\d{0,30})(\.\d{1,30})?$"}
T = {"type": "string", "minLength": 1, "maxLength": 4000}
UNIT = {"type": "string", "minLength": 1, "maxLength": 16, "description": "a unit of the registered table"}
ORIGIN = {"enum": ["MEASURED", "MODELLED", "SIMULATED", "SYNTHETIC", "EXECUTION", "UNKNOWN"]}


def null(s, note=None): return {"anyOf": [{"type": "null"}, s], **({"description": note} if note else {})}
def obj(p, optional=(), **kw): return {"type": "object", "additionalProperties": False, "required": [k for k in p if k not in optional], "properties": p, **kw}
def arr(s, lo=0, hi=2000): return {"type": "array", "items": s, "minItems": lo, "maxItems": hi}


who = obj({"id": ID, "name": T})
quantity = {"quantity": T, "unit": UNIT}
write = {}

write["observation"] = obj({
    "format": {"const": "rlt-rv/observation/1-draft"}, "id": ID,
    "purpose": {"enum": ["research", "fixture"], "description": "a fixture tests software; it never receives a grade"},
    "statement": T, "recorded_by": who, "recorded_on": DAY,
    "measurer": null(obj({"id": ID, "name": T, "relation_to_claim": {"enum": ["claim-author", "other", None]}}), "who took the measurement; null when not known"),
    "measurand": obj({**quantity, "subject": null(T, "the physical thing that was measured"), "definition": T}),
    "event": obj({"started": null(DAY), "ended": null(DAY), "place": null(T)}),
    "instrument": obj({"model": null(T), "specimen": null(T, "serial number or other mark of this one device"), "firmware": null(T),
                       "resolution": null(obj({"value": POS, "unit": UNIT, "basis": T})), "notes": null(T, "for example an inferred model name")}),
    "calibration": null(obj({"state": {"enum": ["CALIBRATED", "CHECKED_AGAINST_REFERENCE", "MANUFACTURER_STATED", "NOT_APPLICABLE"]},
                             "reference": null(T), "date": null(DAY), "basis": T}), "null when not known"),
    "conditions": arr(obj({"name": T, "value": null(T, "null when known to matter and not recorded"), "unit": null(T)})),
    "artifacts": arr(obj({"id": ID, "holds": {"enum": ["raw", "table"], "description": "raw: as the instrument or observer first recorded it; table: anything processed after that"},
                          "sha256": null(SHA), "bytes": null({"type": "integer", "minimum": 0}), "locator": T, "storage": {"enum": ["embedded", "by-reference", "digest-only", "not-available"]},
                          "fields": arr(obj({"field": T, **quantity, "origin": ORIGIN, "origin_basis": T}), 1)}), 1),
    "transformations": arr(obj({"id": ID, "kind": {"enum": ["calculation", "unit-conversion", "transcription", "selection", "model-fit"]},
                                "inputs": arr(obj({"from": ID, "field": null(T)}), 1), "output": obj(quantity),
                                "procedure": null(obj({"locator": T, "sha256": SHA}), "null when the program or written procedure is not pinned"), "parameters": T})),
    "values": arr(obj({"id": ID, "from": ID, "field": null(T), "value": DEC, "unit": UNIT, "summary": {"enum": ["single", "mean", "observed-minimum", "observed-maximum", "count"]},
                       "n": {"type": "integer", "minimum": 1}, "tolerance": POS}), 1),
    "uncertainty": null(obj({"value": POS, "unit": UNIT, "kind": {"enum": ["standard", "expanded", "limits"]}, "coverage_factor": null(POS), "basis": T, "evaluated_by": who}), "the whole uncertainty; null when not stated"),
    "uncertainty_contributions": arr(obj({"source": T, "value": POS, "unit": UNIT, "basis": T, "evaluated_by": who})),
    "fixture_stands_for": {"enum": ["MEASURED", None], "description": "only in a fixture: the origin that its synthetic data stand for"},
    "attribution": T}, title="One measurement, as it was recorded")

note = {"format": {"const": "rlt-rv/observation-note/1-draft"}, "id": ID, "record_sha256": SHA, "by": who, "date": DAY}
rel = {"enum": ["measurer", "developer", "independent"]}
write["observation-note"] = {"title": "Something that a person or a run adds later. The record itself stays as it is", "oneOf": [
    obj({**note, "kind": {"const": "inspection"}, "relation": rel, "relation_basis": T, "artifact": ID, "sha256_seen": SHA, "origin_basis": T, "markers_explained": arr(obj({"marker": T, "explanation": T}))}),
    obj({**note, "kind": {"const": "recomputation"}, "relation": rel, "relation_basis": T, "value": ID, "started_from": {"enum": ["raw", "table"]}, "inputs": arr(obj({"artifact": ID, "sha256": SHA}), 1), "program_sha256": SHA, "environment": T, "output": DEC, "unit": UNIT, "log_sha256": SHA}),
    obj({**note, "kind": {"const": "comparison"}, "second_record_sha256": SHA, "value": ID, "second_value": ID,
         "independence": obj({"independent": {"enum": [True, False, None]}, "basis": T, "shares": arr(T)}),
         "criterion": obj({"multiple": POS, "registered_on": DAY, "registration": T, "standard_uncertainty_of_difference": null(POS, "needed when the two share a cause of error")}), "result": {"enum": ["AGREES", "DISAGREES", "NOT_COUNTED"]}}),
    obj({**note, "kind": {"const": "decision"}, "decision": {"enum": ["ACCEPTED", "DECLINED"]}, "scope": T, "grade": T, "notes_sha256": arr(SHA)})]}

write["nonphysical"] = obj({"format": {"const": "rlt-rv/nonphysical/1-draft"}, "about": T, "entries": arr(obj({"id": ID, "sha256": SHA, "bytes": {"type": "integer", "minimum": 0},
    "origin": {"enum": ["MODELLED", "SIMULATED", "SYNTHETIC", "EXECUTION"]}, "locator": T, "commit": null({"type": "string", "pattern": "^[0-9a-f]{40}$"}), "basis": T}), 1)}, title="Files known to hold no measurement")

write["observation-need"] = obj({"id": ID, "mandatory": {"type": "boolean"}, "record": null(obj({"path": T, "sha256": SHA}), "null: the lane is empty"), "notes": arr(obj({"path": T, "sha256": SHA})),
    "needs": {"enum": ["MEASUREMENT_REPORTED", "MEASUREMENT_DOCUMENTED", "MEASUREMENT_CORROBORATED"]}, "independently_accepted": {"type": "boolean"}}, title="Stage B: what a requirement or an SDK registration asks of an observation")

grade = ["MEASUREMENT_REPORTED", "MEASUREMENT_DOCUMENTED", "MEASUREMENT_CORROBORATED", "MEASUREMENT_CONFLICTING", "FIXTURE_ONLY"]
missing = ["measurer", "subject", "date", "instrument", "specimen", "calibration", "conditions", "raw_data", "analysis", "uncertainty"]
report = {"format": {"const": "rlt-rv/observation-report/1-draft"}, "record_sha256": SHA, "notes_sha256": arr(SHA), "nonphysical_sha256": SHA, "checker": obj({"version": T, "source_sha256": SHA})}
write["observation-report"] = {"title": "What the checker says about one record", "oneOf": [
    obj({**report, "outcome": {"const": "GRADED"}, "grade": {"enum": grade}, "rule": T, "fixture_would_be": {"enum": grade[:4] + [None]}, "missing": arr({"enum": missing}), "measured_by": null(T),
         "raw_data": {"enum": ["INSPECTED", "HELD", "NOT_HELD"]}, "recomputation": arr(obj({"value": ID, "result": {"enum": ["MATCHES", "NOT_RUN", "DIFFERS"]}, "relations": arr(rel), "from_table_only": {"type": "boolean"}})),
         "second_observations": arr(obj({"note": ID, "result": {"enum": ["AGREES", "DISAGREES", "NOT_COUNTED"]}, "reason": T})), "acceptance": {"enum": ["NO_DECISION", "ACCEPTED", "DECLINED", "LAPSED"]}, "notices": arr(T), "unchecked": arr(T, 1)}),
    obj({**report, "outcome": {"const": "REFUSED"}, "code": T, "message": T})]}

OUT.mkdir(exist_ok=True)
for name, s in write.items():
    s = {"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": f"urn:rlt-rv:{name}:1-draft", "description": "DRAFT, registered for review 2026-12-24. Not frozen.", **s}
    (OUT / f"{name}-1-draft.schema.json").write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
