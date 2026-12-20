"""RLT-OXI-001 O1: report admission in the declaration-comparison adapter (registered controls).

The controls and their expected outcomes are registered in tests/o1_controls.py
(docs/RLT-OXI-001-O1-CONTROLS.md). No backend executable is needed: each control replaces the
process result with a synthetic one.
"""

from __future__ import annotations

import unittest

from rlt_rv.backends import engines

from . import o1_controls as C


class ReportAdmission(unittest.TestCase):
    def _run(self, role):
        for control in (c for c in C.ROSTER if c["role"] == role):
            with self.subTest(control=control["id"]):
                r = C.evaluate(engines, control)
                self.assertEqual(r["result"], "PASS", f"{control['id']}: {r['mismatches']} observed {r['observed']}")

    def test_positive_controls(self):
        self._run("positive")

    def test_negative_controls_never_pass(self):
        self._run("negative")

    def test_preserved_behaviour(self):
        self._run("preserved")

    def test_no_inadmissible_report_yields_pass(self):
        """Independent of the detailed expectations: no negative control leaves any PASS cell or closure."""
        for control in (c for c in C.ROSTER if c["role"] == "negative"):
            with self.subTest(control=control["id"]):
                obs = C.observe(engines, control)
                self.assertFalse([r for r, c in obs["records"].items() if c["outcome"] == "PASS"])
                self.assertFalse([r for r, c in obs["closure"].items() if c["outcome"] == "PASS"])

    def test_roster_ids_unique(self):
        ids = [c["id"] for c in C.ROSTER]
        self.assertEqual(len(ids), len(set(ids)))


if __name__ == "__main__":
    unittest.main()
