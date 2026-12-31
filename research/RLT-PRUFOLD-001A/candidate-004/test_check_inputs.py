#!/usr/bin/env python3
"""Regression controls for check_inputs.py. Usage: python3 -I test_check_inputs.py [LOCK...]

R1 is the defect found in review on 2026-12-31: tables after the last [[package]] overwrote its
fields, so `zmij` in examples/Cargo.lock was never checked. Each LOCK given is also parsed.
"""
import hashlib
import importlib.util
import io
import re
import tarfile
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
import sys

spec = importlib.util.spec_from_file_location("check_inputs", Path(__file__).with_name("check_inputs.py"))
ci = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci)
REG = "registry+https://github.com/rust-lang/crates.io-index"
LOCKS = sys.argv[1:]


def crate(name, text):
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode="w:gz") as t:
        info = tarfile.TarInfo(f"{name}/src/lib.rs")
        info.size = len(text)
        t.addfile(info, io.BytesIO(text))
    return b.getvalue()


def lock(sums, tail=""):
    return "version = 4\n\n" + "\n".join(
        f'[[package]]\nname = "{n}"\nversion = "1.0.0"\nsource = "{REG}"\nchecksum = "{s}"\n'
        f'dependencies = [\n "x",\n]\n' for n, s in sums.items()) + tail


TAIL = ('\n[[patch.unused]]\nname = "curve25519-dalek"\nversion = "4.1.3"\n'
        'source = "git+https://example.invalid/a?tag=t#' + "a" * 40 + '"\n'
        '\n[[patch.unused]]\nname = "sha2"\nversion = "0.10.6"\n'
        'source = "git+https://example.invalid/b?tag=t#' + "b" * 40 + '"\n')


def old_parser(text):  # the replaced implementation, kept to show that the fixture exposes it
    return [dict(re.findall(r'^(name|version|source|checksum) = "(.*)"$', b, re.M))
            for b in text.split("[[package]]")[1:]]


class Controls(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.home = Path(self.d.name)
        self.cache = self.home / "registry/cache/idx"
        self.cache.mkdir(parents=True)
        self.sums = {}
        for n in ("anyhow", "zmij"):
            b = crate(f"{n}-1.0.0", b"// " + n.encode())
            (self.cache / f"{n}-1.0.0.crate").write_bytes(b)
            self.sums[n] = hashlib.sha256(b).hexdigest()
        self.lock = self.home / "Cargo.lock"
        self.lock.write_text(lock(self.sums, TAIL))

    def run_check(self, fn):
        out = io.StringIO()
        with redirect_stdout(out):
            ok = fn(str(self.lock), str(self.home))
        return ok, out.getvalue()

    def test_R1_last_package_survives_patch_unused(self):
        text = self.lock.read_text()
        self.assertEqual(old_parser(text)[-1]["name"], "sha2")
        self.assertEqual([p["name"] for p in ci.parse_lock(text)], ["anyhow", "zmij"])

    def test_R2_changed_last_crate_is_caught(self):
        self.assertTrue(self.run_check(ci.crates)[0])
        (self.cache / "zmij-1.0.0.crate").write_bytes(b"changed")
        ok, out = self.run_check(ci.crates)
        self.assertFalse(ok)
        self.assertIn("zmij-1.0.0.crate", out)

    def test_R3_malformed_entries_are_refused(self):
        for bad in ('[[package]]\nname = "a"\nversion = "1"\nsource = "%s"\n' % REG,
                    '[[package]]\nname = "a"\nversion = "1"\nsource = "git+https://x#short"\n',
                    '[[package]]\nname = "a"\nversion = "1"\nsource = "sparse+https://x"\n',
                    '[[package]]\nname = "a"\nname = "b"\nversion = "1"\n', '[[package]]\nname = "a"\n'):
            with self.assertRaises(ValueError):
                ci.parse_lock(bad)

    def test_R4_unpacked_sources(self):
        src = self.home / "registry/src/idx/zmij-1.0.0"
        (src / "src").mkdir(parents=True)
        (src / "src/lib.rs").write_bytes(b"// zmij")
        (src / ".cargo-ok").write_text("ok")
        self.assertTrue(self.run_check(ci.unpacked)[0])
        (src / "build.rs").write_text("extra")
        self.assertFalse(self.run_check(ci.unpacked)[0])
        (src / "build.rs").rename(self.home / "aside")
        (src / "src/lib.rs").write_bytes(b"// zmik")
        self.assertFalse(self.run_check(ci.unpacked)[0])

    def test_R5_real_locks(self):
        for path in LOCKS:
            text = Path(path).read_text()
            self.assertEqual(len(ci.parse_lock(text)), text.count("[[package]]\n"))
            last = re.findall(r'\[\[package\]\]\nname = "(.*)"', text)[-1]
            self.assertEqual(ci.parse_lock(text)[-1]["name"], last)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=2)
