"""S02, S03, S05, S06 and S07 through the API, held to what the SDK itself returns for the same request."""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path

from common import PY, RV004, StudioCase, absent, sandbox_missing

G = {"written": "30 = 2 × 3 × 5", "convention": "NAT-DEC", "axiom_set": "PEANO-ARITH"}


def sdk(code: str, *args, stdin: str = "", env=None) -> dict:
    """Run the SDK directly, without Studio."""
    cp = subprocess.run([PY, "-c", "import json, sys\n" + code, *map(str, args)], input=stdin, capture_output=True, text=True, env=env, timeout=300)
    assert cp.returncode == 0, cp.stderr
    return json.loads(cp.stdout)


class Proofs(StudioCase):  # S02
    def setUp(self):
        self.need_kernel()
        self.certs = self.get("/api/options")["certificates"]

    def proof(self, p):
        r = self.get("/api/proofs/" + self.done("proof", p)["record"])
        direct = sdk("from rlt_sdk import RLT\nprint(json.dumps(RLT().audit(json.load(sys.stdin)).to_dict()))", stdin=json.dumps(r["request"]), env=self.env)
        self.assertEqual(r["result"], direct)  # the SDK's document, unchanged
        return r

    def test_positive_then_explicit_replay(self):
        r = self.proof(G)
        self.assertEqual((r["result"]["status"], r["result"]["discovery"], r["result"]["digest_verified"]), ("VERIFIED", "PROVED", True))
        self.assertEqual(r["registers"]["relationship"]["goal"], "30 = (2 × 3) × 5")
        self.assertEqual(r["registers"]["expression"], "30 = 2 × 3 × 5")
        self.assertEqual(r["registers"]["physical"], {"status": "NOT_ASSESSED", "claims": []})
        cert = next(f for f in r["files"] if f["path"] == "certificate.rlt")
        self.assertEqual(cert["sha256"], r["result"]["audit"]["kernel"]["certificate"]["sha256"])
        again = self.proof({**G, "certificate": {"record": r["id"]}})
        k = again["result"]["audit"]["kernel"]["certificate"]
        self.assertEqual((again["result"]["status"], again["result"]["discovery"], k["sha256"]), ("VERIFIED", "NOT_REQUESTED", cert["sha256"]))
        raw = self.ask("GET", f"/api/download/record/{r['id']}?path=certificate.rlt").body
        self.assertEqual(hashlib.sha256(raw).hexdigest(), cert["sha256"])

    def test_altered_certificate(self):
        r = self.proof({**G, "certificate": {"text": self.certs["thirty-altered"]}})
        self.assertEqual((r["result"]["status"], r["result"]["audit"]["kernel"]["status"]), ("NOT_VERIFIED", "REJECT"))
        self.assertEqual(r["registers"]["relationship"], {"status": "NOT_ESTABLISHED", "goal": None, "kernel_accepted_other_goal": None, "scope": None})

    def test_wrong_goal(self):
        r = self.proof({**G, "written": "30 = 3 × 2 × 5", "certificate": {"text": self.certs["thirty"]}})
        self.assertEqual(r["result"]["status"], "STATEMENT_MISMATCH")
        rel = r["registers"]["relationship"]
        self.assertEqual((rel["goal"], rel["kernel_accepted_other_goal"]), (None, "30 = (2 × 3) × 5"))

    def test_search_exhaustion_is_the_same_for_a_false_and_an_unprovable_statement(self):
        a = self.proof({**G, "written": "30 = 2 × 3 × 7", "bounds": {"depth": 4}})
        b = self.proof({"written": "∀x. ∀y. x + y = y + x", "convention": "NAT-LOGIC", "axiom_set": "ROBINSON-Q"})
        for r in (a, b):
            self.assertEqual((r["result"]["status"], r["result"]["discovery"], r["registers"]["relationship"]["goal"]), ("NOT_VERIFIED", "NOT_FOUND_WITHIN_BOUNDS", None))
            self.assertEqual([o["kind"] for o in r["result"]["obligations"]], ["discovery"])
            self.assertEqual(r["files"][0]["path"], "claim.json")

    def test_assumptions_and_physical_statements_stay_open(self):
        r = self.proof({"written": "∀x. 1 + x = x + 1", "convention": "NAT-LOGIC", "axiom_set": "ROBINSON-Q", "assumptions": [{"name": "comm", "written": "∀x. ∀y. x + y = y + x"}], "physical": ["Thirty spokes were counted."]})
        self.assertEqual(r["registers"]["relationship"]["status"], "ESTABLISHED_UNDER_ASSUMPTIONS")
        self.assertIn("assumptions", [o["kind"] for o in r["result"]["obligations"]])
        self.assertEqual(r["registers"]["physical"], {"status": "UNESTABLISHED", "claims": ["Thirty spokes were counted."]})

    def test_claims_the_sdk_or_kernel_refuses(self):
        for p, code in (({**G, "axiom_set": "NONE"}, "INVALID_CLAIM"), ({**G, "bounds": {"depth": 99}}, "INVALID_CLAIM"), ({**G, "bounds": {"depth": True}}, "INVALID_REQUEST"), ({**G, "written": " "}, "MISSING_FIELD"),
                        ({**G, "certificate": {"text": ""}}, "INVALID_TEXT"), ({**G, "status": "VERIFIED"}, "UNKNOWN_FIELD"), ({**G, "timeout": 10 ** 9}, "INVALID_REQUEST"), ({**G, "certificate": {"record": "proof-9999"}}, "NOT_FOUND")):
            self.refused(code, "/api/plan/proof", p)
        claim = self.post("/api/plan/proof", G)["plan"]["concerns"]["request"]
        claim["axiom_set"]["sha256"] = "0" * 64
        r = self.proof({"claim": claim})
        self.assertNotEqual(r["result"]["status"], "VERIFIED")
        self.assertIsNone(r["registers"]["relationship"]["goal"])

    def test_an_altered_record_is_not_shown_as_a_result(self):
        r = self.proof({**G, "written": "30 = 5 × 6"})
        f = self.root / "records" / r["id"] / "record.json"
        f.write_text(f.read_text().replace('"30 = 5 × 6"', '"30 = 5 × 7"'))
        self.assertEqual(self.ask("GET", f"/api/proofs/{r['id']}").code, "RECORD_ALTERED")
        shutil.rmtree(f.parent)

    def test_saved_results_by_digest_only(self):
        r = self.proof(G)
        doc = r["result"]["audit"]
        ok = self.post("/api/saved-result", {"text": json.dumps(doc)})
        self.assertEqual((ok["kind"], ok["digest"], ok["proof_replay"]), ("audit", "CONSISTENT", "NOT_RUN"))
        self.assertNotIn("registers", ok)
        doc["status"] = "NOT_VERIFIED"
        self.assertEqual(self.post("/api/saved-result", {"text": json.dumps(doc)})["digest"], "INCONSISTENT")
        self.refused("UNKNOWN_FORMAT", "/api/saved-result", {"text": "{}"})
        n = len(self.get("/api/proofs")["records"])
        self.post("/api/saved-result", {"text": json.dumps(r["result"])})
        self.assertEqual(len(self.get("/api/proofs")["records"]), n)


