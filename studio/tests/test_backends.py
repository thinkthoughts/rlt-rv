"""S04: absence, PATH-only exposure, one or both checkers, refused identities, and disagreement kept as the tools gave it."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import unittest
from pathlib import Path

from common import BACKENDS, PY, StudioCase, absent

SIX = ["OX-PASS", "OX-WRONG", "OX-REDEFINED", "OX-INVALID", "OX-SORRY", "EN-COMPARE"]
EXE = {"oxilean": "oxilean-verify", "nanoda": "rlt-oxi-nanoda-perdecl"}


def stub(d: Path, family: str, *, record: bool = True, body: str = "exit 0") -> Path:
    """A stand-in that passes the SDK's own identity checks, as the SDK's isolation tests do it."""
    d.mkdir(parents=True, exist_ok=True)
    exe = d / EXE[family]
    exe.write_text(f"#!/bin/sh\necho ran >> {d}/ran\n{body}\n")
    exe.chmod(0o755)
    if record:
        code = ("import json, sys; from rlt_sdk import _pins as P; from rlt_rv.backends import nanoda as N\n"
                "print(json.dumps({'source_commit': P.OXILEAN_SOURCE_COMMIT, 'cargo_lock_sha256': P.OXILEAN_CARGO_LOCK_SHA256, 'rust_toolchain': P.OXILEAN_RUST_TOOLCHAIN,"
                " 'version': P.OXILEAN_VERSION, 'lean4export_commit': P.OXILEAN_LEAN4EXPORT_COMMIT, 'source_repository': 'x'} if sys.argv[1] == 'oxilean' else N.expected_provenance('pinned')))")
        doc = json.loads(subprocess.run([PY, "-c", code, family], capture_output=True, text=True, check=True).stdout)
        doc["executable_sha256"] = hashlib.sha256(exe.read_bytes()).hexdigest()
        (d / ("build-provenance.json" if family == "oxilean" else "nanoda-provenance.json")).write_text(json.dumps(doc))
    return exe


class PathOnly(StudioCase):
    """Both checkers are on PATH and in the SDK's variables, identified as far as the SDK can tell. Nobody registered them."""

    @classmethod
    def prepare(cls):
        cls.ambient = cls.dir / "ambient"
        ox, na = stub(cls.ambient, "oxilean"), stub(cls.ambient, "nanoda", record=False)
        cls.env = {**cls.env, "PATH": f"{cls.ambient}:{cls.env['PATH']}", "RLT_SDK_OXILEAN_VERIFY": str(ox), "RLT_SDK_NANODA_PERDECL": str(na)}

    def test_found_shown_and_never_used(self):
        s = self.get("/api/system")
        self.assertEqual({(a["found_by"], a["family"], a["identity"], a["used"]) for a in s["ambient"]},
                         {("$RLT_SDK_OXILEAN_VERIFY", "oxilean", "ESTABLISHED", False), ("PATH", "oxilean", "ESTABLISHED", False),
                          ("$RLT_SDK_NANODA_PERDECL", "nanoda", "UNESTABLISHED", False), ("PATH", "nanoda", "UNESTABLISHED", False)})
        self.assertEqual({b["identity"] for b in s["backends"]}, {"NOT_REGISTERED"})
        sdk = subprocess.run([PY, "-c", "from rlt_sdk.lean_backends import oxilean_status; print(oxilean_status().available)"], env=self.env, capture_output=True, text=True)
        self.assertEqual(sdk.stdout.strip(), "True")  # the SDK alone would use it
        w = self.make("lean", upto="reconcile")
        self.assertEqual(w["reconciliation"]["overall"]["optional_not_satisfied"], SIX)
        self.assertEqual({k: v["status"] for k, v in w["runs"][0]["tools"].items()}, {"oxilean": "UNAVAILABLE", "nanoda": "UNAVAILABLE"})
        self.assertFalse((self.ambient / "ran").exists())

    def test_it_cannot_be_selected_by_digest_either(self):
        sha = hashlib.sha256((self.ambient / EXE["oxilean"]).read_bytes()).hexdigest()
        e = {"fixture": "simple_add.solution.ndjson"}
        self.refused("BACKEND_NOT_REGISTERED", "/api/plan/engines", {"export": e, "backends": {"oxilean": sha}})
        self.refused("NO_BACKEND", "/api/plan/engines", {"export": e, "backends": {}})
        self.refused("NO_BACKEND", "/api/plan/engines", {"export": e})
        self.refused("NO_BACKEND", "/api/plan/lean-verify", {"export": e, "targets": ["simple_add"]})

    def test_registration_is_not_possible_through_the_browser(self):
        for p in ("/api/backends", "/api/backend/register", "/api/system"):
            self.assertIn(self.ask("POST", p, {"slot": "oxilean", "executable": "/bin/sh"}).status, (404, 405))
        self.refused("UNKNOWN_BACKEND", "/api/plan/engines", {"export": {"fixture": "simple_add.solution.ndjson"}, "backends": {"/bin/sh": "0" * 64}})


