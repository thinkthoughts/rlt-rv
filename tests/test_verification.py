"""Workflow tests of verification semantics: kinds, binding, staleness, unsuccessful checks, gates."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from rlt_rv.engines import Result, register
from rlt_rv.ingest import import_submission
from rlt_rv.reconcile import reconcile
from rlt_rv.requirements import load_checks_source, load_requirements_source
from rlt_rv.semantics import DECISION_TABLE, EFFECTIVE_TABLE
from rlt_rv.util import dump_json
from rlt_rv.workspace import Workspace
from tests.helpers import write_generic_submission

PY_OK = ["{python}", "-c", "print('RESULT PASS')"]
PY_FAIL = ["{python}", "-c", "raise SystemExit(1)"]


class Boom:
    name = "boom"
    requires_exec = False
    version = "1"
    kinds = ("semantic",)

    def check_spec(self, spec):
        return []

    def run(self, spec, ctx):
        raise RuntimeError("engine crashed")


class Weird:
    name = "weird"
    requires_exec = False
    kinds = ("semantic",)

    def check_spec(self, spec):
        return []

    def run(self, spec, ctx):
        return Result("MAYBE", "not a status")


register(Boom())
register(Weird())


class Base(unittest.TestCase):
    reqs = [
        {"id": "R-1", "title": "semantic requirement", "mandatory": True},
        {"id": "R-2", "title": "integrity requirement", "mandatory": True, "verification": "integrity", "artifacts": ["data.txt"]},
    ]

    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.tmp = Path(self.td.name)
        self.ws = Workspace.init(self.tmp / "ws", "t")
        self.set_requirements(self.reqs)
        self.data = self.tmp / "ws" / "data.txt"
        self.data.write_text("artifact")
        self.digest = hashlib.sha256(b"artifact").hexdigest()

    def tearDown(self):
        self.td.cleanup()

    def set_requirements(self, reqs):
        p = self.tmp / "reqs.json"
        p.write_text(json.dumps({"requirements": reqs}))
        dump_json({"schema": "rlt-rv/requirements/v1", "requirements": load_requirements_source(p, None, "reqs.json")}, self.ws.requirements_file)

    def set_checks(self, checks, assets=None):
        d = self.tmp / "checks"
        d.mkdir(exist_ok=True)
        for name, text in (assets or {}).items():
            (d / name).write_text(text)
        (d / "checks.json").write_text(json.dumps({"schema": "rlt-rv/checks/v1", "checks": checks, "assets": sorted(assets or {})}))
        import shutil

        if self.ws.assets_dir.exists():
            shutil.rmtree(self.ws.assets_dir)
        dump_json(load_checks_source(d / "checks.json", self.ws.assets_dir, "checks.json"), self.ws.checks_file)

    def submit(self, reviewer, claims):
        ev = {"e.txt": f"evidence {reviewer}"}
        src = write_generic_submission(self.tmp / f"sub-{reviewer}", claims, ev)
        import_submission(self.ws, src, reviewer, "generic")

    def verdicts(self, doc):
        return {r["id"]: r["consolidated"] for r in doc["requirements"]}

    def run_ok(self, **kw):
        return reconcile(self.ws, allow_exec=kw.pop("allow_exec", True), **kw)


def claim(rid, status="PASS"):
    return {"requirement": rid, "status": status, "evidence": ["evidence/e.txt"]}


class KindsAndGates(Base):
    def full_checks(self):
        return {
            "R-1": [{"engine": "command", "argv": PY_OK, "expect_stdout": "RESULT PASS", "inputs": ["data.txt"]}],
            "R-2": [{"engine": "sha256", "file": "data.txt", "expect": self.digest}],
        }

    def test_positive_path_reaches_verified(self):
        self.set_checks(self.full_checks())
        self.submit("a", [claim("R-1"), claim("R-2")])
        doc = self.run_ok()
        self.assertEqual(self.verdicts(doc), {"R-1": "VERIFIED_PASS", "R-2": "VERIFIED_PASS"})
        self.assertEqual(doc["overall"]["status"], "VERIFIED")

    def test_integrity_check_never_establishes_semantic_requirement(self):
        self.set_checks({"R-1": [{"engine": "sha256", "file": "data.txt", "expect": self.digest}], "R-2": self.full_checks()["R-2"]})
        self.submit("a", [claim("R-1"), claim("R-2")])
        doc = self.run_ok()
        row = doc["requirements"][0]
        self.assertEqual((row["independent"]["integrity"], row["independent"]["semantic"], row["independent"]["status"]), ("PASS", "NOT_CHECKED", "NOT_CHECKED"))
        self.assertEqual(row["consolidated"], "CLAIMED_PASS")
        self.assertEqual(doc["overall"]["status"], "INCOMPLETE")
        self.assertIn("R-1", next(g for g in doc["overall"]["gates"] if g["id"] == "G3")["failing"])

    def test_command_declared_integrity_is_integrity(self):
        checks = self.full_checks()
        checks["R-1"][0]["kind"] = "integrity"
        self.set_checks(checks)
        doc = self.run_ok()
        self.assertEqual(doc["requirements"][0]["independent"]["status"], "NOT_CHECKED")

    def test_integrity_failure_blocks_semantic_pass(self):
        checks = self.full_checks()
        checks["R-1"].append({"engine": "sha256", "file": "data.txt", "expect": "0" * 64})
        self.set_checks(checks)
        doc = self.run_ok()
        row = doc["requirements"][0]
        self.assertEqual((row["independent"]["status"], row["explanation"]["independent"]["rule"]), ("BLOCKED", "S3"))
        self.assertNotEqual(row["consolidated"], "VERIFIED_PASS")

    def test_missing_mandatory_check_prevents_verified(self):
        self.set_checks({"R-1": self.full_checks()["R-1"]})
        doc = self.run_ok()
        self.assertEqual(self.verdicts(doc)["R-1"], "VERIFIED_PASS")
        self.assertEqual(doc["overall"]["status"], "INCOMPLETE")
        g3 = next(g for g in doc["overall"]["gates"] if g["id"] == "G3")
        self.assertEqual(g3["failing"], ["R-2"])

    def test_validation_error_prevents_verified(self):
        self.set_checks(self.full_checks())
        self.submit("a", [claim("R-1"), claim("R-2"), claim("R-9")])  # unregistered requirement
        doc = self.run_ok()
        self.assertEqual(self.verdicts(doc), {"R-1": "VERIFIED_PASS", "R-2": "VERIFIED_PASS"})
        self.assertEqual(doc["overall"]["status"], "INCOMPLETE")
        failing = {g["id"] for g in doc["overall"]["gates"] if not g["holds"]}
        self.assertEqual(failing, {"G5", "G6"})

    def test_workspace_tamper_prevents_verified(self):
        self.set_checks(self.full_checks())
        self.submit("a", [claim("R-1"), claim("R-2")])
        p = self.ws.submission_dir("a") / "files" / "evidence" / "e.txt"
        p.write_text("edited after import")
        doc = self.run_ok()
        self.assertEqual(doc["overall"]["status"], "INCOMPLETE")
        self.assertIn("G6", {g["id"] for g in doc["overall"]["gates"] if not g["holds"]})

    def test_duplicate_claims_never_promote(self):
        self.set_checks({})
        self.submit("a", [claim("R-1", "PASS"), claim("R-1", "FAIL")])
        doc = self.run_ok()
        row = doc["requirements"][0]
        self.assertEqual(row["claims"]["a"]["status"], "INVALID")
        self.assertEqual((row["consolidated"], row["explanation"]["rule"]), ("UNRESOLVED", "D7"))

    def test_explanations_complete(self):
        self.set_checks(self.full_checks())
        self.submit("a", [claim("R-1"), claim("R-2", "FAIL")])
        doc = self.run_ok()
        ids = {r.id for r in DECISION_TABLE} | {r.id for r in EFFECTIVE_TABLE}
        for row in doc["requirements"]:
            ex = row["explanation"]
            self.assertEqual(ex["verdict"], row["consolidated"])
            self.assertIn(ex["rule"], ids)
            self.assertIn(ex["independent"]["rule"], ids)
            self.assertEqual(ex["independent"]["effective"], row["independent"]["status"])
            for run in row["independent"]["runs"]:
                self.assertRegex(run["binding"]["digest"], r"^[0-9a-f]{64}$")
        self.assertEqual(self.verdicts(doc)["R-2"], "CONTRADICTORY")


class UnsuccessfulChecks(Base):
    def one(self, spec, claims=None, **kw):
        self.set_checks({"R-1": [spec]})
        if claims:
            self.submit("a", claims)
        doc = self.run_ok(**kw)
        return doc["requirements"][0], doc

    def test_failing_check_gives_verified_fail_and_overall_fail(self):
        row, doc = self.one({"engine": "command", "argv": PY_FAIL})
        self.assertEqual((row["independent"]["status"], row["consolidated"]), ("FAIL", "VERIFIED_FAIL"))
        self.assertEqual(doc["overall"]["status"], "FAIL")

    def test_failing_check_against_pass_claim_is_contradictory(self):
        row, _ = self.one({"engine": "command", "argv": PY_FAIL}, [claim("R-1")])
        self.assertEqual((row["consolidated"], row["explanation"]["rule"]), ("CONTRADICTORY", "D2"))

    def test_stdout_mismatch_fails(self):
        row, _ = self.one({"engine": "command", "argv": PY_OK, "expect_stdout": "^RESULT FAIL$"})
        self.assertEqual(row["independent"]["status"], "FAIL")

    def test_timeout_blocks(self):
        row, _ = self.one({"engine": "command", "argv": ["{python}", "-c", "import time; time.sleep(5)"], "timeout": 1}, [claim("R-1")])
        self.assertEqual((row["independent"]["status"], row["consolidated"]), ("BLOCKED", "CLAIMED_PASS"))

    def test_exec_not_permitted_blocks(self):
        row, _ = self.one({"engine": "command", "argv": PY_OK}, [claim("R-1")], allow_exec=False)
        self.assertEqual((row["independent"]["status"], row["consolidated"]), ("BLOCKED", "CLAIMED_PASS"))

    def test_engine_exception_blocks(self):
        row, _ = self.one({"engine": "boom"})
        self.assertEqual(row["independent"]["status"], "BLOCKED")
        self.assertIn("engine error", row["independent"]["runs"][0]["detail"])

    def test_engine_bad_status_blocks(self):
        row, _ = self.one({"engine": "weird"})
        self.assertEqual(row["independent"]["status"], "BLOCKED")

    def test_one_failure_among_passes_fails(self):
        self.set_checks({"R-1": [{"engine": "command", "argv": PY_OK}, {"engine": "command", "argv": PY_FAIL}]})
        doc = self.run_ok()
        self.assertEqual(doc["requirements"][0]["independent"]["status"], "FAIL")

    def test_missing_input_file_blocks_sha256(self):
        row, _ = self.one({"engine": "sha256", "file": "absent.txt", "expect": "0" * 64}, allow_exec=False)
        self.assertEqual(row["independent"]["integrity"], "BLOCKED")


class Binding(Base):
    def setUp(self):
        super().setUp()
        self.checks = {
            "R-1": [{"engine": "command", "argv": ["{python}", "-I", "{assets}/chk.py"], "expect_stdout": "OK", "inputs": ["data.txt"]}],
            "R-2": [{"engine": "sha256", "file": "data.txt", "expect": self.digest}],
        }
        self.assets = {"chk.py": "print('OK')\n"}
        self.set_checks(self.checks, self.assets)
        first = self.run_ok()
        self.assertEqual(first["overall"]["status"], "VERIFIED")

    def status(self, doc):
        return {r["id"]: (r["independent"]["status"], r["consolidated"], [x["provenance"] for x in r["independent"]["runs"]]) for r in doc["requirements"]}

    def test_unchanged_inputs_reuse_as_cached_not_fresh(self):
        doc = self.run_ok(mode="none")
        self.assertEqual(self.status(doc), {"R-1": ("PASS", "VERIFIED_PASS", ["cached"]), "R-2": ("PASS", "VERIFIED_PASS", ["cached"])})
        self.assertEqual({r["id"]: r["evidence_basis"] for r in doc["requirements"]}, {"R-1": "cached", "R-2": "cached"})
        # an unauthenticated cached PASS is never presented as fresh verification
        self.assertEqual(doc["overall"]["status"], "INCOMPLETE")
        g8 = next(g for g in doc["overall"]["gates"] if g["id"] == "G8")
        self.assertEqual(g8["failing"], ["R-1", "R-2"])
        self.assertFalse(doc["requirements"][0]["independent"]["runs"][0]["authenticated"])
        self.assertEqual(self.run_ok()["overall"]["status"], "VERIFIED")  # fresh execution restores it

    def test_altered_cache_record_is_stale(self):
        p = self.ws.independent_dir / "results.json"
        res = json.loads(p.read_text())
        res["results"]["R-1"]["runs"][0]["status"] = "PASS"
        res["results"]["R-1"]["runs"][0]["detail"] = "forged detail"
        p.write_text(json.dumps(res))
        st = self.status(self.run_ok(mode="none"))
        self.assertEqual(st["R-1"][2], ["stale"])

    def test_input_change_invalidates(self):
        self.data.write_text("changed")
        doc = self.run_ok(mode="none")
        st = self.status(doc)
        self.assertEqual(st["R-1"], ("BLOCKED", "MISSING", ["stale"]))
        self.assertEqual(st["R-2"][2], ["stale"])
        self.assertEqual(doc["overall"]["status"], "INCOMPLETE")
        self.assertIn("input data.txt changed", doc["requirements"][0]["independent"]["runs"][0]["detail"])
        self.assertIn("G7", {g["id"] for g in doc["overall"]["gates"] if not g["holds"]})
        # rerunning re-establishes R-1 but R-2 now fails its digest
        doc = self.run_ok()
        self.assertEqual(self.status(doc)["R-2"][:2], ("FAIL", "VERIFIED_FAIL"))

    def test_requirement_change_invalidates(self):
        reqs = [dict(self.reqs[0], title="reworded"), self.reqs[1]]
        self.set_requirements(reqs)
        st = self.status(self.run_ok(mode="none"))
        self.assertEqual(st["R-1"][2], ["stale"])
        self.assertEqual(st["R-2"][2], ["cached"])

    def test_check_spec_change_invalidates(self):
        checks = json.loads(json.dumps(self.checks))
        checks["R-1"][0]["expect_stdout"] = "O"
        self.set_checks(checks, self.assets)
        st = self.status(self.run_ok(mode="none"))
        self.assertEqual(st["R-1"][2], ["stale"])

    def test_asset_change_invalidates(self):
        self.set_checks(self.checks, {"chk.py": "print('OK') # edited\n"})
        st = self.status(self.run_ok(mode="none"))
        self.assertEqual(st["R-1"][2], ["stale"])

    def test_cached_mode_reruns_only_changed(self):
        self.set_requirements([dict(self.reqs[0], title="reworded"), self.reqs[1]])
        doc = self.run_ok(mode="cached")
        st = self.status(doc)
        self.assertEqual((st["R-1"][2], st["R-2"][2]), (["executed"], ["cached"]))
        self.assertEqual(doc["overall"]["status"], "INCOMPLETE")  # R-2 rests on a cached result (G8)

    def test_result_moved_to_other_requirement_is_stale(self):
        p = self.ws.independent_dir / "results.json"
        res = json.loads(p.read_text())
        res["results"]["R-2"]["runs"][0]["binding"] = res["results"]["R-1"]["runs"][0]["binding"]
        p.write_text(json.dumps(res))
        st = self.status(self.run_ok(mode="none"))
        self.assertEqual(st["R-2"][2], ["stale"])

    def test_no_cache_is_stale_not_verified(self):
        (self.ws.independent_dir / "results.json").unlink()
        doc = self.run_ok(mode="none")
        self.assertTrue(all(r["consolidated"] != "VERIFIED_PASS" for r in doc["requirements"]))


if __name__ == "__main__":
    unittest.main()
