"""Writes the SDK-004C control roster registered before implementation (docs/RLT-SDK-004C-SUPPLEMENT.md).

    python3 -I make-roster.py OUT.json

Fixture documents are given as exact text (UTF-8); "same" means the right input is the left input's exact bytes.
Expected outcomes: `candidate` for the SDK-004C candidate; `baseline` for the accepted SDK-004B candidate d620b0b,
where every new-contract control is UNSUPPORTED (the module or option does not exist) unless stated.
"""
import json
import sys

UP = "A" * 0 + "ABCDEF0123456789" * 4
LOW = UP.lower()
C14N = {"id": "rlt-sdk/json-canonical", "version": "1"}


def pol(*rules, **extra):
    return {"format": "rlt-sdk/comparison-policy/1", "id": "fixture", "version": "1.0.0", "applies_to": {"document": "rlt-sdk/fixture/1"},
            "canonicalization": C14N, "unknown_fields": "fail", "rules": list(rules), **extra}


def r(path, kind, presence="required", comparator="exact", **kw):
    t = kind if isinstance(kind, dict) else {"kind": kind}
    return {"path": path if isinstance(path, list) else [path], "presence": presence, "type": t, "comparator": comparator, **kw}


def ign(path, reason="host-dependent, reported and never judged"):
    return {"path": [path], "comparator": "ignore", "reason": reason}


def lst(items, **kw):
    return {"kind": "list", "items": items if isinstance(items, dict) else {"kind": items}, **kw}


def union(*k):
    return {"kind": "union", "of": [x if isinstance(x, dict) else {"kind": x} for x in k]}


def enum(*v):
    return {"kind": "enum", "values": list(v)}


def fx(fid, desc, policy, left, right, verdict, *, raw=None, canon=None, amended=None, left_sha256=None, findings=(), validation=(),
       coverage=None, symmetric=True):
    d = {"id": fid, "description": desc, "policy": policy, "left": left, "right": right, "expected": {"verdict": verdict}, "symmetric": symmetric}
    if raw is not None:
        d["expected"]["raw_byte_identical"] = raw
    if canon is not None:
        d["expected"]["canonical_identical"] = canon
    if findings:
        d["expected"]["findings"] = [list(f) for f in findings]  # [pointer, status]: must be present
    if validation:
        d["expected"]["validation"] = [list(v) for v in validation]  # [side, pointer, code]: must be present
    if coverage:
        d["expected"]["coverage"] = coverage
    if left_sha256:
        d["left_recorded_sha256"] = left_sha256
    if amended:
        d["amended_from"] = amended
    return d


