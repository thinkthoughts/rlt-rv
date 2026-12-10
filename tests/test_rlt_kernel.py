"""Tests that run the real RLT kernel (skipped unless RLT_RV_RLT_ROOT names a checkout
at the pinned commit with a built binary; scripts/replay.sh provides one)."""

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from rlt_rv import formal as F
from rlt_rv.reconcile import reconcile
from rlt_rv.requirements import load_checks_source, load_requirements_source
from rlt_rv.rltkernel import kernel_identity, locate, parse_check_report, run, verdict_of
from rlt_rv.util import dump_json
from rlt_rv.workspace import Workspace

ROOT = Path(__file__).resolve().parents[1]
FORMAL = ROOT / "formal" / "rlt"


def rlt_ready() -> str:
    root, binary, why = locate()
    if root is None:
        return why
    ident = kernel_identity(root, binary)
    if ident["commit"] != F.RLT_COMMIT:
        return f"RLT checkout at {ident['commit']}, tests need {F.RLT_COMMIT}"
    return ""


REASON = rlt_ready()


def check_text(text: str) -> tuple[int, dict]:
    root, binary, _ = locate()
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "x.rlt"
        p.write_text(text, encoding="utf-8")
        code, out, _ = run(binary, root, ["check", str(p)], 600)
    reps = parse_check_report(out)
    return code, reps[0] if reps else {}


