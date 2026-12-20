"""RLT-OXI-001 O2 harness tests (counted separately from the incumbent suites).

    python3 -m unittest discover -s docs/evidence/rlt-oxi-001-integration/o2/tests -v

Needs the accepted rlt-rv and rlt-sdk installed. The full registered control roster is run by controls.py;
here: registered constants against the accepted pins, the roster, the capture seam, rule equivalence between
the validator's specification rules and the accepted adapter, and a clean synthetic run end to end.
"""

from __future__ import annotations

import json
import random
import re
import sys
import tempfile
import unittest
from pathlib import Path

O2 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(O2))
CHECKOUT = O2.parents[3]

from o2study import registration as R  # noqa: E402
from o2study.corpus import load  # noqa: E402
from o2study.util import sha256_file  # noqa: E402


class Registered(unittest.TestCase):
    def test_constants_match_registration_001(self):
        text = (CHECKOUT / "docs" / "RLT-OXI-001-O2-REGISTRATION.md").read_text()
        for v in [R.ROSTER_SHA256, R.SPEC["sha256"], R.LEAN_RELEASE_SHA256, R.RLT_ROOT_COMMIT,
                  *(i["executable_sha256"] for i in R.IDENTITIES.values()), R.IDENTITIES[R.OXILEAN]["provenance_sha256"],
                  R.IDENTITIES[R.OXILEAN]["source_commit"], R.IDENTITIES[R.OXILEAN]["lean4export_commit"],
                  R.IDENTITIES[R.NANODA]["nanoda_commit"], R.IDENTITIES[R.NANODA]["nanoda_tree"],
                  R.IDENTITIES[R.NANODA_PATCHED]["nanoda_tree"], *(s["sha256"] for s in R.NATIVE_SOURCES)]:
            self.assertIn(v, text)
        self.assertIn("900 s wall time and 4096 MiB", text)
        self.assertIn("512 MiB thread stack", text)

    def test_constants_match_accepted_pins(self):
        from rlt_rv.backends import nanoda
        from rlt_sdk import _pins
        self.assertEqual((R.IDENTITIES[R.NANODA]["nanoda_commit"], R.IDENTITIES[R.NANODA]["nanoda_tree"],
                          R.IDENTITIES[R.NANODA_PATCHED]["nanoda_tree"]), (nanoda.COMMIT, nanoda.TREE, nanoda.PATCHED_TREE))
        ox = R.IDENTITIES[R.OXILEAN]
        self.assertEqual((ox["version"], ox["source_commit"], ox["lean4export_commit"], ox["rust_toolchain"]),
                         (_pins.OXILEAN_VERSION, _pins.OXILEAN_SOURCE_COMMIT, _pins.OXILEAN_LEAN4EXPORT_COMMIT, _pins.OXILEAN_RUST_TOOLCHAIN))
        self.assertEqual(nanoda.ENGINE["patched-candidate"], R.NANODA_PATCHED)

    def test_accepted_adapter_unchanged_in_checkout(self):
        for rel, want in R.ADAPTER_SHA256.items():
            self.assertEqual(sha256_file(CHECKOUT / "src" / rel), want, rel)
        for rel, want in R.SDK_SHA256.items():
            self.assertEqual(sha256_file(CHECKOUT / "sdk" / "src" / rel), want, rel)
        self.assertEqual(sha256_file(CHECKOUT / "spec" / "verification-outcomes.json"), R.SPEC["sha256"])

    def test_installed_adapter_is_accepted(self):
        from o2study.identity import installed_files
        self.assertEqual(installed_files()[1], [])


class Roster(unittest.TestCase):
    def test_frozen_corpus_loads(self):
        _doc, entries = load(CHECKOUT)
        self.assertEqual(len(entries), 15)
        self.assertEqual(sum(len(e.records) for e in entries), 263)
        self.assertEqual(sum(len(r["members"]) for e in entries for r in e.records), 432)
        self.assertEqual(sum(len(e.aliases) for e in entries), 2)
        self.assertEqual({e.lean_version for e in entries}, set(R.LEAN_VERSIONS))

    def test_registered_cases_are_in_the_roster(self):
        from rlt_rv.backends import nanoda
        shas = {e.sha256 for e in load(CHECKOUT)[1]}
        self.assertEqual(len(nanoda.CASES), 7)
        self.assertTrue({c["sha256"] for c in nanoda.CASES} <= shas)


