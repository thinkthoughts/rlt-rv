#!/usr/bin/env python3
"""Regenerate the synthetic RLT-SDK-002 example registrations and materials from the pinned RLT kernel.

    RLT_SDK_RLT_ROOT=PATH PYTHONPATH=src:sdk/src python3 sdk/scripts/make-workspace-examples.py [DEST]

DEST defaults to sdk/src/rlt_sdk/workspace/examples. Output is deterministic; the tests and the acceptance
procedure compare a regeneration with the committed files.
"""

import hashlib
import json
import sys
from pathlib import Path

from rlt_rv.compare.rltbridge import audit_digest
from rlt_rv.outcomes import load_spec
from rlt_sdk import RLT, _pins
from rlt_sdk.workspace import examples, validate_registration
from rlt_sdk.workspace.ops import SUBMITTER

DEST = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "src/rlt_sdk/workspace/examples"
GOAL, FACTORS = "30 = 2 × 3 × 5", "30 = (2 × 3) × 5"
DEC = {"convention": "NAT-DEC", "axiom_set": "PEANO-ARITH"}
sha = lambda b: hashlib.sha256(b).hexdigest()
dump = lambda d: (json.dumps(d, indent=1, ensure_ascii=False) + "\n").encode()


def put(name: str, path: str, data: bytes) -> None:
    p = DEST / name / "materials" / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)


def art(name: str, id_: str, role: str, path: str, required=True, data=None, **kw) -> dict:
    data = data if data is not None else examples.material(name, path) if path.startswith(tuple(examples.SHARED)) else \
        (DEST / name / "materials" / path).read_bytes()
    return {"id": id_, "role": role, "path": path, "sha256": sha(data), "bytes": len(data), "required": required, **kw}


def ob(id_, workflow, role, question, spec, native, required=True, **fields) -> dict:
    f = {k.replace("__", ":"): v for k, v in fields.pop("fields", {}).items()} | fields
    return {"id": id_, "workflow": f"RLT-OP-{workflow}", "role": role, "required": required, "question": question, "spec": spec,
            "expect": {"native": native, **({"fields": f} if f else {})}}


def reg(name, title, question, artifacts, obligations, **kw) -> None:
    spec = load_spec().identity()
    doc = {"format": "rlt-ws/registration/1", "id": f"WS-EXAMPLE-{name.upper()}", "title": title, "question": question, "parent": None,
           "pins": {"rlt_commit": _pins.RLT_COMMIT, "outcome_spec": {"version": spec["version"], "sha256": spec["sha256"]}},
           "budget": {"obligation_timeout_seconds": 300, "max_artifact_bytes": 16 << 20}, "artifacts": artifacts, "obligations": obligations, **kw}
    (DEST / name).mkdir(parents=True, exist_ok=True)
    (DEST / name / "registration.json").write_bytes(dump(validate_registration(doc)))


# ---- arithmetic: proof, replay, and three ways not to have a proof -------------------------------
rlt = RLT()
claim = rlt.claim(GOAL, id="OB-PROVE", discover=True)
claim["submitted_by"] = SUBMITTER
audit = rlt.audit(claim)
assert audit.verified and audit.checked_goal == FACTORS
cert = (rlt.root / audit.certificate["path"]).read_bytes()
good, bad = b"(s1 (= (+ 6 0) 6) (inst add_zero (x 6)))", b"(s1 (= (+ 6 0) 7) (inst add_zero (x 6)))"
assert cert.count(good) == 1
put("arithmetic", "proofs/thirty.rlt", cert)
put("arithmetic", "proofs/thirty-altered.rlt", cert.replace(good, bad))
put("arithmetic", "inputs/source/note.txt", "Synthetic source. Thirty is the product of its first three primes: 30 = 2 × 3 × 5.\n".encode())
source = {"artifact": "SRC-NOTE", "locator": "second sentence"}
proved = {"checked_goal": FACTORS, "mathematical": "ESTABLISHED", "replay": "REPRODUCED"}
reg("arithmetic", "Thirty as a product of primes", "Is 30 = 2 × 3 × 5 provable from PEANO-ARITH, and does its certificate replay for exactly that goal?",
    [art("arithmetic", "SRC-NOTE", "source", "inputs/source/note.txt"), art("arithmetic", "CERT", "certificate", "proofs/thirty.rlt"),
     art("arithmetic", "CERT-ALTERED", "certificate", "proofs/thirty-altered.rlt", note="one step changed: 6 + 0 = 7")],
    [ob("OB-PROVE", "001", "claim", "Find a proof and replay it.", {"written": GOAL, **DEC, "source": source}, "VERIFIED", discovery="PROVED", **proved),
     ob("OB-REPLAY", "002", "claim", "Replay the certificate OB-PROVE produced.", {"written": GOAL, **DEC, "certificate": {"obligation": "OB-PROVE"}}, "VERIFIED", **proved),
     ob("OB-REPLAY-SUPPLIED", "002", "claim", "Replay the registered certificate.", {"written": GOAL, **DEC, "certificate": {"artifact": "CERT"}, "source": source},
        "VERIFIED", certificate_sha256=sha(cert), **proved),
     ob("CT-ALTERED", "002", "control", "Is a certificate with one altered step rejected?", {"written": GOAL, **DEC, "certificate": {"artifact": "CERT-ALTERED"}},
        "NOT_VERIFIED", kernel_verdict="REJECT", mathematical="NOT_ESTABLISHED"),
     ob("CT-WRONG-GOAL", "002", "control", "Is a valid proof of another written statement refused?",
        {"written": "30 = 3 × 2 × 5", **DEC, "certificate": {"artifact": "CERT"}}, "STATEMENT_MISMATCH", kernel_verdict="ACCEPT", mathematical="NOT_ESTABLISHED"),
     ob("CT-EXHAUSTED", "001", "control", "Does an exhausted search claim nothing?", {"written": "30 = 2 × 3 × 7", **DEC, "bounds": {"depth": 4}},
        "NOT_VERIFIED", discovery="NOT_FOUND_WITHIN_BOUNDS", mathematical="NOT_ESTABLISHED", open_obligations=["discovery"]),
     ob("OB-CONDITIONAL", "001", "claim", "Does 1 + x = x + 1 follow in ROBINSON-Q when commutativity is assumed?",
        {"written": "∀x. 1 + x = x + 1", "convention": "NAT-LOGIC", "axiom_set": "ROBINSON-Q", "mode": "conditional",
         "assumptions": [{"name": "comm", "written": "∀x. ∀y. x + y = y + x"}]}, "VERIFIED", mathematical="ESTABLISHED_UNDER_ASSUMPTIONS",
        open_obligations=["assumptions"])],
    physical_records=[{"id": "PH-WHEEL", "statement": "A wheel with thirty spokes was counted (synthetic statement)."}],
    limitations=["Synthetic example: the source note was written for it."])

