"""RLT-OXI-001: the optional Lean backend in the SDK. OxiLean is never required."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "src" / "rlt_sdk" / "demos" / "data" / "lean"
LIVE = bool(os.environ.get("RLT_SDK_OXILEAN_VERIFY"))


def sdk(*args, env_extra=None, absent=False):
    env = {k: v for k, v in os.environ.items()}
    if absent:
        for k in ("RLT_SDK_OXILEAN_VERIFY", "RLT_SDK_OXILEAN_PROVENANCE", "RLT_SDK_NANODA_PERDECL"):
            env.pop(k, None)
        env["PATH"] = os.path.dirname(sys.executable) + os.pathsep + "/usr/bin:/bin"
    env.update(env_extra or {})
    return subprocess.run([sys.executable, "-m", "rlt_sdk", *args], capture_output=True, text=True, env=env, timeout=600)


class WithoutOxiLean(unittest.TestCase):
    def test_import_is_lazy(self):
        cp = subprocess.run([sys.executable, "-c", "import sys, rlt_sdk; print('rlt_rv.backends.oxilean' in sys.modules)"],
                            capture_output=True, text=True)
        self.assertEqual(cp.stdout.strip(), "False")

    def test_status_reports_optional(self):
        cp = sdk("--json", "lean", "status", absent=True)
        self.assertEqual(cp.returncode, 0, cp.stderr)
        doc = json.loads(cp.stdout)
        self.assertFalse(doc["oxilean"]["available"])
        self.assertTrue(doc["optional"])

    def test_verify_without_backend_is_unavailable(self):
        cp = sdk("lean", "verify", str(DATA / "simple_add.solution.ndjson"), "--target", "simple_add", absent=True)
        self.assertEqual(cp.returncode, 69)
        self.assertIn("unavailable", cp.stderr)

    def test_digest_needs_no_backend(self):
        cp = sdk("lean", "digest", str(DATA / "simple_add.solution.ndjson"), "simple_add", absent=True)
        self.assertEqual(cp.returncode, 0, cp.stderr)
        self.assertRegex(cp.stdout.strip(), r"^[0-9a-f]{64}$")

    def test_bad_provenance_is_not_available(self):
        import tempfile
        from rlt_sdk.lean_backends import oxilean_status
        with tempfile.TemporaryDirectory() as td:
            exe = Path(td) / "oxilean-verify"
            exe.write_text("#!/bin/sh\n")
            exe.chmod(0o755)
            (Path(td) / "build-provenance.json").write_text(json.dumps({"source_commit": "0" * 40}))
            st = oxilean_status(str(exe))  # the provenance beside it, whatever the environment says
            self.assertFalse(st.available)
            self.assertIn("differs from the SDK pins", st.detail)
            st = oxilean_status(str(exe), str(Path(td) / "build-provenance.json"))
            self.assertFalse(st.available)
            self.assertIn("differs from the SDK pins", st.detail)

    def test_pins_unchanged(self):
        from rlt_sdk import _pins
        self.assertEqual(_pins.RLT_COMMIT, "06763c72114953a9b1f2251b8e7d993aae9674a6")
        self.assertEqual(_pins.OXILEAN_SOURCE_COMMIT, "906967a92fe89636fbf6c03b4baba748c0d30345")


@unittest.skipUnless(LIVE, "RLT_SDK_OXILEAN_VERIFY not set (OxiLean is optional)")
class WithOxiLean(unittest.TestCase):
    def test_demo(self):
        cp = sdk("lean", "demo")
        self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
        self.assertIn("All registered expectations met.", cp.stdout)

    def test_verify_exit_codes(self):
        s, c = str(DATA / "simple_add.solution.ndjson"), str(DATA / "simple_add.challenge.ndjson")
        self.assertEqual(sdk("lean", "verify", s, "--target", "simple_add", "--challenge", c).returncode, 0)
        self.assertEqual(sdk("lean", "verify", s, "--target", "simple_add").returncode, 3)  # no statement: UNRESOLVED
        w = str(DATA / "simple_add.challenge-wrong.ndjson")
        self.assertEqual(sdk("lean", "verify", s, "--target", "simple_add", "--challenge", w).returncode, 1)
        d = sdk("lean", "digest", s, "simple_add").stdout.strip()
        self.assertEqual(sdk("lean", "verify", s, "--target", "simple_add", "--statement-digest", f"simple_add={d}").returncode, 0)

    def test_python_api(self):
        from rlt_sdk.lean_backends import OxiLean
        r = OxiLean().verify(DATA / "simple_add.invalid-term.ndjson", ["simple_add"], challenge=DATA / "simple_add.challenge.ndjson")
        self.assertEqual(r.assessment, "PROOF_REJECTED")
        self.assertFalse(r.passed)
        self.assertIn("not decided", r.summary())


if __name__ == "__main__":
    unittest.main()