@unittest.skipIf(REASON, REASON or "")
class KernelChecksFormalization(unittest.TestCase):
    def test_kernel_check_matches_committed_record(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            for p in FORMAL.glob("*"):
                if p.name != "kernel-check.json":
                    shutil.copy(p, d / p.name)
            res = F.kernel_check(d)
        committed = json.loads((FORMAL / "kernel-check.json").read_text(encoding="utf-8"))
        self.assertTrue(res["all_accepted"])
        self.assertEqual(res, committed)

    def test_proof_is_bound_to_its_statement(self):
        # A valid proof presented for a different (incorrect-rule) statement is refused.
        import dataclasses

        from rlt_rv import semantics as S

        text = (FORMAL / "RV-T1-consensus.rlt").read_text(encoding="utf-8")
        bad = dataclasses.replace(S.DECISION, rows=tuple(
            dataclasses.replace(r, outcome="VERIFIED_PASS") if r.id == "D8" else r for r in S.DECISION.rows))
        th = next(t for t in F.THEOREMS if t.id == "RV-T1-consensus")
        bad_goal = F.written(F._statement_for(th, bad))
        lines = [f'  (goal "{bad_goal}")' if ln.startswith("  (goal ") else ln for ln in text.splitlines()]
        code, rep = check_text("\n".join(lines) + "\n")
        self.assertNotEqual(code, 0)
        self.assertNotEqual(verdict_of(rep), "ACCEPT")

    def test_tampered_step_is_rejected(self):
        import re

        text = (FORMAL / "RV-T7-empty.rlt").read_text(encoding="utf-8")
        m = re.search(r"\(inst q2_zero_ne_succ \(x (\d+)\)\)", text)
        tampered = text[:m.start(1)] + str(int(m.group(1)) + 1) + text[m.end(1):]
        code, rep = check_text(tampered)
        self.assertEqual((code, verdict_of(rep)), (1, "REJECT"))


@unittest.skipIf(REASON, REASON or "")
class RltEngine(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.tmp = Path(self.td.name)
        self.ws = Workspace.init(self.tmp / "ws", "rlt")
        p = self.tmp / "reqs.json"
        p.write_text(json.dumps({"requirements": [{"id": "T1", "title": "consensus", "mandatory": True}]}))
        dump_json({"schema": "rlt-rv/requirements/v1", "requirements": load_requirements_source(p, None, "r")}, self.ws.requirements_file)
        self.kc = json.loads((FORMAL / "kernel-check.json").read_text(encoding="utf-8"))["results"]

    def tearDown(self):
        self.td.cleanup()

    def spec(self, proof_file="RV-T1-consensus.rlt", statement_of="RV-T1-consensus", **kw):
        st = dict(self.kc[statement_of]["statement"])
        s = {"engine": "rlt", "proof": f"requirements/assets/{proof_file}", "statement": st,
             "kernel": {"commit": F.RLT_COMMIT}}
        s.update(kw)
        return s

    def run_with(self, spec, assets=None, text_override=None):
        d = self.tmp / "checks"
        if d.exists():
            shutil.rmtree(d)
        d.mkdir()
        names = assets or ["RV-T1-consensus.rlt", "RV-T7-empty.rlt"]
        for n in names:
            shutil.copy(FORMAL / n, d / n)
        if text_override:
            (d / text_override[0]).write_text(text_override[1], encoding="utf-8")
        (d / "checks.json").write_text(json.dumps({"schema": "rlt-rv/checks/v1", "checks": {"T1": [spec]}, "assets": names}))
        if self.ws.assets_dir.exists():
            shutil.rmtree(self.ws.assets_dir)
        dump_json(load_checks_source(d / "checks.json", self.ws.assets_dir, "checks.json"), self.ws.checks_file)
        doc = reconcile(self.ws, allow_exec=True)
        return doc["requirements"][0], doc

    def test_accepted_registered_statement_passes(self):
        row, doc = self.run_with(self.spec(proof_sha256=self.kc["RV-T1-consensus"]["proof_sha256"]))
        self.assertEqual((row["independent"]["status"], row["consolidated"]), ("PASS", "VERIFIED_PASS"))
        self.assertEqual(doc["overall"]["status"], "VERIFIED")
        ev = row["independent"]["runs"][0]["evidence"]
        self.assertEqual(ev["kernel"]["commit"], F.RLT_COMMIT)
        self.assertEqual(ev["statement_sha256"], ev["registered_statement_sha256"])
        self.assertEqual(ev["proof"]["sha256"], self.kc["RV-T1-consensus"]["proof_sha256"])
        self.assertEqual(row["independent"]["runs"][0]["binding"]["environment"]["rlt"]["commit"], F.RLT_COMMIT)

    def test_accepted_proof_of_unrelated_statement_does_not_satisfy(self):
        row, _ = self.run_with(self.spec(proof_file="RV-T7-empty.rlt"))
        run_ = row["independent"]["runs"][0]
        self.assertEqual(run_["evidence"]["verdict"], "ACCEPT")  # the kernel accepted it …
        self.assertEqual(run_["status"], "BLOCKED")               # … but it proves something else
        self.assertIn("different statement", run_["detail"])
        self.assertNotEqual(row["consolidated"], "VERIFIED_PASS")

    def test_kernel_commit_pin_mismatch_blocks(self):
        row, _ = self.run_with(self.spec(kernel={"commit": "0" * 40}))
        self.assertEqual(row["independent"]["status"], "BLOCKED")
        self.assertIn("differs from pinned commit", row["independent"]["runs"][0]["detail"])

    def test_proof_pin_mismatch_blocks(self):
        row, _ = self.run_with(self.spec(proof_sha256="0" * 64))
        self.assertEqual(row["independent"]["status"], "BLOCKED")

    def test_rejected_proof_blocks_or_fails_on_request(self):
        text = (FORMAL / "RV-T1-consensus.rlt").read_text(encoding="utf-8").replace("(inst q2_zero_ne_succ (x 6))", "(inst q2_zero_ne_succ (x 5))", 1)
        row, _ = self.run_with(self.spec(), text_override=("RV-T1-consensus.rlt", text))
        self.assertEqual((row["independent"]["status"], row["independent"]["runs"][0]["evidence"]["verdict"]), ("BLOCKED", "REJECT"))
        row, _ = self.run_with(self.spec(reject_as="FAIL"), text_override=("RV-T1-consensus.rlt", text))
        self.assertEqual((row["independent"]["status"], row["consolidated"]), ("FAIL", "VERIFIED_FAIL"))

    def test_record_mode_uses_structured_explain(self):
        st = {"checked_goal": "∃k. 8 = 2 × k", "axiom_set": "ROBINSON-Q",
              "axiom_set_sha256": "4ad55192222576e3901abc4ee7ea5a6760b64ff212e8c55796ab9847e423b00c", "convention": "NAT-DEF"}
        spec = {"engine": "rlt", "record": "statements/DVD-2-8.yaml", "statement": st, "kernel": {"commit": F.RLT_COMMIT}}
        row, _ = self.run_with(spec)
        self.assertEqual(row["independent"]["status"], "PASS", row["independent"]["runs"][0]["detail"])
        self.assertEqual(row["independent"]["runs"][0]["evidence"]["record"]["state"], "current")
        spec["statement"] = dict(st, checked_goal="∃k. 10 = 2 × k")
        row, _ = self.run_with(spec)
        self.assertEqual(row["independent"]["status"], "BLOCKED")
        self.assertIn("different statement", row["independent"]["runs"][0]["detail"])

    def test_unavailable_rlt_blocks(self):
        saved = os.environ.pop("RLT_RV_RLT_ROOT")
        try:
            row, _ = self.run_with(self.spec())
        finally:
            os.environ["RLT_RV_RLT_ROOT"] = saved
        self.assertEqual(row["independent"]["status"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