FIXTURES = [
    fx("F01", "identical bytes, both conforming", pol(r("n", "int")), '{"n":1}', "same", "EQUIVALENT", raw=True, canon=True,
       amended="004A proposal C2 (byte identity as a verdict rule) withdrawn; amendment 001 F01"),
    fx("F02", "same content, keys reordered and whitespace differing", pol(r("a", "int"), r("b", "string")), '{"a":1,"b":"x"}',
       '{ "b" : "x", "a" : 1 }', "EQUIVALENT", raw=False, canon=True),
    fx("F03", "set comparator: reordered list", pol(r("verified", lst("string"), comparator="set", duplicates="different")),
       '{"verified":["a","b"]}', '{"verified":["b","a"]}', "EQUIVALENT"),
    fx("F04", "ordered comparator: reordered list", pol(r("verified", lst("string"), comparator="ordered")),
       '{"verified":["a","b"]}', '{"verified":["b","a"]}', "DIFFERENT", findings=[("/verified/0", "DIFFERENT"), ("/verified/1", "DIFFERENT")]),
    fx("F05", "true against 1 where the policy types the path bool (the P-021 case)", pol(r("flag", "bool")), '{"flag":true}', '{"flag":1}',
       "INVALID", validation=[("right", "/flag", "TYPE_INVALID")], amended="DIFFERENT (TYPE_MISMATCH) -> INVALID: amendment 001 V2, per-side type validation"),
    fx("F06", "0 against false where the policy types the path int (the P-023 case)", pol(r("n", "int")), '{"n":0}', '{"n":false}',
       "INVALID", validation=[("right", "/n", "TYPE_INVALID")], amended="DIFFERENT (TYPE_MISMATCH) -> INVALID: amendment 001 V2"),
    fx("F07", "missing against null, path required", pol(r("x", union("string", "null"))), '{}', '{"x":null}', "INCOMPLETE",
       validation=[("left", "/x", "REQUIRED_MISSING")], amended="DIFFERENT (MISSING_LEFT) -> INCOMPLETE: amendment 001 V3, required path per side"),
    fx("F08", "missing against the text (absent), path optional (the P-022 case)", pol(r("x", "string", presence="optional")), '{}',
       '{"x":"(absent)"}', "DIFFERENT", findings=[("/x", "MISSING_LEFT")]),
    fx("F09", "null on both sides, string|null", pol(r("x", union("string", "null"))), '{"x":null}', '{"x":null}', "EQUIVALENT", raw=True),
    fx("F10", "unknown field on one side", pol(r("a", "int")), '{"a":1}', '{"a":1,"b":2}', "INCOMPLETE",
       validation=[("right", "/b", "UNKNOWN_FIELD")], amended="DIFFERENT (UNKNOWN_FIELD) -> INCOMPLETE: amendment 001 V3"),
    fx("F11", "the extra field ignored with a reason", pol(r("a", "int"), ign("b")), '{"a":1}', '{"a":1,"b":2}', "EQUIVALENT",
       findings=[("/b", "IGNORED")], coverage={"ignored": 1}),
    fx("F12", "duplicate key on one side", pol(r("a", "int")), '{"a":1,"a":2}', '{"a":2}', "NOT_COMPARABLE"),
    fx("F13", "bytes differ from their recorded digest", pol(r("a", "int")), '{"a":1}', '{"a":1}', "NOT_COMPARABLE", left_sha256="0" * 64),
    fx("F14", "set with a duplicate, contract: a duplicate is a definitive difference", pol(r("s", lst("int"), comparator="set", duplicates="different")),
       '{"s":[1,1]}', '{"s":[1]}', "DIFFERENT", findings=[("/s", "DIFFERENT")]),
    fx("F15", "nested true against 1 inside an untyped object", pol(r("o", "object")), '{"o":{"k":[true]}}', '{"o":{"k":[1]}}', "DIFFERENT",
       findings=[("/o/k/0", "TYPE_MISMATCH")]),
    fx("F18", "registered required child path present on neither side", pol(r("c", "object"), r(["c", "d"], "int")), '{"c":{}}', '{"c":{}}',
       "INCOMPLETE", validation=[("left", "/c/d", "REQUIRED_MISSING"), ("right", "/c/d", "REQUIRED_MISSING")]),
    fx("F19", "uppercase hex where the policy types a digest", pol(r("digest", "digest")), '{"digest":"%s"}' % UP, '{"digest":"%s"}' % LOW,
       "INVALID", validation=[("left", "/digest", "TYPE_INVALID")], amended="DIFFERENT (TYPE_MISMATCH) -> INVALID: amendment 001 V2"),
    fx("F20", "changed substantive observation; inputs kept unchanged", pol(r("native", enum("A", "B")), r("x", "int")), '{"native":"A","x":1}',
       '{"native":"B","x":1}', "DIFFERENT", findings=[("/native", "DIFFERENT"), ("/x", "EQUAL")]),
    fx("F21", "identical bytes, both of the wrong type", pol(r("n", "int")), '{"n":true}', "same", "INVALID", raw=True, canon=True,
       validation=[("left", "/n", "TYPE_INVALID"), ("right", "/n", "TYPE_INVALID")]),
    fx("F22", "identical bytes, both lacking a required path", pol(r("n", "int")), '{}', "same", "INCOMPLETE", raw=True,
       validation=[("left", "/n", "REQUIRED_MISSING"), ("right", "/n", "REQUIRED_MISSING")]),
    fx("F23", "identical bytes, both with an unknown field", pol(r("a", "int")), '{"a":1,"z":2}', "same", "INCOMPLETE", raw=True,
       validation=[("left", "/z", "UNKNOWN_FIELD"), ("right", "/z", "UNKNOWN_FIELD")]),
    fx("F24", "identical bytes with a duplicated key", pol(r("a", "int")), '{"a":1,"a":1}', "same", "NOT_COMPARABLE", raw=True),
    fx("F25", "identical bytes, uppercase hex digest", pol(r("d", "digest")), '{"d":"%s"}' % UP, "same", "INVALID", raw=True,
       validation=[("left", "/d", "TYPE_INVALID"), ("right", "/d", "TYPE_INVALID")]),
    fx("F26", "precomposed against decomposed e-acute; no Unicode normalization", pol(r("s", "string")), '{"s":"\u00e9"}', '{"s":"e\u0301"}',
       "DIFFERENT", raw=False, canon=False, findings=[("/s", "DIFFERENT")]),
    fx("F27", "identical bytes, conforming, one path ignored with a reason", pol(r("a", "int"), ign("h")), '{"a":1,"h":"x"}', "same",
       "EQUIVALENT", raw=True, canon=True, findings=[("/h", "IGNORED")], coverage={"ignored": 1}),
    fx("X01", "identical sets with a duplicate, contract: a duplicate makes the side INVALID", pol(r("s", lst("int"), comparator="set", duplicates="invalid")),
       '{"s":[1,1]}', "same", "INVALID", raw=True, validation=[("left", "/s", "DUPLICATE_IN_SET"), ("right", "/s", "DUPLICATE_IN_SET")]),
    fx("X02", "F14 under the invalid-duplicate contract", pol(r("s", lst("int"), comparator="set", duplicates="invalid")), '{"s":[1,1]}', '{"s":[1]}',
       "INVALID", validation=[("left", "/s", "DUPLICATE_IN_SET")]),
    fx("X03", "null against the text (absent)", pol(r("x", union("string", "null"), presence="optional")), '{"x":null}', '{"x":"(absent)"}',
       "DIFFERENT", findings=[("/x", "TYPE_MISMATCH")]),
    fx("X04", "missing against null, path optional", pol(r("x", union("string", "null"), presence="optional")), '{}', '{"x":null}', "DIFFERENT",
       findings=[("/x", "MISSING_LEFT")]),
    fx("X05", "nested true against 1 where a child rule types the list", pol(r("o", "object"), r(["o", "k"], lst("bool"))), '{"o":{"k":[true]}}',
       '{"o":{"k":[1]}}', "INVALID", validation=[("right", "/o/k/0", "TYPE_INVALID")]),
    fx("X06", "nested key missing inside an untyped object", pol(r("o", "object")), '{"o":{"a":1}}', '{"o":{}}', "DIFFERENT",
       findings=[("/o/a", "MISSING_RIGHT")]),
    fx("X07", "a set of the text 1 against a set of the integer 1: no coercion", pol(r("s", lst(union("string", "int")), comparator="set", duplicates="invalid")),
       '{"s":["1"]}', '{"s":[1]}', "DIFFERENT", findings=[("/s", "DIFFERENT")]),
    fx("X08", "a forbidden path present", pol(r("a", "int"), {"path": ["secret"], "presence": "forbidden"}), '{"a":1,"secret":"x"}', '{"a":1}',
       "INVALID", validation=[("left", "/secret", "FORBIDDEN_PRESENT")]),
    fx("X10", "keys holding / and ~ against nested keys: RFC 6901 pointers stay distinct",
       pol(r("a/b", "int"), r("a~b", "int"), r("a", "object")), '{"a/b":1,"a":{"b":2},"a~b":3}', '{"a/b":1,"a":{"b":3},"a~b":3}', "DIFFERENT",
       findings=[("/a/b", "DIFFERENT"), ("/a~1b", "EQUAL"), ("/a~0b", "EQUAL")]),
    fx("X11", "prefix precedence: exact key, then longest prefix", pol(r([{"prefix": "p:"}], "int", presence="optional"),
       r([{"prefix": "p:x"}], "string", presence="optional"), r("p:xy", "bool", presence="optional")), '{"p:1":1,"p:x1":"s","p:xy":true}', "same",
       "EQUIVALENT", raw=True),
    fx("X11B", "the longest prefix rule governs: an int under the string rule", pol(r([{"prefix": "p:"}], "int", presence="optional"),
       r([{"prefix": "p:x"}], "string", presence="optional")), '{"p:x1":1}', '{"p:x1":"s"}', "INVALID", validation=[("left", "/p:x1", "TYPE_INVALID")]),
    fx("X18", "a float on one side", pol(r("n", "int")), '{"n":1}', '{"n":1.0}', "NOT_COMPARABLE"),
    fx("X20", "integers beyond 64 bits keep their value", pol(r("n", "int")), '{"n":123456789012345678901234567890}',
       '{"n":123456789012345678901234567891}', "DIFFERENT", findings=[("/n", "DIFFERENT")]),
    fx("X21", "0 against false inside a json-typed value", pol(r("j", "json")), '{"j":[0]}', '{"j":[false]}', "DIFFERENT",
       findings=[("/j/0", "TYPE_MISMATCH")]),
    fx("X22", "a value outside the registered enumeration", pol(r("e", enum("A", "B"))), '{"e":"C"}', '{"e":"A"}', "INVALID",
       validation=[("left", "/e", "TYPE_INVALID")]),
    fx("X23", "the text (absent) as a list element against an empty list", pol(r("l", lst("string"), comparator="ordered")), '{"l":["(absent)"]}',
       '{"l":[]}', "DIFFERENT", findings=[("/l/0", "MISSING_RIGHT")]),
]

