"""RLT-SDK-003: the optional Nanoda engine's identity, its indexed-projection regression, and evidence bases.

Most tests need no Nanoda: a stand-in harness answers with chosen verdicts, so wrong behaviour under a
right identity, and right behaviour under a wrong one, are both exercised. Tests of the real builds run
when RLT_SDK_NANODA_PINNED / RLT_SDK_NANODA_PATCHED name them, and are skipped otherwise."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

from rlt_rv.backends import engines as E
from rlt_rv.backends import lean_export
from rlt_rv.backends import nanoda as N
from rlt_rv.correspondence import correspond

REPO = Path(__file__).resolve().parents[1]
UNWRAP = "called `Option::unwrap()` on a `None` value"
SRC = REPO / "src"
PINNED_REASON = "RLT_SDK_NANODA_PINNED not set (Nanoda is optional)"
PATCHED_REASON = "RLT_SDK_NANODA_PATCHED not set (Nanoda is optional)"

# Verdicts per export file: {declaration: (verdict, detail, at)}; every other declaration is verified.
PINNED = {"ProjRecIndexed": {n: ("error", UNWRAP, "/x/src/tc.rs:499") for n in ("ProjRecIndexed.Tagged.val", "ProjRecIndexed.Tagged.tag")},
          "IndexedProj": {"Idx.get": ("error", UNWRAP, "src/tc.rs:499")},
          "IndexedProjParam": {n: ("error", UNWRAP, "/x/y-1/src/tc.rs:499") for n in ("Tagged.val", "Tagged.tag")},
          "IndexedProj-N1-two-constructors": {"Idx.get": ("error", UNWRAP, "/x/src/tc.rs:499")},
          "IndexedProj-N2-field-out-of-range": {"Idx.get": ("error", UNWRAP, "/x/src/tc.rs:499")},
          "IndexedProj-N3-not-an-inductive": {"Idx.get": ("error", UNWRAP, "/x/src/tc.rs:496")}}
PATCHED = {"IndexedProj-N1-two-constructors": {"Idx.get": ("rejected", "Invalid projection: Nat is not an inductive type with "
                                                          "exactly one constructor", "/x/src/tc.rs:508")},
           "IndexedProj-N2-field-out-of-range": {"Idx.get": ("rejected", "Ran out of constructor telescope getting field", "src/tc.rs:555")},
           "IndexedProj-N3-not-an-inductive": {"Idx.get": ("rejected", "Invalid projection: the type of the projected value is not "
                                                          "an inductive type", "src/tc.rs:498")}}

STUB = textwrap.dedent('''\
    #!{python}
    # {marker}
    import json, sys
    sys.path.insert(0, {src!r})
    from pathlib import Path
    from rlt_rv.backends import lean_export
    plan = json.loads({plan!r})
    path = json.load(open(sys.argv[1]))["export_file_path"]
    bad = plan.get(Path(path).stem, {{}})
    for name in lean_export.read(path).declarations:
        v, d, at = bad.get(name, ("verified", None, None))
        print(json.dumps({{"name": name, "verdict": v, "detail": d, "at": at}}))
    sys.exit(1 if bad else 0)
''')


class Stub(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.dir = Path(self.td.name)

    def tearDown(self):
        self.td.cleanup()

    def build(self, plan, *, variant=None, marker=False, **over) -> Path:
        d = Path(tempfile.mkdtemp(dir=self.dir))
        exe = d / "rlt-oxi-nanoda-perdecl"
        # the marker text reaches the corrected build's file as its own diagnostic; the plan must not add it
        plan = json.dumps(plan)
        text = STUB.format(python=sys.executable, src=str(SRC), plan=plan, marker=N._MARKER.decode() if marker else "-")
        exe.write_text(text if marker else text.replace(N._MARKER.decode(), "is-not-one-constructor"))
        exe.chmod(0o755)
        if variant:
            doc = {**N.expected_provenance(variant), "executable_sha256": N.sha256_file(exe), **over}
            (d / N.PROVENANCE_NAME).write_text(json.dumps(doc))
        return exe

    def pinned(self, plan=PINNED, **kw):
        return self.build(plan, variant="pinned", **kw)

    def patched(self, plan=PATCHED, **kw):
        return self.build(plan, variant="patched-candidate", marker=True, **kw)


class Identity(Stub):
    def refused(self, exe, text, **kw):
        with self.assertRaises(N.NanodaIdentityError) as cm:
            N.identify(exe, **kw)
        self.assertIn(text, str(cm.exception))

    def test_recorded_builds(self):
        for exe, v in ((self.pinned(), "pinned"), (self.patched(), "patched-candidate")):
            i = N.identify(exe)
            self.assertEqual((i.variant, i.to_dict()["nanoda_tree"]), (v, N.VARIANTS[v]["nanoda_tree"]))

    def test_without_a_record(self):
        self.assertEqual(N.identify(self.build(PINNED)).variant, "unidentified")
        self.refused(self.build(PATCHED, marker=True), "patched candidate's diagnostics")

    def test_wrong_records(self):
        self.refused(self.pinned(nanoda_commit="0" * 40), "nanoda_commit")
        self.refused(self.patched(patch_sha256="0" * 64), "patch_sha256")
        self.refused(self.pinned(executable_sha256="0" * 64), "is not the executable")
        self.refused(self.pinned(variant_="x", format="other/1"), "format")
        self.refused(self.build(PATCHED, variant="pinned", marker=True), "those of the other variant")
        self.refused(self.build(PINNED, variant="patched-candidate"), "those of the other variant")
        exe = self.pinned()
        (exe.parent / N.PROVENANCE_NAME).write_text("{")
        self.refused(exe, "unreadable")
        (exe.parent / N.PROVENANCE_NAME).write_text('{"variant": "newest"}')
        self.refused(exe, "unknown variant")
        self.refused(self.dir / "absent", "not a file")


class Regression(Stub):
    def run_(self, exe, variant, **kw):
        d = N.run_regression(exe, variant=variant, **kw)
        body = {k: v for k, v in d.items() if k != "result_sha256"}
        self.assertEqual(d["result_sha256"], hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False,
                                                                       separators=(",", ":")).encode()).hexdigest())
        self.assertNotIn(str(self.dir), json.dumps(d["cases"]))
        return d

    def test_fixture_digests(self):
        for c in N.CASES:
            self.assertEqual(N.sha256_file(N.DATA / c["file"]), c["sha256"], c["file"])
        demo = REPO / "sdk/src/rlt_sdk/demos/data/lean/upstream.ProjRecIndexed.ndjson"
        self.assertEqual(demo.read_bytes(), (N.DATA / "ProjRecIndexed.ndjson").read_bytes())

    def test_each_variant_as_registered(self):
        d = self.run_(self.pinned(), "pinned")
        self.assertEqual((d["status"], d["exit"], d["reference"]), ("AS_REGISTERED", 0, "NOT_RUN"))
        seen = {o["outcome"] for c in d["cases"] for o in c["nanoda"]["not_pass"].values()}
        self.assertEqual(seen, {"ERROR"})  # an execution error: never FAIL, never PASS
        d = self.run_(self.patched(), "patched-candidate")
        self.assertEqual(d["status"], "AS_REGISTERED")
        self.assertEqual({c["case"] for c in d["cases"] if c["nanoda"]["not_pass"]}, set(PATCHED))
        self.assertEqual({o["outcome"] for c in d["cases"] for o in c["nanoda"]["not_pass"].values()}, {"FAIL"})

    def test_other_behaviour_is_unexpected(self):
        rej = {"IndexedProj": {"Idx.get": ("rejected", "type mismatch", "src/tc.rs:1")}}
        for what, exe, v in (("pinned build that passes everything", self.pinned({}), "pinned"),
                             ("pinned build that rejects instead of failing", self.pinned({**PINNED, **rej}), "pinned"),
                             ("pinned build failing elsewhere", self.pinned({**PINNED, "IndexedProj": {"Idx.get": ("error", UNWRAP, "src/tc.rs:500")}}), "pinned"),
                             ("candidate that accepts the malformed projections", self.patched({}), "patched-candidate"),
                             ("candidate that still fails", self.patched({**PATCHED, **{k: PINNED[k] for k in ("IndexedProj",)}}), "patched-candidate"),
                             ("candidate that breaks the control", self.patched({**PATCHED, "IndexedProj-control": {"NoIdx.get": ("rejected", "x", "y")}}),
                              "patched-candidate")):
            with self.subTest(what):
                d = self.run_(exe, v)
                self.assertEqual((d["status"], d["exit"]), ("UNEXPECTED", 1))

    def test_only_the_named_variant_runs(self):
        for exe, v in ((self.patched(), "pinned"), (self.pinned(), "patched-candidate"), (self.build(PINNED), "pinned"),
                       (self.build(PATCHED, marker=True), "patched-candidate"), (self.build(PATCHED, marker=True), "pinned")):
            d = self.run_(exe, v)
            self.assertEqual((d["status"], d["exit"], d["cases"], d["backend"]), ("REFUSED", 2, [], None))
        with self.assertRaises(ValueError):
            N.run_regression(self.pinned(), variant="newest")

    def test_altered_fixture_is_refused(self):
        import shutil
        data = self.dir / "data"
        shutil.copytree(N.DATA, data)
        with open(data / "IndexedProj.ndjson", "a") as f:
            f.write("\n")
        d = self.run_(self.pinned(), "pinned", data=data)
        self.assertEqual((d["status"], d["cases"]), ("REFUSED", []))


class EvidenceBasis(Stub):
    """Lean's native source check is never shown as, or counted with, replay of the export."""

    def setUp(self):
        super().setUp()
        self.export = str(N.DATA / "IndexedProj.ndjson")
        self.native = {"module": "IndexedProj", "exit_code": 0, "declarations": ["Idx", "Idx.get"]}

    def test_native_source_stays_apart(self):
        m = E.compare_engines(self.export, {"nanoda": str(self.patched({}))}, lean_native=self.native)
        self.assertEqual({e["engine"]: e["evidence_basis"] for e in m["engines"]}, {"nanoda": "export_replay", "lean": "native_source"})
        s = m["evidence_scope"]
        self.assertEqual((s["export_replay"], s["native_source"], s["shared_export_sha256"]), (["nanoda"], ["lean"], m["export"]["sha256"]))
        row = next(r for r in m["rows"] if r["record"] == "Idx.get")
        # the registered class joins both observations; the export was replayed by one engine only
        self.assertEqual((row["class"], row["export_replay_class"]), ("agree_pass", "not_run"))
        self.assertNotIn("agree_pass", m["export_replay_classes"])

    def test_outcome_documents_carry_their_basis(self):
        m = E.compare_engines(self.export, {"nanoda": str(self.patched({}))}, lean_native=self.native)
        rep = E.declaration_outcomes(m, "nanoda")
        with self.assertRaises(ValueError):
            E.declaration_outcomes(m, "lean")  # a source check cannot be issued without its source
        with self.assertRaises(ValueError):
            E.declaration_outcomes(m, "nanoda", source_sha256="a" * 64)
        with self.assertRaises(ValueError):
            E.declaration_outcomes(m, "oxilean")
        src = E.declaration_outcomes(m, "lean", source_sha256=N.sha256_file(N.DATA / "IndexedProj.lean"))
        d = correspond(self.export, self.export, profile="strict", left_outcomes=src, right_outcomes=rep)
        self.assertEqual((d["status"], d["outcomes"]["comparable"]), ("CORRESPONDS", False))
        d = correspond(self.export, self.export, profile="strict", left_outcomes=rep, right_outcomes=rep)
        self.assertTrue(d["outcomes"]["shared_export"])

    def test_patched_candidate_has_its_own_name(self):
        exe = str(self.patched())
        m = E.compare_engines(self.export, {E.NANODA_PATCHED: exe})
        self.assertEqual([e["engine"] for e in m["engines"]], ["nanoda-patched-candidate"])
        self.assertEqual(set(m["rows"][0]["cells"]), {"nanoda-patched-candidate"})
        with self.assertRaises(ValueError):
            E.compare_engines(self.export, {"nanoda": exe, E.NANODA_PATCHED: exe})


