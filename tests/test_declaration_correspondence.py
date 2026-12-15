"""RLT-OXI-002 obligation C: declaration correspondence and its registered canonicalization.

Controls that must be invisible to the structural levels (index renumbering, record order,
sharing) are tested apart from controls that must be detected (binder names and mdata under the
strict profile only; statement, proof, dependency and axiom changes under both), and from the
refusals (malformed input, missing declarations, ambiguous identities).
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from rlt_rv.correspondence import ExportError, compare, load_outcomes, read_export
from rlt_rv.correspondence import controls as C
from rlt_rv.correspondence.compare import main as cli_main
from rlt_rv.correspondence.lean4export import closure

FIX = Path(__file__).resolve().parent / "data" / "correspondence" / "RLT001.ndjson"
FIX_SHA = "8a745f90fc1067286d0e74908f75de93ad61d508b93542e42be06457da0d2288"


class Base(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.dir = Path(self.td.name)
        self.lines = C.load(FIX)

    def tearDown(self):
        self.td.cleanup()

    def write(self, lines, name="r.ndjson") -> Path:
        p = self.dir / name
        C.dump(lines, p)
        return p

    def raw(self, text: str, name="raw.ndjson") -> Path:
        p = self.dir / name
        p.write_text(text, encoding="utf-8")
        return p

    def cmp(self, right_lines, **kw):
        return compare(FIX, self.write(right_lines), **kw)

    @staticmethod
    def row(doc, name):
        return next(r for r in doc["declarations"] if r["name"] == name)


class TestFixture(Base):
    def test_fixture_identity(self):
        x = read_export(FIX)
        self.assertEqual(x.sha256, FIX_SHA)
        self.assertEqual((x.records, len(x.constants)), (81, 102))

    def test_byte_identical(self):
        d = compare(FIX, FIX)
        self.assertEqual(d["diagnosis"]["class"], "BYTE_IDENTICAL")

    def test_report_is_deterministic(self):
        a = json.dumps(compare(FIX, self.write(C.renumber(self.lines, 3))), sort_keys=True)
        b = json.dumps(compare(FIX, self.write(C.renumber(self.lines, 3), "s.ndjson")), sort_keys=True)
        self.assertEqual(a, b)


class TestInvisibleControls(Base):
    """Index renumbering, record order and sharing change bytes, never structure."""

    def assert_structurally_identical(self, d):
        self.assertEqual(d["files"]["export"]["bytes"], "DIFFERENT")
        self.assertEqual(d["diagnosis"]["class"], "STRUCTURALLY_IDENTICAL_STRICT", d["summary"])
        for level in ("declaration", "header", "statement_strict", "statement_kernel", "body_strict", "body_kernel",
                      "closure", "axioms"):
            self.assertEqual(set(d["summary"][level]) - {"IDENTICAL", "NOT_APPLICABLE"}, set(), level)

    def test_renumbered_and_reordered(self):
        for seed in (1, 2, 3):
            with self.subTest(seed=seed):
                self.assert_structurally_identical(self.cmp(C.renumber(self.lines, seed)))

    def test_unshared(self):
        self.assert_structurally_identical(self.cmp(C.unshare(self.lines, 200)))

    def test_unshared_then_renumbered(self):
        self.assert_structurally_identical(self.cmp(C.renumber(C.unshare(self.lines, 200), 7)))


class TestMetaHeader(Base):
    def test_meta_version_only(self):
        # the RLT-OXI-002 cross-environment difference: the exporter's Lean version string in the header
        d = self.cmp(C.set_meta(self.lines, "lean.version", "4.37.0"))
        self.assertEqual(d["files"]["export"]["meta"], "DIFFERENT")
        self.assertEqual(d["diagnosis"]["class"], "META_HEADER_ONLY")
        d = self.cmp(C.renumber(C.set_meta(self.lines, "lean.version", "4.37.0"), 5))
        self.assertEqual(d["diagnosis"]["class"], "META_HEADER_ONLY")


class TestDetectedControls(Base):
    def test_binder_name_strict_only(self):
        d = self.cmp(C.rename_binder(self.lines))
        self.assertEqual(d["diagnosis"]["class"], "KERNEL_PROFILE_IDENTICAL")
        s = d["summary"]
        self.assertGreater(s["statement_strict"].get("DIFFERENT", 0) + s["body_strict"].get("DIFFERENT", 0), 0)
        self.assertNotIn("DIFFERENT", s["statement_kernel"])
        self.assertNotIn("DIFFERENT", s["body_kernel"])

    def test_mdata_strict_only(self):
        d = self.cmp(C.wrap_mdata(self.lines, "RLT001.T1"))
        r = self.row(d, "RLT001.T1")["levels"]
        self.assertEqual((r["statement_strict"], r["statement_kernel"]), ("DIFFERENT", "IDENTICAL"))

    def test_changed_statement(self):
        d = self.cmp(C.swap_field(self.lines, "RLT001.T4", "RLT001.T5a", "type"))
        r = self.row(d, "RLT001.T4")["levels"]
        self.assertEqual((r["statement_strict"], r["statement_kernel"], r["body_kernel"]),
                         ("DIFFERENT", "DIFFERENT", "IDENTICAL"))
        self.assertEqual(d["diagnosis"]["class"], "STRUCTURAL_DIFFERENCES")
        self.assertEqual(self.row(d, "RLT001.T5a")["levels"]["statement_kernel"], "IDENTICAL")

    def test_changed_proof(self):
        d = self.cmp(C.swap_field(self.lines, "RLT001.T4", "RLT001.T5a", "value"))
        r = self.row(d, "RLT001.T4")["levels"]
        self.assertEqual((r["statement_kernel"], r["body_strict"], r["body_kernel"]), ("IDENTICAL", "DIFFERENT", "DIFFERENT"))

    def test_changed_dependency(self):
        x = read_export(FIX)
        dep = ("Nat", "add_succ")
        users = sorted(n for n in x.constants if n != dep and dep in closure(x, n)[0])
        self.assertTrue(users)
        d = self.cmp(C.swap_field(self.lines, "Nat.add_succ", "Nat.add_zero", "value"))
        self.assertEqual(self.row(d, "Nat.add_succ")["levels"]["body_kernel"], "DIFFERENT")
        for n in users:
            r = self.row(d, ".".join(map(str, n)))
            self.assertEqual(r["levels"]["closure"], "DIFFERENT", r["name"])
            self.assertIn("Nat.add_succ", r["closure_members_different"])
            if n[0] == "RLT001":
                self.assertEqual((r["levels"]["statement_kernel"], r["levels"]["body_kernel"]), ("IDENTICAL", "IDENTICAL"))

    def test_added_axiom(self):
        d = self.cmp(C.add_axiom_use(self.lines, "RLT001.T4"))
        r = self.row(d, "RLT001.T4")
        self.assertEqual((r["levels"]["axioms"], r["levels"]["body_kernel"], r["levels"]["closure"]),
                         ("DIFFERENT", "DIFFERENT", "DIFFERENT"))
        self.assertIn("RLTControlAxiom", r["axioms"]["right"])
        self.assertEqual(d["diagnosis"]["class"], "CONSTANT_SETS_DIFFER")
        self.assertEqual(self.row(d, "RLTControlAxiom")["absent_on"], "left")

    def test_removed_dependency_makes_closure_not_established(self):
        d = self.cmp(C.remove_decl(self.lines, "Nat.add_zero"))
        self.assertEqual(self.row(d, "Nat.add_zero")["levels"]["declaration"], "ABSENT")
        hit = [r for r in d["declarations"] if r["levels"]["closure"] == "NOT_ESTABLISHED"]
        self.assertTrue(hit)
        for r in hit:
            self.assertIn("Nat.add_zero", r["closure_missing"]["right"])
            self.assertEqual(r["levels"]["axioms"], "NOT_ESTABLISHED")


UNIV = ('{"meta":{"format":{"version":"3.1.0"}}}\n{"in":1,"str":{"pre":0,"str":"%s"}}\n'
        '{"in":2,"str":{"pre":0,"str":"Foo"}}\n{"il":1,"param":1}\n{"ie":0,"sort":1}\n'
        '{"axiom":{"isUnsafe":false,"levelParams":[1],"name":2,"type":0}}\n')


class TestUniverseNames(Base):
    def test_universe_alpha_renaming_kernel_only(self):
        d = compare(self.raw(UNIV % "u", "a.ndjson"), self.raw(UNIV % "v", "b.ndjson"))
        r = self.row(d, "Foo")["levels"]
        self.assertEqual((r["header"], r["statement_kernel"], r["statement_strict"]), ("IDENTICAL", "IDENTICAL", "DIFFERENT"))
        self.assertEqual(d["diagnosis"]["class"], "KERNEL_PROFILE_IDENTICAL")


class TestRefusals(Base):
    def refused(self, text: str):
        with self.assertRaises(ExportError):
            read_export(self.raw(text))

    def test_malformed_inputs(self):
        good = UNIV % "u"
        bad = {
            "not json": good + "{oops\n",
            "no header": good.split("\n", 1)[1],
            "second header": good + '{"meta":{"format":{"version":"3.1.0"}}}\n',
            "old format": good.replace('"3.1.0"', '"2.0.0"'),
            "unknown record": good + '{"theorem":{}}\n',
            "unknown expression": good + '{"ie":9,"fvar":1}\n',
            "extra field": good.replace('"isUnsafe":false,', '"isUnsafe":false,"extra":1,'),
            "dangling expression": good.replace('"type":0', '"type":7'),
            "dangling name": good.replace('"name":2', '"name":9'),
            "duplicate index": good + '{"ie":0,"sort":0}\n',
            "reserved name index": good + '{"in":0,"str":{"pre":0,"str":"x"}}\n',
            "cyclic expression": good + '{"ie":5,"app":{"fn":5,"arg":0}}\n',
            "bad binder info": good + '{"ie":6,"lam":{"binderInfo":"weird","body":0,"name":1,"type":0}}\n',
            "ambiguous identity": good + '{"axiom":{"isUnsafe":false,"levelParams":[1],"name":2,"type":0}}\n',
        }
        for what, text in bad.items():
            with self.subTest(what):
                self.refused(text)

    def test_requested_declaration_absent_from_both(self):
        with self.assertRaises(ExportError):
            compare(FIX, FIX, targets=["RLT001.NoSuchTheorem"])
        with self.assertRaises(ExportError):
            compare(FIX, FIX, targets=["RLT001.T1", "RLT001.T1"])

    def test_cli_refuses_with_exit_2(self):
        self.assertEqual(cli_main([str(FIX), str(self.raw("{}\n"))]), 2)

    def test_unknown_outcome_refused(self):
        p = self.dir / "o.json"
        p.write_text(json.dumps({"RLT001.T1": "VERIFIED"}))
        with self.assertRaises(ValueError):
            load_outcomes(p)


class TestNativeLevel(Base):
    def test_native_outcomes_kept_apart(self):
        a, b = self.dir / "a.json", self.dir / "b.json"
        a.write_text(json.dumps({"RLT001.T1": "PASS", "RLT001.T4": "PASS"}))
        b.write_text(json.dumps({"RLT001.T1": "PASS", "RLT001.T4": {"outcome": "TIMEOUT"}}))
        d = compare(FIX, FIX, targets=["RLT001.T1", "RLT001.T4", "RLT001.T5a"], native=(load_outcomes(a), load_outcomes(b)))
        st = {r["name"]: r["levels"]["native"] for r in d["declarations"]}
        self.assertEqual(st, {"RLT001.T1": "IDENTICAL", "RLT001.T4": "DIFFERENT", "RLT001.T5a": "ABSENT"})
        # structural identity does not turn into a verification result
        self.assertEqual(self.row(d, "RLT001.T4")["levels"]["statement_kernel"], "IDENTICAL")

    def test_without_outcomes_native_is_not_run(self):
        d = compare(FIX, FIX)
        self.assertEqual(set(d["summary"]["native"]), {"NOT_RUN"})


if __name__ == "__main__":
    unittest.main()