POLICY_REFUSALS = [  # policy documents refused at load, with the stable error code
    ("F16", "policy bytes differ from the digest its reference names (edited without a new version)", "digest-mismatch", "POLICY_DIGEST_MISMATCH"),
    ("F28", "unknown canonicalization version", {"canonicalization": {"id": "rlt-sdk/json-canonical", "version": "2"}}, "POLICY_CANONICALIZATION_UNKNOWN"),
    ("F28B", "unknown canonicalization id", {"canonicalization": {"id": "jcs", "version": "1"}}, "POLICY_CANONICALIZATION_UNKNOWN"),
    ("X09", "two rules with the same path (ambiguous)", {"rules": [r("a", "int"), r("a", "string")]}, "POLICY_MALFORMED"),
    ("X09B", "two prefix rules with the same prefix", {"rules": [r([{"prefix": "p:"}], "int", presence="optional"), r([{"prefix": "p:"}], "string", presence="optional")]}, "POLICY_MALFORMED"),
    ("X12", "a child rule without its parent rule", {"rules": [r(["c", "d"], "int")]}, "POLICY_MALFORMED"),
    ("X12B", "a child rule under a parent that is not an object", {"rules": [r("c", "int"), r(["c", "d"], "int")]}, "POLICY_MALFORMED"),
    ("X13", "ignore without a reason", {"rules": [{"path": ["h"], "comparator": "ignore"}]}, "POLICY_MALFORMED"),
    ("X14", "set comparator without a duplicate contract", {"rules": [r("s", lst("int"), comparator="set")]}, "POLICY_MALFORMED"),
    ("X14B", "set comparator on a non-list type", {"rules": [r("s", "int", comparator="set", duplicates="invalid")]}, "POLICY_MALFORMED"),
    ("X15", "a wildcard rule marked required", {"rules": [r([{"prefix": "p:"}], "int")]}, "POLICY_MALFORMED"),
    ("X16", "an unknown key in the policy", {"extra": 1}, "POLICY_MALFORMED"),
    ("X16B", "unknown_fields other than fail", {"unknown_fields": "allow"}, "POLICY_MALFORMED"),
    ("X16C", "a version that is not MAJOR.MINOR.PATCH", {"version": "1.0"}, "POLICY_MALFORMED"),
    ("X16D", "an executable-looking comparator name", {"rules": [r("a", "int", comparator="python:eq")]}, "POLICY_MALFORMED"),
    ("X16E", "a float type", {"rules": [r("a", "float")]}, "POLICY_MALFORMED"),
    ("X17", "policy bytes that are not their canonical serialization", "non-canonical", "POLICY_MALFORMED"),
]