class Seam(unittest.TestCase):
    def test_result_passes_through_unchanged(self):
        from rlt_rv.backends import engines
        from o2study.capture import seam
        calls, sentinel = [], {"started": False, "error": "x"}
        acc = engines.run_backend
        import o2study.capture as cap
        engines.run_backend = lambda argv, *, wall_timeout_s, memory_mib: sentinel
        try:
            with seam(R.OXILEAN, calls):
                got = engines.run_backend(["a", "b"], wall_timeout_s=1, memory_mib=1)
            self.assertIs(got, sentinel)
            self.assertEqual(len(calls), 1)
        finally:
            engines.run_backend = acc
        self.assertIs(engines.run_backend, acc)
        self.assertTrue(cap)

    def test_worker_uses_the_accepted_run_backend(self):
        from rlt_rv.backends import engines, oxilean
        self.assertIs(engines.run_backend, oxilean.run_backend)


class Rules(unittest.TestCase):
    """The validator's specification rules equal the accepted closure and row-class functions."""

    def test_random_cells(self):
        from rlt_rv.backends import engines, lean_export
        from o2study.validate import class_rule, closure_rule
        order = list(engines.spec().doc["closure_rule"]["otherwise"])
        sub = engines.spec().doc["subkinds"]
        rng = random.Random(20261220)
        exp = lean_export.read(CHECKOUT / "sdk/src/rlt_sdk/demos/data/lean/simple_add.challenge-wrong.ndjson")
        recs = [r for r, _ in exp.records]
        choices = [(o, s) for o in engines.spec().doc["outcomes"] for s in ([None] + [x for x in sub[o] if x != "undeclared_constant"])]
        for _ in range(400):
            runs = []
            for eng in ("oxilean", "nanoda"):
                cells = {}
                for r in recs:
                    o, s = rng.choice(choices) if rng.random() < 0.3 else ("PASS", None)
                    cells[r] = engines.cell(o, None, None, s)
                runs.append(engines.EngineRun(eng, "completed", "", cells))
            acc = {r.engine: engines.closure_outcomes(exp, r) for r in runs}
            for rec in recs:
                mine = {r.engine: closure_rule(exp, r.records, rec, order) for r in runs}
                self.assertEqual(mine, {e: acc[e][rec] for e in acc})
                cells = {r.engine: r.records[rec] for r in runs}
                self.assertEqual(class_rule(cells, mine), engines.classify(cells, mine))


class EndToEnd(unittest.TestCase):
    def test_clean_synthetic_run_validates(self):
        from o2study.runner import run
        from o2study.synthetic import prepare
        from o2study.validate import validate
        d = Path(tempfile.mkdtemp(prefix="o2-test-"))
        sd = prepare(d / "s", load(CHECKOUT)[1])
        doc = run(d / "e", root=CHECKOUT, synthetic_dir=sd, timeout_s=5)
        self.assertEqual(doc["status"], "COMPLETE")
        rep = validate(d / "e", root=CHECKOUT, synthetic=True)
        self.assertEqual((rep["exit"], rep["problems"]), (0, []))
        live = validate(d / "e", root=CHECKOUT, synthetic=False)
        self.assertEqual(live["exit"], 1)
        tsv = (d / "e" / "matrix-primary.tsv").read_text().splitlines()
        self.assertEqual(len(tsv), 264)
        self.assertTrue(all(re.fullmatch(r"[0-9a-f]{64}", ln.split("\t")[1]) for ln in tsv[1:]))
        obs = json.loads((d / "e" / "observations" / "07-nanoda" / "observation.json").read_text())
        self.assertEqual(len(obs["raw_members"]), 44)  # ProjRecIndexed: every member emission kept


if __name__ == "__main__":
    unittest.main()