class Consent(StudioCase):  # S05
    def setUp(self):
        self.need_kernel()

    def execute(self, params, code, action="proof", **consent):
        p = self.post(f"/api/plan/{action}", params)
        c = {"plan_sha256": p["plan_sha256"], "run_checkers": True, "as_reviewer": False, "trusted_subjects": [], **consent}
        c = {k: v for k, v in c.items() if v is not ...}
        self.refused(code, f"/api/execute/{action}", {"params": params, "consent": c})

    def test_execution_needs_consent_for_the_plan_that_was_shown(self):
        jobs = len(self.get("/api/jobs")["jobs"])
        for bad in (False, None, "true", 1, ...):
            self.execute(G, "NOT_AUTHORIZED", run_checkers=bad)
        for bad in (..., "0" * 64, None):
            self.execute(G, "PLAN_CHANGED", plan_sha256=bad)
        self.execute(G, "NOT_AUTHORIZED", as_reviewer=True)
        self.execute(G, "INVALID_CONSENT", trusted_subjects=["0" * 64])
        self.execute(G, "INVALID_CONSENT", trusted_subjects="x")
        self.execute(G, "UNKNOWN_FIELD", everything=True)
        self.refused("NOT_AUTHORIZED", "/api/execute/proof", {"params": G})
        other = self.post("/api/plan/proof", {**G, "written": "30 = 5 × 6"})
        self.refused("PLAN_CHANGED", "/api/execute/proof", {"params": G, "consent": {"plan_sha256": other["plan_sha256"], "run_checkers": True}})
        self.assertEqual(len(self.get("/api/jobs")["jobs"]), jobs)

    def test_consent_is_used_once(self):
        p = self.post("/api/plan/proof", G)
        body = {"params": G, "consent": {"plan_sha256": p["plan_sha256"], "run_checkers": True}}
        self.assertEqual(self.wait(self.post("/api/execute/proof", body))["status"], "DONE")
        self.refused("PLAN_USED", "/api/execute/proof", body)

    def test_consent_for_a_workspace_lapses_when_the_workspace_moves_on(self):
        self.make("evidence", "moves", upto="acquire")
        q = {"workspace": "moves"}
        p = self.post("/api/plan/workspace", q)
        self.done("workspace", {**q, "only": ["EV-MISSING"]})
        self.refused("PLAN_CHANGED", "/api/execute/workspace", {"params": q, "consent": {"plan_sha256": p["plan_sha256"], "run_checkers": True}})

    def test_steps_that_read_or_record_execute_nothing(self):
        w = self.make("arithmetic", "quiet", upto="acquire")
        self.post("/api/plan/workspace", {"workspace": "quiet"})
        self.post("/api/workspace/quiet/verify")
        self.assertEqual((w["runs"], list((self.root / "workspaces/quiet").glob("evidence*"))), ([], []))
        self.assertFalse([j for j in self.get("/api/jobs")["jobs"] if j["subject"] == {"workspace": "quiet"}])

    def test_cancel_ends_every_process(self):
        self.make("arithmetic", "cancelled", upto="acquire")
        p = self.post("/api/plan/workspace", {"workspace": "cancelled"})
        j = self.post("/api/execute/workspace", {"params": {"workspace": "cancelled"}, "consent": {"plan_sha256": p["plan_sha256"], "run_checkers": True}})
        self.post(f"/api/jobs/{j['id']}/cancel")
        j = self.wait(j)
        self.assertIn(j["status"], ("CANCELLED", "DONE"))
        left = []
        for d in Path("/proc").iterdir():
            try:
                words = (d / "cmdline").read_bytes() if d.name.isdigit() else b""
            except OSError:
                continue
            if b"rlt_studio.worker" in words or b"/rlt\0--root" in words:
                left.append(words)
        self.assertEqual(left, [])
        self.done("workspace", {"workspace": "cancelled"})
        self.post("/api/workspace/cancelled/reconcile")
        self.assertEqual(self.get("/api/workspace/cancelled")["reconciliation"]["overall"]["status"], "OBLIGATIONS_SATISFIED")