class Identities(StudioCase):
    def list(self):
        return {b["slot"]: b for b in self.get("/api/system")["backends"]}

    def tearDown(self):
        for s in ("oxilean", "nanoda", "nanoda-patched-candidate"):
            self.cli("backend", "remove", s)

    def test_a_build_without_a_record_stays_unestablished(self):
        exe = stub(self.dir / "old", "nanoda", record=False)
        cp = self.cli("backend", "register", "nanoda", exe)
        self.assertIn("UNESTABLISHED", cp.stdout)
        b = self.list()["nanoda"]
        self.assertEqual((b["identity"], b["selectable"], b["record"]), ("UNESTABLISHED", False, None))
        self.refused("BACKEND_IDENTITY", "/api/plan/engines", {"export": {"fixture": "simple_add.solution.ndjson"}, "backends": {"nanoda": b["sha256"]}})

    def test_wrong_digest_changed_and_missing_files(self):
        exe = stub(self.dir / "ox", "oxilean")
        self.assertEqual(self.cli("backend", "register", "oxilean", exe).returncode, 0)
        q = {"export": {"fixture": "simple_add.solution.ndjson"}, "backends": {"oxilean": "0" * 64}}
        self.assertIn("the request names", self.refused("BACKEND_IDENTITY", "/api/plan/engines", q))
        q["backends"]["oxilean"] = self.list()["oxilean"]["sha256"]
        plan = self.post("/api/plan/engines", q)
        stub(exe.parent, "oxilean", body="exit 1")  # another program, with a fitting record of its own
        self.assertEqual((self.list()["oxilean"]["identity"], self.list()["oxilean"]["selectable"]), ("CHANGED", False))
        self.refused("BACKEND_IDENTITY", "/api/execute/engines", {"params": q, "consent": {"plan_sha256": plan["plan_sha256"], "run_checkers": True}})
        self.assertFalse((exe.parent / "ran").exists())
        exe.unlink()
        self.assertEqual(self.list()["oxilean"]["identity"], "MISSING")

    def test_records_that_do_not_fit_are_refused_at_registration(self):
        exe = stub(self.dir / "bad", "oxilean")
        prov = exe.parent / "build-provenance.json"
        doc = json.loads(prov.read_text())
        for k, v in (("source_commit", "0" * 40), ("executable_sha256", "0" * 64)):
            prov.write_text(json.dumps({**doc, k: v}))
            cp = self.cli("backend", "register", "oxilean", exe)
            self.assertEqual((cp.returncode, "BACKEND_IDENTITY" in cp.stderr), (2, True))
        self.assertEqual(self.cli("backend", "register", "oxilean", "/nonexistent").returncode, 2)

    def test_the_pinned_and_the_patched_nanoda_are_different_checkers(self):
        pin, pat = BACKENDS["nanoda"], BACKENDS["nanoda-patched-candidate"]
        if not (pin and pat):
            absent("both Nanoda builds are needed")
        for slot, exe in (("nanoda", pat), ("nanoda-patched-candidate", pin)):
            cp = self.cli("backend", "register", slot, exe)
            self.assertEqual((cp.returncode, "BACKEND_IDENTITY" in cp.stderr), (2, True), cp.stdout)
        bare = self.dir / "bare" / EXE["nanoda"]
        bare.parent.mkdir()
        shutil.copy(pat, bare)
        self.assertIn("patched candidate", self.cli("backend", "register", "nanoda", bare).stderr)
        self.cli("backend", "register", "nanoda", pin)
        self.cli("backend", "register", "nanoda-patched-candidate", pat)
        self.refused("BACKEND_CONFLICT", "/api/plan/engines", {"export": {"fixture": "simple_add.solution.ndjson"}, "backends": self.chosen("nanoda", "nanoda-patched-candidate")})