AUTHORITY = [  # workspace and registry integration of policy identity; candidate result: refusal code or ACCEPTED
    ("A01", "registration names a policy no registry holds", "POLICY_UNREGISTERED"),
    ("A02", "registration names a digest that is not the registry's bytes (substitution)", "POLICY_DIGEST_MISMATCH"),
    ("A03", "operator registry holds a built-in id@version with other bytes", "POLICY_CONFLICT"),
    ("A04", "operator registry holds a built-in id@version with the same bytes", "ACCEPTED"),
    ("A05", "operator registry inside the workspace it judges", "POLICY_NOT_INDEPENDENT"),
    ("A06", "replay with the registry inside the frozen workspace under review", "POLICY_NOT_INDEPENDENT"),
    ("A07", "package names an operator policy and carries its bytes as an artifact; reviewer registry lacks it", "POLICY_UNREGISTERED"),
    ("A07B", "the same replay with the reviewer holding identical bytes in the reviewer's own registry", "ACCEPTED"),
    ("A08", "two registered policies for one workflow kind", "POLICY_AMBIGUOUS"),
    ("A09", "a workflow kind without a registered policy", "POLICY_MISSING"),
    ("A10", "a policy for another kind or document", "POLICY_NOT_APPLICABLE"),
    ("A11", "expectation of the wrong type under the policy (P-023 expectation false for an int)", "INVALID_EXPECTATION"),
    ("A12", "expectation on a path the policy ignores", "INVALID_EXPECTATION"),
    ("A13", "expectation on a field the policy does not register", "INVALID_EXPECTATION"),
    ("A14", "registry file named other than its id@version", "POLICY_MALFORMED"),
    ("A15", "registry directory holding a file that is not a policy", "POLICY_REGISTRY_MALFORMED"),
    ("A16", "a built-in policy file altered on disk", "POLICY_DIGEST_MISMATCH"),
    ("A17", "registration/2 without policies", "SCHEMA"),
    ("A18", "a registry entry that is a symbolic link", "POLICY_REGISTRY_MALFORMED"),
]