class Lifecycle(StudioCase):  # S03, S06
    def setUp(self):
        self.need_kernel()

    def replay(self, w, name, **kw):
        p = w["packages"][0]
        insp = self.wait(self.post("/api/packages/inspect", {"package": p["id"], "expect_manifest": p["freeze_manifest_sha256"]}))
        self.assertEqual(insp["status"], "DONE", insp["error"])
        trust = kw.pop("trust", ())
        return self.done("package", {"package": p["id"], "name": name, "operator": "reviewer", "expect_manifest": p["freeze_manifest_sha256"], **kw}, reviewer=True, trust=trust)

    def test_arithmetic_study_and_independent_replay(self):
        w = self.make("arithmetic")
        r = self.rows(w)
        self.assertEqual(w["reconciliation"]["overall"]["status"], "OBLIGATIONS_SATISFIED")
        self.assertEqual({i: (x["registered"]["native"], x["native"], x["dimensions"]["proof_replay"], x["dimensions"]["statement"]) for i, x in r.items() if x["role"] == "control"},
                         {"CT-ALTERED": ("NOT_VERIFIED", "NOT_VERIFIED", "REJECTED", "NOT_ASSESSED"), "CT-WRONG-GOAL": ("STATEMENT_MISMATCH", "STATEMENT_MISMATCH", "ACCEPTED", "MISMATCH"), "CT-EXHAUSTED": ("NOT_VERIFIED", "NOT_VERIFIED", "NOT_RUN", "NOT_ASSESSED")})
        ev = w["reconciliation"]["evidence"]
        self.assertEqual(([m["obligation"] for m in ev["mathematical"]], [p["status"] for p in ev["physical"]]), (["OB-PROVE", "OB-REPLAY", "OB-REPLAY-SUPPLIED", "OB-CONDITIONAL"], ["RECORDED_NOT_ESTABLISHED"]))
        # the SDK's own command line agrees about the workspace Studio made
        cp = subprocess.run([PY, "-m", "rlt_sdk", "workspace", "verify", str(self.root / "workspaces/arithmetic"), "--expect-manifest", w["freeze"]["manifest_sha256"]], capture_output=True, text=True, env=self.env)
        self.assertEqual(cp.returncode, 0, cp.stderr)
        before = {p: p.read_bytes() for p in (self.root / "workspaces/arithmetic").rglob("*") if p.is_file()}
        self.assertEqual(self.replay(w, "arithmetic-review")["status"], "REPRODUCED")
        self.assertEqual(before, {p: p.read_bytes() for p in (self.root / "workspaces/arithmetic").rglob("*") if p.is_file()})
        d, rw = self.get("/api/replay/arithmetic-review/comparison"), self.get("/api/replay/arithmetic-review")
        self.assertEqual({x["status"] for x in d["rows"]}, {"REPRODUCED"})
        self.assertEqual((rw["status"]["role"], {e["role"] for e in rw["events"]}, w["status"]["role"]), ("reviewer", {"reviewer"}, "developer"))
        self.assertNotEqual(rw["freeze"]["manifest_sha256"], w["freeze"]["manifest_sha256"])
        for s in ("reconcile", "freeze"):
            self.assertIn(self.ask("POST", f"/api/workspace/arithmetic/{s}", {}).code, ("FROZEN", "INVALID_TRANSITION"))
        self.refused("INVALID_TRANSITION", "/api/plan/workspace", {"workspace": "arithmetic"})

    def test_evidence_study_with_a_missing_artifact(self):
        w = self.make("evidence")
        self.assertEqual((w["artifacts"]["RAW-LOG"]["status"], w["freeze"]["missing_artifacts"]), ("MISSING", ["RAW-LOG"]))
        self.assertEqual({i: x["native"] for i, x in self.rows(w).items()}, {"EV-INVENTORY": "INVENTORY_COMPLETE", "EV-MISSING": "INVENTORY_INCOMPLETE", "EV-FORGED": "INVENTORY_ALTERED"})
        self.assertEqual(self.rows(w)["EV-INVENTORY"]["dimensions"]["proof_replay"], "NOT_RUN")
        self.assertEqual(self.replay(w, "evidence-review")["status"], "REPRODUCED")

    def test_unselected_checkers_give_explicit_noncomparable_obligations(self):
        w = self.make("lean")
        r = self.rows(w)
        six = ["OX-PASS", "OX-WRONG", "OX-REDEFINED", "OX-INVALID", "OX-SORRY", "EN-COMPARE"]
        self.assertEqual(w["reconciliation"]["overall"]["optional_not_satisfied"], six)
        self.assertEqual({r[i]["execution"]["status"] for i in six}, {"UNAVAILABLE"})
        self.replay(w, "lean-review")
        d = self.get("/api/replay/lean-review/comparison")
        self.assertEqual([x["id"] for x in d["rows"] if x["status"] == "NOT_COMPARABLE"], six)
        self.assertTrue(all(x["reason"] for x in d["rows"] if x["status"] == "NOT_COMPARABLE"))

    def test_comparison_needs_the_subject_named_separately(self):  # S05, S07
        if why := sandbox_missing():
            absent(f"isolation sandbox: {why}")
        self.make("comparison", upto="acquire")
        plan = self.post("/api/plan/workspace", {"workspace": "comparison"})["plan"]
        sha = plan["subjects"][0]["sha256"]
        self.assertEqual(sha, hashlib.sha256((self.root / "workspaces/comparison/inputs/rv004/experiment.json").read_bytes()).hexdigest())
        self.done("workspace", {"workspace": "comparison"})  # consent to checkers alone
        w = self.get("/api/workspace/comparison")
        self.assertEqual(w["runs"][0]["executions"]["OB-WHEEL30"]["execution"]["status"], "NOT_RUN")
        self.assertIn("not authorized", w["runs"][0]["executions"]["OB-WHEEL30"]["execution"]["detail"])
        self.assertEqual(w["runs"][0]["consent"]["trusted_subjects"], [])
        self.done("workspace", {"workspace": "comparison"}, trust=[sha])
        for s in ("reconcile", "freeze", "report", "export"):
            self.post(f"/api/workspace/comparison/{s}")
        w = self.get("/api/workspace/comparison")
        r = self.rows(w)["OB-WHEEL30"]
        self.assertEqual((r["native"], r["stable"]["assessment_sha256"]), ("SUPPORTED", RV004))
        m = r["measurements"]
        self.assertEqual((m["source"]["files_changed"], len(m["cases_corrected"]), m["cases_regressed"], len(m["unchanged_controls"]), m["controls_with_changed_observation"]),
                         ([{"path": "wheel30.py", "lines_added": 1, "lines_removed": 1}], 3, [], 6, ["NC-WRONG-ORACLE"]))
        # the developer's trust does not travel: the reviewer names the subject too, or it does not run
        self.assertEqual(self.replay(w, "untrusting")["status"], "INCOMPLETE")
        self.assertEqual(self.replay(w, "trusting", trust=[sha])["status"], "REPRODUCED")

    def test_replay_needs_the_reviewers_own_consent_and_manifest(self):
        w = self.make("evidence", "ev2")
        p = {"package": w["packages"][0]["id"], "name": "r1", "operator": "r"}
        self.refused("NOT_INSPECTED", "/api/plan/package", p)
        self.wait(self.post("/api/packages/inspect", {"package": p["package"]}))
        self.refused("MANIFEST_MISMATCH", "/api/plan/package", {**p, "expect_manifest": "0" * 64})
        self.refused("MISSING_FIELD", "/api/plan/package", {**p, "operator": None})
        plan = self.post("/api/plan/package", p)
        self.assertIn("No manifest digest", plan["plan"]["notes"][0])
        self.assertIsNone(plan["plan"]["concerns"]["expected_manifest_sha256"])
        self.refused("NOT_AUTHORIZED", "/api/execute/package", {"params": p, "consent": {"plan_sha256": plan["plan_sha256"], "run_checkers": True}})
        j = self.wait(self.post("/api/packages/inspect", {"package": p["package"], "expect_manifest": "0" * 64}))
        self.assertEqual((j["status"], j["error"]["code"]), ("FAILED", "MANIFEST_MISMATCH"))
        self.assertFalse((self.root / "replays/r1").exists())

    def test_a_package_altered_after_inspection_is_refused(self):
        w = self.make("evidence", "ev3")
        data = self.ask("GET", f"/api/download/package/{w['packages'][0]['id']}").body
        out = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(data)) as a, zipfile.ZipFile(out, "w") as b:
            for i in a.infolist():
                d = a.read(i)
                b.writestr(i, d.replace(b"INVENTORY_COMPLETE", b"INVENTORY_ALTERED!") if "reconciliation" in i.filename else d)
        j = self.wait(self.post("/api/packages/inspect", {"upload": self.upload(out.getvalue(), "altered.zip")}))
        self.assertEqual(j["status"], "FAILED")
        self.assertIn(j["error"]["code"], ("FROZEN_FILE_ALTERED", "RESULT_ALTERED"))
        good = self.upload(data, "given.zip")
        self.assertEqual(self.wait(self.post("/api/packages/inspect", {"upload": good}))["status"], "DONE")

    def test_altered_evidence_is_reported_and_no_result_is_shown(self):
        w = self.make("evidence", "ev4")
        f = self.root / "workspaces/ev4/evidence/run-0001/EV-FORGED/native.json"
        os.chmod(f, 0o644)
        f.write_text(f.read_text().replace("INCONSISTENT", "inconsistent"))
        w = self.get("/api/workspace/ev4")
        self.assertIn(w["problem"]["code"], ("EVIDENCE_ALTERED", "FROZEN_FILE_ALTERED"))
        self.assertIsNone(w["reconciliation"])
        g = self.make("evidence", "ev5") and self.root / "workspaces/ev5/specification/registration.json"
        self.assertEqual(self.get("/api/workspace/ev5")["problem"], None)
        (g.parent / "added.txt").write_text("x")  # consistent evidence, an unexpected file after the freeze
        w = self.get("/api/workspace/ev5")
        self.assertEqual((w["problem"]["code"], w["reconciliation"]), ("UNEXPECTED_FILE", None))
        self.assertGreaterEqual(self.ask("POST", "/api/workspace/ev4/verify", {}).status, 400)

    def test_contradicted_expectation_then_amendment_and_impact(self):
        reg = json.loads(self.make("arithmetic", "first", upto="reconcile") and (self.root / "sources/first/registration.json").read_text())
        reg["id"] = "WS-CONTRADICTED"
        next(o for o in reg["obligations"] if o["id"] == "OB-PROVE")["expect"]["fields"]["checked_goal"] = "30 = 2 × (3 × 5)"
        mats = io.BytesIO()
        with zipfile.ZipFile(mats, "w") as z:
            for f in sorted((self.root / "sources/first/materials").rglob("*")):
                if f.is_file():
                    z.write(f, f.relative_to(self.root / "sources/first/materials"))
        up = self.upload(mats.getvalue(), "materials.zip")
        self.post("/api/workspaces", {"name": "second", "registration": json.dumps(reg)})
        self.post("/api/workspace/second/acquire", {"source": up})
        self.done("workspace", {"workspace": "second"})
        self.post("/api/workspace/second/reconcile")
        w = self.get("/api/workspace/second")
        self.assertEqual(w["reconciliation"]["overall"]["contradicted"], ["OB-PROVE"])
        row = self.rows(w)["OB-PROVE"]
        self.assertEqual((row["registered"]["fields"]["checked_goal"], row["stable"]["checked_goal"]), ("30 = 2 × (3 × 5)", "30 = (2 × 3) × 5"))
        a = json.loads(self.get("/api/workspace/second/amendment")["registration"])
        self.refused("PARENT_REQUIRED", "/api/workspaces", {"name": "third", "registration": json.dumps(a)})
        next(o for o in a["obligations"] if o["id"] == "OB-PROVE")["expect"]["fields"]["checked_goal"] = "30 = (2 × 3) × 5"
        self.post("/api/workspaces", {"name": "third", "registration": json.dumps(a), "parent": "second"})
        self.post("/api/workspace/third/acquire", {"source": up})
        self.done("workspace", {"workspace": "third"})
        self.post("/api/workspace/third/reconcile")
        d = self.post("/api/impact", {"before": "second", "after": "third"})
        self.assertEqual((d["declared_amendment"], d["obligations"]["changed"], d["outcomes"]["changed"], d["unchanged_controls"]), (True, ["OB-PROVE"], [], ["CT-ALTERED", "CT-EXHAUSTED", "CT-WRONG-GOAL"]))

    def test_refused_registration_leaves_nothing_behind(self):
        for body, code in (({"registration": "{}"}, "SCHEMA"), ({"registration": "{"}, "MALFORMED_JSON"), ({"example": "none"}, "UNKNOWN_EXAMPLE"), ({}, "INVALID_REQUEST")):
            self.refused(code, "/api/workspaces", {"name": "refused", **body})
        self.assertFalse((self.root / "workspaces/refused").exists() or (self.root / "sources/refused").exists())


