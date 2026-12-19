"""RLT-SDK-004B (B5): RLT.check binds its verdict to exactly one well-formed report agreeing with the exit status.

Stand-in executables run with the pinned checkout as root, so they need a pinned RLT; the real-kernel cases
need it too. Skipped (with the reason) when no pinned RLT is available.
"""

import os
import tempfile
import unittest
from pathlib import Path

from rlt_sdk import RLT
from rlt_sdk.discovery import SDKError
from rlt_sdk.results import CheckResult
from rlt_sdk.workspace.examples import material


def _rlt():
    try:
        return RLT()
    except SDKError as exc:
        return exc


R = _rlt()
REASON = None if isinstance(R, RLT) else f"no pinned RLT available ({R})"

ACCEPT = "ACCEPT — unconditional theorem relative to registered axiom set PEANO-ARITH"


def report(verdict=ACCEPT, file='"$4"'):
    return f"printf 'RLT check       %s\\nproof id        X\\n' {file}\nprintf 'verdict         {verdict}\\n'\n"


@unittest.skipIf(REASON, REASON or "")
class CheckReport(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.tmp = Path(self.td.name)
        self.file = self.tmp / "p.rlt"
        self.file.write_bytes(b"synthetic\n")

    def tearDown(self):
        self.td.cleanup()

    def standin(self, body, timeout=None) -> CheckResult:
        exe = self.tmp / "rlt-standin"
        exe.write_text("#!/bin/sh\n" + body)
        exe.chmod(0o755)
        kw = {"timeout": timeout} if timeout else {}
        return RLT(R.root, str(exe), **kw).check(self.file)[0]

    def test_real_kernel(self):
        for name, want in (("thirty", "ACCEPT"), ("thirty-altered", "REJECT")):
            p = self.tmp / f"{name}.rlt"
            p.write_bytes(material("arithmetic", f"proofs/{name}.rlt"))
            r = R.check(p)[0]
            self.assertEqual((r.verdict, r.detail), (want, ""), r.report)
        self.assertEqual(R.check(self.tmp / "absent.rlt")[0].verdict, "MALFORMED")

    def test_output_errors(self):
        cases = {
            "empty": "exit 0\n",
            "truncated": "printf 'RLT check       %s\\n' \"$4\"\nexit 0\n",
            "two reports": report() + report() + "exit 0\n",
            "two verdicts": report() + "printf 'verdict         ACCEPT\\n'\nexit 0\n",
            "accept, exit 1": report() + "exit 1\n",
            "reject, exit 0": report("REJECT at s1") + "exit 0\n",
            "other file": report(file="/elsewhere/x.rlt") + "exit 0\n",
            "unknown verdict": report("MAYBE") + "exit 0\n",
        }
        for name, body in cases.items():
            with self.subTest(name):
                r = self.standin(body)
                self.assertEqual(r.verdict, "OUTPUT_ERROR")
                self.assertTrue(r.detail)
                self.assertFalse(r.accepted)

    def test_process_outcomes_and_consistent_reports(self):
        self.assertEqual(self.standin(report() + "kill -9 $$\n").verdict, "PROCESS_ERROR")
        self.assertEqual(self.standin(report() + "sleep 30\n", timeout=2).verdict, "TIMEOUT")
        self.assertEqual(self.standin(report("EXPLORATORY — synthetic") + "exit 4\n").verdict, "EXPLORATORY")
        r = self.standin(report() + "echo diag >&2\nexit 0\n")
        self.assertEqual((r.verdict, r.exit), ("ACCEPT", 0))
        self.assertIn("RLT check", r.report)
        self.assertIn("diag", r.stderr)


class Interface(unittest.TestCase):
    def test_check_result_fields_are_a_superset(self):
        r = CheckResult("f", "ACCEPT", 0, "")
        self.assertEqual((r.stderr, r.detail), ("", ""))


if __name__ == "__main__":
    unittest.main()