class Vendored(unittest.TestCase):
    def test_registered_sources(self):
        root = REPO / "backends" / "nanoda"
        listed = dict(reversed(l.split("  ", 1)) for l in (root / "SHA256SUMS").read_text().splitlines())
        files = {p.relative_to(root).as_posix() for d in ("harness", "patch") for p in (root / d).rglob("*") if p.is_file()}
        self.assertEqual(files, set(listed))
        for f, h in listed.items():
            self.assertEqual(N.sha256_file(root / f), h, f)
        self.assertEqual(listed["harness/src/main.rs"], N.HARNESS_SHA256)
        self.assertEqual([h for f, h in listed.items() if f.startswith("patch/")], [N.PATCH_SHA256])
        self.assertIn(f'rev = "{N.COMMIT}"', (root / "harness/Cargo.toml").read_text())

    def test_the_installer_never_builds_or_names_it(self):
        for f in ("sdk/scripts/install.sh", "sdk/scripts/build-dist.sh"):
            self.assertNotIn("nanoda", (REPO / f).read_text().lower(), f)


def live(var):
    exe = os.environ.get(var)
    ox = os.environ.get("RLT_SDK_OXILEAN_VERIFY")
    return exe, ox


class Live(unittest.TestCase):
    def check(self, var, variant):
        exe, ox = live(var)
        d = N.run_regression(exe, variant=variant, oxilean=ox)
        self.assertEqual((d["status"], len(d["cases"])), ("AS_REGISTERED", 7), d["reason"])
        other = next(v for v in N.VARIANTS if v != variant)
        self.assertEqual(N.run_regression(exe, variant=other)["status"], "REFUSED")

    @unittest.skipUnless(os.environ.get("RLT_SDK_NANODA_PINNED"), PINNED_REASON)
    def test_pinned_build(self):
        self.check("RLT_SDK_NANODA_PINNED", "pinned")

    @unittest.skipUnless(os.environ.get("RLT_SDK_NANODA_PATCHED"), PATCHED_REASON)
    def test_patched_candidate_build(self):
        self.check("RLT_SDK_NANODA_PATCHED", "patched-candidate")


if __name__ == "__main__":
    unittest.main()
