"""RLT-SDK-003: strict refusals of the export reader, and the versioned single-profile correspondence result.

Positive and negative controls come from rlt_rv.correspondence.controls on a real export (RLT001). Every
result built here is validated against the published schema by check_result."""

from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from rlt_rv.correspondence import CODES, ResultError, check_result, compare, correspond, schema
from rlt_rv.correspondence import controls as C
from rlt_rv.correspondence.lean4export import Digester, ExportError, read_export
from rlt_rv.correspondence.result import OUTCOMES_FORMAT, RESULT_LEVELS, result_digest
from rlt_rv.outcomes import load_spec

REPO = Path(__file__).resolve().parents[1]
FIX = REPO / "tests" / "data" / "correspondence" / "RLT001.ndjson"
HEAD = '{"meta":{"format":{"version":"3.1.0"}}}\n'
NAMES = '{"in":1,"str":{"pre":0,"str":"u"}}\n{"in":2,"str":{"pre":0,"str":"Foo"}}\n'
BODY = '{"il":1,"param":1}\n{"ie":0,"sort":1}\n'
AX = '{"axiom":{"isUnsafe":false,"levelParams":[1],"name":2,"type":0}}\n'
DEF = '{"def":{"all":[2],"hints":"abbrev","levelParams":[1],"name":2,"safety":"safe","type":0,"value":0}}\n'
GOOD = HEAD + NAMES + BODY + AX
GOOD_DEF = HEAD + NAMES + BODY + DEF
BOTH = ("strict", "kernel")


