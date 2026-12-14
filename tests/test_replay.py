"""Replay failure propagation: scripts/replay.sh must exit non-zero on any failure."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipIf(os.environ.get("RLT_RV_IN_REPLAY") == "1", "running inside a replay (avoids recursion)")
@unittest.skipIf(shutil.which("sh") is None or shutil.which("diff") is None, "needs sh and diff")
class ReplayPropagation(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.repo = Path(self.td.name) / "repo"
        shutil.copytree(ROOT, self.repo, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.egg-info", "build", "dist"))

    def tearDown(self):
        self.td.cleanup()

    def replay(self):
        env = {k: v for k, v in os.environ.items() if k not in ("RLT_RV_IN_REPLAY", "PYTHONPATH")}
        env.update(RLT_RV_REPLAY_SOURCE="1", PYTHON=sys.executable)
        if not env.get("RLT_RV_RLT_ROOT"):
            env["RLT_RV_SKIP_KERNEL"] = "1"  # nested replays reuse an existing RLT checkout or skip the kernel steps
        cp = subprocess.run(["sh", str(self.repo / "scripts" / "replay.sh")], cwd=self.repo, env=env,
                            capture_output=True, text=True, timeout=600)
        return cp.returncode, cp.stdout + cp.stderr

    def test_clean_tree_passes(self):
        code, out = self.replay()
        self.assertEqual(code, 0, out)
        self.assertIn("REPLAY PASS", out)
        if os.environ.get("RLT_RV_RLT_ROOT"):
            # RLT-SDK-001: with a pinned kernel supplied, the nested replay must use it, not skip it
            self.assertNotIn("kernel steps skipped", out)
            self.assertIn("formal artifacts and kernel-check record: IDENTICAL", out)
            self.assertIn("RLT kernel tests run:", out)
            if os.environ.get("RLT_RV_AUDIT_ROOT"):
                self.assertIn("IDENTICAL to", out)

    def test_failing_regression_test_propagates(self):
        (self.repo / "tests" / "test_zz_injected_failure.py").write_text(
            "import unittest\n\nclass Injected(unittest.TestCase):\n    def test_fails(self):\n        self.fail('injected')\n"
        )
        code, out = self.replay()
        self.assertNotEqual(code, 0, out)
        self.assertNotIn("REPLAY PASS", out)
        self.assertIn("injected", out)

    def test_erroring_regression_test_propagates(self):
        (self.repo / "tests" / "test_zz_injected_error.py").write_text("raise ImportError('injected import error')\n")
        code, out = self.replay()
        self.assertNotEqual(code, 0, out)
        self.assertNotIn("REPLAY PASS", out)

    def test_workspace_drift_propagates(self):
        p = self.repo / "examples" / "euler1747" / "workspace" / "reports" / "matrix.tsv"
        p.write_text(p.read_text() + "drift\n")
        code, out = self.replay()
        self.assertNotEqual(code, 0, out)
        # caught by the regression suite (step 2) or the workspace comparison (step 3)
        self.assertTrue("differs from committed copy" in out or "DIFFERS" in out, out)
        self.assertNotIn("REPLAY PASS", out)

    def test_formal_artifact_drift_propagates(self):
        p = self.repo / "formal" / "rlt" / "RV-T4-stale.rlt"
        p.write_text(p.read_text() + "; drift\n")
        code, out = self.replay()
        self.assertNotEqual(code, 0, out)
        self.assertNotIn("REPLAY PASS", out)

    def test_build_failure_propagates(self):
        p = self.repo / "examples" / "euler1747" / "checks.json"
        p.write_text("{ not json")
        code, out = self.replay()
        self.assertNotEqual(code, 0, out)
        self.assertNotIn("REPLAY PASS", out)


if __name__ == "__main__":
    unittest.main()
