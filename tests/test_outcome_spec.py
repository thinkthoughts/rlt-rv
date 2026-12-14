"""spec/verification-outcomes.json: unknown outcomes, missing definitions and unannounced vocabulary
changes cannot silently alter verification results; evidence is read under its own version."""

from __future__ import annotations

import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from rlt_rv import outcomes as O
from rlt_rv.backends import engines as E

REPO = Path(__file__).resolve().parents[1]
SPEC = REPO / "spec" / "verification-outcomes.json"


def write(doc, raw=None) -> Path:
    td = tempfile.mkdtemp()
    p = Path(td) / "spec.json"
    p.write_bytes(raw if raw is not None else json.dumps(doc, indent=1).encode())
    return p


class Published(unittest.TestCase):
    def test_current_file_is_published_and_identical_everywhere(self):
        s = O.load_spec(SPEC)
        self.assertEqual(s.version, O.CURRENT_VERSION)
        self.assertEqual(s.sha256, O.PINNED[s.version])
        raw = SPEC.read_bytes()
        self.assertEqual(raw, (REPO / "spec" / "history" / f"verification-outcomes-{s.version}.json").read_bytes())
        self.assertEqual(raw, (REPO / "src" / "rlt_rv" / "data" / f"verification-outcomes-{s.version}.json").read_bytes())

    def test_every_published_version_is_kept_with_its_digest(self):
        for v, d in O.PINNED.items():
            p = REPO / "spec" / "history" / f"verification-outcomes-{v}.json"
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(), d, v)
            self.assertEqual(O.load_spec(version=v).sha256, d)

    def test_engine_neutral(self):
        doc = json.loads(SPEC.read_text())
        normative = json.dumps({k: v for k, v in doc.items() if k != "provenance"}).lower()
        for engine in ("oxilean", "nanoda", "lean4", "lean "):
            self.assertNotIn(engine, normative)


class Refusals(unittest.TestCase):
    def base(self):
        return json.loads(SPEC.read_text())

    def refused(self, doc=None, raw=None):
        with self.assertRaises(O.SpecError):
            O.load_spec(write(doc, raw))

    def test_any_byte_change_without_a_new_version(self):
        raw = SPEC.read_bytes()
        self.refused(raw=raw.replace(b"explicitly rejects the proof", b"rejects the proof"))
        self.refused(raw=raw + b" ")

    def test_unknown_outcome(self):
        d = self.base()
        d["outcomes"]["PARTIAL"] = "some declarations verified"
        self.refused(d)

    def test_missing_outcome_or_definition(self):
        d = self.base()
        del d["outcomes"]["TIMEOUT"]
        self.refused(d)
        d = self.base()
        d["outcomes"]["FAIL"] = " "
        self.refused(d)
        d = self.base()
        del d["subkind_definitions"]["missing_evidence"]
        self.refused(d)
        d = self.base()
        d["row_classes"][0]["definition"] = ""
        self.refused(d)

    def test_reordered_or_renamed_classes_and_changed_rules(self):
        d = self.base()
        d["row_classes"][0], d["row_classes"][1] = d["row_classes"][1], d["row_classes"][0]
        self.refused(d)
        d = self.base()
        d["row_classes"][0]["kind"] = "coverage"  # a disagreement re-labelled as a coverage difference
        self.refused(d)
        d = self.base()
        d["closure_rule"]["otherwise"] = ["NOT_RUN", "ERROR", "UNSUPPORTED", "TIMEOUT"]
        self.refused(d)
        d = self.base()
        d["subkinds"]["UNSUPPORTED"].append("maybe")
        self.refused(d)

    def test_unpublished_version(self):
        d = self.base()
        d["version"] = "1.1.0"
        self.refused(d)

    def test_internal_consistency_is_checked_even_for_a_pinned_digest(self):
        # if a pinned digest ever described an inconsistent file, validation still refuses it
        d = self.base()
        d["outcomes"]["PARTIAL"] = "x"
        raw = json.dumps(d).encode()
        saved = dict(O.PINNED)
        try:
            O.PINNED["1.0.0"] = hashlib.sha256(raw).hexdigest()
            self.refused(raw=raw)
        finally:
            O.PINNED.clear()
            O.PINNED.update(saved)


class UseSites(unittest.TestCase):
    def test_unknown_outcome_cannot_enter_a_cell_or_a_row(self):
        with self.assertRaises(O.SpecError):
            E.cell("PARTIAL")
        with self.assertRaises(O.SpecError):
            E.cell("UNSUPPORTED", subkind="maybe")
        good = E.cell("PASS", "verified")
        forged = {"outcome": "VERIFIED", "native_verdict": "verified", "diagnostic": None}
        with self.assertRaises(O.SpecError):
            E.classify({"a": good, "b": forged}, {"a": {"outcome": "PASS"}, "b": {"outcome": "PASS"}})

    def test_classes_come_from_the_spec(self):
        s = E.spec()
        self.assertEqual(E.ROW_CLASSES, s.row_classes)
        self.assertEqual(E.OUTCOMES, s.outcomes)
        self.assertTrue(s.is_disagreement("kernel_disagreement"))
        self.assertFalse(any(s.is_disagreement(c) for c in s.row_classes if c != "kernel_disagreement"))


class ReportGenerator(unittest.TestCase):
    def doc(self):
        return {"outcome_spec": O.load_spec().identity(),
                "row_classes": {"agree_pass": 3, "coverage_difference": 1, "kernel_disagreement": 0},
                "cell_outcomes": {"x": {"PASS": 3, "UNSUPPORTED": 1}},
                "register": [{"entry": "e", "record": "r", "class": "coverage_difference",
                              "cells": {"x": {"outcome": "UNSUPPORTED", "subkind": "feature", "native_verdict": "unsupported", "diagnostic": "d"}},
                              "closure": {"x": {"outcome": "UNSUPPORTED", "subkind": "feature"}}}]}

    def test_renders_under_the_recorded_version(self):
        from rlt_rv.outcome_report import render
        md = render(self.doc())
        self.assertIn(O.PINNED["1.0.0"], md)
        self.assertIn("Kernel disagreements: **0**", md)

    def test_refuses_unknown_or_mismatched_vocabulary(self):
        from rlt_rv.outcome_report import render
        for mutate in (lambda d: d["row_classes"].update(partial_agreement=1),
                       lambda d: d["cell_outcomes"]["x"].update(MAYBE=1),
                       lambda d: d["register"][0]["cells"]["x"].update(outcome="VERIFIED"),
                       lambda d: d["outcome_spec"].update(sha256="0" * 64),
                       lambda d: d["outcome_spec"].update(version="0.9.0"),
                       lambda d: d.pop("outcome_spec")):
            d = copy.deepcopy(self.doc())
            mutate(d)
            with self.subTest(d=str(mutate)), self.assertRaises(O.SpecError):
                render(d)


class Assessments(unittest.TestCase):
    def test_adapter_report_records_the_spec(self):
        from rlt_rv.backends import oxilean
        rep = oxilean.verify({"format": "x"})
        self.assertEqual(rep["outcome_spec"], O.load_spec().identity())


if __name__ == "__main__":
    unittest.main()
