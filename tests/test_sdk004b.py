"""RLT-SDK-004B regressions: strict JSON ingress (B1), roster binding (B2), interrupted checks (B3), verdict exits (B4).

Synthetic fixtures only. The registered acceptance controls live in docs/evidence/rlt-sdk-004b/controls.py;
these tests keep the corrections covered by the ordinary suite.
"""

import argparse
import hashlib
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from rlt_rv import cli
from rlt_rv.reconcile import bind_roster, reconcile
from rlt_rv.strictjson import DUPLICATE_KEY, NONFINITE, StrictJSONError, loads
from rlt_rv.util import RvError, load_json
from rlt_rv.workspace import Workspace
from tests.helpers import write_generic_submission

PASS = ["{python}", "-c", "print('RESULT PASS')"]
FAIL = ["{python}", "-c", "raise SystemExit(1)"]


def run(*args) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli.main([str(a) for a in args])
    return code, out.getvalue(), err.getvalue()


class StrictReader(unittest.TestCase):
    def test_duplicate_keys_at_any_depth_both_orders(self):
        for text in ('{"a":1,"a":2}', '{"a":2,"a":1}', '{"x":{"b":true,"b":false}}', '[{"c":[{"d":1,"d":1}]}]'):
            with self.assertRaises(StrictJSONError) as cm:
                loads(text)
            self.assertEqual(cm.exception.code, DUPLICATE_KEY)
            self.assertIsInstance(cm.exception, json.JSONDecodeError)

    def test_nonfinite_refused_finite_kept(self):
        for text in ("NaN", "[Infinity]", '{"x":-Infinity}', "1e999", "-1e999"):
            with self.assertRaises(StrictJSONError) as cm:
                loads(text)
            self.assertEqual(cm.exception.code, NONFINITE)
        self.assertEqual(loads('{"t": 30.5, "n": 3, "s": "x"}'), {"t": 30.5, "n": 3, "s": "x"})

    def test_bytes_and_invalid_utf8(self):
        self.assertEqual(loads(b'{"a": "\xc3\xa9"}'), {"a": "é"})
        with self.assertRaises(StrictJSONError):
            loads(b'{"a": "\xff"}')

    def test_load_json_refusal_is_an_rv_error(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "x.json"
            p.write_text('{"a":1,"a":1}')
            with self.assertRaisesRegex(RvError, "JSON_DUPLICATE_KEY"):
                load_json(p)


class Base(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.tmp = Path(self.td.name)
        self.ws_path = self.tmp / "ws"
        run("init", self.ws_path)

    def tearDown(self):
        self.td.cleanup()

    def reqs(self, reqs):
        p = self.tmp / "reqs.json"
        p.write_text(json.dumps({"schema": "rlt-rv/requirements/v1", "requirements": reqs}))
        return run("-w", self.ws_path, "import", "requirements", p, "--replace")

    def checks(self, checks):
        d = self.tmp / "checks"
        d.mkdir(exist_ok=True)
        (d / "checks.json").write_text(json.dumps({"schema": "rlt-rv/checks/v1", "checks": checks, "assets": []}))
        return run("-w", self.ws_path, "import", "checks", d / "checks.json", "--replace")

    def submit(self, statuses, name="rev-a"):
        sub = write_generic_submission(self.tmp / f"sub-{name}", [{"requirement": r, "status": s, "evidence": "evidence/e.txt"} for r, s in statuses],
                                       {"e.txt": "x\n"})
        return run("-w", self.ws_path, "import", "submission", sub, "--reviewer", name)

    def doc(self):
        return json.loads((self.ws_path / "reports" / "reconciliation.json").read_text())

    def pins(self):
        r = self.ws_path / "requirements"
        return (hashlib.sha256((r / "requirements.json").read_bytes()).hexdigest(),
                hashlib.sha256((r / "checks.json").read_bytes()).hexdigest())


class StrictIngress(Base):
    def test_duplicate_check_key_refused(self):
        d = self.tmp / "c"
        d.mkdir()
        for first, second in ((FAIL, PASS), (PASS, FAIL)):
            (d / "checks.json").write_text('{"schema":"rlt-rv/checks/v1","assets":[],"checks":{"R-1":[{"engine":"command","argv":%s}],'
                                           '"R-1":[{"engine":"command","argv":%s}]}}' % (json.dumps(first), json.dumps(second)))
            code, _, err = run("-w", self.ws_path, "import", "checks", d / "checks.json", "--replace")
            self.assertEqual(code, 2)
            self.assertIn("JSON_DUPLICATE_KEY", err)
        self.assertFalse((self.ws_path / "requirements" / "checks.json").exists())

    def test_duplicate_compliance_key_yields_no_claims(self):
        self.reqs([{"id": "R-1"}])
        self.checks({"R-1": [{"engine": "command", "argv": PASS}]})
        sub = self.tmp / "sub"
        (sub / "evidence").mkdir(parents=True)
        (sub / "evidence" / "e.txt").write_text("x\n")
        (sub / "compliance.json").write_text('{"claims":[{"requirement":"R-1","status":"FAIL","status":"PASS","evidence":"evidence/e.txt"}]}')
        self.assertEqual(run("-w", self.ws_path, "import", "submission", sub, "--reviewer", "a")[0], 0)
        rec = json.loads((self.ws_path / "submissions" / "a" / "submission.json").read_text())
        self.assertEqual(rec["claims"], [])
        self.assertIn("COMPLIANCE_DUPLICATE_KEY", {f["code"] for f in rec["parse_findings"]})
        run("-w", self.ws_path, "reconcile", "--allow-exec")
        self.assertNotEqual(self.doc()["overall"]["status"], "VERIFIED")


class RosterBinding(Base):
    def setUp(self):
        super().setUp()
        self.reqs([{"id": "R-1"}, {"id": "R-2"}])
        self.checks({"R-1": [{"engine": "command", "argv": PASS}], "R-2": [{"engine": "command", "argv": PASS}]})
        self.submit([("R-1", "PASS"), ("R-2", "PASS")])

    def test_bound(self):
        r, c = self.pins()
        code, out, _ = run("-w", self.ws_path, "reconcile", "--allow-exec", "--expect-requirements", r, "--expect-checks", c)
        self.assertEqual(code, 0)
        b = self.doc()["roster_binding"]
        self.assertEqual((b["status"], b["requirements"]["observed"], b["checks"]["observed"]), ("BOUND", r, c))
        self.assertIn("roster binding: BOUND", out)

    def test_substitution_refused_before_anything_runs(self):
        r, c = self.pins()
        self.reqs([{"id": "R-1"}])
        code, _, err = run("-w", self.ws_path, "reconcile", "--allow-exec", "--expect-requirements", r, "--expect-checks", c)
        self.assertEqual(code, 2)
        self.assertIn("ROSTER_MISMATCH", err)
        self.assertFalse((self.ws_path / "independent" / "results.json").exists())
        self.assertFalse((self.ws_path / "reports" / "reconciliation.json").exists())

    def test_malformed_pins(self):
        r, _ = self.pins()
        for bad in (r[:10], r.upper(), "g" * 64):
            self.assertEqual(run("-w", self.ws_path, "reconcile", "--expect-requirements", bad)[0], 2)

    def test_partial_and_legacy(self):
        r, _ = self.pins()
        code, out, _ = run("-w", self.ws_path, "reconcile", "--allow-exec", "--expect-requirements", r)
        self.assertEqual((code, self.doc()["roster_binding"]["status"]), (0, "PARTIAL"))
        self.assertIn("not independently roster-bound", out)
        run("-w", self.ws_path, "reconcile", "--allow-exec")
        self.assertNotIn("roster_binding", self.doc())

    def test_pinned_bytes_are_the_bytes_interpreted(self):
        r, c = self.pins()
        ws = Workspace.open(self.ws_path)
        binding = bind_roster(ws, r, c)
        (self.ws_path / "requirements" / "requirements.json").write_text('{"schema":"rlt-rv/requirements/v1","requirements":[]}')
        doc = reconcile(ws, allow_exec=True, roster_binding=binding)
        self.assertEqual([x["id"] for x in doc["requirements"]], ["R-1", "R-2"])
        self.assertEqual(doc["inputs"]["requirements_sha256"], r)

    def test_duplicate_id_in_pinned_roster(self):
        p = self.ws_path / "requirements" / "requirements.json"
        d = json.loads(p.read_text())
        d["requirements"].append(d["requirements"][0])
        p.write_text(json.dumps(d))
        r, c = self.pins()
        code, _, err = run("-w", self.ws_path, "reconcile", "--expect-requirements", r, "--expect-checks", c)
        self.assertEqual(code, 2)
        self.assertIn("ROSTER_INVALID", err)


class Interrupted(Base):
    def outcome(self, argv, claim="FAIL"):
        self.reqs([{"id": "R-1"}])
        self.checks({"R-1": [{"engine": "command", "argv": argv}]})
        self.submit([("R-1", claim)])
        run("-w", self.ws_path, "reconcile", "--allow-exec")
        d = self.doc()
        return d["requirements"][0]["independent"]["runs"][0], d["overall"]["status"]

    def test_signals_block(self):
        for sig in ("SIGKILL", "SIGTERM", "SIGSEGV"):
            with self.subTest(sig=sig):
                self.setUp()
                run_, overall = self.outcome(["{python}", "-c", f"import os, signal; print('RESULT PASS', flush=True); os.kill(os.getpid(), signal.{sig})"])
                self.assertEqual((run_["status"], overall), ("BLOCKED", "INCOMPLETE"))
                self.assertIn(sig, run_["detail"])
                self.tearDown()

    def test_genuine_failure_stays_fail(self):
        run_, overall = self.outcome(FAIL)
        self.assertEqual((run_["status"], overall), ("FAIL", "FAIL"))


class VerdictExit(Base):
    def make(self, argv, claim):
        self.reqs([{"id": "R-1"}])
        self.checks({"R-1": [{"engine": "command", "argv": argv}]})
        self.submit([("R-1", claim)])

    def test_mapping_and_legacy(self):
        cases = ((PASS, "PASS", 0), (FAIL, "FAIL", 1), (["/nonexistent/tool"], "PASS", 3))
        for argv, claim, want in cases:
            with self.subTest(want=want):
                self.setUp()
                self.make(argv, claim)
                self.assertEqual(run("-w", self.ws_path, "reconcile", "--allow-exec")[0], 0)
                self.assertEqual(run("-w", self.ws_path, "report")[0], 0)
                self.assertEqual(run("-w", self.ws_path, "reconcile", "--allow-exec", "--verdict-exit")[0], want)
                self.assertEqual(run("-w", self.ws_path, "report", "--verdict-exit")[0], want)
                self.tearDown()

    def test_inconsistent_or_unknown_record_refused(self):
        self.make(FAIL, "FAIL")
        run("-w", self.ws_path, "reconcile", "--allow-exec")
        p = self.ws_path / "reports" / "reconciliation.json"
        good = json.loads(p.read_text())
        for status, rule in (("VERIFIED", "O2"), ("PASSED", "O1")):
            d = json.loads(json.dumps(good))
            d["overall"]["status"], d["overall"]["rule"] = status, rule
            p.write_text(json.dumps(d))
            code, _, err = run("-w", self.ws_path, "report", "--verdict-exit")
            self.assertEqual(code, 2, err)


if __name__ == "__main__":
    unittest.main()
