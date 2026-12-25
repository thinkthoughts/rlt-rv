"""RLT-OXI-003 part B: controls K01 to K10 on the SDK's comparison reader and `lean compare --verdict-exit`.

Stand-in engines only. Each control states what the accepted base gave; `RLT_OXI003_BASE=1` checks that instead."""
import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rlt_sdk import lean_backends  # noqa: E402
from rlt_sdk.workspace import ops  # noqa: E402
from tests.crosskernel_standin import build  # noqa: E402

BASE = os.environ.get("RLT_OXI003_BASE") == "1"
LEAN = Path(lean_backends.__file__).resolve().parent / "demos/data/lean"
SOL, INV, ADM = (LEAN / f"simple_add.{n}.ndjson" for n in ("solution", "invalid-term", "admitted"))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
OPTIONAL = ("RLT_SDK_OXILEAN_VERIFY", "RLT_SDK_OXILEAN_PROVENANCE", "RLT_SDK_NANODA_PERDECL")
BAD = {"verdicts": {"simple_add": "rejected"}}
OB = {"id": "x", "workflow": "RLT-OP-003", "spec": {"action": "compare", "export": "e", "engines": ["oxilean", "nanoda"], "targets": ["simple_add"]}}


class Case(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.d, self.n = Path(td.name), 0
        kept = {k: os.environ.pop(k) for k in OPTIONAL if k in os.environ}
        self.addCleanup(os.environ.update, kept)

    def engine(self, name, plan=None, **k):
        self.n += 1
        return build(self.d / str(self.n), name, plan, **k)

    def compare(self, export, plan=None, nplan=None, **k):
        return json.loads(json.dumps(lean_backends.compare_engines(export, oxilean=self.engine("oxilean", plan),
                                                                   nanoda=self.engine("nanoda", nplan if nplan is not None else plan, **k))))

    def read(self, doc, export):
        return ops.interpret(OB, {"kind": "lean-compare", "document": doc}, {"certificate": sha(export)}, ops.COMPLETED)

    def flagged(self, doc, export, text):
        r = self.read(doc, export)
        if BASE:
            self.assertIsNone(r.problem)
        else:
            self.assertIn(text, r.problem or "")
        return r


class Reader(Case):
    def test_K01_document_of_another_export(self):
        r = self.flagged(self.compare(SOL), INV, "another export")
        self.assertEqual(r.dimensions["proof_replay"], "ACCEPTED")

    def test_K02_closure_over_local_fail(self):
        d = self.compare(INV, BAD)
        for r in d["rows"]:
            r["closure"] = {e: {"outcome": "PASS"} if c["outcome"] == "FAIL" else c for e, c in r["closure"].items()}
        self.flagged(d, INV, "contradicts its own outcome")

    def test_K03_engine_status(self):
        d = self.compare(SOL)
        d["engines"][0]["status"] = "timeout"
        self.flagged(d, SOL, "although its run is timeout")

    def test_K04_row_class(self):
        d = self.compare(INV, BAD)
        next(r for r in d["rows"] if r["record"] == "simple_add")["class"] = "agree_pass"
        self.flagged(d, INV, "row class")
        d = self.compare(SOL)
        d["classes"] = {"agree_pass": 1}
        self.flagged(d, SOL, "class counts")

    def test_K05_target_in_two_rows(self):
        d = self.compare(INV, BAD)
        good = copy.deepcopy(next(r for r in self.compare(SOL)["rows"] if r["record"] == "simple_add"))
        d["rows"].append(good)
        self.flagged(d, INV, "one row per record")

    def test_K06_genuine_documents(self):
        for export, plan, want in ((SOL, None, "ACCEPTED"), (INV, BAD, "REJECTED")):
            r = self.read(self.compare(export, plan), export)
            self.assertIsNone(r.problem)
            self.assertEqual((r.native, r.dimensions["proof_replay"], r.open), ("COMPARED", want, []))
        # outcomes of partial runs stay readable: Nanoda keeps what it printed before it stopped
        for nplan in ({"exit": 134}, {"exit": 2}, {"verdicts": {"simple_add": "absent"}}):
            self.assertIsNone(self.read(self.compare(SOL, None, nplan), SOL).problem)

    def test_K07_unidentified_build(self):
        r = self.read(self.compare(SOL, keep_record=False), SOL)
        self.assertEqual((r.problem, r.dimensions["proof_replay"]), (None, "ACCEPTED"))
        self.assertEqual([x for x in r.open if "unidentified" in x] == [], BASE)


class Workspace(Case):
    def test_K01_obligation_is_unresolved(self):
        """End to end: a comparison of the valid proof recorded for an obligation on the rejected one."""
        from unittest import mock

        from rlt_sdk.workspace import Workspace as W
        fields = {f"{c}:{e}:simple_add": "PASS" for c in ("outcome", "closure") for e in ("oxilean", "nanoda")}
        from rlt_sdk.workspace import examples
        reg = {**examples.registration("arithmetic"), "id": "K01", "artifacts": [
            {"id": "E", "path": "inputs/e.ndjson", "sha256": sha(INV), "bytes": INV.stat().st_size, "required": True, "role": "lean-export"}],
            "obligations": [{"id": "OB", "workflow": "RLT-OP-003", "role": "claim", "required": True, "question": "accepted?",
                             "spec": {**OB["spec"], "export": "E"}, "expect": {"native": "COMPARED", "fields": fields}}]}
        (self.d / "m/inputs").mkdir(parents=True)
        (self.d / "m/inputs/e.ndjson").write_bytes(INV.read_bytes())
        env = {"RLT_SDK_OXILEAN_VERIFY": str(self.engine("oxilean")), "RLT_SDK_NANODA_PERDECL": str(self.engine("nanoda"))}
        wrong = self.compare(SOL)
        with mock.patch.dict(os.environ, env), mock.patch.object(lean_backends, "compare_engines", lambda *a, **k: copy.deepcopy(wrong)):
            w = W.register(reg, self.d / "ws", operator="test")
            w.acquire(self.d / "m")
            w.execute(allow_exec=True)
            row = w.compute()["obligations"][0]["test_obligation"]
        self.assertEqual(row["status"], "SATISFIED" if BASE else "UNRESOLVED", row)


class VerdictExit(Case):
    def cli(self, export, ox, nano, *opt):
        env = {**os.environ, "PATH": "/usr/bin:/bin"}
        if ox:
            env["RLT_SDK_OXILEAN_VERIFY"] = str(ox)
        if nano:
            env["RLT_SDK_NANODA_PERDECL"] = str(nano)
        return subprocess.run([sys.executable, "-m", "rlt_sdk", "lean", "compare", str(export), *opt], env=env, capture_output=True, text=True).returncode

    def test_K08_K09_K10(self):
        e = self.engine
        cases = {"accepted": (SOL, e("oxilean"), e("nanoda"), 0), "rejected": (INV, e("oxilean", BAD), e("nanoda", BAD), 1),
                 "crash": (SOL, e("oxilean"), e("nanoda", {"exit": 9}), 3), "disagreement": (SOL, e("oxilean"), e("nanoda", BAD), 1),
                 "no second engine": (SOL, e("oxilean"), None, 3), "unidentified": (SOL, e("oxilean"), e("nanoda", keep_record=False), 3),
                 "missing verdict": (SOL, e("oxilean", {"verdicts": {"instAddNat": "absent"}}), e("nanoda"), 3),
                 "K10 sorryAx": (ADM, e("oxilean"), e("nanoda"), 1)}
        for name, (x, o, n, want) in cases.items():
            with self.subTest(case=name):
                self.assertEqual(self.cli(x, o, n, "--verdict-exit"), 64 if BASE else want)
                self.assertEqual(self.cli(x, o, n), 0)


if __name__ == "__main__":
    unittest.main()
