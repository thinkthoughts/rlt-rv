#!/usr/bin/env python3
"""Builds controls/dispute: a real kernel result with synthetic reviewers, taken through the whole procedure.

    RLT_SDK_RLT_ROOT=<kernel at 06763c7> python -I make_dispute.py      with the accepted SDK 0.1.0.dev5
"""
import hashlib, json, shutil, tempfile
from pathlib import Path
from rlt_sdk.workspace import Workspace, examples, export
H = Path(__file__).resolve().parent; D = H / "dispute"; shutil.rmtree(D, ignore_errors=True); (D / "reviews").mkdir(parents=True)
sha = lambda b: hashlib.sha256(b).hexdigest(); dump = lambda d: (json.dumps(d, indent=1, ensure_ascii=False) + "\n").encode()
def put(p, d): b = dump(d); (D / p).write_bytes(b); return {"path": p, "sha256": sha(b)}
claim = json.loads((H / "thirty-one/claim.json").read_text())
claim.update(id="CT-DISPUTE", nature="synthetic-control", text="Thirty is the product of 2, 3 and 5, and these are exactly its prime factors.")
claim["source"].update(citation="Semantics amendment 002, worked example", locator="docs/rlt-studio-003/draft-3/controls/make_dispute.py")
claim["parts"] = [{"id": "P1", "text": "30 is the product of 2, 3 and 5", "kind": "mathematical", "bound": "exact"}, {"id": "P2", "text": "2, 3 and 5 are prime, and no other prime divides 30", "kind": "mathematical", "bound": "none"}]
claim["statements"][0]["parts"] = ["P1", "P2"]; c = put("claim.json", claim); cb = (D / "claim.json").read_bytes(); s = claim["statements"][0]
t = Path(tempfile.mkdtemp()); w = t / "s"; shutil.copytree(Path(examples.__file__).with_suffix("") / "arithmetic", w); reg = json.loads((w / "registration.json").read_text()); reg.update(id="CT-DISPUTE", title="Worked example of a disputed correspondence")
reg["artifacts"].append({"id": "CLAIM", "role": "other", "path": "inputs/claim.json", "sha256": sha(cb), "bytes": len(cb), "required": True})
reg["obligations"].append({"id": "CLAIM-BYTES", "workflow": "RLT-OP-005", "role": "claim", "required": True, "question": "Is the claim record present as registered?", "spec": {"artifacts": ["CLAIM"]}, "expect": {"native": "INVENTORY_COMPLETE"}})
(w / "materials/inputs/claim.json").write_bytes(cb); (w / "registration.json").write_text(json.dumps(reg, indent=1)); x = Workspace.register(w / "registration.json", t / "w"); x.acquire(w / "materials"); x.execute(allow_exec=True); x.reconcile(); m = x.freeze(); x.report(); export(x, D / "package.zip")
S = {"conclusion": "SAME", "assumptions": "SAME", "scope": "SAME"}; NS = {"state": "NOT_SHOWN", "basis": "Nothing is claimed."}
def review(i, who, role, ind, p2, result, rationale, disc=()):
    return put(f"reviews/{i}.json", {"format": "rlt-studio/correspondence/3-draft", "id": i, "claim_sha256": c["sha256"], "source_version": claim["source"]["version"], "statement": "S1", "statement_text_sha256": sha(s["text"].encode()), "statement_version": s["version"], "date": "2026-12-01", "supersedes": None,
        "reviewer": {"id": who, "name": f"Synthetic {role.replace('-', ' ')}", "kind": "person", "role": role}, "independence": {"independent": ind, "basis": "Invented for this control.", "recorded_by": "RLT Studio roadmap"}, "scope": {"parts": ["P1", "P2"], "left_out": None},
        "items": [{"part": "P1", "relation": "SAME", "note": "The same product.", "comparison": S, "entailment": NS}, p2], "context": [], "result": result, "rationale": rationale, "evidence_refs": [], "discrepancies": list(disc)})
a = review("RV-READER", "reader-1", "independent-reader", True, {"part": "P2", "relation": "SAME", "note": "Read as a prime factorization.", "comparison": S, "entailment": NS}, "FAITHFUL", "The formula looks like the prime factorization of 30.")
b = review("RV-AUTHOR", "claim-author-1", "claim-author", False, {"part": "P2", "relation": "UNMAPPED", "note": "The formula is a product and says nothing about primes.", "comparison": None, "entailment": NS}, "FAITHFUL_IN_PART", "Only the product is stated.",
    [{"ref": "P2", "claim_says": "2, 3 and 5 are prime, and no other prime divides 30.", "statement_says": "30 equals 2 × 3 × 5.", "why_material": "A reader would believe that primality and completeness were checked."},
     {"ref": "P2", "claim_says": "The factors are named as a set.", "statement_says": "The factors are multiplied in the order 2, 3, 5.", "why_material": "A reader might think that the order matters."}])
dispute = {"id": "D1", "statement": "S1", "objection_sha256": b["sha256"], "opened": "2026-12-02",
  "answers": [{"discrepancy": 1, "by": "reader-1", "date": "2026-12-03", "answer": "NOT_ACCEPTED", "reason": "Everybody knows that 2, 3 and 5 are prime.", "evidence_refs": []}, {"discrepancy": 2, "by": "reader-1", "date": "2026-12-03", "answer": "NOT_ACCEPTED", "reason": "Order leaves a product unchanged.", "evidence_refs": []}],
  "replies": [{"invited": "2026-12-03", "date": "2026-12-05", "state": "MAINTAINED", "text": "That the primes are well known is no part of the statement."}],
  "adjudications": [{"adjudicator": {"id": "adjudicator-1", "name": "Synthetic adjudicator", "kind": "person"}, "independence": {"independent": True, "basis": "Invented for this control. Wrote no claim, statement or review here.", "recorded_by": "RLT Studio roadmap"}, "date": "2026-12-08", "reviews_sha256": [a["sha256"], b["sha256"]],
    "findings": [{"discrepancy": 1, "finding": "UPHELD", "reason": "The statement contains no word about primes."}, {"discrepancy": 2, "finding": "NOT_UPHELD", "reason": "The claim and the statement give the same product in any order."}], "result": "FAITHFUL_IN_PART", "rationale": "The product is covered. Primality and completeness are left to the reader."}]}
rec = {"format": "rlt-studio/research-record/3-draft", "id": "CT-DISPUTE", "title": "Worked example: a dispute, from objection to decision", "standing": {"word": "NO_DECISION", "note": "Synthetic control. The kernel result is real; every reviewer, date and opinion is invented."}, "claim": c,
  "evidence": put("evidence.json", {"format": "rlt-studio/evidence/2-draft", "claim_sha256": c["sha256"], "items": []}), "requirements": put("requirements.json", {"format": "rlt-studio/requirements/2-draft", "claim_sha256": c["sha256"], "items": [{"id": "R1", "text": "State and prove that 2, 3 and 5 are prime and that no other prime divides 30.", "state": "OPEN", "basis": None, "waits_for": None, "blocks": []}]}),
  "reviews": [a, b], "package": {"path": "package.zip", "sha256": sha((D / "package.zip").read_bytes()), "freeze_manifest_sha256": m, "claim_path": "workspace/inputs/claim.json"}, "replays": [], "acceptance": [], "previous_record_sha256": None, "open_disputes_before": [], "disputes": [dispute]}
put("record.json", rec); print("dispute", c["sha256"][:12])
