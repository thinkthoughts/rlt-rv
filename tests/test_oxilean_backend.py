"""RLT-OXI-001: the OxiLean backend adapter (rlt_rv.backends.oxilean) and RLT's lean4export reader.

Most tests need no OxiLean: a stub executable replays genuine oxilean-verify 0.1.7 reports
(tests/data/oxilean, captured from the registered build on the demo exports) and damages
them in registered ways. Tests against the live binary run when RLT_SDK_OXILEAN_VERIFY (and
its build provenance) are set, and are skipped otherwise.
"""

from __future__ import annotations

import copy
import json
import os
import stat
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

from rlt_rv.backends import lean_export
from rlt_rv.backends import oxilean as ox

REPO = Path(__file__).resolve().parents[1]
DATA = REPO / "tests" / "data" / "oxilean"
LEAN = REPO / "sdk" / "src" / "rlt_sdk" / "demos" / "data" / "lean"
STD = ["propext", "Classical.choice", "Quot.sound"]
L4E = "0b77e12952ad39077d80d8bd6b66d601f225c321"
SRC = {"repository": "https://github.com/thinkthoughts/oxilean", "commit": "906967a92fe89636fbf6c03b4baba748c0d30345",
       "cargo_lock_sha256": "7a4e22b0d38ae539912aac04c33d82465f021f342ac673616ee5bc5e365c6a13", "rust_toolchain": "1.97.0"}

STUB = textwrap.dedent('''\
    #!{python}
    import json, os, sys, time
    a = sys.argv[1:]
    data = {data!r}
    if a[:1] == ["--version"]:
        sys.stdout.write(open(os.path.join(data, "version.txt")).read()); sys.exit(0)
    plan = json.load(open(os.environ["RLT_OXI_STUB_PLAN"]))
    if plan.get("sleep"):
        time.sleep(plan["sleep"])
    sys.stdout.write(plan["stdout"]); sys.stderr.write(plan.get("stderr", "")); sys.exit(plan["exit"])
''')


def sha(p) -> str:
    return ox.sha256_file(p)


