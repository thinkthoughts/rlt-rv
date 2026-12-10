import tempfile
import unittest
from pathlib import Path

from rlt_rv.adapters import BUILTIN, parse_compliance, requirements_from_table
from rlt_rv.evidence import FileIndex, resolve_ref
from rlt_rv.integrity import check_list, coverage, parse_checksum_text
from rlt_rv.models import normalise_claim_status

EULER = BUILTIN["euler1747"]


class Evidence(unittest.TestCase):
    files = [
        "review/COMPLIANCE.tsv",
        "review/REPORT.md",
        "review/evidence/A09_check.py",
        "review/evidence/A09_out.txt",
        "review/evidence/dup.txt",
        "review/other/dup.txt",
        "review/subject/ci/F8Final.out",
    ]

    def r(self, ref):
        return resolve_ref(ref, FileIndex(self.files, "review"), EULER)

    def test_exact(self):
        self.assertEqual(self.r("evidence/A09_check.py")["path"], "review/evidence/A09_check.py")

    def test_under_evidence_root(self):
        self.assertEqual(self.r("A09_out.txt")["path"], "review/evidence/A09_out.txt")

    def test_locator(self):
        x = self.r("REPORT.md sec 3")
        self.assertEqual((x["kind"], x["path"], x["locator"]), ("file", "review/REPORT.md", "sec 3"))

    def test_alias(self):
        x = self.r("this report (header)")
        self.assertEqual((x["path"], x["locator"]), ("review/REPORT.md", "(header)"))

    def test_basename_with_prose(self):
        x = self.r("subject/ci-evidence receipt F8Final.out")
        self.assertEqual(x["path"], "review/subject/ci/F8Final.out")

    def test_ambiguous(self):
        x = resolve_ref("dup.txt", FileIndex(["a/dup.txt", "b/dup.txt"], ""), BUILTIN["generic"])
        self.assertEqual(x["kind"], "ambiguous")

    def test_directory(self):
        self.assertEqual(self.r("evidence/")["kind"], "directory")

    def test_unresolved_and_unsafe(self):
        self.assertEqual(self.r("evidence/nope.txt")["kind"], "unresolved")
        self.assertEqual(self.r("../secret.txt")["kind"], "unsafe")


class Integrity(unittest.TestCase):
    def test_parse_formats(self):
        h = "a" * 64
        entries, bad = parse_checksum_text(f"{h}  x.txt\n{h} *y.bin\nSHA256 (z) = {h}\n# c\ngarbage\n")
        self.assertEqual([e[1] for e in entries], ["x.txt", "y.bin", "z"])
        self.assertEqual(bad, [5])

    def test_check_list(self):
        import hashlib

        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "r").mkdir()
            (d / "r/a.txt").write_text("a")
            (d / "r/b.txt").write_text("b")
            ha = hashlib.sha256(b"a").hexdigest()
            (d / "r/SUMS").write_text(f"{ha}  a.txt\n{ha}  b.txt\n{ha}  c.txt\n{ha}  ../x\n")
            res = check_list(d, "r/SUMS", {"r/a.txt", "r/b.txt", "r/SUMS"})
            self.assertEqual(res["verified"], ["r/a.txt"])
            self.assertEqual(res["mismatch"], ["r/b.txt"])
            self.assertEqual(res["missing"], ["r/c.txt"])
            self.assertEqual(res["unsafe"], ["../x"])
            self.assertEqual(coverage([res])["r/b.txt"], "mismatch")


class Adapters(unittest.TestCase):
    def test_positional_fallback_and_blank_rows(self):
        text = "ID\tA\tB\tC\tD\tReviewer status\tclass x\tpaths\tremarks\nR-1\t\t\t\t\tPASS\tREAD\te.txt\tok\nR-2\t\t\t\t\t\t\t\t\n"
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "COMPLIANCE.tsv"
            p.write_text(text)
            claims, findings, _ = parse_compliance(EULER, p, "COMPLIANCE.tsv")
        self.assertEqual([(c["requirement"], c["status"], c["evidence_refs"]) for c in claims], [("R-1", "PASS", ["e.txt"])])
        codes = {f["code"] for f in findings}
        self.assertIn("COLUMNS_POSITIONAL", codes)
        self.assertIn("CLAIM_BLANK", codes)

    def test_template_requirements(self):
        text = "ID\tPart\tLevel\tRequirement\tAcceptance\tStatus\tBasis\tEvidence\tNotes\nR-1\tA\tMUST\tDo X\tShow X\t\t\t\t\nR-2\tA\tSHOULD\tDo Y\tShow Y\t\t\t\t\n"
        reqs = requirements_from_table(EULER, text, "t")
        self.assertEqual([(r["id"], r["title"], r["mandatory"], r["acceptance"]) for r in reqs],
                         [("R-1", "Do X", True, "Show X"), ("R-2", "Do Y", False, "Show Y")])

    def test_status_synonyms(self):
        self.assertEqual(normalise_claim_status("not run"), "NOT_RUN")
        self.assertEqual(normalise_claim_status("n/a"), "NOT_APPLICABLE")
        self.assertEqual(normalise_claim_status(" passed "), "PASS")


if __name__ == "__main__":
    unittest.main()