CURRENT = [  # (id, scenario, candidate expectation); baseline: UNSUPPORTED (no registration/2)
    ("CA-01", "COMPLETED run-0001, then ERROR run-0002", {"status": "UNRESOLVED", "class": "CURRENT_ATTEMPT_UNSUCCESSFUL", "exit": 3,
                                                       "current": ["run-0002", "ERROR"], "last_definite": "run-0001"}),
    ("CA-02", "COMPLETED run-0001, then TIMEOUT run-0002", {"status": "UNRESOLVED", "class": "CURRENT_ATTEMPT_UNSUCCESSFUL", "exit": 3,
                                                         "current": ["run-0002", "TIMEOUT"], "last_definite": "run-0001"}),
    ("CA-03", "COMPLETED run-0001, then an execution killed mid-run (interrupted)", {"status": "UNRESOLVED", "class": "CURRENT_ATTEMPT_UNSUCCESSFUL",
                                                                                   "exit": 3, "current": ["interrupted-0001", "INTERRUPTED"], "last_definite": "run-0001"}),
    ("CA-04", "COMPLETED, ERROR, then COMPLETED with an equivalent reading", {"status": "SATISFIED", "class": "CURRENT_DEFINITE_EQUIVALENT", "exit": 0,
                                                                            "current": ["run-0003", "COMPLETED"], "last_definite": "run-0003"}),
    ("CA-05", "COMPLETED, interrupted, then COMPLETED", {"status": "SATISFIED", "class": "CURRENT_DEFINITE_EQUIVALENT", "exit": 0,
                                                       "current": ["run-0002", "COMPLETED"], "last_definite": "run-0002"}),
    ("CA-06", "two obligations; run-0002 selects only OB-B and errors: OB-A keeps its current definite attempt",
     {"rows": {"OB-A": ["SATISFIED", "CURRENT_DEFINITE_EQUIVALENT"], "OB-B": ["UNRESOLVED", "CURRENT_ATTEMPT_UNSUCCESSFUL"]}, "exit": 3}),
    ("CA-07", "an obligation never selected, beside one attempted and failed", {"rows": {"OB-A": ["UNRESOLVED", "CURRENT_ATTEMPT_UNSUCCESSFUL"],
                                                                                  "OB-B": ["UNRESOLVED", "NOT_ATTEMPTED"]}, "exit": 3}),
    ("CA-08", "mixed: OB-A definite and different from its expectation, OB-B current ERROR", {"rows": {"OB-A": ["CONTRADICTED", "CURRENT_DEFINITE_DIFFERENT"],
                                                                                              "OB-B": ["UNRESOLVED", "CURRENT_ATTEMPT_UNSUCCESSFUL"]}, "exit": 1}),
    ("CA-09", "two definite attempts that disagree under the policy", {"status": "UNRESOLVED", "class": "ATTEMPTS_DISAGREE", "exit": 3}),
    ("CA-10", "ERROR with no earlier attempt: unresolved, never contradicted", {"status": "UNRESOLVED", "class": "CURRENT_ATTEMPT_UNSUCCESSFUL", "exit": 3,
                                                                             "last_definite": None}),
    ("CA-11", "an interrupted run that did not select the obligation leaves it alone", {"rows": {"OB-A": ["SATISFIED", "CURRENT_DEFINITE_EQUIVALENT"],
                                                                                         "OB-B": ["UNRESOLVED", "CURRENT_ATTEMPT_UNSUCCESSFUL"]}, "exit": 3}),
    ("CA-12", "CA-01 frozen, reported and replayed: frozen as unresolved; the replay row is NOT_COMPARABLE", {"reconcile_exit": 3, "report_exit": 3,
                                                                                                         "replay_row": "NOT_COMPARABLE", "replay_exit": 3}),
    ("CA-13", "a run that completed but was never recorded (its event missing) counts as an interrupted attempt of what it selected",
     {"status": "UNRESOLVED", "class": "CURRENT_ATTEMPT_UNSUCCESSFUL", "exit": 3, "current": ["interrupted-0001", "INTERRUPTED"]}),
]

