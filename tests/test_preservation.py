"""RLT-SDK-003 G1/G4: pins, specification, reference results and evidence versions that must not move."""

from __future__ import annotations

import hashlib
import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def sha(p) -> str:
    return hashlib.sha256((REPO / p).read_bytes()).hexdigest()


class Preservation(unittest.TestCase):
    def test_three_historical_rlt_pins(self):
        from rlt_rv.compare import RLT_AUDIT_COMMIT
        from rlt_rv.formal import RLT_COMMIT
        sdk = (REPO / "sdk/src/rlt_sdk/_pins.py").read_text()
        self.assertEqual(RLT_COMMIT, "58f1d40b3e07fb0e2681e5208da319a1f388a7ce")
        self.assertEqual(RLT_AUDIT_COMMIT, "5b89f97a32f0628e5a810e3e47eb049352535107")
        self.assertEqual(re.search(r'^RLT_COMMIT = "(.*)"$', sdk, re.M).group(1), "06763c72114953a9b1f2251b8e7d993aae9674a6")

    def test_outcome_specification(self):
        want = "dc77329df900cfbcdd7ae556afd5290df44db9af3913b699e7d40da5cc05ec0c"
        for p in ("spec/verification-outcomes.json", "spec/history/verification-outcomes-1.0.0.json",
                  "src/rlt_rv/data/verification-outcomes-1.0.0.json"):
            self.assertEqual(sha(p), want, p)

    def test_rv004_reference(self):
        from rlt_rv.compare.assess import assessment_digest
        doc = json.loads((REPO / "examples/rv004-synthetic/expected/assessment.json").read_text())
        want = "7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63"
        self.assertEqual((doc["assessment_sha256"], assessment_digest(doc)), (want, want))

    def test_evidence_version_and_distribution_label(self):
        import rlt_rv
        self.assertEqual(rlt_rv.__version__, "0.4.0")
        dist = re.search(r'^version = "(.*)"$', (REPO / "pyproject.toml").read_text(), re.M).group(1)
        pins = (REPO / "sdk/src/rlt_sdk/_pins.py").read_text()
        self.assertEqual(dist.split("+")[0], rlt_rv.__version__)
        self.assertIn(f'RLT_RV_DISTRIBUTION = "{dist}"', pins)
        self.assertIn(f'"rlt-rv=={dist}"', (REPO / "sdk/pyproject.toml").read_text())


if __name__ == "__main__":
    unittest.main()