# ---- lean: structure without a backend, and the optional backend's registered controls -----------
L = [("SOLUTION", "lean-export", "solution"), ("INVALID", "lean-export", "invalid-term"), ("ADMITTED", "lean-export", "admitted"),
     ("CHALLENGE", "lean-challenge", "challenge"), ("CHALLENGE-WRONG", "lean-challenge", "challenge-wrong"),
     ("CHALLENGE-REDEFINED", "lean-challenge", "challenge-redefined")]
T, STD = "simple_add", list(_pins.LEAN_STANDARD_AXIOMS)
verify = lambda e, c: {"action": "verify", "export": e, "challenge": c, "targets": [T], "permitted_axioms": STD}
R = f"requirement__{T}__"
reg("lean", "One Lean theorem in five situations", "What do structure, export replay, axiom policy and statement correspondence each say about simple_add : 2 + 3 = 5?",
    [art("lean", i, r, f"inputs/lean/simple_add.{n}.ndjson") for i, r, n in L],
    [ob("ST-SELF", "003", "claim", "Does the export correspond to itself?", {"action": "correspond", "left": "SOLUTION", "right": "SOLUTION", "profile": "strict"},
        "CORRESPONDS", compared=38),
     ob("ST-INVALID-SELF", "003", "claim", "Does an invalid proof correspond to itself? (Yes, and nothing follows about the proof.)",
        {"action": "correspond", "left": "INVALID", "right": "INVALID", "profile": "strict"}, "CORRESPONDS"),
     ob("ST-BODY", "003", "control", "Is a changed proof term seen?", {"action": "correspond", "left": "SOLUTION", "right": "INVALID", "profile": "kernel", "targets": [T]},
        "DIFFERS", different=[T]),
     ob("ST-DEPENDENCY", "003", "control", "Is a redefined dependency seen below an identical statement text?",
        {"action": "correspond", "left": "CHALLENGE", "right": "CHALLENGE-REDEFINED", "profile": "kernel"}, "DIFFERS"),
     ob("OX-PASS", "003", "claim", "Does the export replay, for the registered statement?", verify("SOLUTION", "CHALLENGE"), "VERIFIED_PASS", False,
        fields={f"outcome__{T}": "PASS", f"closure__{T}": "PASS"}),
     ob("OX-WRONG", "003", "control", "Is a valid proof of another statement kept apart?", verify("SOLUTION", "CHALLENGE-WRONG"), "NOT_ESTABLISHED", False,
        fields={f"outcome__{T}": "PASS", R + "statement_correspondence": "FAILED"}),
     ob("OX-REDEFINED", "003", "control", "Is a changed dependency of the statement detected?", verify("SOLUTION", "CHALLENGE-REDEFINED"), "NOT_ESTABLISHED", False,
        fields={f"outcome__{T}": "PASS", R + "statement_correspondence": "FAILED"}),
     ob("OX-INVALID", "003", "control", "Is an invalid proof term rejected?", verify("INVALID", "CHALLENGE"), "PROOF_REJECTED", False, fields={f"outcome__{T}": "FAIL"}),
     ob("OX-SORRY", "003", "control", "Is an admitted proof held to the axiom policy although every declaration checks?", verify("ADMITTED", "CHALLENGE"),
        "NOT_ESTABLISHED", False, fields={f"outcome__{T}": "PASS", f"axioms__{T}": ["sorryAx"], R + "axiom_policy": "FAILED"}),
     ob("EN-COMPARE", "003", "claim", "Do two independent engines replay the export alike?",
        {"action": "compare", "export": "SOLUTION", "targets": [T], "engines": ["oxilean", "nanoda"]}, "COMPARED", False,
        fields={f"outcome__oxilean__{T}": "PASS", f"outcome__nanoda__{T}": "PASS", f"closure__oxilean__{T}": "PASS",
                f"closure__nanoda__{T}": "PASS", f"export_replay_class__{T}": "agree_pass"})])