LEGACY = [  # candidate result equals the baseline result
    ("L-01", "format-1 workspaces and packages made by the baseline: candidate verifies, recomputes reconciliation and report byte for byte, inspects identically"),
    ("L-02", "P-018 on a format-1 workspace: SATISFIED, exit 0 (legacy rule, kept as historical behaviour)"),
    ("L-03", "P-021/P-022 legacy replay comparison (_fields): true equals 1, missing equals the text (absent)"),
    ("L-04", "P-023 on a format-1 workspace: SATISFIED (legacy top-level type check)"),
    ("L-05", "format-1 texts digest f2aaccdd513db30a175338cc99841450711198d9f9b487a961873d238b75af0d"),
    ("L-06", "format-1 schema files byte-identical"),
    ("L-07", "format-1 reconcile exit codes and CLI JSON shape for the four examples"),
]

INTEGRATION = [
    ("I-01", "registration/2 evidence example: register, acquire, execute, reconcile (SATISFIED, 0), freeze, verify, report (report/2), export, inspect (names the policies), replay (replay/2 REPRODUCED, 0), impact (impact/2, all unchanged)"),
    ("I-02", "registration/2 arithmetic example with the pinned kernel: SATISFIED (0); every row EQUIVALENT under rlt-sdk.stable.op-001/002"),
    ("I-03", "registration/2 comparison example: SATISFIED (0); assessment_sha256 7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63"),
    ("I-04", "registration/2 lean example without backends: UNRESOLVED (3), current attempts UNAVAILABLE; never SATISFIED"),
    ("I-05", "reevaluate a format-1 workspace (the P-023 registration) under rlt-sdk.stable.op-005@1.0.0: record says INVALID_EXPECTATION; workspace bytes and its reconciliation/1 unchanged"),
    ("I-06", "reevaluate a registration/2 workspace under an operator op-005@1.1.0 (F17): new record names 1.1.0; the recorded reconciliation still names 1.0.0, byte-identical"),
    ("I-07", "CLI: --policy-registry on reconcile and replay; reevaluate writes outside the workspace, refuses to overwrite; exit codes"),
    ("I-08", "impact between a format-1 and a registration/2 workspace is refused (FORMAT_MIXED)"),
    ("I-09", "Studio registers and reconciles a registration/2 workspace with built-in policies; one naming an unregistered policy is refused (POLICY_UNREGISTERED)"),
]

