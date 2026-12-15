"""RLT-SDK-003: the SDK's correspondence interface and the optional Nanoda regression.

Runs against an installation from any directory; needs no RLT executable, no Lean and no optional
backend, except the two classes that name the optional build they need."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import rlt_rv
from rlt_rv.correspondence import controls as C
from rlt_sdk import CorrespondenceResult, correspond

DATA = Path(__file__).resolve().parents[1] / "src" / "rlt_sdk" / "demos" / "data" / "lean"
PKG = Path(rlt_rv.__file__).resolve().parent / "data" / "nanoda"
SOL, INV = DATA / "simple_add.solution.ndjson", DATA / "simple_add.invalid-term.ndjson"
OPTIONAL = ("RLT_SDK_OXILEAN_VERIFY", "RLT_SDK_OXILEAN_PROVENANCE", "RLT_SDK_NANODA_PERDECL", "RLT_SDK_NANODA_PINNED",
            "RLT_SDK_NANODA_PATCHED", "RLT_SDK_RLT_ROOT")


def sdk(*args, **extra):
    env = {k: v for k, v in os.environ.items() if k not in OPTIONAL}
    env["PATH"] = "/usr/bin:/bin"
    env["RLT_SDK_HOME"] = "/nonexistent"  # no RLT either
    env.update(extra)
    return subprocess.run([sys.executable, "-m", "rlt_sdk", *map(str, args)], capture_output=True, text=True, env=env, timeout=600)


class Api(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.dir = Path(self.td.name)

    def tearDown(self):
        self.td.cleanup()

    def write(self, lines) -> Path:
        p = self.dir / "x.ndjson"
        C.dump(lines, p)
        return p

    def test_positive_and_negative_controls(self):
        L = C.load(SOL)
        for prof in ("strict", "kernel"):
            r = correspond(SOL, self.write(C.renumber(L, 5)), profile=prof)
            self.assertIsInstance(r, CorrespondenceResult)
            self.assertEqual((r.status, r.corresponds, r.exit, r.different, r.profile), ("CORRESPONDS", True, 0, [], prof))
            r = correspond(SOL, INV, profile=prof, targets=["simple_add"])
            self.assertEqual((r.status, r.corresponds, r.exit, r.different), ("DIFFERS", False, 1, ["simple_add"]))
        b = self.write(C.rename_binder(L))
        self.assertEqual([correspond(SOL, b, profile=p).status for p in ("strict", "kernel")], ["DIFFERS", "CORRESPONDS"])

    def test_never_a_verification_result(self):
        """An invalid proof corresponds to itself; nothing in the result reads as verified."""
        r = correspond(INV, INV, profile="strict")
        self.assertTrue(r.corresponds)
        self.assertFalse(hasattr(r, "verified") or hasattr(r, "passed"))
        self.assertEqual(r.boundaries["proof_replay"], "NOT_RUN")
        self.assertIn("proof replay NOT_RUN", r.summary())

    def test_refusal_is_a_result(self):
        p = self.dir / "bad"
        p.write_text("{}\n")
        r = correspond(SOL, p, profile="kernel")
        self.assertEqual((r.status, r.refused, r.error_code, r.exit), ("REFUSED", True, "UNSUPPORTED_FORMAT", 2))
        self.assertIn("UNSUPPORTED_FORMAT (right)", r.summary())
        with self.assertRaises(ValueError):
            correspond(SOL, SOL, profile="loose")
        with self.assertRaises(TypeError):
            correspond(SOL, SOL)


class CommandLine(unittest.TestCase):
    def test_exit_status_and_documents(self):
        with tempfile.TemporaryDirectory() as td:
            out, bad = Path(td) / "r.json", Path(td) / "bad"
            bad.write_text("not an export\n")
            self.assertEqual(sdk("correspond", SOL, SOL, "--profile", "strict").returncode, 0)
            cp = sdk("--json", "correspond", SOL, INV, "--profile", "kernel", "--out", out)
            doc = json.loads(cp.stdout)
            self.assertEqual((cp.returncode, doc["format"], doc["kind"], doc["status"]), (1, "rlt-sdk/result/1", "correspondence", "DIFFERS"))
            self.assertEqual(doc["correspondence"], json.loads(out.read_text()))
            cp = sdk("--json", "correspond", SOL, bad, "--profile", "kernel")
            self.assertEqual((cp.returncode, json.loads(cp.stdout)["error_code"]), (2, "MALFORMED_EXPORT"))
            self.assertEqual(sdk("correspond", SOL, SOL, "--profile", "strict", "--target", "nope").returncode, 2)
            self.assertEqual(sdk("verify-correspondence", out).returncode, 0)
            out.write_text(out.read_text().replace('"status": "DIFFERS"', '"status": "CORRESPONDS"'))
            self.assertEqual(sdk("verify-correspondence", out).returncode, 1)

    def test_usage_errors_exit_64(self):
        for args in (["correspond", SOL, SOL], ["correspond", SOL, SOL, "--profile", "loose"], ["correspond", SOL],
                     ["correspond", SOL, SOL, "--profile", "strict", "--left-source", SOL], ["lean", "nanoda-regression"], ["nope"]):
            cp = sdk(*args)
            self.assertEqual(cp.returncode, 64, cp.stderr)


class NanodaAbsent(unittest.TestCase):
    def test_unavailable_not_failed(self):
        for v in ("pinned", "patched-candidate"):
            cp = sdk("lean", "nanoda-regression", "--variant", v)
            self.assertEqual(cp.returncode, 69, cp.stderr)
        doc = json.loads(sdk("--json", "lean", "status").stdout)
        self.assertFalse(doc["nanoda"]["available"])


class NanodaSelection(unittest.TestCase):
    """A corrected build found on PATH or in the environment is never used as, or instead of, the pinned one."""

    def test_the_patched_candidate_is_never_picked_up(self):
        from rlt_rv.backends import nanoda as N
        with tempfile.TemporaryDirectory() as td:
            exe = Path(td) / "rlt-oxi-nanoda-perdecl"
            exe.write_text("#!/bin/sh\n# " + N._MARKER.decode() + "\nexit 0\n")
            exe.chmod(0o755)
            for recorded in (False, True):
                if recorded:
                    (Path(td) / N.PROVENANCE_NAME).write_text(json.dumps(
                        {**N.expected_provenance("patched-candidate"), "executable_sha256": N.sha256_file(exe)}))
                for env in ({"RLT_SDK_NANODA_PERDECL": str(exe)}, {"PATH": td + ":/usr/bin:/bin"}):
                    with self.subTest(recorded=recorded, env=sorted(env)):
                        doc = json.loads(sdk("--json", "lean", "status", **env).stdout)
                        self.assertFalse(doc["nanoda"]["available"], doc)
                        self.assertEqual(sdk("lean", "compare", SOL, **env).returncode, 69)
                        self.assertEqual(sdk("lean", "nanoda-regression", "--variant", "pinned", **env).returncode, 2)
            from rlt_sdk.lean_backends import nanoda_status
            self.assertTrue(nanoda_status(str(exe), variant="patched-candidate").available)


@unittest.skipUnless(os.environ.get("RLT_SDK_NANODA_PINNED"), "RLT_SDK_NANODA_PINNED not set (Nanoda is optional)")
class NanodaPinned(unittest.TestCase):
    def test_execution_error_reproduced(self):
        exe = os.environ["RLT_SDK_NANODA_PINNED"]
        cp = sdk("--json", "lean", "nanoda-regression", "--variant", "pinned", "--nanoda", exe)
        d = json.loads(cp.stdout)
        self.assertEqual((cp.returncode, d["status"], d["backend"]["variant"]), (0, "AS_REGISTERED", "pinned"))
        self.assertEqual({o["outcome"] for c in d["cases"] for o in c["nanoda"]["not_pass"].values()}, {"ERROR"})
        m = json.loads(sdk("--json", "lean", "compare", PKG / "IndexedProj.ndjson", RLT_SDK_NANODA_PERDECL=exe).stdout)
        self.assertEqual([(e["engine"], e["identity"].get("variant")) for e in m["engines"]], [("nanoda", "pinned"), ("lean", None)])


@unittest.skipUnless(os.environ.get("RLT_SDK_NANODA_PATCHED"), "RLT_SDK_NANODA_PATCHED not set (Nanoda is optional)")
class NanodaPatched(unittest.TestCase):
    def test_candidate_behaviour(self):
        exe = os.environ["RLT_SDK_NANODA_PATCHED"]
        cp = sdk("--json", "lean", "nanoda-regression", "--variant", "patched-candidate", "--nanoda", exe)
        d = json.loads(cp.stdout)
        self.assertEqual((cp.returncode, d["status"], d["backend"]["variant"]), (0, "AS_REGISTERED", "patched-candidate"))
        cp = sdk("--json", "lean", "compare", PKG / "IndexedProj.ndjson", "--nanoda-variant", "patched-candidate",
                 RLT_SDK_NANODA_PERDECL=exe)
        self.assertEqual(json.loads(cp.stdout)["engines"][0]["engine"], "nanoda-patched-candidate")


if __name__ == "__main__":
    unittest.main()
