"""SDK-004C correction 001: the control roster = the registered roster (amendment 001, 2a547435...) plus the
null-root and integrity controls N01-N07 and mutant M09, appended; nothing earlier changes.

    python3 -I make-roster.py ../controls-roster.json OUT.json

New expectation keys (fixtures):
  integrity            {"left": MATCH|FAILED|NOT_RECORDED, "right": ...}      per-side integrity in the record
  canonical_reported   {"left": bool, "right": bool}                           whether each side's canonical digest is reported
  reason_names         ["left", ...]                                           sides the NOT_COMPARABLE reason must name
  right_recorded_sha256                                                         digest recorded for the right bytes (default: their own)
"""
import json
import sys

C14N = {"id": "rlt-sdk/json-canonical", "version": "1"}
POL = {"format": "rlt-sdk/comparison-policy/1", "id": "fixture", "version": "1.0.0", "applies_to": {"document": "rlt-sdk/fixture/1"},
       "canonicalization": C14N, "unknown_fields": "fail",
       "rules": [{"path": ["a"], "presence": "required", "type": {"kind": "int"}, "comparator": "exact"}]}


def fx(fid, desc, left, right, verdict, *, raw, canon, integrity, reported, validation=(), reason_names=(), lsha=None, rsha=None):
    d = {"id": fid, "description": desc, "policy": POL, "left": left, "right": right, "symmetric": True,
         "expected": {"verdict": verdict, "raw_byte_identical": raw, "canonical_identical": canon,
                      "integrity": dict(zip(("left", "right"), integrity)), "canonical_reported": dict(zip(("left", "right"), reported))},
         "added_by": "SDK-004C correction 001"}
    if validation:
        d["expected"]["validation"] = [list(v) for v in validation]
    if reason_names:
        d["expected"]["reason_names"] = list(reason_names)
    if lsha:
        d["left_recorded_sha256"] = lsha
    if rsha:
        d["right_recorded_sha256"] = rsha
    return d


Z = "0" * 64
ADDED = [
    fx("N01", "intact JSON null root against a valid object", "null", '{"a":1}', "INVALID", raw=False, canon=False,
       integrity=("MATCH", "MATCH"), reported=(True, True), validation=[("left", "", "TYPE_INVALID")]),
    fx("N02", "two identical, intact JSON null documents", "null", "same", "INVALID", raw=True, canon=True,
       integrity=("MATCH", "MATCH"), reported=(True, True), validation=[("left", "", "TYPE_INVALID"), ("right", "", "TYPE_INVALID")]),
    fx("N03", "JSON null against JSON null with other whitespace", "null", " null\n", "INVALID", raw=False, canon=True,
       integrity=("MATCH", "MATCH"), reported=(True, True), validation=[("left", "", "TYPE_INVALID"), ("right", "", "TYPE_INVALID")]),
    fx("N04", "JSON null bytes whose recorded digest differs, against intact null", "null", "null", "NOT_COMPARABLE", raw=True, canon=None,
       integrity=("FAILED", "MATCH"), reported=(False, True), reason_names=["left"], lsha=Z),
    fx("N05", "both inputs with a recorded digest that differs from their bytes", '{"a":1}', '{"a":1}', "NOT_COMPARABLE", raw=True, canon=None,
       integrity=("FAILED", "FAILED"), reported=(False, False), reason_names=["left", "right"], lsha=Z, rsha=Z),
    fx("N06", "bytes that do not parse as JSON, against intact null", "nul", "null", "NOT_COMPARABLE", raw=False, canon=None,
       integrity=("FAILED", "MATCH"), reported=(False, True), reason_names=["left"]),
    fx("N07", "two identical, intact non-object roots (an empty array)", "[]", "same", "INVALID", raw=True, canon=True,
       integrity=("MATCH", "MATCH"), reported=(True, True), validation=[("left", "", "TYPE_INVALID"), ("right", "", "TYPE_INVALID")]),
]
M09 = {"id": "M09", "description": "an intact null root treated as an integrity failure (the defect this correction removes)",
       "must_fail": ["N01", "N02", "N03"], "added_by": "SDK-004C correction 001"}

if __name__ == "__main__":
    old = json.load(open(sys.argv[1]))
    new = dict(old, fixtures=old["fixtures"] + ADDED, mutants=old["mutants"] + [M09])
    with open(sys.argv[2], "w") as f:
        json.dump(new, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print(f"{len(new['fixtures'])} fixtures (+{len(ADDED)}), {len(new['mutants'])} mutants (+1)")