class Base(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.dir = Path(self.td.name)
        self.n = 0

    def tearDown(self):
        self.td.cleanup()

    def raw(self, text) -> Path:
        self.n += 1
        p = self.dir / f"x{self.n}.ndjson"
        p.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
        return p

    def lines(self, lines) -> Path:
        self.n += 1
        p = self.dir / f"x{self.n}.ndjson"
        C.dump(lines, p)
        return p

    def run_(self, right, profile, left=FIX, **kw):
        d = check_result(correspond(left, right, profile=profile, **kw))
        self.assertEqual(json.loads(json.dumps(d)), d)
        return d

    @staticmethod
    def row(d, name):
        return next(r for r in d["declarations"] if r["name"] == name)


class ReaderRefusals(Base):
    """Inputs the OXI-002 candidate accepted, or answered with an untyped exception."""

    CASES = {
        "duplicate key in an expression": (GOOD.replace('"sort":1', '"sort":0,"sort":1'), "AMBIGUOUS_IDENTITY"),
        "duplicate key in a declaration": (GOOD.replace('"type":0', '"type":9,"type":0'), "AMBIGUOUS_IDENTITY"),
        "boolean index": (GOOD.replace('"name":2', '"name":true'), "MALFORMED_EXPORT"),
        "float level reference": (GOOD + '{"ie":3,"const":{"name":2,"us":[1.0]}}\n', "MALFORMED_EXPORT"),
        "list as level reference": (GOOD + '{"ie":3,"const":{"name":2,"us":[[1]]}}\n', "MALFORMED_EXPORT"),
        "cyclic level": (GOOD + '{"il":5,"succ":6}\n{"il":6,"succ":5}\n', "MALFORMED_EXPORT"),
        "cyclic name": (GOOD + '{"in":7,"str":{"pre":8,"str":"a"}}\n{"in":8,"str":{"pre":7,"str":"a"}}\n', "MALFORMED_EXPORT"),
        "format given as a string": (GOOD.replace('{"version":"3.1.0"}', '"3.1.0"'), "UNSUPPORTED_FORMAT"),
        "undefined name in a name list": (GOOD_DEF.replace('"all":[2]', '"all":[99]'), "MALFORMED_EXPORT"),
        "string for a boolean": (GOOD.replace('"isUnsafe":false', '"isUnsafe":"no"'), "MALFORMED_EXPORT"),
        "unknown safety": (GOOD_DEF.replace('"safe"', '"sure"'), "MALFORMED_EXPORT"),
        "unknown hints": (GOOD_DEF.replace('"abbrev"', '{"regular":-1}'), "MALFORMED_EXPORT"),
        "repeated universe parameter": (GOOD.replace('"levelParams":[1]', '"levelParams":[1,1]'), "AMBIGUOUS_IDENTITY"),
        "non-canonical numeral": (GOOD + '{"ie":4,"natVal":"007"}\n', "MALFORMED_EXPORT"),
        "non-ASCII numeral": (GOOD + '{"ie":4,"natVal":"²"}\n', "MALFORMED_EXPORT"),
        "unpaired surrogate": (GOOD.replace('"Foo"', '"\\ud800"'), "MALFORMED_EXPORT"),
        "NaN": (GOOD + '{"ie":4,"mdata":{"data":NaN,"expr":0}}\n', "MALFORMED_EXPORT"),
        "runaway nesting": (GOOD + "[" * 100000 + "]" * 100000 + "\n", "MALFORMED_EXPORT"),
        "invalid UTF-8": (GOOD.encode() + b'{"in":9,"str":{"pre":0,"str":"\xff"}}\n', "MALFORMED_EXPORT"),
        "UTF-16 line": (GOOD.encode() + '{"in":9}'.encode("utf-16"), "MALFORMED_EXPORT"),
        "truncated last line": (GOOD[:-9], "MALFORMED_EXPORT"),
        "blank line": (GOOD + "\n", "MALFORMED_EXPORT"),
        "empty file": ("", "UNSUPPORTED_FORMAT"),
        "older format": (GOOD.replace("3.1.0", "2.0.0"), "UNSUPPORTED_FORMAT"),
        "constant declared twice": (GOOD + AX, "AMBIGUOUS_IDENTITY"),
        "index defined twice": (GOOD + '{"ie":0,"sort":0}\n', "AMBIGUOUS_IDENTITY"),
    }

    def test_refused_with_a_stable_code_on_either_side(self):
        ok = self.raw(GOOD)
        self.assertEqual(self.run_(ok, "strict", left=ok)["status"], "CORRESPONDS")
        for what, (text, code) in self.CASES.items():
            p = self.raw(text)
            for left, right, side in ((p, ok, "left"), (ok, p, "right")):
                with self.subTest(what, side=side):
                    d = self.run_(right, "strict", left=left)
                    self.assertEqual((d["status"], d["exit"], d["error"]["code"], d["error"]["side"]), ("REFUSED", 2, code, side))
                    self.assertEqual((d["inputs"], d["declarations"], d["summary"]), (None, [], None))

    def test_random_damage_never_escapes_as_another_exception(self):
        """Every one-token change of a small export is either read or refused with a code."""
        vals = [True, None, -1, 1.5, 99, "x", [], {}, [[]], {"regular": "a"}]
        recs = [json.loads(l) for l in (REPO / "src/rlt_rv/data/nanoda/IndexedProj.ndjson").read_text().splitlines()]

        def paths(x, at=()):
            if isinstance(x, (dict, list)):
                for k in (list(x) if isinstance(x, dict) else range(len(x))):
                    yield at + (k,)
                    yield from paths(x[k], at + (k,))

        tried = refused = 0
        for i, r in enumerate(recs):
            for j, path in enumerate(paths(r)):
                new = copy.deepcopy(recs)
                tgt = new[i]
                for k in path[:-1]:
                    tgt = tgt[k]
                tgt[path[-1]] = vals[(i + j) % len(vals)]
                p = self.dir / "fuzz.ndjson"
                C.dump(new, p)
                d = correspond(p, p, profile="kernel")  # any other exception fails the test
                tried += 1
                refused += d["status"] == "REFUSED"
        self.assertGreater(tried, 300)
        self.assertGreater(refused, tried // 2)

    def test_unreadable_input(self):
        d = self.run_(self.dir / "absent.ndjson", "kernel")
        self.assertEqual((d["status"], d["error"]["code"], d["error"]["side"]), ("REFUSED", "UNREADABLE_INPUT", "right"))
        self.assertNotIn(str(self.dir), json.dumps(d))  # no local path enters the document

    def test_long_chains_are_read(self):
        names = "".join('{"in":%d,"str":{"pre":%d,"str":"a"}}\n' % (i, i + 1 if i < 4999 else 0) for i in range(10, 5000))
        lvls = "".join('{"il":%d,"succ":%d}\n' % (i, i - 1 if i > 10 else 0) for i in range(10, 5000))
        p = self.raw(GOOD.replace('"sort":1', '"sort":4999') + names + lvls)
        for prof in BOTH:
            self.assertEqual(self.run_(p, prof, left=p)["status"], "CORRESPONDS")

    def test_real_exports_still_read(self):
        for f in sorted((REPO / "sdk/src/rlt_sdk/demos/data/lean").glob("*.ndjson")):
            with self.subTest(f.name):
                self.assertTrue(read_export(f).constants)


class SharedDisplayNames(Base):
    """`«A.rec»` and `A.rec` are different constants with one dotted rendering; both occur in real exports."""

    def export(self):
        return self.raw(HEAD + NAMES + BODY + '{"in":5,"str":{"pre":2,"str":"1"}}\n{"in":6,"num":{"pre":2,"i":1}}\n'
                        + AX.replace('"name":2', '"name":5') + AX.replace('"name":2', '"name":6'))

    def test_components_identify_them(self):
        p = self.export()
        d = self.run_(p, "strict", left=p)
        self.assertEqual([(r["name"], r["components"]) for r in d["declarations"]],
                         [("Foo.1", ["Foo", 1]), ("Foo.1", ["Foo", "1"])])
        legacy = compare(p, p)
        self.assertEqual({json.dumps(r["name_components"]) for r in legacy["declarations"]}, {'["Foo", 1]', '["Foo", "1"]'})
        one = self.run_(p, "strict", left=p, targets=['["Foo", "1"]'])
        self.assertEqual([r["components"] for r in one["declarations"]], [["Foo", "1"]])

    def test_outcomes_that_could_mean_either_are_refused(self):
        p = self.export()
        o = outcomes("export_replay", "oxilean", read_export(p).sha256, {"Foo.1": "PASS"})
        d = self.run_(p, "strict", left=p, left_outcomes=o, right_outcomes=o)
        self.assertEqual(d["error"]["code"], "AMBIGUOUS_IDENTITY")


class Controls(Base):
    def setUp(self):
        super().setUp()
        self.L = C.load(FIX)

    def both(self, lines, **kw):
        p = self.lines(lines)
        return {prof: self.run_(p, prof, **kw) for prof in BOTH}

    def test_positive_controls(self):
        for what, x in {"same": self.L, "renumbered": C.renumber(self.L, 3), "unshared": C.unshare(self.L, 200),
                        "both": C.renumber(C.unshare(self.L, 200), 7),
                        "header": C.set_meta(self.L, "lean.version", "4.37.0")}.items():
            for prof, d in self.both(x).items():
                with self.subTest(what, profile=prof):
                    self.assertEqual((d["status"], d["exit"], d["profile"]), ("CORRESPONDS", 0, prof))
                    self.assertEqual(d["scope"], {"selection": "all", "compared": 102, "not_compared": 0})
        self.assertEqual(d["inputs"]["meta"], "DIFFERENT")

    def test_strict_only_controls(self):
        for what, x in {"binder": C.rename_binder(self.L), "mdata": C.wrap_mdata(self.L, "RLT001.T1")}.items():
            r = self.both(x)
            with self.subTest(what):
                self.assertEqual((r["strict"]["status"], r["kernel"]["status"]), ("DIFFERS", "CORRESPONDS"))

    def test_negative_controls(self):
        for what, (x, name, level) in {
                "statement": (C.swap_field(self.L, "RLT001.T4", "RLT001.T5a", "type"), "RLT001.T4", "statement"),
                "proof": (C.swap_field(self.L, "RLT001.T4", "RLT001.T5a", "value"), "RLT001.T4", "body"),
                "axiom": (C.add_axiom_use(self.L, "RLT001.T4"), "RLT001.T4", "axioms")}.items():
            for prof, d in self.both(x).items():
                with self.subTest(what, profile=prof):
                    self.assertEqual((d["status"], d["exit"]), ("DIFFERS", 1))
                    self.assertEqual(self.row(d, name)["levels"][level], "DIFFERENT")
        self.assertEqual(self.row(d, "RLTControlAxiom")["levels"], {k: "ABSENT" for k in RESULT_LEVELS})
        self.assertEqual(self.row(d, "RLT001.T4")["axioms"]["right"], ["RLTControlAxiom"])

    def test_a_difference_below_a_target_is_not_hidden(self):
        """The target's own statement and proof are equal; what it rests on is not, under the requested profile."""
        dep = C.swap_field(self.L, "Nat.add_succ", "Nat.add_zero", "value")
        x = read_export(FIX)
        from rlt_rv.correspondence.lean4export import closure
        user = next(n for n in sorted(x.constants) if n[0] == "RLT001" and ("Nat", "add_succ") in closure(x, n)[0])
        user = ".".join(map(str, user))
        for prof, d in self.both(dep, targets=[user]).items():
            r = self.row(d, user)
            self.assertEqual((d["status"], r["levels"]["statement"], r["levels"]["body"], r["levels"]["closure"]),
                             ("DIFFERS", "IDENTICAL", "IDENTICAL", "DIFFERENT"))
            self.assertIn("Nat.add_succ", r["closure"]["different"])
        # a strict-only change below the target: the closure follows the profile
        md = self.both(C.wrap_mdata(self.L, "Nat.add_succ"), targets=[user])
        self.assertEqual((md["strict"]["status"], md["kernel"]["status"]), ("DIFFERS", "CORRESPONDS"))

    def test_incomplete_closure_is_not_established(self):
        x = C.remove_decl(self.L, "Nat.add_zero")
        p = self.lines(x)
        d = self.run_(p, "kernel", left=p)
        self.assertEqual((d["status"], d["exit"]), ("NOT_ESTABLISHED", 3))
        hit = [r for r in d["declarations"] if r["levels"]["closure"] == "NOT_ESTABLISHED"]
        self.assertTrue(hit)
        self.assertTrue(all(r["levels"]["axioms"] == "NOT_ESTABLISHED" and r["closure"]["missing_left"] for r in hit))

    def test_nothing_compared_is_not_established(self):
        empty = self.raw(HEAD)
        self.assertEqual(self.run_(empty, "strict", left=empty)["status"], "NOT_ESTABLISHED")
        self.assertEqual(self.run_(FIX, "strict", targets=[])["status"], "NOT_ESTABLISHED")

    def test_universe_parameter_names(self):
        a, b = self.raw(GOOD.replace('"sort":1', '"sort":0')), self.raw(GOOD.replace('"sort":1', '"sort":0').replace('"u"', '"v"'))
        self.assertEqual(self.run_(b, "strict", left=a)["status"], "DIFFERS")  # the parameter occurs only in levelParams
        self.assertEqual(self.run_(b, "kernel", left=a)["status"], "CORRESPONDS")
        self.assertEqual(compare(a, b)["diagnosis"]["class"], "KERNEL_PROFILE_IDENTICAL")


class LegacyDiagnosis(Base):
    def test_a_partial_comparison_does_not_explain_the_files(self):
        L = C.load(FIX)
        p = self.lines(C.swap_field(L, "RLT001.T4", "RLT001.T5a", "value"))
        m = compare(FIX, p, targets=["RLT001.T1"])["diagnosis"]["meaning"]
        self.assertIn("101 constant(s) outside the requested declarations were not compared", m)
        self.assertNotIn("byte difference", m)


def outcomes(basis, engine, sha, table, **over) -> dict:
    key = "export_sha256" if basis == "export_replay" else "source_sha256"
    return {"format": OUTCOMES_FORMAT, "basis": basis, "engine": engine, key: sha, "outcome_spec": load_spec().identity(),
            "outcomes": {k: {"outcome": v} for k, v in table.items()}, **over}


class Outcomes(Base):
    """Declaration outcomes stand beside the structure, with their basis, and never change the status."""

    def setUp(self):
        super().setUp()
        self.sha = read_export(FIX).sha256
        self.t = ["RLT001.T1", "RLT001.T4"]

    def go(self, l, r, **kw):
        return self.run_(FIX, "strict", targets=self.t, left_outcomes=l, right_outcomes=r, **kw)

    def test_same_export_replayed_by_two_engines(self):
        d = self.go(outcomes("export_replay", "oxilean", self.sha, {"RLT001.T1": "PASS", "RLT001.T4": "PASS"}),
                    outcomes("export_replay", "nanoda", self.sha, {"RLT001.T1": "PASS", "RLT001.T4": "FAIL", "Other": "PASS"}))
        self.assertEqual((d["outcomes"]["shared_export"], d["outcomes"]["comparable"]), (True, True))
        self.assertEqual([r["outcome"]["agreement"] for r in d["declarations"]], ["IDENTICAL", "DIFFERENT"])
        self.assertEqual(d["outcomes"]["unmatched"], {"left": 0, "right": 1})
        self.assertEqual(d["status"], "CORRESPONDS")  # structure only: a FAIL beside it changes nothing here

    def test_native_source_is_not_comparable_with_export_replay(self):
        d = self.go(outcomes("native_source", "lean", "a" * 64, {"RLT001.T1": "PASS", "RLT001.T4": "PASS"}),
                    outcomes("export_replay", "oxilean", self.sha, {"RLT001.T1": "PASS", "RLT001.T4": "PASS"}))
        self.assertEqual({r["outcome"]["agreement"] for r in d["declarations"]}, {"NOT_COMPARABLE"})
        self.assertEqual((d["outcomes"]["comparable"], d["outcomes"]["shared_export"]), (False, False))
        self.assertEqual(d["outcomes"]["left"]["binding"], "STATED")

    def test_bindings_are_enforced(self):
        ok = outcomes("export_replay", "oxilean", self.sha, {"RLT001.T1": "PASS"})
        bad = outcomes("export_replay", "oxilean", "b" * 64, {"RLT001.T1": "PASS"})
        self.assertEqual(self.go(ok, bad)["error"]["code"], "OUTCOME_BINDING_MISMATCH")
        src = self.raw("theorem x")
        import hashlib
        h = hashlib.sha256(b"theorem x").hexdigest()
        nat = outcomes("native_source", "lean", h, {"RLT001.T1": "PASS"})
        d = self.go(nat, nat, left_source=src, right_source=src)
        self.assertEqual((d["outcomes"]["left"]["binding"], d["inputs"]["source"]["bytes"]), ("VERIFIED", "IDENTICAL"))
        other = outcomes("native_source", "lean", "c" * 64, {"RLT001.T1": "PASS"})
        self.assertEqual(self.go(nat, other, left_source=src, right_source=src)["error"]["code"], "OUTCOME_BINDING_MISMATCH")

    def test_malformed_documents(self):
        ok = outcomes("export_replay", "oxilean", self.sha, {"RLT001.T1": "PASS"})
        relabelled = outcomes("native_source", "lean", "a" * 64, {"RLT001.T1": "PASS"})
        relabelled["basis"] = "export_replay"
        unknown = outcomes("export_replay", "oxilean", self.sha, {"RLT001.T1": "VERIFIED"})
        spec = dict(ok, outcome_spec=dict(ok["outcome_spec"], sha256="0" * 64))
        for what, bad in {"a source check relabelled as export replay": relabelled, "unknown outcome": unknown,
                          "altered specification": spec, "bare table": {"RLT001.T1": "PASS"}, "no basis": {k: v for k, v in ok.items()
                          if k != "basis"}, "extra field": dict(ok, note="x"), "flat outcome": dict(ok, outcomes={"RLT001.T1": "PASS"}),
                          "both digests": dict(ok, source_sha256="a" * 64)}.items():
            with self.subTest(what):
                self.assertEqual(self.go(ok, bad)["error"]["code"], "INVALID_OUTCOMES")
        p = self.raw(json.dumps(ok)[:-1] + ', "basis": "native_source"}')
        self.assertEqual(self.go(ok, p)["error"]["code"], "AMBIGUOUS_IDENTITY")


class ResultDocument(Base):
    def test_deterministic_and_path_free(self):
        a, b = self.lines(C.renumber(C.load(FIX), 3)), self.lines(C.renumber(C.load(FIX), 3))
        x, y = correspond(FIX, a, profile="strict"), correspond(FIX, b, profile="strict")
        self.assertEqual(x, y)
        self.assertNotIn(str(self.dir), json.dumps(x))

    def test_boundaries_are_in_every_document(self):
        for d in (correspond(FIX, FIX, profile="strict"), correspond(FIX, self.raw("{}"), profile="kernel")):
            self.assertEqual(d["boundaries"], {"definitional_equality": "NOT_ESTABLISHED", "proof_replay": "NOT_RUN",
                                               "source_fidelity": "NOT_ESTABLISHED", "physical_evidence": "NOT_ASSESSED"})
            vocabulary = json.dumps(d)
            for word in ("VERIFIED", "PASS", "ACCEPT"):
                self.assertNotIn(f'"{word}"', vocabulary)

    def test_altered_documents_are_detected(self):
        good = correspond(FIX, self.lines(C.swap_field(C.load(FIX), "RLT001.T4", "RLT001.T5a", "value")), profile="kernel")

        def alter(f, resign=True):
            d = copy.deepcopy(good)
            f(d)
            if resign:
                d["result_sha256"] = result_digest(d)
            return d

        def set_status(d):
            d.update(status="CORRESPONDS", exit=0)

        cases = {"status without digest": alter(set_status, resign=False), "status, digest recomputed": alter(set_status),
                 "boundary": alter(lambda d: d["boundaries"].update(proof_replay="PASS")),
                 "unknown field": alter(lambda d: d.update(verified=True)),
                 "unknown level": alter(lambda d: d["declarations"][0]["levels"].update(native="IDENTICAL")),
                 "exit": alter(lambda d: d.update(exit=0)), "boolean exit": alter(lambda d: d.update(exit=True)),
                 "row removed": alter(lambda d: d["declarations"].pop()),
                 "other version": alter(lambda d: d.update(format="rlt-rv/correspondence-result/2")),
                 "not an object": []}
        check_result(good)
        for what, d in cases.items():
            with self.subTest(what), self.assertRaises(ResultError):
                check_result(d)

    def test_published_schema(self):
        pub = REPO / "spec" / "correspondence-result-1.schema.json"
        self.assertEqual(json.loads(pub.read_text()), schema())
        self.assertEqual(pub.read_bytes(), (REPO / "src/rlt_rv/data/correspondence-result-1.schema.json").read_bytes())
        self.assertTrue(all(c.isupper() or c == "_" for k in CODES for c in k))

    def test_misuse_is_an_exception_not_a_result(self):
        for kw in ({"profile": "loose"}, {"profile": None}, {"profile": "strict", "left_outcomes": {}},
                   {"profile": "strict", "left_source": FIX}):
            with self.subTest(kw), self.assertRaises(ValueError):
                correspond(FIX, FIX, **kw)
        with self.assertRaises(TypeError):
            correspond(FIX, FIX)

    def test_targets(self):
        for t, code in ((["RLT001.Nope"], "TARGET_NOT_FOUND"), (["RLT001.T1", "RLT001.T1"], "DUPLICATE_TARGET"),
                        (["[1"], "TARGET_NOT_FOUND"), (['[["a"]]'], "TARGET_NOT_FOUND")):
            self.assertEqual(self.run_(FIX, "strict", targets=t)["error"]["code"], code)

    def test_command_line(self):
        def cli(*a):
            return subprocess.run([sys.executable, "-m", "rlt_rv.correspondence", *map(str, a)], capture_output=True, text=True,
                                  cwd=REPO)
        cp = cli(FIX, FIX, "--profile", "kernel")
        self.assertEqual(cp.returncode, 0, cp.stderr)
        self.assertEqual(check_result(json.loads(cp.stdout))["status"], "CORRESPONDS")
        self.assertEqual(cli(FIX, self.raw("{}"), "--profile", "kernel").returncode, 2)
        self.assertEqual(json.loads(cli(FIX, FIX).stdout)["format"], "rlt-rv/declaration-correspondence/1")


class DigestStability(Base):
    """Digests of the registered profiles, fixed at the OXI-002 candidate 8af8d0f."""

    def test_rlt001(self):
        import hashlib
        x = read_export(FIX)
        for prof, want in EXPECTED_DIGESTS.items():
            d = Digester(x, prof)
            h = hashlib.sha256()
            for n in sorted(x.constants, key=lambda t: tuple(map(str, t))):
                c = x.constants[n]
                h.update(json.dumps([list(n), d.header(c), d.statement(c), d.body(c)]).encode())
            self.assertEqual(h.hexdigest(), want, prof)


EXPECTED_DIGESTS = {"strict": "f92f55ee5e4dc3be368e8f8e6967699140a0f60c0d548c72a85cc9753cc1d0b9", "kernel": "22ea059b351920f249aae53310b51c603960083e3b32d4bfde7b056cde0ad8d6"}


if __name__ == "__main__":
    unittest.main()
