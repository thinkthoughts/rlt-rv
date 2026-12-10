import contextlib
import filecmp
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from rlt_rv.cli import main
from rlt_rv.engines import Context, Result, get_engine, register
from tests.helpers import REQS, write_generic_submission, zip_dir

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "euler1747"


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main([str(a) for a in argv])
    return code, out.getvalue() + err.getvalue()


class GenericWorkflow(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.tmp = Path(self.td.name)
        self.ws = self.tmp / "ws"
        (self.tmp / "reqs.json").write_text(json.dumps(REQS))
        self.assertEqual(run("init", self.ws, "--requirements", self.tmp / "reqs.json")[0], 0)
        a = write_generic_submission(
            self.tmp / "a",
            [
                {"requirement": "R-1", "status": "PASS", "basis": "VERIFIED", "evidence": ["evidence/r1.txt"]},
                {"requirement": "R-2", "status": "BLOCKED", "evidence": []},
                {"requirement": "R-3", "status": "PASS", "evidence": ["r3.txt"]},
            ],
            {"r1.txt": "one", "r3.txt": "three"},
        )
        b = write_generic_submission(
            self.tmp / "b",
            [
                {"requirement": "R-1", "status": "FAIL", "evidence": ["evidence/r1.txt"]},
                {"requirement": "R-3", "status": "PASS", "evidence": ["evidence/r3.txt"]},
            ],
            {"r1.txt": "one-b", "r3.txt": "three-b"},
        )
        self.za = zip_dir(a, self.tmp / "a.zip", prefix="sub/")
        self.zb = zip_dir(b, self.tmp / "b.zip")

    def tearDown(self):
        self.td.cleanup()

    def _import_both(self):
        self.assertEqual(run("-w", self.ws, "import", "submission", self.za, "--reviewer", "rev-a")[0], 0)
        self.assertEqual(run("-w", self.ws, "import", "submission", self.zb, "--reviewer", "rev-b")[0], 0)

    def test_full_cycle_and_determinism(self):
        self._import_both()
        code, out = run("-w", self.ws, "validate")
        self.assertEqual(code, 0, out)
        self.assertEqual(run("-w", self.ws, "reconcile")[0], 0)
        self.assertEqual(run("-w", self.ws, "report")[0], 0)
        rec = json.loads((self.ws / "reports/reconciliation.json").read_text())
        status = {r["id"]: r["consolidated"] for r in rec["requirements"]}
        self.assertEqual(status, {"R-1": "CONTRADICTORY", "R-2": "BLOCKED", "R-3": "CLAIMED_PASS", "R-4": "MISSING"})
        first = {p: (self.ws / "reports" / p).read_bytes() for p in ("assessment.md", "assessment.json", "matrix.tsv", "reconciliation.json")}
        run("-w", self.ws, "reconcile")
        run("-w", self.ws, "report")
        for p, data in first.items():
            self.assertEqual((self.ws / "reports" / p).read_bytes(), data, p)
        a = json.loads((self.ws / "reports/assessment.json").read_text())
        self.assertEqual(a["overall"]["status"], "INCOMPLETE")
        self.assertEqual(a["established_independently"], [])

    def test_independent_check_establishes_pass(self):
        """A digest match (integrity) leaves R-3 a claim; a semantic check establishes it."""
        self._import_both()
        import hashlib

        digest = hashlib.sha256((self.ws / "submissions/rev-a/files/sub/evidence/r3.txt").read_bytes()).hexdigest()
        sha = {"engine": "sha256", "file": "submissions/rev-a/files/sub/evidence/r3.txt", "expect": digest}
        sem = {"engine": "command", "argv": ["{python}", "-c", "print('RESULT PASS')"], "expect_stdout": "RESULT PASS"}

        def verdict(checks):
            (self.tmp / "checks.json").write_text(json.dumps({"schema": "rlt-rv/checks/v1", "checks": {"R-3": checks}}))
            self.assertEqual(run("-w", self.ws, "import", "checks", self.tmp / "checks.json", "--replace")[0], 0)
            run("-w", self.ws, "reconcile", "--allow-exec")
            rec = json.loads((self.ws / "reports/reconciliation.json").read_text())
            return {r["id"]: r["consolidated"] for r in rec["requirements"]}["R-3"]

        self.assertEqual(verdict([sha]), "CLAIMED_PASS")
        self.assertEqual(verdict([sha, sem]), "VERIFIED_PASS")

    def test_pinned_sha256_mismatch_rejected(self):
        code, out = run("-w", self.ws, "import", "submission", self.za, "--reviewer", "x", "--sha256", "0" * 64)
        self.assertEqual(code, 2)
        self.assertIn("differs from expected", out)
        self.assertFalse((self.ws / "submissions/x").exists())

    def test_reimport_requires_replace(self):
        self._import_both()
        self.assertEqual(run("-w", self.ws, "import", "submission", self.za, "--reviewer", "rev-a")[0], 2)
        self.assertEqual(run("-w", self.ws, "import", "submission", self.za, "--reviewer", "rev-a", "--replace")[0], 0)

    def test_workspace_tamper_detected(self):
        self._import_both()
        p = self.ws / "submissions/rev-a/files/sub/evidence/r1.txt"
        os.chmod(p, 0o644)
        p.write_text("changed")
        code, out = run("-w", self.ws, "validate")
        self.assertEqual(code, 1)
        self.assertIn("WORKSPACE_TAMPERED", out)

    def test_embedded_checksum_mismatch(self):
        c = write_generic_submission(
            self.tmp / "c",
            [{"requirement": "R-1", "status": "PASS", "evidence": ["evidence/r1.txt"]}],
            {"r1.txt": "x"},
            tamper="evidence/r1.txt",
        )
        run("-w", self.ws, "import", "submission", c, "--reviewer", "rev-c")
        code, out = run("-w", self.ws, "validate")
        self.assertEqual(code, 1)
        self.assertIn("CHECKSUM_MISMATCH", out)
        self.assertIn("EVIDENCE_HASH_MISMATCH", out)
        run("-w", self.ws, "reconcile")
        rec = json.loads((self.ws / "reports/reconciliation.json").read_text())
        self.assertEqual(rec["requirements"][0]["consolidated"], "UNRESOLVED")


class Engines(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.ctx = Context(workspace=Path(self.td.name), assets=Path(self.td.name) / "assets")

    def tearDown(self):
        self.td.cleanup()

    def test_exec_requires_permission(self):
        r = get_engine("command").run({"argv": ["{python}", "-c", "print(1)"]}, self.ctx)
        self.assertEqual(r.status, "BLOCKED")

    def test_command_pass_and_fail(self):
        self.ctx.allow_exec = True
        eng = get_engine("command")
        self.assertEqual(eng.run({"argv": ["{python}", "-c", "print('RESULT PASS')"], "expect_stdout": "RESULT PASS"}, self.ctx).status, "PASS")
        self.assertEqual(eng.run({"argv": ["{python}", "-c", "raise SystemExit(3)"]}, self.ctx).status, "FAIL")
        self.assertEqual(eng.run({"argv": ["{python}", "-c", "print('no')"], "expect_stdout": "yes"}, self.ctx).status, "FAIL")
        self.assertEqual(eng.run({"argv": ["/nonexistent/binary"]}, self.ctx).status, "BLOCKED")

    def test_asset_tamper_blocks(self):
        self.ctx.allow_exec = True
        self.ctx.asset_hashes = {"x.py": "0" * 64}
        r = get_engine("command").run({"argv": ["{python}", "-c", "pass"]}, self.ctx)
        self.assertEqual(r.status, "BLOCKED")

    def test_lean_and_rlt_blocked_when_absent(self):
        self.ctx.allow_exec = True
        self.assertEqual(get_engine("lean").run({"project": ".", "file": "A.lean", "lake": "no-such-lake-xyz"}, self.ctx).status, "BLOCKED")
        spec = {"engine": "rlt", "proof": "a.rlt", "statement": {"checked_goal": "0 = 0", "axiom_set": "ROBINSON-Q"},
                "kernel": {"commit": "0" * 40}}
        self.assertEqual(get_engine("rlt").check_spec(spec), [])
        saved = {k: os.environ.pop(k) for k in ("RLT_RV_RLT_ROOT", "RLT_RV_RLT_BIN") if k in os.environ}
        try:
            self.assertEqual(get_engine("rlt").run(spec, self.ctx).status, "BLOCKED")
            os.environ["RLT_RV_RLT_ROOT"] = str(Path(self.td.name))  # not an RLT checkout
            self.assertEqual(get_engine("rlt").run(spec, self.ctx).status, "BLOCKED")
        finally:
            os.environ.pop("RLT_RV_RLT_ROOT", None)
            os.environ.update(saved)
        self.assertTrue(get_engine("rlt").check_spec({"engine": "rlt", "proof": "a.rlt"}))  # statement identity required

    def test_sha256_engine(self):
        p = Path(self.td.name) / "f"
        p.write_text("abc")
        eng = get_engine("sha256")
        good = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        self.assertEqual(eng.run({"file": "f", "expect": good}, self.ctx).status, "PASS")
        self.assertEqual(eng.run({"file": "f", "expect": "1" * 64}, self.ctx).status, "FAIL")
        self.assertEqual(eng.run({"file": "../f", "expect": good}, self.ctx).status, "BLOCKED")

    def test_custom_engine_registration(self):
        class Always:
            name = "always-pass"
            requires_exec = False

            def check_spec(self, spec):
                return []

            def run(self, spec, ctx):
                return Result("PASS", "ok")

        register(Always())
        self.assertEqual(get_engine("always-pass").run({}, self.ctx).status, "PASS")


class EulerExample(unittest.TestCase):
    """Rebuild the committed example workspace and compare it byte for byte."""

    def test_rebuild_matches_committed_workspace(self):
        if shutil.which("sh") is None:
            self.skipTest("sh not available")
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "ws"
            shim = Path(td) / "rlt-rv"
            shim.write_text(f"#!/bin/sh\nexec {sys.executable} -m rlt_rv \"$@\"\n")
            shim.chmod(0o755)
            env = dict(os.environ, RLT_RV=str(shim), PYTHON=sys.executable,
                       PYTHONPATH=os.pathsep.join([str(ROOT / "src"), os.environ.get("PYTHONPATH", "")]))
            cp = subprocess.run(["sh", str(EXAMPLE / "build.sh"), str(out)], env=env, capture_output=True, text=True)
            self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
            cmp = filecmp.dircmp(out, EXAMPLE / "workspace")
            diffs = []

            def walk(d, prefix=""):
                diffs.extend(prefix + x for x in d.left_only + d.right_only + d.diff_files + d.funny_files)
                for name, sub in d.subdirs.items():
                    walk(sub, prefix + name + "/")

            walk(cmp)
            self.assertEqual(diffs, [], "example workspace differs from committed copy")


if __name__ == "__main__":
    unittest.main()