class Readings(StudioCase):  # S06
    def setUp(self):
        self.need_kernel()

    def test_a_reading_never_has_a_proof_status(self):
        ok = self.done("proof", G)["record"]
        no = self.done("proof", {**G, "written": "30 = 2 × 3 × 7", "bounds": {"depth": 4}})["record"]
        base = {"title": "t", "observation": "o", "written": G["written"], "convention": "NAT-DEC"}
        for extra, state, goal in (({}, "NONE", None), ({"link": {"record": ok}}, "LINKED_ESTABLISHED", "30 = (2 × 3) × 5"), ({"link": {"record": no}}, "LINKED_NOT_ESTABLISHED", None),
                                   ({"link": {"record": ok}, "written": "29 = 2 × 3 × 5"}, "LINKED_OTHER_EXPRESSION", ...), ({"link": {"record": ok}, "convention": "NAT-LOGIC"}, "LINKED_OTHER_EXPRESSION", ...)):
            r = self.post("/api/readings", {**base, **extra})
            self.assertEqual((r["proof_status"], r["relationship"]["state"]), ("NONE", state))
            if goal is not ...:
                self.assertEqual(r["relationship"].get("goal"), goal)
        for f in ("proof_status", "status", "relationship", "verified"):
            self.refused("UNKNOWN_FIELD", "/api/readings", {**base, f: "VERIFIED"})
        self.refused("UNKNOWN_FIELD", "/api/readings", {**base, "link": {"record": ok, "status": "VERIFIED"}})

    def test_labels_physical_records_and_amendments(self):
        base = {"title": "Spokes", "observation": "counted", "label": "Π"}
        r = self.post("/api/readings", {**base, "physical": {"statement": "Thirty spokes.", "observed_by": "D."}})
        self.assertEqual((r["label"], r["physical"]["statement"], r["relationship"]["state"]), ("Π", "Thirty spokes.", "NONE"))
        a = self.post("/api/readings", {**base, "amends": r["id"], "observation": "counted twice"})
        all_ = {x["id"]: x for x in self.get("/api/readings")["readings"]}
        self.assertEqual((a["amends"], all_[r["id"]]["observation"]), (r["id"], "counted"))
        self.refused("INVALID_REQUEST", "/api/readings", {**base, "label": "Σ"})

    def test_a_link_to_an_obligation_follows_the_evidence(self):
        self.make("arithmetic", "linked", upto="acquire")
        q = {"title": "t", "observation": "o", "written": G["written"], "convention": "NAT-DEC", "link": {"workspace": "linked", "obligation": "OB-PROVE"}}
        rid = self.post("/api/readings", q)["id"]
        state = lambda: next(r for r in self.get("/api/readings")["readings"] if r["id"] == rid)["relationship"]["state"]
        self.assertEqual(state(), "LINK_UNAVAILABLE")
        self.done("workspace", {"workspace": "linked"})
        self.post("/api/workspace/linked/reconcile")
        self.assertEqual(state(), "LINKED_ESTABLISHED")
        control = self.post("/api/readings", {**q, "link": {"workspace": "linked", "obligation": "CT-ALTERED"}})
        self.assertEqual(control["relationship"]["state"], "LINKED_NOT_ESTABLISHED")


if __name__ == "__main__":
    unittest.main()
