"""RLT SDK tests.

Unit tests use a stand-in executable (process failures, timeouts, forged digests,
missing dependencies, identity checks). Integration tests run the real RLT and need
RLT_SDK_RLT_ROOT (a built checkout at the pinned commit) or an installation; they
skip, saying why, otherwise.
"""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

from rlt_sdk import RLT, IdentityError, MissingDependency, _pins
from rlt_sdk.discovery import locate

AXIOMS = """sets:
  - id: PEANO-ARITH
    file: spec/peano-arith.rlt
    sha256: 00ceffa9a60b53286f350edbf2f1a5f48a14169a9b09a82cbedc6f9956ff01e4
    source: X
  - id: ROBINSON-Q
    file: spec/robinson-q.rlt
    sha256: 4ad55192222576e3901abc4ee7ea5a6760b64ff212e8c55796ab9847e423b00c
definitions:
  file: spec/definitions.rlt
  sha256: 122e37fc627b136023a1a5ffac0344162ed77ae95312248a9f6a76c2b639ecda
"""


def fake_root(td: Path, script: str) -> Path:
    root = Path(tempfile.mkdtemp(dir=td)) / "rlt"
    (root / "kernel").mkdir(parents=True)
    (root / "spec").mkdir()
    (root / "conventions").mkdir()
    (root / "spec" / "axioms.yaml").write_text(AXIOMS)
    (root / "conventions" / "nat-dec.yaml").write_text("x")
    b = root / "target" / "release" / "rlt"
    b.parent.mkdir(parents=True)
    b.write_text("#!" + sys.executable + "\n" + textwrap.dedent(script))
    b.chmod(b.stat().st_mode | stat.S_IEXEC)
    return root


def audit_doc(status="VERIFIED", exit_=0, **extra) -> dict:
    from rlt_rv.compare.rltbridge import audit_digest
    d = {"format": "rlt-audit/1", "status": status, "exit": exit_, "obligations": [], "errors": [],
         "evidence": {"mathematical": {"status": "ESTABLISHED"}}, **extra}
    d["result_sha256"] = audit_digest(d)
    return d


