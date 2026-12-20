"""RLT-OXI-001 O2 Correction 001 tests (counted with the O2 tests, separately from the incumbent suites).

The full registered roster (42 controls) runs in correction-001/procedure_controls.py; here: the suite checker on
the three accepted O1 VPS suite logs and on the reviewer's reproductions, stage-table reconciliation, sealing,
the inherited RLT roots, and the native supplement contract.
"""

from __future__ import annotations

import base64
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

O2 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(O2))
CHECKOUT = O2.parents[3]

import procedure  # noqa: E402
import suite_check  # noqa: E402
from o2study import registration as R  # noqa: E402

O1_ARCHIVE = CHECKOUT / "docs/evidence/rlt-oxi-001-integration/o1/vps-20261220/rlt-oxi-001-o1-vps-20261220.tar.gz.b64"


def o1_logs() -> dict:
    raw = base64.b64decode(O1_ARCHIVE.read_bytes())
    out = {}
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as t:
        for m in t.getmembers():
            name = Path(m.name).name
            if name in ("rltrv.log", "sdk.log", "studio.log"):
                out[name] = t.extractfile(m).read().decode("utf-8", errors="replace")
    return out


class SuiteCheck(unittest.TestCase):
    def test_accepted_o1_vps_logs_pass(self):
        logs = o1_logs()
        for name, stage in (("rltrv.log", "S14-RLTRV-SUITE"), ("sdk.log", "S15-SDK-SUITE"), ("studio.log", "S16-STUDIO-SUITE")):
            want = R.SUITES[stage]
            r = suite_check.check(logs[name], producer_exit=0, ran=want["ran"], allow_skip=want["allow_skip"])
            self.assertEqual((r["status"], r["problems"]), ("PASS", []), name)

    def test_producer_exit_is_bound(self):
        r = suite_check.check(o1_logs()["sdk.log"], producer_exit=1, ran=139)
        self.assertEqual(r["status"], "FAIL")
        self.assertIn("producer exit status 1 (expected 0)", r["problems"])

    def test_reviewer_reproductions_fail(self):
        self.assertEqual(suite_check.check("Ran 285 tests in 1.0s\n\nOK\n", producer_exit=1, ran=285)["status"], "FAIL")
        r = suite_check.check("Ran 1 test in 0.1s\nOK\nRan 285 tests in 1.0s\nOK\n", producer_exit=0, ran=285)
        self.assertEqual(r["status"], "FAIL")
        self.assertTrue(any("'Ran' summaries" in p for p in r["problems"]))

    def test_skip_count_and_failures(self):
        good = "t (a.B.t) ... skipped 'RLT_RV_EXTRA_PYTHONS not set'\n\nRan 1 test in 0.1s\n\nOK (skipped=1)\n"
        self.assertEqual(suite_check.check(good, producer_exit=0, ran=1, allow_skip=("RLT_RV_EXTRA_PYTHONS not set",))["status"], "PASS")
        self.assertEqual(suite_check.check(good.replace("skipped=1", "skipped=2"), producer_exit=0, ran=1,
                                           allow_skip=("RLT_RV_EXTRA_PYTHONS not set",))["status"], "FAIL")
        bad = "t (a.B.t) ... FAIL\n\nFAIL: t (a.B.t)\n\nRan 1 test in 0.1s\n\nOK\n"
        self.assertEqual(suite_check.check(bad, producer_exit=0, ran=1)["status"], "FAIL")
        self.assertEqual(suite_check.check("", producer_exit=0, ran=0)["status"], "FAIL")

    def test_missing_log_cli(self):
        d = Path(tempfile.mkdtemp())
        cp = subprocess.run([sys.executable, "-I", str(O2 / "suite_check.py"), str(d / "absent.log"), "--producer-exit", "0",
                             "--ran", "1", "--record", str(d / "r.json")], capture_output=True, text=True)
        self.assertEqual(cp.returncode, 1)
        self.assertIn("log is missing", json.loads((d / "r.json").read_text())["problems"])


def table(rows) -> Path:
    f = Path(tempfile.mkdtemp()) / "stages.tsv"
    f.write_text("stage\texpected\tobserved\tstatus\tdetail\n" + "".join("\t".join(r) + "\n" for r in rows))
    return f


def ref_rows(native_not_run=False):
    rows = []
    for s in R.PROCEDURE_STAGES:
        if native_not_run and s in ("S06-NATIVE-OBSERVE", "S06-NATIVE-VALIDATE"):
            rows.append([s, "-", "-", "NOT_RUN", "pass 1"])
        else:
            rows.append([s, "0", "0", "PASS", "ok"])
    return rows