class Selected(StudioCase):
    backends = ("oxilean", "nanoda", "nanoda-patched-candidate")

    def engines(self, fixture, *slots):
        return self.get("/api/comparisons/" + self.done("engines", {"export": {"fixture": fixture}, "backends": self.chosen(*slots)})["record"])

    def test_exactly_the_selected_executables_run(self):
        w = self.make("lean", backends=self.chosen("oxilean", "nanoda"))
        self.assertEqual((w["reconciliation"]["overall"]["status"], w["reconciliation"]["overall"]["optional_not_satisfied"]), ("OBLIGATIONS_SATISFIED", []))
        ev = self.root / "workspaces/lean/evidence/run-0001"
        ox = json.loads((ev / "OX-PASS/native.json").read_text())["document"]["requirements"]["backend_identity"]["executable_sha256"]
        na = {e["engine"]: e for e in json.loads((ev / "EN-COMPARE/native.json").read_text())["document"]["engines"]}["nanoda"]["identity"]
        self.assertEqual({"oxilean": ox, "nanoda": na["executable_sha256"]}, self.chosen("oxilean", "nanoda"))
        self.assertEqual(na["variant"], "pinned")
        n = self.rows(w)["OX-INVALID"]
        self.assertEqual((n["native"], n["normalized"]["declarations"]["simple_add"]["declaration"]["outcome"]), ("PROOF_REJECTED", "FAIL"))

    def test_one_checker_is_no_comparison(self):
        w = self.make("lean", "lean-one", upto="reconcile", backends=self.chosen("oxilean"))
        self.assertEqual(w["reconciliation"]["overall"]["optional_not_satisfied"], ["EN-COMPARE"])
        r = self.rows(w)["EN-COMPARE"]
        self.assertEqual((r["execution"]["status"], r["test_obligation"]["status"]), ("UNAVAILABLE", "UNRESOLVED"))
        self.assertIn("nanoda did not run", r["execution"]["detail"])
        self.assertEqual(r["normalized"]["declarations"]["simple_add"]["nanoda"]["closure"], {"outcome": "NOT_RUN", "subkind": "engine_unavailable"})
        plan = self.post("/api/workspaces", {"name": "lean-plan", "example": "lean"}) and self.post("/api/workspace/lean-plan/acquire", {"source": "example"}) and \
            self.post("/api/plan/workspace", {"workspace": "lean-plan", "backends": self.chosen("oxilean")})["plan"]
        self.assertEqual([x["id"] for x in plan["runs"] if x["will_stay_unresolved"]], ["EN-COMPARE"])
        self.assertEqual([x["role"] for x in plan["executables"]], ["OxiLean"])
        doc = self.engines("simple_add.solution.ndjson", "nanoda")["result"]
        self.assertEqual(doc["evidence_scope"]["export_replay"], ["nanoda"])

    def test_native_and_normalized_disagreement_is_kept(self):
        r = self.engines("upstream.ProjRecIndexed.ndjson", "oxilean", "nanoda")
        d = r["result"]
        off = {x["record"]: x for x in d["rows"] if x["export_replay_class"] != "agree_pass"}
        self.assertEqual((sorted(off), d["export_replay_classes"]), (["ProjRecIndexed.Tagged.tag", "ProjRecIndexed.Tagged.val", "ProjRecIndexed.proj_mk"], {"agree_pass": 19, "execution_error": 3}))
        c = off["ProjRecIndexed.Tagged.val"]["cells"]
        self.assertEqual((c["oxilean"]["native_verdict"], c["oxilean"]["outcome"], c["nanoda"]["native_verdict"], c["nanoda"]["outcome"], c["nanoda"]["subkind"]), ("verified", "PASS", "error", "ERROR", "execution_failure"))
        self.assertIn("Option::unwrap", c["nanoda"]["diagnostic"])
        m = off["ProjRecIndexed.proj_mk"]
        self.assertEqual((m["cells"]["nanoda"]["outcome"], m["closure"]["nanoda"]["outcome"]), ("PASS", "ERROR"))
        self.assertEqual({x["slot"]: x["sha256"] for x in r["executables"]}, self.chosen("oxilean", "nanoda"))
        patched = self.engines("upstream.ProjRecIndexed.ndjson", "oxilean", "nanoda-patched-candidate")["result"]
        self.assertEqual((patched["export_replay_classes"], patched["evidence_scope"]["export_replay"]), ({"agree_pass": 22}, ["oxilean", "nanoda-patched-candidate"]))

    def test_structure_and_replay_answer_different_questions(self):
        inv = {"fixture": "simple_add.invalid-term.ndjson"}
        jobs = self.get("/api/jobs")["jobs"]
        s = self.wait(self.post("/api/structure", {"left": inv, "right": inv, "profile": "strict"}))
        self.assertFalse(s["runs_checkers"])
        self.assertEqual((s["result"]["result"]["status"], s["result"]["proof_replay"]), ("CORRESPONDS", "NOT_RUN"))
        self.assertEqual(len(self.get("/api/jobs")["jobs"]), len(jobs) + 1)
        d = self.engines("simple_add.invalid-term.ndjson", "oxilean", "nanoda")["result"]
        self.assertEqual({e: next(x for x in d["rows"] if x["record"] == "simple_add")["cells"][e]["outcome"] for e in ("oxilean", "nanoda")}, {"oxilean": "FAIL", "nanoda": "FAIL"})

    def test_statement_and_axiom_policy(self):
        for export, challenge, want in (("solution", "challenge", "VERIFIED_PASS"), ("solution", "challenge-wrong", "NOT_ESTABLISHED"), ("admitted", "challenge", "NOT_ESTABLISHED"), ("invalid-term", "challenge", "PROOF_REJECTED")):
            p = {"export": {"fixture": f"simple_add.{export}.ndjson"}, "challenge": {"fixture": f"simple_add.{challenge}.ndjson"}, "targets": ["simple_add"], "backends": self.chosen("oxilean")}
            r = self.get("/api/comparisons/" + self.done("lean-verify", p)["record"])
            self.assertEqual(r["result"]["assessment"], want, (export, challenge))
        self.refused("INVALID_REQUEST", "/api/plan/lean-verify", {**p, "permitted_axioms": ["sorryAx"]})

    def test_refused_and_uploaded_exports(self):
        sha = self.upload(b"not an export\n", "x.ndjson")
        s = self.wait(self.post("/api/structure", {"left": {"upload": sha}, "right": {"fixture": "simple_add.solution.ndjson"}, "profile": "kernel"}))
        self.assertEqual(s["result"]["result"]["status"], "REFUSED")


if __name__ == "__main__":
    unittest.main()