class StubCase(unittest.TestCase):
    """A stub oxilean-verify whose output each test chooses."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        t = Path(cls.tmp.name)
        cls.stub = t / "oxilean-verify"
        cls.stub.write_text(STUB.format(python=sys.executable, data=str(DATA)))
        cls.stub.chmod(cls.stub.stat().st_mode | stat.S_IXUSR)
        cls.plan = t / "plan.json"
        os.environ["RLT_OXI_STUB_PLAN"] = str(cls.plan)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
        os.environ.pop("RLT_OXI_STUB_PLAN", None)

    def backend(self, **over):
        b = {"executable": str(self.stub), "sha256": sha(self.stub), "version": "0.1.7", "lean4export_commit": L4E,
             "source": dict(SRC)}
        b.update(over)
        return b

    def request(self, export, *, challenge=None, targets=("simple_add",), **over):
        r = {"format": ox.REQUEST_FORMAT, "backend": self.backend(),
             "export": {"path": str(LEAN / export), "sha256": sha(LEAN / export)},
             "targets": [{"name": t} for t in targets], "permitted_axioms": list(STD)}
        if challenge:
            r["challenge"] = {"path": str(LEAN / challenge), "sha256": sha(LEAN / challenge)}
        r.update(over)
        return r

    def run_with(self, req, report, exit_code, *, mutate=None, raw=None, sleep=0):
        doc = json.loads((DATA / report).read_text()) if report else None
        if mutate:
            mutate(doc)
        self.plan.write_text(json.dumps({"stdout": raw if raw is not None else json.dumps(doc), "exit": exit_code,
                                         "sleep": sleep}))
        return ox.verify(req)

    @staticmethod
    def status(rep, key, target="simple_add"):
        if key in rep["requirements"]:
            return rep["requirements"][key]["status"]
        return rep["targets"].get(target, {}).get(key, {}).get("status")


class ReaderTests(unittest.TestCase):
    def test_reads_demo_exports(self):
        e = lean_export.read(LEAN / "simple_add.solution.ndjson")
        self.assertEqual(e.format_version, "3.1.0")
        self.assertEqual(len(e.records), 23)
        self.assertIn("simple_add", e.declarations)
        names, missing = e.closure({"simple_add"})
        self.assertFalse(missing)
        self.assertIn("instAddNat", names)

    def test_statement_digests_separate_text_from_meaning(self):
        sol = lean_export.read(LEAN / "simple_add.solution.ndjson")
        ok = lean_export.read(LEAN / "simple_add.challenge.ndjson")
        wrong = lean_export.read(LEAN / "simple_add.challenge-wrong.ndjson")
        redef = lean_export.read(LEAN / "simple_add.challenge-redefined.ndjson")
        d = lambda e: e.statement_closure_sha256("simple_add")[0]
        self.assertEqual(d(sol), d(ok))
        self.assertNotEqual(d(sol), d(wrong))
        self.assertEqual(sol.declarations["simple_add"].statement_sha256, redef.declarations["simple_add"].statement_sha256)
        self.assertNotEqual(d(sol), d(redef))  # same type expression, a dependency differs

    def test_admitted_proof_axiom_found(self):
        e = lean_export.read(LEAN / "simple_add.admitted.ndjson")
        names, _ = e.closure({"simple_add"})
        self.assertIn("sorryAx", e.axioms_in(names))

    def test_flat_and_hierarchical_names_are_distinct(self):
        e = lean_export.read(LEAN / "upstream.RecRuleJunk.ndjson")
        self.assertIn("T.rec", e.declarations)

    def test_fails_closed(self):
        src = (LEAN / "simple_add.solution.ndjson").read_bytes()
        lines = src.splitlines(keepends=True)
        bad = {
            "truncated": src[:-20],
            "dangling": src.replace(b'"value":490}', b'"value":999999}'),
            "duplicate index": b"".join(lines[:40] + [lines[39]] + lines[40:]),
            "no meta": b"".join(lines[1:]),
            "future format": src.replace(b'"format":{"version":"3.1.0"}', b'"format":{"version":"4.0.0"}'),
            "unknown record": src + b'{"theorem2":{}}\n',
            "duplicate declaration": src + lines[-1],
        }
        with tempfile.TemporaryDirectory() as td:
            for k, data in bad.items():
                p = Path(td) / "x.ndjson"
                p.write_bytes(data)
                with self.subTest(k), self.assertRaises(lean_export.ExportError):
                    lean_export.read(p)


class RequestTests(unittest.TestCase):
    def base(self):
        return {"format": ox.REQUEST_FORMAT,
                "backend": {"executable": "/x", "sha256": "0" * 64, "version": "0.1.7", "lean4export_commit": L4E, "source": dict(SRC)},
                "export": {"path": "e.ndjson", "sha256": "1" * 64}, "targets": [{"name": "t"}], "permitted_axioms": list(STD)}

    def test_valid(self):
        self.assertEqual(ox.validate_request(self.base()), [])

    def test_refusals(self):
        cases = {
            "unknown field": lambda r: r.update(extra=1),
            "sorry permitted": lambda r: r["permitted_axioms"].append("sorryAx"),
            "no targets": lambda r: r.update(targets=[]),
            "duplicate targets": lambda r: r.update(targets=[{"name": "t"}, {"name": "t"}]),
            "bad digest": lambda r: r["export"].update(sha256="xyz"),
            "missing source": lambda r: r["backend"].pop("source"),
            "bad fuel": lambda r: r.update(limits={"decl_fuel": "2^99"}),
            "both statement sources": lambda r: (r.update(challenge={"path": "c", "sha256": "2" * 64}),
                                                 r["targets"][0].update(statement_closure_sha256="3" * 64)),
            "wrong format": lambda r: r.update(format="other/1"),
        }
        for k, f in cases.items():
            r = self.base()
            f(r)
            with self.subTest(k):
                self.assertTrue(ox.validate_request(r))
                self.assertEqual(ox.verify(r)["assessment"], "INVALID")


class AdapterWithStub(StubCase):
    def test_pass_requires_everything(self):
        rep = self.run_with(self.request("simple_add.solution.ndjson", challenge="simple_add.challenge.ndjson"),
                            "pass.compare.json", 0)
        self.assertEqual(rep["assessment"], "VERIFIED_PASS", json.dumps(rep, indent=1)[:2000])
        again = self.run_with(self.request("simple_add.solution.ndjson", challenge="simple_add.challenge.ndjson"),
                              "pass.compare.json", 0)
        self.assertEqual(rep["report_sha256"], again["report_sha256"])  # deterministic

    def test_exit_zero_without_statement_is_unresolved(self):
        rep = self.run_with(self.request("simple_add.solution.ndjson"), "pass.plain.json", 0)
        self.assertEqual(rep["assessment"], "UNRESOLVED")
        self.assertEqual(self.status(rep, "statement_correspondence"), "UNRESOLVED")

    def test_registered_digest_establishes_statement(self):
        d = lean_export.read(LEAN / "simple_add.solution.ndjson").statement_closure_sha256("simple_add")[0]
        req = self.request("simple_add.solution.ndjson")
        req["targets"][0]["statement_closure_sha256"] = d
        self.assertEqual(self.run_with(req, "pass.plain.json", 0)["assessment"], "VERIFIED_PASS")
        req["targets"][0]["statement_closure_sha256"] = "f" * 64
        rep = self.run_with(req, "pass.plain.json", 0)
        self.assertEqual(rep["assessment"], "NOT_ESTABLISHED")

    def test_wrong_statement(self):
        rep = self.run_with(self.request("simple_add.solution.ndjson", challenge="simple_add.challenge-wrong.ndjson"),
                            "wrong.compare.json", 3)
        self.assertEqual(rep["assessment"], "NOT_ESTABLISHED")
        self.assertEqual(self.status(rep, "statement_correspondence"), "FAILED")
        self.assertEqual(rep["disagreements"], [])

    def test_rejection_is_not_refutation(self):
        rep = self.run_with(self.request("simple_add.invalid-term.ndjson"), "invalid.plain.json", 1)
        self.assertEqual(rep["assessment"], "PROOF_REJECTED")
        self.assertEqual(rep["targets"]["simple_add"]["target_verified"]["note"],
                         "proof rejection, not mathematical refutation")

    def test_admitted_proof_with_exit_zero(self):
        rep = self.run_with(self.request("simple_add.admitted.ndjson"), "admitted.plain.json", 0)
        self.assertEqual(rep["assessment"], "NOT_ESTABLISHED")
        self.assertIn("sorryAx", rep["targets"]["simple_add"]["axiom_policy"]["detail"])

    def test_missing_target(self):
        rep = self.run_with(self.request("simple_add.solution.ndjson", targets=("simple_add_typo",)), "pass.plain.json", 0)
        self.assertEqual(rep["assessment"], "NOT_ESTABLISHED")
        self.assertEqual(self.status(rep, "target_present", "simple_add_typo"), "FAILED")

    def test_damaged_reports_fail_closed(self):
        req = self.request("simple_add.solution.ndjson")
        damage = {
            "missing field": lambda d: d["totals"].pop("rejected"),
            "unexpected field": lambda d: d.update(note="x"),
            "unexpected compare section": lambda d: d.update(compare={}),
            "totals": lambda d: d["totals"].update(verified=d["totals"]["verified"] + 1),
            "dropped declaration": lambda d: (d["decls"].pop(), d["totals"].update(verified=d["totals"]["verified"] - 1)),
            "reordered": lambda d: d["decls"].reverse(),
            "renamed": lambda d: d["decls"][0].update(name="Eq'"),
            "input digest": lambda d: d["input"].update(sha256="0" * 64),
            "tool version": lambda d: d["tool"].update(version="0.1.8"),
            "verdict vocabulary": lambda d: d["decls"][0].update(verdict="accepted"),
            "wrong type": lambda d: d["decls"][0].update(micros="5"),
            "rejected list": lambda d: d["rejected"].append({"name": "Eq", "reason": "x"}),
        }
        for k, f in damage.items():
            with self.subTest(k):
                rep = self.run_with(req, "pass.plain.json", 0, mutate=f)
                self.assertEqual(rep["assessment"], "INVALID")
                self.assertEqual(self.status(rep, "backend_report"), "FAILED")
        for k, raw in {"truncated": (DATA / "pass.plain.json").read_text()[:500], "empty": "", "text": "ok\n"}.items():
            with self.subTest(k):
                self.assertEqual(self.run_with(req, None, 0, raw=raw)["assessment"], "INVALID")

    def test_exit_status_must_match_report(self):
        rep = self.run_with(self.request("simple_add.invalid-term.ndjson"), "invalid.plain.json", 0)
        self.assertEqual(rep["assessment"], "INVALID")

    def test_forged_established_flag(self):
        def forge(d):
            d["compare"]["established"] = True
        rep = self.run_with(self.request("simple_add.solution.ndjson", challenge="simple_add.challenge-wrong.ndjson"),
                            "wrong.compare.json", 0, mutate=forge)
        self.assertEqual(rep["assessment"], "INVALID")

    def test_identity(self):
        req = self.request("simple_add.solution.ndjson")
        req["backend"]["sha256"] = "0" * 64
        rep = self.run_with(req, "pass.plain.json", 0)
        self.assertEqual(rep["assessment"], "INVALID")
        self.assertEqual(self.status(rep, "backend_identity"), "FAILED")
        self.assertNotIn("backend_execution", rep["requirements"])  # never ran
        req = self.request("simple_add.solution.ndjson")
        req["backend"]["version"] = "0.1.6"
        self.assertEqual(self.run_with(req, "pass.plain.json", 0)["assessment"], "INVALID")
        req = self.request("simple_add.solution.ndjson")
        req["export"]["sha256"] = "0" * 64
        rep = self.run_with(req, "pass.plain.json", 0)
        self.assertEqual(self.status(rep, "export_identity"), "FAILED")

    def test_provenance_must_agree(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "prov.json"
            good = {"executable_sha256": sha(self.stub), "source_commit": SRC["commit"], "cargo_lock_sha256": SRC["cargo_lock_sha256"],
                    "rust_toolchain": SRC["rust_toolchain"], "version": "0.1.7"}
            p.write_text(json.dumps(good))
            req = self.request("simple_add.solution.ndjson")
            req["backend"]["provenance"] = str(p)
            self.assertEqual(self.run_with(req, "pass.plain.json", 0)["requirements"]["backend_identity"]["status"], "SATISFIED")
            p.write_text(json.dumps({**good, "cargo_lock_sha256": "9" * 64}))
            self.assertEqual(self.run_with(req, "pass.plain.json", 0)["assessment"], "INVALID")

    def test_crash_and_timeout_are_unresolved(self):
        req = self.request("simple_add.solution.ndjson")
        rep = self.run_with(req, None, 101, raw="")
        self.assertEqual(rep["assessment"], "UNRESOLVED")
        self.assertEqual(rep["requirements"]["backend_execution"]["failure_class"], "execution_error")
        self.plan.write_text(json.dumps({"stdout": "", "exit": -6 & 255, "stderr": "memory allocation of 8589934592 bytes failed\n"}))
        rep = ox.verify(req)
        self.assertEqual(rep["assessment"], "UNRESOLVED")
        self.assertEqual(rep["requirements"]["backend_execution"]["failure_class"], "resource_limit")
        req["limits"] = {"wall_timeout_s": 1}
        rep = self.run_with(req, "pass.plain.json", 0, sleep=30)
        self.assertEqual(rep["assessment"], "UNRESOLVED")
        self.assertIn("timeout", rep["requirements"]["backend_execution"]["detail"])

    def test_malformed_input_agreement(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.ndjson"
            p.write_bytes((LEAN / "simple_add.solution.ndjson").read_bytes()[:-30])
            req = self.request("simple_add.solution.ndjson")
            req["export"] = {"path": str(p), "sha256": sha(p)}
            rep = self.run_with(req, None, 2, raw="")
            self.assertEqual(rep["assessment"], "INVALID")
            self.assertEqual(self.status(rep, "export_readable"), "FAILED")
        # the backend refusing a file RLT reads is a recorded disagreement, never a pass
        rep = self.run_with(self.request("simple_add.solution.ndjson"), None, 2, raw="")
        self.assertEqual(rep["assessment"], "UNRESOLVED")
        self.assertEqual(rep["disagreements"][0]["kind"], "input_acceptance")


@unittest.skipUnless(os.environ.get("RLT_SDK_OXILEAN_VERIFY"), "RLT_SDK_OXILEAN_VERIFY not set (OxiLean is optional)")
class LiveOxiLean(unittest.TestCase):
    def setUp(self):
        self.exe = os.environ["RLT_SDK_OXILEAN_VERIFY"]
        prov = os.environ.get("RLT_SDK_OXILEAN_PROVENANCE") or str(Path(self.exe).parent / "build-provenance.json")
        p = json.loads(Path(prov).read_text())
        self.backend = {"executable": self.exe, "sha256": sha(self.exe), "version": p["version"],
                        "lean4export_commit": p["lean4export_commit"], "provenance": prov,
                        "source": {"repository": p["source_repository"], "commit": p["source_commit"],
                                   "cargo_lock_sha256": p["cargo_lock_sha256"], "rust_toolchain": p["rust_toolchain"]}}

    def req(self, export, challenge=None):
        r = {"format": ox.REQUEST_FORMAT, "backend": self.backend,
             "export": {"path": str(LEAN / export), "sha256": sha(LEAN / export)},
             "targets": [{"name": "simple_add"}], "permitted_axioms": list(STD)}
        if challenge:
            r["challenge"] = {"path": str(LEAN / challenge), "sha256": sha(LEAN / challenge)}
        return r

    def test_registered_cases(self):
        cases = [("simple_add.solution.ndjson", "simple_add.challenge.ndjson", "VERIFIED_PASS"),
                 ("simple_add.solution.ndjson", "simple_add.challenge-wrong.ndjson", "NOT_ESTABLISHED"),
                 ("simple_add.solution.ndjson", "simple_add.challenge-redefined.ndjson", "NOT_ESTABLISHED"),
                 ("simple_add.invalid-term.ndjson", "simple_add.challenge.ndjson", "PROOF_REJECTED"),
                 ("simple_add.admitted.ndjson", "simple_add.challenge.ndjson", "NOT_ESTABLISHED")]
        for exp, ch, want in cases:
            with self.subTest(exp=exp, ch=ch):
                rep = ox.verify(self.req(exp, ch))
                self.assertEqual(rep["assessment"], want)
                self.assertEqual(rep["disagreements"], [])

    def test_captured_reports_still_match(self):
        """The stub fixtures are genuine: the live binary reproduces them (timings aside)."""
        import subprocess
        strip = lambda d: ({**d, "totals": {k: v for k, v in d["totals"].items() if k != "wall_ms"},
                            "decls": [{k: v for k, v in x.items() if k != "micros"} for x in d["decls"]],
                            "input": {k: v for k, v in d["input"].items() if k != "path"}}
                           | ({"compare": {k: v for k, v in d["compare"].items() if k != "challenge_path"}} if "compare" in d else {}))
        cp = subprocess.run([self.exe, "--no-color", "--quiet", "--json", "-", "--json-full", str(LEAN / "simple_add.invalid-term.ndjson")],
                            capture_output=True)
        self.assertEqual(cp.returncode, 1)
        self.assertEqual(strip(json.loads(cp.stdout)), strip(json.loads((DATA / "invalid.plain.json").read_text())))


if __name__ == "__main__":
    unittest.main()


class EngineMapping(StubCase):
    """The rlt-rv engine: PASS only for VERIFIED_PASS; a rejection is BLOCKED unless reject_as FAIL."""

    def ctx(self, allow=True):
        from rlt_rv.engines import Context
        return Context(workspace=LEAN, assets=LEAN, allow_exec=allow)

    def spec(self, export, challenge=None, **kw):
        return {"engine": "oxilean", "request": self.request(export, challenge=challenge), **kw}

    def plan_for(self, report, code):
        self.plan.write_text(json.dumps({"stdout": (DATA / report).read_text(), "exit": code}))

    def test_registered_and_mapped(self):
        from rlt_rv.engines import get_engine, spec_errors
        eng = get_engine("oxilean")
        s = self.spec("simple_add.solution.ndjson", "simple_add.challenge.ndjson")
        self.assertEqual(spec_errors(s), [])
        self.assertEqual(eng.run(s, self.ctx(False)).status, "BLOCKED")
        self.plan_for("pass.compare.json", 0)
        r = eng.run(s, self.ctx())
        self.assertEqual(r.status, "PASS")
        self.assertEqual(r.evidence["assessment"], "VERIFIED_PASS")
        self.plan_for("pass.plain.json", 0)
        self.assertEqual(eng.run(self.spec("simple_add.solution.ndjson"), self.ctx()).status, "BLOCKED")  # exit 0, no statement
        self.plan_for("invalid.plain.json", 1)
        self.assertEqual(eng.run(self.spec("simple_add.invalid-term.ndjson"), self.ctx()).status, "BLOCKED")
        self.assertEqual(eng.run(self.spec("simple_add.invalid-term.ndjson", reject_as="FAIL"), self.ctx()).status, "FAIL")
        self.plan_for("admitted.plain.json", 0)
        self.assertEqual(eng.run(self.spec("simple_add.admitted.ndjson", reject_as="FAIL"), self.ctx()).status, "BLOCKED")
        self.assertTrue(spec_errors({"engine": "oxilean", "request": {}}))


class RegisteredOutcomeRules(StubCase):
    """RLT-OXI-001 registry/outcomes.json: common vocabulary, closure rule, row classes."""

    def test_row_classes(self):
        from rlt_rv.backends.engines import cell, classify
        P, F = cell("PASS", "verified"), cell("FAIL", "rejected")
        cp, cf = {"outcome": "PASS"}, {"outcome": "FAIL"}
        nr = cell("NOT_RUN", None, None, "not_in_scope")
        cnr = {"outcome": "NOT_RUN"}
        self.assertEqual(classify({"a": P, "b": P, "lean": nr}, {"a": cp, "b": cp, "lean": cnr}), "agree_pass")
        self.assertEqual(classify({"a": P, "b": F}, {"a": cp, "b": cf}), "kernel_disagreement")
        self.assertEqual(classify({"a": F, "b": P}, {"a": cf, "b": cf}), "dependency_propagation")
        self.assertEqual(classify({"a": F, "b": F}, {"a": cf, "b": cf}), "agree_fail")
        u = cell("UNSUPPORTED", "unsupported", "x", "feature")
        self.assertEqual(classify({"a": P, "b": u}, {"a": cp, "b": {"outcome": "UNSUPPORTED", "subkind": "feature"}}),
                         "coverage_difference")
        r = cell("UNSUPPORTED", "unsupported", "fuel", "resource_limit")
        self.assertEqual(classify({"a": P, "b": r}, {"a": cp, "b": {"outcome": "UNSUPPORTED", "subkind": "resource_limit"}}),
                         "resource_limitation")
        t = cell("TIMEOUT")
        self.assertEqual(classify({"a": P, "b": t}, {"a": cp, "b": {"outcome": "TIMEOUT"}}), "resource_limitation")
        x = cell("ERROR", "refused", "x", "export_incompatibility")
        self.assertEqual(classify({"a": P, "b": x}, {"a": cp, "b": {"outcome": "ERROR", "subkind": "export_incompatibility"}}),
                         "export_failure")
        self.assertEqual(classify({"a": P, "b": nr}, {"a": cp, "b": cnr}), "not_run")
        # a kernel disagreement takes precedence over everything else
        self.assertEqual(classify({"a": P, "b": F, "c": x}, {"a": cp, "b": cf, "c": {"outcome": "ERROR", "subkind": "export_incompatibility"}}),
                         "kernel_disagreement")

    def test_missing_evidence_is_never_pass(self):
        from rlt_rv.backends import lean_export
        from rlt_rv.backends.engines import run_oxilean
        exp = lean_export.read(LEAN / "simple_add.solution.ndjson")

        def drop(d):
            d["decls"] = [x for x in d["decls"] if x["name"] != "instAddNat"]
            d["totals"]["verified"] -= 1
        doc = json.loads((DATA / "pass.plain.json").read_text())
        drop(doc)
        self.plan.write_text(json.dumps({"stdout": json.dumps(doc), "exit": 0}))
        run = run_oxilean(str(self.stub), str(LEAN / "simple_add.solution.ndjson"), exp)
        self.assertEqual(run.records["instAddNat"]["outcome"], "ERROR")
        self.assertEqual(run.records["instAddNat"]["subkind"], "missing_evidence")
        from rlt_rv.backends.engines import closure_outcomes
        self.assertEqual(closure_outcomes(exp, run)["simple_add"]["outcome"], "ERROR")  # exit 0 did not make it PASS

    def test_nanoda_abort_mapping(self):
        from rlt_rv.backends import lean_export
        from rlt_rv.backends.engines import run_nanoda
        exp = lean_export.read(LEAN / "simple_add.solution.ndjson")
        recs = [r for r, _ in exp.records]
        members = lambda rec: [n for n in exp.declarations if exp.record_of(n) == rec]
        first = members(recs[0])
        out = "".join(json.dumps({"name": n, "kind": "x", "verdict": "verified", "detail": None, "at": None}) + "\n" for n in first)
        self.plan.write_text(json.dumps({"stdout": out, "exit": 134,
                                         "stderr": "thread '<unknown>' has overflowed its stack\nfatal runtime error: stack overflow, aborting\n"}))
        run = run_nanoda(str(self.stub), str(LEAN / "simple_add.solution.ndjson"), exp)
        self.assertEqual(run.status, "aborted")
        self.assertEqual(run.records[recs[0]]["outcome"], "PASS")
        self.assertEqual((run.records[recs[1]]["outcome"], run.records[recs[1]]["subkind"]), ("UNSUPPORTED", "resource_limit"))
        self.assertEqual(run.records[recs[2]]["outcome"], "NOT_RUN")