class Stages(unittest.TestCase):
    def reconcile(self, rows, p=2):
        return procedure.reconcile(procedure.read_stages(table(rows))[0], p)

    def test_reference_and_pass1(self):
        self.assertEqual(self.reconcile(ref_rows()), ([], []))
        probs, nr = self.reconcile(ref_rows(True), 1)
        self.assertEqual((probs, nr), ([], ["S06-NATIVE-OBSERVE", "S06-NATIVE-VALIDATE"]))
        self.assertTrue(self.reconcile(ref_rows(True), 2)[0])  # pass 2 cannot leave native stages NOT_RUN

    def test_defective_tables(self):
        rows = ref_rows()
        for bad in (rows[:3] + rows[4:], rows + [rows[2]], rows + [["S99-X", "0", "0", "PASS", ""]],
                    [rows[0], [rows[1][0], "0", "1", "PASS", ""]] + rows[2:], [rows[0], [rows[1][0], "-", "-", "NOT_RUN", ""]] + rows[2:],
                    [rows[0], [rows[1][0], "0", "0", "MAYBE", ""]] + rows[2:]):
            self.assertTrue(self.reconcile(bad)[0])

    def test_seal_refuses_symlink_and_lists_nested(self):
        d = Path(tempfile.mkdtemp())
        (d / "comparison").mkdir()
        (d / "comparison" / "a.json").write_text("{}")
        (d / "comparison" / "SHA256SUMS").write_text(
            f"{procedure._sha(d / 'comparison' / 'a.json')}  a.json\n")
        self.assertEqual(procedure.seal(d), 0)
        self.assertIn("comparison/SHA256SUMS", (d / "SHA256SUMS").read_text())
        os.symlink("a.json", d / "comparison" / "link")
        self.assertEqual(procedure.seal(d), 1)


class RealRecords(unittest.TestCase):
    """procedure.records accepts the real O1 record formats (the accepted O1 developer evidence)."""

    def test_o1_records(self):
        import shutil
        o1 = CHECKOUT / "docs/evidence/rlt-oxi-001-integration/o1/f01/candidate-593b31d"
        out = Path(tempfile.mkdtemp())
        (out / "records").mkdir()
        shutil.copyfile(o1 / "controls.jsonl", out / "records" / "S09-o1-controls.jsonl")
        shutil.copyfile(o1 / "mutants.json", out / "records" / "S10-o1-mutants.json")
        shutil.copyfile(o1 / "m11.json", out / "records" / "S11-o1-m11.json")
        rows = [{"stage": s, "expected": "0", "observed": "0", "status": "PASS", "detail": ""}
                for s in ("S09-O1-CONTROLS", "S10-O1-M01-M10", "S11-O1-M11")]
        self.assertEqual(procedure.records(out, rows), [])
        (out / "records" / "S10-o1-mutants.json").write_text(json.dumps({"reference_passed": True, "all_detected": True}))
        self.assertTrue(procedure.records(out, rows))  # the printed summary line is not the record


class Kernels(unittest.TestCase):
    def test_registered_roots_match_o1_acceptance(self):
        text = (CHECKOUT / "docs/RLT-OXI-001-O1-VPS-RECEIPT.md").read_text()
        for n, k in R.KERNELS.items():
            self.assertIn(f"| {k['commit']} | {k['executable_sha256']} |", text, n)

    def test_stand_in_roots_refused(self):
        from o2study.kernels import check
        k = Path(tempfile.mkdtemp())
        for n in ("rlt", "rv"):
            (k / n / "target" / "release").mkdir(parents=True)
            subprocess.run(["git", "init", "-q", str(k / n)], check=True)
            (k / n / "target" / "release" / "rlt").write_text("x")
        doc = check(k)
        self.assertEqual(doc["status"], "FAIL")
        joined = " ".join(doc["problems"])
        for n in ("rlt:", "rv:", "audit:"):
            self.assertIn(n, joined)


class NativeContract(unittest.TestCase):
    def test_empty_and_partial_supplements(self):
        from o2study.native import supplement_problems
        base = {"format": R.SUPPLEMENT_FORMAT, "registration": R.REGISTRATION_COMMIT, "status": "READY", "problems": [],
                "sources": [], "commands": []}
        self.assertTrue(supplement_problems(base, now=False))
        self.assertTrue(supplement_problems({}, now=False))

    def test_limits_unchanged_and_qualified(self):
        self.assertEqual(R.LIMITS, {"timeout_s": 900, "memory_mib": 4096, "stack_bytes": 512 * 1024 * 1024})
        self.assertIn("4096 MiB", R.NATIVE_RESOURCE_QUALIFICATION)


if __name__ == "__main__":
    unittest.main()