class Unit(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.dir = Path(self.td.name)
        self.saved = {k: os.environ.get(k) for k in ("RLT_SDK_RLT_ROOT", "RLT_SDK_HOME")}
        os.environ.pop("RLT_SDK_RLT_ROOT", None)
        os.environ["RLT_SDK_HOME"] = str(self.dir / "home")

    def tearDown(self):
        for k, v in self.saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.td.cleanup()

    def client(self, script, **kw):
        return RLT(fake_root(self.dir, script), strict=False, **kw)

    def test_missing_installation_message(self):
        with self.assertRaises(MissingDependency) as cm:
            locate()
        self.assertIn("rlt-sdk doctor", str(cm.exception))
        self.assertIn("install.sh", str(cm.exception))

    def test_missing_executable_message(self):
        root = fake_root(self.dir, "pass")
        (root / "target" / "release" / "rlt").unlink()
        with self.assertRaises(MissingDependency) as cm:
            RLT(root, strict=False)
        self.assertIn("cargo build --release --locked", str(cm.exception))

    def test_not_a_checkout(self):
        (self.dir / "x").mkdir()
        with self.assertRaises(MissingDependency):
            RLT(self.dir / "x")

    def test_strict_refuses_unpinned(self):
        root = fake_root(self.dir, "pass")
        with self.assertRaises(IdentityError) as cm:
            RLT(root)
        self.assertIn(_pins.RLT_COMMIT, str(cm.exception))
        r = RLT(root, strict=False)
        self.assertEqual(r.identity.to_dict()["status"], "UNPINNED")

    def test_claim_is_explicit(self):
        r = self.client("pass")
        c = r.claim("30 = 2 × 3 × 5")
        self.assertEqual(c["format"], "rlt-claim/1")
        self.assertEqual(c["statement"], {"written": "30 = 2 × 3 × 5", "convention": "NAT-DEC", "mode": "unconditional"})
        self.assertEqual(c["axiom_set"]["id"], "PEANO-ARITH")
        self.assertEqual(len(c["axiom_set"]["sha256"]), 64)
        c = r.claim("∀x. 1 + x = x + 1", convention="NAT-LOGIC", axiom_set="ROBINSON-Q",
                    assumptions=[("comm", "∀x. ∀y. x + y = y + x")], discover=True, bounds={"depth": 3})
        self.assertEqual(c["statement"]["mode"], "conditional")
        self.assertEqual(c["discovery"], {"bounds": {"depth": 3}})
        with self.assertRaises(ValueError):
            r.claim("1 = 1", axiom_set="NOT-REGISTERED")
        with self.assertRaises(ValueError):
            r.claim("1 = 1", bounds={"depth": 13})
        with self.assertRaises(ValueError):
            r.claim("1 = 1", assumptions=[("a", "1 = 1")], mode="unconditional")
        with self.assertRaises(ValueError):
            r.claim("1 = 1", definitions=self.dir / "outside.rlt")

    def test_inline_certificate_pin(self):
        r = self.client("pass")
        cert = self.dir / "c.rlt"
        cert.write_bytes(b"(rlt-proof)")
        c = r.claim("1 = 1", certificate=cert)
        import hashlib
        self.assertEqual(c["certificate"], {"inline": "(rlt-proof)", "sha256": hashlib.sha256(b"(rlt-proof)").hexdigest()})

    def test_verified_response_passes_through(self):
        doc = audit_doc()
        r = self.client(f"import sys; sys.stdin.read(); print({json.dumps(json.dumps(doc))}); sys.exit(0)")
        res = r.audit(r.claim("1 = 1"))
        self.assertEqual(res.status, "VERIFIED")
        self.assertTrue(res.verified and res.digest_verified)

    def test_forged_digest_detected(self):
        doc = audit_doc()
        doc["status"] = "VERIFIED"
        doc["evidence"]["mathematical"]["status"] = "FORGED"
        r = self.client(f"import sys; sys.stdin.read(); print({json.dumps(json.dumps(doc))}); sys.exit(0)")
        res = r.audit(r.claim("1 = 1"))
        self.assertEqual(res.status, "DIGEST_MISMATCH")
        self.assertFalse(res.verified)

    def test_exit_disagreement_detected(self):
        doc = audit_doc()
        r = self.client(f"import sys; sys.stdin.read(); print({json.dumps(json.dumps(doc))}); sys.exit(1)")
        self.assertEqual(r.audit(r.claim("1 = 1")).status, "DIGEST_MISMATCH")

    def test_timeout_kills_process_group(self):
        marker = self.dir / "child-alive"
        r = self.client(f"""
            import os, sys, time
            if os.fork() == 0:
                time.sleep(3); open({str(marker)!r}, 'w').write('x'); os._exit(0)
            time.sleep(60)
            """, timeout=1)
        res = r.audit(r.claim("1 = 1"))
        self.assertEqual(res.status, "TIMEOUT")
        self.assertIsNone(res.exit)
        import time
        time.sleep(4)
        self.assertFalse(marker.exists(), "a child of the timed-out process survived")

    def test_crash_and_garbage(self):
        r = self.client("import os; os.kill(os.getpid(), 9)")
        self.assertEqual(r.audit(r.claim("1 = 1")).status, "PROCESS_ERROR")
        r = self.client("print('not json')")
        self.assertEqual(r.audit(r.claim("1 = 1")).status, "OUTPUT_ERROR")

    def test_cli_exit_codes(self):
        from rlt_sdk.cli import main
        doc = audit_doc("NOT_VERIFIED", 1)
        root = fake_root(self.dir, f"import sys; sys.stdin.read(); print({json.dumps(json.dumps(doc))}); sys.exit(1)")
        self.assertEqual(main(["--rlt-root", str(root), "--allow-unpinned", "--json", "prove", "1 = 2"]), 1)
        self.assertEqual(main(["--rlt-root", str(root), "prove", "1 = 2"]), 6)          # unpinned, strict
        self.assertEqual(main(["--rlt-root", str(self.dir / "nowhere"), "prove", "1 = 2"]), 6)


def real_root():
    r = os.environ.get("RLT_SDK_RLT_ROOT")
    try:
        RLT(r) if r else RLT()
        return None
    except Exception as exc:
        return f"no pinned RLT available ({exc})"


SKIP = real_root()


@unittest.skipIf(SKIP, SKIP or "")
class Integration(unittest.TestCase):
    def test_design_target(self):
        rlt = RLT()
        r = rlt.prove("30 = 2 × 3 × 5")
        self.assertTrue(r.verified, r.summary())
        self.assertEqual(r.axiom_set["id"], "PEANO-ARITH")
        self.assertEqual(r.statement["convention"], "NAT-DEC")
        self.assertEqual(r.to_dict()["format"], "rlt-sdk/result/1")

    def test_audit_file_and_result_verification(self):
        rlt = RLT()
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "claim.json"
            p.write_text(json.dumps(rlt.claim("(1 + 1) × 3 × 5 = 30", discover=True)), encoding="utf-8")
            r = rlt.audit(p)
            self.assertEqual(r.status, "VERIFIED")
            out = Path(td) / "audit.json"
            out.write_text(json.dumps({**r.document, "environment": r.environment}), encoding="utf-8")
            self.assertTrue(rlt.verify_result(out))
            forged = dict(r.document, status="NOT_VERIFIED")
            self.assertFalse(rlt.verify_result(forged))

    def test_mathematical_demonstrations(self):
        from rlt_sdk import demos
        rows = demos.run(RLT(), demos.MATH, verbose=False)
        bad = [r for r in rows if r["result"] != "MATCH"]
        self.assertEqual(bad, [])
        self.assertGreaterEqual(len(rows), 20)

    def test_doctor(self):
        cp = subprocess.run([sys.executable, "-m", "rlt_sdk", "--json", "doctor"], capture_output=True, text=True,
                            timeout=600)
        doc = json.loads(cp.stdout or "{}")
        self.assertEqual([c for c in doc["checks"] if c["status"] == "FAIL"], [])
        self.assertEqual(cp.returncode, 0)


if __name__ == "__main__":
    unittest.main()