# ---- comparison: the RLT-RV-004 subject, with the reach of its correction measured -----------------
exp = json.loads(examples.material("comparison", "inputs/rv004/experiment.json"))
files = [("BUNDLE", "subject.bundle"), ("HARNESS", "run_case.py"), ("CLAIM-THIRTY", "claims/thirty.json"), ("CLAIM-UPPER", "claims/upper-bound.json"),
         ("CLAIM-RESIDUE", "claims/residue59.json")]
reg("comparison", "The wheel30 correction", "Does the candidate commit correct the registered defect, and how far does the correction reach?",
    [art("comparison", "EXPERIMENT", "experiment", "inputs/rv004/experiment.json")] + [art("comparison", i, "experiment-input", f"inputs/rv004/{p}") for i, p in files],
    [ob("OB-WHEEL30", "004", "claim", "Is the defect reproduced and corrected on the registered cases, with every control unchanged in outcome?",
        {"experiment": "EXPERIMENT", "files": [i for i, _ in files]}, "SUPPORTED",
        assessment_sha256="7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63", cases_regressed=[],
        cases_corrected=[c["id"] for c in exp["cases"] if c["kind"] == "counterexample"],
        unchanged_controls=[c["id"] for c in exp["cases"] if c["kind"] in ("regression", "execution-control")],
        controls_with_changed_observation=["NC-WRONG-ORACLE"], source_files_changed=["wheel30.py"],
        fields={"correction__REQ-SPOKES": "DEMONSTRATED_ON_REGISTERED_CASES", "control__negative": "DISCRIMINATING"})],
    limitations=["The subject is the trusted synthetic fixture of RLT-RV-004."])

# ---- evidence: an inventory with a missing artifact and a forged result ---------------------------
doc = {k: v for k, v in audit.document.items()}
assert audit_digest(doc) == doc["result_sha256"]
data = b"spoke,counted\n1,1\n30,1\n"
put("evidence", "inputs/record/audit.json", dump(doc))
put("evidence", "inputs/record/audit-forged.json", dump({**doc, "status": "NOT_VERIFIED"}))
put("evidence", "inputs/record/observations.csv", data)
put("evidence", "inputs/record/SHA256SUMS", f"{sha(dump(doc))}  audit.json\n{sha(data)}  observations.csv\n".encode())
lost = b"raw instrument log, deliberately not supplied\n"
reg("evidence", "A small evidence record", "Is the record complete and unaltered, and what stays open when it is?",
    [art("evidence", "AUDIT", "saved-result", "inputs/record/audit.json"), art("evidence", "AUDIT-FORGED", "saved-result", "inputs/record/audit-forged.json"),
     art("evidence", "OBSERVATIONS", "physical-record", "inputs/record/observations.csv"), art("evidence", "SUMS", "checksum-list", "inputs/record/SHA256SUMS"),
     art("evidence", "RAW-LOG", "physical-record", "inputs/record/raw.log", False, lost, locator="held by the operator; not available (synthetic)")],
    [ob("EV-INVENTORY", "005", "claim", "Are the listed artifacts present with their registered bytes, and is the saved audit internally consistent?",
        {"artifacts": ["AUDIT", "OBSERVATIONS"], "checksums": "SUMS", "saved_results": [{"artifact": "AUDIT", "kind": "audit"}]}, "INVENTORY_COMPLETE",
        fields={"saved_result__AUDIT": "CONSISTENT"}),
     ob("EV-MISSING", "005", "control", "Is the unavailable raw log reported as missing?", {"artifacts": ["RAW-LOG"]}, "INVENTORY_INCOMPLETE",
        fields={"artifact__RAW-LOG": "MISSING"}),
     ob("EV-FORGED", "005", "control", "Is a saved audit with an edited status noticed?",
        {"artifacts": ["AUDIT-FORGED"], "saved_results": [{"artifact": "AUDIT-FORGED", "kind": "audit"}]}, "INVENTORY_ALTERED",
        fields={"artifact__AUDIT-FORGED": "MATCH", "saved_result__AUDIT-FORGED": "INCONSISTENT"})],
    physical_records=[{"id": "PH-COUNT", "statement": "Thirty spokes were counted once each (synthetic).", "artifact": "OBSERVATIONS"}])
print("wrote", DEST)
