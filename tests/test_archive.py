import os
import stat
import tarfile
import tempfile
import unittest
from pathlib import Path

from rlt_rv.archive import ArchiveError, Limits, extract
from tests.helpers import tar_members, zip_members

REG = stat.S_IFREG | 0o644


class ArchiveSafety(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.tmp = Path(self.td.name)

    def tearDown(self):
        self.td.cleanup()

    def _rejects(self, archive: Path, fragment: str, limits=None):
        dest = self.tmp / "out"
        with self.assertRaises(ArchiveError) as cm:
            extract(archive, dest, limits)
        self.assertIn(fragment, str(cm.exception))
        self.assertFalse(dest.exists(), "partial extraction must be removed")

    def test_zip_ok(self):
        z = zip_members(self.tmp / "ok.zip", [("a/b.txt", b"x", REG), ("c.txt", b"y", REG)])
        kind, files = extract(z, self.tmp / "out")
        self.assertEqual((kind, files), ("zip", ["a/b.txt", "c.txt"]))
        self.assertEqual(stat.S_IMODE(os.stat(self.tmp / "out/c.txt").st_mode), 0o644)

    def test_zip_traversal(self):
        self._rejects(zip_members(self.tmp / "t.zip", [("../evil.txt", b"x", REG)]), "parent reference")

    def test_zip_absolute(self):
        self._rejects(zip_members(self.tmp / "t.zip", [("/etc/evil", b"x", REG)]), "absolute")

    def test_zip_backslash_and_drive(self):
        self._rejects(zip_members(self.tmp / "t.zip", [("a\\..\\b", b"x", REG)]), "backslash")
        self._rejects(zip_members(self.tmp / "t2.zip", [("C:/x", b"x", REG)]), "drive")

    def test_zip_symlink(self):
        self._rejects(zip_members(self.tmp / "t.zip", [("link", b"/etc/passwd", stat.S_IFLNK | 0o777)]), "symlink")

    def test_zip_duplicate_and_case(self):
        self._rejects(zip_members(self.tmp / "t.zip", [("A.txt", b"1", REG), ("a.txt", b"2", REG)]), "case-colliding")

    def test_zip_member_count_limit(self):
        z = zip_members(self.tmp / "t.zip", [(f"f{i}", b"x", REG) for i in range(5)])
        self._rejects(z, "too many members", Limits(max_members=3))

    def test_zip_size_limit(self):
        z = zip_members(self.tmp / "t.zip", [("big", b"x" * 100, REG)])
        self._rejects(z, "too large", Limits(max_file_bytes=10))

    def test_tar_ok(self):
        t = tarfile.TarInfo("d/f.txt")
        out = tar_members(self.tmp / "ok.tar", [t], {"d/f.txt": b"hello"})
        kind, files = extract(out, self.tmp / "out")
        self.assertEqual((kind, files), ("tar", ["d/f.txt"]))

    def test_tar_symlink(self):
        t = tarfile.TarInfo("s")
        t.type, t.linkname = tarfile.SYMTYPE, "/etc/passwd"
        self._rejects(tar_members(self.tmp / "t.tar", [t]), "symlink")

    def test_tar_hardlink(self):
        t = tarfile.TarInfo("h")
        t.type, t.linkname = tarfile.LNKTYPE, "x"
        self._rejects(tar_members(self.tmp / "t.tar", [t]), "hard link")

    def test_tar_device(self):
        t = tarfile.TarInfo("dev")
        t.type = tarfile.CHRTYPE
        self._rejects(tar_members(self.tmp / "t.tar", [t]), "special")

    def test_tar_traversal(self):
        t = tarfile.TarInfo("../../x")
        self._rejects(tar_members(self.tmp / "t.tar", [t], {"../../x": b"x"}), "parent reference")

    def test_directory_symlink_rejected(self):
        src = self.tmp / "src"
        src.mkdir()
        (src / "f").write_text("x")
        os.symlink("/etc/passwd", src / "l")
        self._rejects(src, "non-regular")

    def test_unsupported(self):
        p = self.tmp / "x.bin"
        p.write_bytes(b"not an archive")
        with self.assertRaises(ArchiveError):
            extract(p, self.tmp / "out")


if __name__ == "__main__":
    unittest.main()
