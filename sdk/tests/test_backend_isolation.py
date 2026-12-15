"""RLT-SDK-002-CORRECTION-001: a backend-absent phase has to be one.

The SDK discovers the optional backends through its environment variables and then through PATH. These controls put
backends on PATH only, one or both, and hold the acceptance tools to it: scripts/backend-free-path.sh must hide them and
nothing else, and scripts/backend_discovery.py must refuse a phase, or a workspace, whose label is wrong.
Stub executables suffice except in RealBackends.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from rlt_sdk import _pins
from rlt_sdk.workspace import Workspace
from rlt_sdk.workspace import examples as ex

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
VARIABLES = ("RLT_SDK_OXILEAN_VERIFY", "RLT_SDK_OXILEAN_PROVENANCE", "RLT_SDK_NANODA_PERDECL", "RLT_SDK_NANODA_PINNED", "RLT_SDK_NANODA_PATCHED")
SIX = ["OX-PASS", "OX-WRONG", "OX-REDEFINED", "OX-INVALID", "OX-SORRY", "EN-COMPARE"]
OXI, NANODA = os.environ.get("RLT_SDK_OXILEAN_VERIFY"), os.environ.get("RLT_SDK_NANODA_PINNED")


class Case(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.dir = Path(td.name).resolve()

    def stub(self, where: str, *names: str) -> Path:
        """Stand-ins that pass the SDK's identity checks: the stub's own digest in a build record with the pinned values."""
        d = self.dir / where
        d.mkdir(exist_ok=True)
        for n in names:
            exe = d / {"oxilean": "oxilean-verify", "nanoda": "rlt-oxi-nanoda-perdecl"}.get(n, n)
            exe.write_text(f"#!/bin/sh\necho stub {n}\n")
            exe.chmod(0o755)
            if n == "oxilean":
                (d / "build-provenance.json").write_text(json.dumps({
                    "source_commit": _pins.OXILEAN_SOURCE_COMMIT, "cargo_lock_sha256": _pins.OXILEAN_CARGO_LOCK_SHA256,
                    "rust_toolchain": _pins.OXILEAN_RUST_TOOLCHAIN, "version": _pins.OXILEAN_VERSION,
                    "lean4export_commit": _pins.OXILEAN_LEAN4EXPORT_COMMIT, "executable_sha256": hashlib.sha256(exe.read_bytes()).hexdigest()}))
        return d

    def env(self, *dirs, **extra) -> dict:
        e = {k: v for k, v in os.environ.items() if k not in VARIABLES}
        return {**e, "PATH": os.pathsep.join([*map(str, dirs), "/usr/bin", "/bin"]), "PYTHONDONTWRITEBYTECODE": "1", **extra}

    def free(self, env: dict, name="free", code=0) -> str:
        cp = subprocess.run(["sh", str(SCRIPTS / "backend-free-path.sh"), str(self.dir / name)], env=env, cwd=self.dir, capture_output=True, text=True)
        self.assertEqual(cp.returncode, code, cp.stderr)
        return cp.stdout.strip()

    def check(self, env: dict, what: str, target, *args):
        cp = subprocess.run([sys.executable, str(SCRIPTS / "backend_discovery.py"), what, str(target), *map(str, args)], env=env, capture_output=True, text=True)
        return cp.returncode, (json.loads(cp.stdout) if cp.stdout else None), cp.stderr

    def discover(self, env, *args):
        code, doc, err = self.check(env, "discover", self.dir / "record.json", *args)
        self.assertEqual(doc, json.loads((self.dir / "record.json").read_text()), err)
        return code, {n: b["available"] for n, b in doc["backends"].items()}, doc

    def lean(self, env: dict, where="ws") -> Workspace:
        with mock.patch.dict(os.environ, env, clear=True):
            ex.materialize("lean", self.dir / f"{where}-example")
            ws = Workspace.register(self.dir / f"{where}-example/registration.json", self.dir / where)
            ws.acquire(self.dir / f"{where}-example/materials")
            ws.execute(allow_exec=True)
            self.doc = ws.reconcile()
        return ws


class Discovery(Case):
    def test_path_alone_is_enough_for_discovery(self):
        """The accepted SDK behaviour the failed candidate overlooked: variables unset, backends in use."""
        env = self.env(self.stub("bin", "oxilean", "nanoda"))
        code, found, doc = self.discover(env, "--expect", "absent")
        self.assertEqual((code, found, doc["variables"], doc["as_expected"]), (1, {"oxilean": True, "nanoda": True}, {}, False))

    def test_isolation_hides_both_names_and_nothing_else(self):
        d = self.stub("bin", "oxilean", "nanoda", "other-tool")
        before = {p.name: p.read_bytes() for p in d.iterdir()}
        env = self.env(d)
        env["PATH"] = self.free(env)
        code, found, doc = self.discover(env, "--expect", "absent")
        self.assertEqual((code, found, doc["problems"]), (0, {"oxilean": False, "nanoda": False}, []))
        self.assertEqual([b["on_path"] for b in doc["backends"].values()], [None, None])
        self.assertEqual(subprocess.run(["other-tool"], env=env, executable=str(self.dir / "free/1/other-tool"), capture_output=True).stdout, b"stub other-tool\n")
        self.assertEqual(before, {p.name: p.read_bytes() for p in d.iterdir()})

    def test_mixed_availability(self):
        for one, other in (("oxilean", "nanoda"), ("nanoda", "oxilean")):
            with self.subTest(one):
                env = self.env(self.stub(f"only-{one}", one))
                code, found, doc = self.discover(env, "--expect", "absent")
                self.assertEqual((code, found), (1, {one: True, other: False}))
                self.assertEqual(len(doc["problems"]), 1)
                env["PATH"] = self.free(env, f"free-{one}")
                self.assertEqual(self.discover(env, "--expect", "absent")[0], 0)

    def test_every_occurrence_on_path_is_hidden(self):
        a, b, c = self.stub("a", "oxilean"), self.stub("b", "nanoda", "oxilean"), self.stub("c", "tool")
        (self.dir / "links").mkdir()
        (self.dir / "links/oxilean-verify").symlink_to(a / "oxilean-verify")   # as an installation links it
        (self.dir / "links/rlt-oxi-nanoda-perdecl").symlink_to("nowhere")
        env = self.env(a, b, c, self.dir / "links", a)
        new = self.free(env).split(os.pathsep)
        self.assertEqual((len(new), new[2], new[5:]), (7, str(c), ["/usr/bin", "/bin"]))
        self.assertEqual(self.discover({**env, "PATH": os.pathsep.join(new)}, "--expect", "absent")[0], 0)

    def test_relative_entries_are_dropped_and_a_clean_path_is_kept(self):
        self.stub(".", "oxilean", "nanoda")
        env = self.env()
        self.assertEqual(self.free(env, "x"), "/usr/bin:/bin")
        self.assertEqual(self.free({**env, "PATH": ".::/usr/bin:/bin:"}, "y"), "/usr/bin:/bin")
        self.free(env, ".", code=64)  # not empty

    def test_a_variable_defeats_absence_even_on_a_clean_path(self):
        d = self.stub("bin", "oxilean")
        code, found, doc = self.discover(self.env(RLT_SDK_OXILEAN_VERIFY=str(d / "oxilean-verify")), "--expect", "absent")
        self.assertEqual((code, found["oxilean"]), (1, True))

    def test_presence_means_the_named_executables(self):
        d, other = self.stub("bin", "oxilean", "nanoda"), self.stub("other", "oxilean", "nanoda")
        named = {"RLT_SDK_OXILEAN_VERIFY": str(d / "oxilean-verify"), "RLT_SDK_NANODA_PERDECL": str(d / "rlt-oxi-nanoda-perdecl")}
        want = ["--expect", "present", "--oxilean", d / "oxilean-verify", "--nanoda", d / "rlt-oxi-nanoda-perdecl"]
        self.assertEqual(self.discover(self.env(**named), *want)[0], 0)
        self.assertEqual(self.discover(self.env(d), *want)[0], 1)            # found, but only by PATH
        self.assertEqual(self.discover(self.env(other, **named), *want)[0], 1)  # another pair is within reach
        self.assertEqual(self.discover(self.env(**{**named, "RLT_SDK_NANODA_PERDECL": str(other / "rlt-oxi-nanoda-perdecl")}), *want)[0], 1)
        self.assertEqual(self.discover(self.env(), *want)[0], 1)


class Evidence(Case):
    def test_absent_workspace(self):
        env = self.env(self.stub("bin", "oxilean", "nanoda"))
        env["PATH"] = self.free(env)
        ws = self.lean(env)
        self.assertEqual((self.doc["overall"]["status"], self.doc["overall"]["optional_not_satisfied"]), ("OBLIGATIONS_SATISFIED", SIX))
        self.assertEqual(self.check(env, "evidence", ws.root, "--expect", "absent")[0], 0)

    def test_one_backend_on_path_is_neither_absence_nor_agreement(self):
        for one in ("oxilean", "nanoda"):
            with self.subTest(one):
                env = self.env(self.stub(f"only-{one}", one))
                ws = self.lean(env, f"ws-{one}")
                en = next(o for o in self.doc["obligations"] if o["id"] == "EN-COMPARE")
                self.assertEqual((en["execution"]["status"], en["test_obligation"]["status"]), ("UNAVAILABLE", "UNRESOLVED"))
                self.assertEqual(self.doc["overall"]["optional_not_satisfied"], SIX)  # the summary alone looks like absence
                code, _, err = self.check(env, "evidence", ws.root, "--expect", "absent")
                self.assertEqual((code, f"{one} was " in err), (1, True), err)

    def test_an_empty_workspace_shows_nothing(self):
        (self.dir / "ws").mkdir()
        self.assertEqual(self.check(self.env(), "evidence", self.dir / "ws", "--expect", "absent")[0], 1)


@unittest.skipUnless(OXI and NANODA, "RLT_SDK_OXILEAN_VERIFY and RLT_SDK_NANODA_PINNED not set (OxiLean is optional)")
class RealBackends(Case):
    def test_the_failure_and_its_correction(self):
        """Independent failure 001: both backends reachable through PATH alone, as links, every variable unset."""
        bin_ = self.dir / "bin"
        bin_.mkdir()
        (bin_ / "oxilean-verify").symlink_to(Path(OXI).resolve())
        (bin_ / "rlt-oxi-nanoda-perdecl").symlink_to(Path(NANODA).resolve())
        env = self.env(bin_)
        ws = self.lean(env, "exposed")
        self.assertEqual(self.doc["overall"]["optional_not_satisfied"], [])  # what the VPS observed
        self.assertEqual(self.check(env, "evidence", ws.root, "--expect", "absent")[0], 1)
        named = ("--expect", "present", "--oxilean", OXI, "--nanoda", NANODA)
        self.assertEqual(self.check(env, "evidence", ws.root, *named)[0], 0)
        self.assertEqual(self.check(env, "evidence", ws.root, *named[:3], "/bin/sh", *named[4:])[0], 1)
        self.assertEqual(self.check(env, "evidence", ws.root, *named[:5], "/bin/sh")[0], 1)
        env["PATH"] = self.free(env)
        ws = self.lean(env, "isolated")
        self.assertEqual(self.doc["overall"]["optional_not_satisfied"], SIX)
        self.assertEqual(self.check(env, "evidence", ws.root, "--expect", "absent")[0], 0)


if __name__ == "__main__":
    unittest.main()
