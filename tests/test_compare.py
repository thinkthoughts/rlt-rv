"""RLT-RV-004 comparative verification: registry, isolation, assessment, adversarial controls.

Execution tests need Linux user namespaces; they are skipped (with the reason)
where the sandbox cannot be established — never run unisolated. RLT audits run
when RLT_RV_AUDIT_ROOT names a built RLT checkout with `rlt audit`.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from rlt_rv.compare import assess as A
from rlt_rv.compare import execute, rltbridge, sandbox
from rlt_rv.compare.registry import RegistryError, load, strict_loads, validate, verify_inputs

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "rv004-synthetic"


def isolation_reason() -> str | None:
    try:
        sandbox.probe()
        return None
    except sandbox.IsolationUnavailable as exc:
        return str(exc)


ISO = isolation_reason()
RLT_ROOT = os.environ.get("RLT_RV_AUDIT_ROOT")


def rlt_ready() -> bool:
    try:
        rltbridge.locate(RLT_ROOT, None)
        return True
    except FileNotFoundError:
        return False


class Variant:
    """A copy of the example directory with an edited experiment registry."""

    def __init__(self, edit=None, files: dict | None = None):
        self.td = tempfile.TemporaryDirectory(prefix="rv004-test-")
        self.dir = Path(self.td.name) / "exp"
        shutil.copytree(EXAMPLE, self.dir, ignore=shutil.ignore_patterns("expected", "__pycache__"))
        for rel, data in (files or {}).items():
            (self.dir / rel).write_bytes(data)
        doc = json.loads((self.dir / "experiment.json").read_text(encoding="utf-8"))
        if edit:
            edit(doc)
        (self.dir / "experiment.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        self.path = self.dir / "experiment.json"

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.td.cleanup()


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def base_doc() -> dict:
    return json.loads((EXAMPLE / "experiment.json").read_text(encoding="utf-8"))


class TestRegistry(unittest.TestCase):
    def bad(self, edit, needle):
        d = base_doc()
        edit(d)
        with self.assertRaises(RegistryError) as cm:
            validate(d)
        self.assertIn(needle, str(cm.exception))

    def test_example_is_valid_and_inputs_verify(self):
        doc, digest = load(EXAMPLE / "experiment.json")
        self.assertEqual(len(verify_inputs(doc, EXAMPLE)), 5)
        self.assertRegex(digest, r"^[0-9a-f]{64}$")

    def test_strict_json(self):
        for raw, needle in ((b'{"a":1,"a":2}', "duplicate"), (b'{"a":1.5}', "non-integer"),
                            (b'{"a":NaN}', "non-integer"), (b"\xff", "UTF-8")):
            with self.assertRaises(RegistryError) as cm:
                strict_loads(raw)
            self.assertIn(needle, str(cm.exception))

    def test_refusals(self):
        self.bad(lambda d: d.update(extra=1), "unknown key")
        self.bad(lambda d: d["subject"]["candidate"].update(commit=d["subject"]["baseline"]["commit"]), "different commits")
        self.bad(lambda d: d["subject"]["baseline"].update(commit="8e2e5d8"), "40-hex")
        self.bad(lambda d: d["subject"]["bundle"].update(path="../subject.bundle"), "plain components")
        self.bad(lambda d: d["subject"]["bundle"].update(path="/etc/passwd"), "relative")
        self.bad(lambda d: d["harness"].update(argv=["{python}", "{harness}/run_case.py"]), "{case}")
        self.bad(lambda d: d["harness"].update(argv=["{python}", "{home}", "{case}"]), "placeholder")
        self.bad(lambda d: d["execution"].update(network="allowed"), "denied")
        self.bad(lambda d: d["execution"].update(timeout_seconds=0), "timeout_seconds")
        self.bad(lambda d: d["cases"][0]["expect"].update(baseline="PASS"), "counterexample case expects")
        self.bad(lambda d: d["cases"][0].update(requirement="REQ-NONE"), "unknown requirement")
        self.bad(lambda d: d.update(cases=[c for c in d["cases"] if c["kind"] != "negative-control"]),
                 "negative-control")
        self.bad(lambda d: d.update(cases=[c for c in d["cases"] if c["kind"] != "regression"]), "regression")
        self.bad(lambda d: d["cases"].append(copy.deepcopy(d["cases"][0])), "duplicate id")

    def test_pinned_inputs_fail_closed(self):
        with Variant(files={"run_case.py": b"print('tampered')\n"}) as v:
            with self.assertRaises(RegistryError):
                verify_inputs(load(v.path)[0], v.dir)
            a = execute(v.path, None, allow_exec=True, skip_rlt=True)
            self.assertEqual(a["overall"]["status"], "INVALID")
        with Variant() as v:
            (v.dir / "claims" / "thirty.json").unlink()
            (v.dir / "claims" / "thirty.json").symlink_to(EXAMPLE / "claims" / "thirty.json")
            a = execute(v.path, None, allow_exec=True, skip_rlt=True)
            self.assertEqual(a["overall"]["status"], "INVALID")
            self.assertIn("symbolic link", a["overall"]["reasons"][0])


class TestAuthorization(unittest.TestCase):
    def test_no_execution_without_authorization(self):
        with mock.patch.object(sandbox, "probe", side_effect=AssertionError("probe must not run")) as p, \
                mock.patch.object(sandbox, "run_isolated", side_effect=AssertionError("nothing may run")):
            a = execute(EXAMPLE / "experiment.json", None, allow_exec=False)
        self.assertEqual((a["overall"]["status"], a["overall"]["exit"]), ("INVALID", 2))
        self.assertIn("not authorized", a["overall"]["reasons"][0])
        self.assertFalse(p.called)

    def test_no_unisolated_fallback(self):
        with mock.patch.object(sandbox, "probe", side_effect=sandbox.IsolationUnavailable("simulated")), \
                mock.patch.object(sandbox, "run_isolated", side_effect=AssertionError("nothing may run")):
            a = execute(EXAMPLE / "experiment.json", None, allow_exec=True, skip_rlt=True)
        self.assertEqual(a["overall"]["status"], "INVALID")
        self.assertIn("IsolationUnavailable", a["overall"]["reasons"][0])


@unittest.skipIf(ISO is not None, f"isolation unavailable: {ISO}")
class TestSandbox(unittest.TestCase):
    def test_isolation_properties(self):
        with tempfile.TemporaryDirectory() as td:
            Path(td, "p.py").write_text(
                "import os, socket, json\n"
                "r = {'pid': os.getpid()}\n"
                "try:\n socket.create_connection(('1.1.1.1', 80), timeout=2); r['net'] = True\n"
                "except OSError: r['net'] = False\n"
                "r['home'] = os.listdir('/home') if os.path.isdir('/home') else []\n"
                "r['root'] = os.listdir('/root') if os.path.isdir('/root') else []\n"
                "try:\n open('/mnt/rv/work/w', 'w'); r['work_writable'] = True\n"
                "except OSError: r['work_writable'] = False\n"
                "open('/tmp/scratch', 'w').write('x'); r['tmp_writable'] = True\n"
                "r['env'] = sorted(os.environ)\n"
                "print(json.dumps(r))\n")
            os.environ["RV_SECRET_TOKEN"] = "do-not-leak"
            try:
                res = sandbox.run_isolated(Path(td), [sandbox.interpreter(), "-I", "-B", "p.py"], timeout=20,
                                           memory_mb=512, max_output=65536)
            finally:
                del os.environ["RV_SECRET_TOKEN"]
        r = json.loads(res.stdout)
        self.assertEqual(r["pid"], 1)
        self.assertFalse(r["net"])
        # empty, apart from the path leading to interpreter files bound back (RLT-RV-005)
        top = lambda h: sorted({k[len(h) + 1:].split("/")[0] for k in sandbox._python_paths() if k.startswith(h + "/")})
        self.assertEqual((r["home"], r["root"]), (top("/home"), top("/root")))
        self.assertFalse(r["work_writable"])
        self.assertTrue(r["tmp_writable"])
        self.assertNotIn("RV_SECRET_TOKEN", r["env"])

    def test_timeout_and_output_cap(self):
        with tempfile.TemporaryDirectory() as td:
            Path(td, "h.py").write_text("import time\ntime.sleep(30)\n")
            Path(td, "o.py").write_text("print('x' * 100000)\n")
            r = sandbox.run_isolated(Path(td), [sandbox.interpreter(), "-I", "h.py"], timeout=1, memory_mb=256,
                                     max_output=1024)
            self.assertTrue(r.timed_out)
            self.assertIsNone(r.returncode)
            r = sandbox.run_isolated(Path(td), [sandbox.interpreter(), "-I", "o.py"], timeout=10, memory_mb=256,
                                     max_output=1024)
            self.assertTrue(r.stdout_truncated)


@unittest.skipIf(ISO is not None, f"isolation unavailable: {ISO}")
class TestSandboxHardening(unittest.TestCase):
    """RLT-SDK-001 review: inherited mounts, host processes, /dev/shm, output and process limits."""

    def run_py(self, code: str, **kw):
        with tempfile.TemporaryDirectory() as td:
            Path(td, "p.py").write_text(code)
            return sandbox.run_isolated(Path(td), [sandbox.interpreter(), "-I", "-B", "p.py"],
                                        timeout=kw.get("timeout", 20), memory_mb=512,
                                        max_output=kw.get("max_output", 1 << 20))

    def test_every_inherited_mount_is_read_only(self):
        r = self.run_py(
            "import json\nrows = []\n"
            "for line in open('/proc/self/mountinfo'):\n"
            "    f = line.split()\n    rows.append((f[4], f[5].split(',')))\n"
            "import os\n"
            "def reachable(p):\n    try:\n        os.stat(p); return True\n    except OSError:\n        return False\n"
            "print(json.dumps([(mp, o) for mp, o in rows if reachable(mp)]))\n")
        # a mount point listed twice is stacked: only the last (topmost) mount is reachable;
        # mount points the subject cannot look up at all are left out (sandbox.READONLY_ROOT skips them)
        rows = list(dict(json.loads(r.stdout)).items())
        own = {"/mnt", "/mnt/rv/work", "/tmp", "/proc", "/dev/shm", *sandbox.HIDDEN}
        writable = [mp for mp, opts in rows if "ro" not in opts and mp not in own and not mp.startswith("/mnt/rv/")
                    and not any(mp.startswith(h + "/") for h in sandbox.HIDDEN)]
        self.assertEqual(writable, [], "inherited mounts left writable inside the sandbox")
        self.assertIn("/", [mp for mp, opts in rows if "ro" in opts])

    def test_host_processes_are_not_visible(self):
        r = self.run_py("import os\nprint(len([p for p in os.listdir('/proc') if p.isdigit()]))\n")
        self.assertLessEqual(int(r.stdout), 3)

    def test_dev_shm_is_private(self):
        if not os.path.isdir("/dev/shm") or not os.access("/dev/shm", os.W_OK):
            self.skipTest("no writable /dev/shm on the host")
        with tempfile.NamedTemporaryFile(dir="/dev/shm", prefix="rv-host-") as marker:
            name = os.path.basename(marker.name)
            r = self.run_py("import os\nprint(sorted(os.listdir('/dev/shm')))\n"
                            "open('/dev/shm/rv-from-sandbox', 'w').write('x')\n")
            self.assertNotIn(name, r.stdout.decode())
        self.assertFalse(os.path.exists("/dev/shm/rv-from-sandbox"))

    def test_unbounded_output_is_drained_with_bounded_capture(self):
        r = self.run_py("import os\nos.write(1, b'y' * (32 << 20))\n", max_output=4096)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(len(r.stdout), 4096)
        self.assertTrue(r.stdout_truncated)

    @unittest.skipIf(os.getuid() == 0, "RLIMIT_NPROC does not bind uid 0")
    def test_process_count_is_limited(self):
        r = self.run_py("import os, time\nn = 0\ntry:\n"
                        "    while n < 100000:\n"
                        "        if os.fork() == 0:\n            time.sleep(5); os._exit(0)\n"
                        "        n += 1\nexcept OSError:\n    pass\nprint(n)\n", timeout=30)
        self.assertLess(int(r.stdout or b"0"), 100000)


@unittest.skipIf(ISO is not None, f"isolation unavailable: {ISO}")
class TestComparative(unittest.TestCase):
    def run_variant(self, edit=None, files=None, rlt=False):
        with Variant(edit, files) as v:
            return execute(v.path, None, allow_exec=True, rlt_root=RLT_ROOT, skip_rlt=not rlt)

    def test_demo_without_rlt_is_at_most_inconclusive(self):
        a = self.run_variant()
        self.assertEqual(a["overall"]["status"], "INCONCLUSIVE")
        self.assertIn("RLT claim not audited", " ".join(a["overall"]["reasons"]))
        spokes = next(r for r in a["requirements"] if r["id"] == "REQ-SPOKES")
        self.assertEqual(spokes["defect"], "REPRODUCED")
        self.assertEqual(spokes["correction"], "DEMONSTRATED_ON_REGISTERED_CASES")
        self.assertEqual(spokes["universal_correctness"], "NOT_ESTABLISHED")
        self.assertEqual(a["controls"]["execution"]["status"], "ERRORS_DETECTED")
        self.assertEqual(a["controls"]["negative"]["status"], "DISCRIMINATING")
        rows = {c["id"]: c for c in a["cases"]}
        self.assertEqual(rows["EC-TIMEOUT"]["baseline"]["reason"], "timeout")
        self.assertEqual(rows["RG-RESIDUE-NEG"]["baseline"]["observed_value"], {"raises": "ValueError"})
        # identical inputs on both versions
        self.assertTrue(all(c["input_sha256"] for c in a["cases"]))

    @unittest.skipUnless(rlt_ready(), "RLT_RV_AUDIT_ROOT does not name a built RLT checkout with rlt audit")
    def test_demo_supported_and_deterministic(self):
        a = self.run_variant(rlt=True)
        b = self.run_variant(rlt=True)
        self.assertEqual((a["overall"]["status"], a["overall"]["exit"]), ("SUPPORTED", 0), a["overall"])
        self.assertEqual(a["assessment_sha256"], b["assessment_sha256"])
        self.assertEqual(A.assessment_digest(a), a["assessment_sha256"])
        for r in a["requirements"]:
            self.assertEqual(r["mathematical"]["status"], "VERIFIED")
        ref = json.loads((EXAMPLE / "expected" / "assessment.json").read_text(encoding="utf-8"))
        self.assertEqual(a["assessment_sha256"], ref["assessment_sha256"], "committed reference assessment")

    @unittest.skipUnless(rlt_ready(), "RLT_RV_AUDIT_ROOT does not name a built RLT checkout with rlt audit")
    def test_false_mathematical_claim_is_not_supported(self):
        def edit(d):
            d["requirements"][1]["rlt_claims"] = [{"path": "claims/false.json", "sha256": ""}]
        bad = json.loads((EXAMPLE / "claims" / "residue59.json").read_text(encoding="utf-8"))
        bad["statement"]["written"] = "59 = 1 × 30 + 28"
        bad["discovery"] = {"bounds": {"depth": 2, "budget": 2000}}
        data = (json.dumps(bad, ensure_ascii=False) + "\n").encode()

        def edit2(d):
            edit(d)
            d["requirements"][1]["rlt_claims"][0]["sha256"] = hashlib.sha256(data).hexdigest()
        a = self.run_variant(edit2, {"claims/false.json": data}, rlt=True)
        self.assertEqual(a["overall"]["status"], "NOT_SUPPORTED", a["overall"])

    def test_swapped_versions_contradict_registration(self):
        def edit(d):
            s = d["subject"]
            s["baseline"], s["candidate"] = s["candidate"], s["baseline"]
        a = self.run_variant(edit)
        self.assertEqual((a["overall"]["status"], a["overall"]["exit"]), ("NOT_SUPPORTED", 1))
        spokes = next(r for r in a["requirements"] if r["id"] == "REQ-SPOKES")
        self.assertEqual(spokes["defect"], "NOT_REPRODUCED")

    def test_execution_error_is_not_a_reproduced_defect(self):
        def edit(d):
            d["cases"][0]["input"] = {"call": "control:crash"}
        a = self.run_variant(edit)
        spokes = next(r for r in a["requirements"] if r["id"] == "REQ-SPOKES")
        self.assertEqual(spokes["defect"], "INCONCLUSIVE_EXECUTION_ERROR")
        self.assertEqual(spokes["correction"], "INCONCLUSIVE_EXECUTION_ERROR")
        self.assertEqual(a["overall"]["status"], "INCONCLUSIVE")

    def test_unknown_commit_and_tree_mismatch_are_invalid(self):
        a = self.run_variant(lambda d: d["subject"]["candidate"].update(commit="0" * 40))
        self.assertEqual(a["overall"]["status"], "INVALID")
        a = self.run_variant(lambda d: d["subject"]["candidate"].update(tree="1" * 40))
        self.assertEqual(a["overall"]["status"], "INVALID")
        self.assertIn("tree", a["overall"]["reasons"][0])

    def test_negative_control_that_passes_is_a_control_failure(self):
        def edit(d):
            nc = next(c for c in d["cases"] if c["kind"] == "negative-control")
            nc["oracle"] = {"returns": [1, 7, 11, 13, 17, 19, 23, 29]}
        a = self.run_variant(edit)
        self.assertEqual(a["controls"]["negative"]["status"], "CONTROL_FAILURE")
        self.assertEqual(a["overall"]["status"], "NOT_SUPPORTED")

    def test_tampered_assessment_detected(self):
        a = self.run_variant()
        t = copy.deepcopy(a)
        t["requirements"][0]["defect"] = "REPRODUCED?"
        self.assertNotEqual(A.assessment_digest(t), t["assessment_sha256"])


class TestBridge(unittest.TestCase):
    def test_rust_canonical_escaping(self):
        v = {"b": "\x7f \x01\n\"\\é", "a": [1, True, None]}
        self.assertEqual(rltbridge.rust_canonical(v),
                         '{"a":[1,true,null],"b":"\\u007f\\u2028\\u0001\\n\\"\\\\é"}')

    def test_assess_math_failure_is_not_supported(self):
        doc = base_doc()
        cases = []
        for c in doc["cases"]:
            obs = {}
            for side in ("baseline", "candidate"):
                o = c["expect"][side]
                obs[side] = {"outcome": o, "observed": None, "reason": None if o != "EXECUTION_ERROR" else "timeout"}
            cases.append({"id": c["id"], "input_sha256": "0" * 64, "observations": obs})
        run = {"experiment": doc, "experiment_sha256": "0" * 64, "inputs": [], "environment": {},
               "versions": {s: {"commit": doc["subject"][s]["commit"], "tree": "t", "archive_sha256": "a", "files": 1}
                            for s in ("baseline", "candidate")},
               "cases": cases, "rlt_audits": {}}
        for r in doc["requirements"]:
            for c in r["rlt_claims"]:
                run["rlt_audits"][f"{r['id']}:{c['path']}"] = {"status": "VERIFIED"}
        self.assertEqual(A.assess(run)["overall"]["status"], "SUPPORTED")
        key = next(iter(run["rlt_audits"]))
        run["rlt_audits"][key] = {"status": "STATEMENT_MISMATCH"}
        self.assertEqual(A.assess(run)["overall"]["status"], "NOT_SUPPORTED")
        run["rlt_audits"][key] = {"status": "AUDIT_ERROR"}
        self.assertEqual(A.assess(run)["overall"]["status"], "INCONCLUSIVE")


if __name__ == "__main__":
    unittest.main()