VERSIONED = [  # baseline UNSUPPORTED_OPTION, candidate HANDLED
    ("P-018/004C-1", "P-018", "registration/2: a later ERROR or TIMEOUT after COMPLETED is UNRESOLVED (exit 3) with the current attempt and the retained observation"),
    ("P-021/004C-1", "P-021", "replay comparison under rlt-sdk.stable policy: true against 1 is not REPRODUCED"),
    ("P-022/004C-1", "P-022", "replay comparison: missing against the text (absent) is not REPRODUCED"),
    ("P-023/004C-1", "P-023", "registration/2: the nested expectation false for an int is refused (INVALID_EXPECTATION); with 0 it is SATISFIED"),
]

MUTANTS = [  # each mutant must make every listed control fail
    ("M01", "identity shortcut: canonical identity returns EQUIVALENT before validation", ["F21", "F22", "F23", "F25", "X01"]),
    ("M02", "values compared with Python equality", ["F15", "X21"]),
    ("M03", "types checked with isinstance (bool counts as int)", ["F06", "F21"]),
    ("M04", "missing rendered as the text (absent)", ["F08"]),
    ("M05", "unknown fields skipped from coverage", ["F10", "F23"]),
    ("M06", "policy digest not compared with the registry bytes", ["A02", "F16"]),
    ("M07", "stale success: the last definite attempt judged, the current attempt ignored", ["CA-01", "CA-02", "CA-03"]),
    ("M08", "sets silently deduplicated", ["F14", "X01", "X02"]),
]

if __name__ == "__main__":
    doc = {"format": "rlt-sdk-004c/controls-roster/1",
           "baseline": {"commit": "d620b0badf15be5f614a8456dcaad881ba2bc4e8", "distributions": ["0.4.0+sdk004b", "0.1.0.dev4", "0.1.0.dev2"]},
           "candidate_distributions": ["0.4.0+sdk004c", "0.1.0.dev5", "0.1.0.dev3"],
           "fixtures": FIXTURES, "policy_refusals": [{"id": i, "description": d, "change": c, "expected": e} for i, d, c, e in POLICY_REFUSALS],
           "authority": [{"id": i, "description": d, "expected": e} for i, d, e in AUTHORITY],
           "current_attempt": [{"id": i, "description": d, "expected": e} for i, d, e in CURRENT],
           "legacy": [{"id": i, "description": d, "expected": "BASELINE_EQUAL"} for i, d in LEGACY],
           "integration": [{"id": i, "description": d, "expected": "AS_DESCRIBED"} for i, d in INTEGRATION],
           "versioned_probes": [{"id": i, "maps_to": m, "description": d, "baseline": "UNSUPPORTED_OPTION", "candidate": "HANDLED"} for i, m, d in VERSIONED],
           "original_probes": {"count": 33, "candidate": "classes equal to the baseline's; P-003 PROBE_ERROR with the 004B amendment-002 signature on both"},
           "mutants": [{"id": i, "description": d, "must_fail": f} for i, d, f in MUTANTS],
           "baseline_new_contract": "UNSUPPORTED"}
    with open(sys.argv[1], "w") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
        f.write("\n")
    n = len(FIXTURES) + len(POLICY_REFUSALS) + len(AUTHORITY) + len(CURRENT) + len(LEGACY) + len(INTEGRATION)
    print(f"{n} controls, {len(VERSIONED)} versioned probes, {len(MUTANTS)} mutants")
