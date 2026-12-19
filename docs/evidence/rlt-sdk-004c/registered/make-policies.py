"""Writes the seven built-in comparison policies registered for SDK-004C (exact bytes: canonical JSON, no newline).

    python3 -I make-policies.py OUT_DIR
"""
import json
import sys
from pathlib import Path

C14N = {"id": "rlt-sdk/json-canonical", "version": "1"}
DOC = "rlt-sdk/stable-reading/1"
DEFINITE = {
    "RLT-OP-001": ["VERIFIED", "NOT_VERIFIED", "STATEMENT_MISMATCH", "INVALID_REQUEST"],
    "RLT-OP-002": ["VERIFIED", "NOT_VERIFIED", "STATEMENT_MISMATCH", "INVALID_REQUEST"],
    "RLT-OP-003-verify": ["VERIFIED_PASS", "PROOF_REJECTED", "NOT_ESTABLISHED"],
    "RLT-OP-003-compare": ["COMPARED"],
    "RLT-OP-003-correspond": ["CORRESPONDS", "DIFFERS", "REFUSED", "NOT_ESTABLISHED"],
    "RLT-OP-004": ["SUPPORTED", "NOT_SUPPORTED"],
    "RLT-OP-005": ["INVENTORY_COMPLETE", "INVENTORY_INCOMPLETE", "INVENTORY_ALTERED"],
}
OUTCOMES = ["PASS", "FAIL", "UNSUPPORTED", "TIMEOUT", "ERROR", "NOT_RUN"]


def T(kind, **kw):
    return {"kind": kind, **kw}


def U(*kinds):
    return {"kind": "union", "of": [T(k) if isinstance(k, str) else k for k in kinds]}


STR, INT, DIG, NUL = T("string"), T("int"), T("digest"), T("null")
LSTR = T("list", items=STR)


def req(path, typ, comparator="exact", **kw):
    return {"path": path, "presence": "required", "type": typ, "comparator": comparator, **kw}


def opt(path, typ, comparator="exact", **kw):
    return {"path": path, "presence": "optional", "type": typ, "comparator": comparator, **kw}


def ids(path, presence="required"):  # a list of distinct names: compared as a set; a duplicate makes the side INVALID
    return {"path": path, "presence": presence, "type": LSTR, "comparator": "set", "duplicates": "invalid"}


def native(kind):
    return req(["native"], T("enum", values=DEFINITE[kind]))


AUDIT = [req(["kernel_verdict"], U("string", "null")), req(["mathematical"], U("string", "null")), req(["discovery"], U("string", "null")),
         req(["checked_goal"], U("string", "null")), req(["proved"], U("string", "null")), req(["axiom_set"], U("string", "null")),
         req(["axiom_set_sha256"], U("digest", "null")), req(["axioms_used"], U(LSTR, "null"), "exact"),
         req(["certificate_sha256"], U("digest", "null")), req(["statement_sha256"], U("digest", "null")),
         req(["replay"], U("string", "null")), req(["open_obligations"], LSTR, "ordered"), req(["result_sha256"], U("digest", "null"))]
RULES = {
    "RLT-OP-001": AUDIT,
    "RLT-OP-002": AUDIT,
    "RLT-OP-003-verify": [opt([{"prefix": "requirement:"}], T("enum", values=["SATISFIED", "FAILED", "UNRESOLVED"])),
                          opt([{"prefix": "outcome:"}], T("enum", values=OUTCOMES)), opt([{"prefix": "closure:"}], T("enum", values=OUTCOMES)),
                          opt([{"prefix": "axioms:"}], U(LSTR, "null"), "exact"), opt([{"prefix": "statement_closure_sha256:"}], U("digest", "null"))],
    "RLT-OP-003-compare": [opt([{"prefix": "outcome:"}], T("enum", values=OUTCOMES)), opt([{"prefix": "closure:"}], T("enum", values=OUTCOMES)),
                           opt([{"prefix": "class:"}], U("string", "null")), opt([{"prefix": "export_replay_class:"}], U("string", "null"))],
    "RLT-OP-003-correspond": [req(["profile"], STR), req(["compared"], U("int", "null")), ids(["different"]), ids(["not_established"]),
                              req(["error_code"], U("string", "null")), req(["result_sha256"], DIG)],
    "RLT-OP-004": [req(["assessment_sha256"], DIG), ids(["cases_changed"]), ids(["cases_corrected"]), ids(["cases_regressed"]),
                   ids(["unchanged_controls"]), ids(["controls_with_changed_observation"]), ids(["source_files_changed"]),
                   req(["source_files_unchanged"], INT), req(["source_lines_added"], INT), req(["source_lines_removed"], INT),
                   *(opt([{"prefix": f"{p}:"}], STR) for p in ("defect", "correction", "regression", "mathematical", "control")),
                   opt([{"prefix": "case:"}], LSTR, "ordered")],
    "RLT-OP-005": [opt([{"prefix": "artifact:"}], T("enum", values=["MATCH", "MISSING", "MISMATCH"])),
                   opt([{"prefix": "saved_result:"}], T("enum", values=["CONSISTENT", "INCONSISTENT", "NOT_CHECKED"])),
                   req(["checksums"], U("object", "null")),
                   req(["checksums", "status"], T("enum", values=["MATCH", "MISSING", "MISMATCH"])),
                   {**ids(["checksums", "verified"]), "type": U(LSTR, "null")}, {**ids(["checksums", "mismatch"]), "type": U(LSTR, "null")},
                   {**ids(["checksums", "missing"]), "type": U(LSTR, "null")}, req(["checksums", "unparsed_lines"], U("int", "null"))],
}
SLUG = {"RLT-OP-001": "op-001", "RLT-OP-002": "op-002", "RLT-OP-003-verify": "op-003-verify", "RLT-OP-003-compare": "op-003-compare",
        "RLT-OP-003-correspond": "op-003-correspond", "RLT-OP-004": "op-004", "RLT-OP-005": "op-005"}


def canonical(doc) -> bytes:
    return json.dumps(doc, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def policies() -> dict:
    out = {}
    for kind, rules in RULES.items():
        pid = f"rlt-sdk.stable.{SLUG[kind]}"
        out[f"{pid}@1.0.0.json"] = canonical({
            "format": "rlt-sdk/comparison-policy/1", "id": pid, "version": "1.0.0",
            "applies_to": {"document": DOC, "kind": kind}, "canonicalization": C14N, "unknown_fields": "fail",
            "description": f"Stable reading of {kind}: every field the SDK's reading emits, typed; unknown fields fail closed.",
            "rules": [native(kind), *rules]})
    return out


if __name__ == "__main__":
    d = Path(sys.argv[1])
    d.mkdir(parents=True, exist_ok=True)
    for name, data in policies().items():
        (d / name).write_bytes(data)
        print(name)
