"""A real Studio server per test class, started and stopped through its own command line, and a plain HTTP client.

RLT_STUDIO_PYTHON names the interpreter that has rlt-studio and rlt-sdk (default: this one), so that the browser tests
can run from another environment. RLT_STUDIO_REQUIRE_ALL=1 turns every skip for a missing tool into a failure.
"""

from __future__ import annotations

import http.client
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

PY = os.environ.get("RLT_STUDIO_PYTHON") or sys.executable
REQUIRE = os.environ.get("RLT_STUDIO_REQUIRE_ALL") == "1"
BACKENDS = {"oxilean": os.environ.get("RLT_STUDIO_TEST_OXILEAN"), "nanoda": os.environ.get("RLT_STUDIO_TEST_NANODA"),
            "nanoda-patched-candidate": os.environ.get("RLT_STUDIO_TEST_NANODA_PATCHED")}
SDK_VARIABLES = ("RLT_SDK_OXILEAN_VERIFY", "RLT_SDK_OXILEAN_PROVENANCE", "RLT_SDK_NANODA_PERDECL", "RLT_SDK_NANODA_PINNED", "RLT_SDK_NANODA_PATCHED")
RV004 = "7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63"


def absent(why: str):
    """Skip, or fail where everything is required."""
    if REQUIRE:
        raise AssertionError(f"required here, and absent: {why}")
    raise unittest.SkipTest(why)


class Reply:
    def __init__(self, r):
        self.status, self.headers, self.body = r.status, r.headers, r.read()

    @property
    def json(self):
        return json.loads(self.body)

    @property
    def code(self):
        return self.json["error"]["code"] if self.status >= 400 else None


class StudioCase(unittest.TestCase):
    backends: tuple = ()
    path_dirs: tuple = ()
    extra_env: dict = {}

    @classmethod
    def setUpClass(cls):
        cls.dir = Path(tempfile.mkdtemp(prefix="rlt-studio-test-")).resolve()
        cls.addClassCleanup(shutil.rmtree, cls.dir, True)
        cls.root = cls.dir / "root"
        cls.env = {k: v for k, v in os.environ.items() if k not in SDK_VARIABLES}
        cls.prepare()
        for slot in cls.backends:
            if not BACKENDS[slot]:
                absent(f"no {slot} given (RLT_STUDIO_TEST_*)")
            assert cls.cli("backend", "register", slot, BACKENDS[slot]).returncode == 0
        cls.start()
        cls.addClassCleanup(cls.cli, "stop")

    @classmethod
    def prepare(cls):
        pass

    @classmethod
    def cli(cls, *args, root=None):
        return subprocess.run([PY, "-m", "rlt_studio", "--root", str(root or cls.root), *map(str, args)], env=cls.env, capture_output=True, text=True, timeout=120)

    @classmethod
    def start(cls):
        cp = cls.cli("start", "--detach", "--port", "0")
        assert cp.returncode == 0, cp.stderr
        cls.url = cls.cli("url").stdout.strip()
        base, cls.key = cls.url.split("/#key=")
        cls.host = base.removeprefix("http://")
        cls.port = int(cls.host.rsplit(":", 1)[1])

    # ------------------------------------------------------------------ requests
    def ask(self, method, path, body=None, *, key=True, origin=True, host=None, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=300)
        h = {"Host": host or self.host, **({"X-Studio-Key": self.key} if key else {}), **({"Origin": f"http://{self.host}"} if origin else {})}
        if isinstance(body, (dict, list)):
            body, h["Content-Type"] = json.dumps(body).encode(), "application/json"
        h.update(headers or {})
        c.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
        for k, v in h.items():
            c.putheader(k, v)
        if body is not None and "Content-Length" not in h and "Transfer-Encoding" not in h:
            c.putheader("Content-Length", str(len(body)))
        c.endheaders()
        if body:
            c.send(body)
        r = Reply(c.getresponse())
        c.close()
        return r

    def get(self, path):
        r = self.ask("GET", path)
        self.assertEqual(r.status, 200, r.body[:500])
        return r.json

    def post(self, path, body=None, status=200):
        r = self.ask("POST", path, body or {})
        self.assertEqual(r.status, status, r.body[:800])
        return r.json

    def refused(self, code, path, body=None):
        r = self.ask("POST", path, body or {})
        self.assertGreaterEqual(r.status, 400, r.body[:500])
        self.assertEqual(r.code, code, r.body[:500])
        return r.json["error"]["message"]

    def upload(self, data: bytes, name="file"):
        r = self.ask("POST", "/api/uploads", data, headers={"Content-Type": "application/octet-stream", "X-File-Name": name})
        self.assertEqual(r.status, 200, r.body)
        return r.json["sha256"]

    def wait(self, job):
        while job["status"] in ("WAITING", "RUNNING"):
            time.sleep(0.05)
            job = self.get(f"/api/jobs/{job['id']}")
        return job

    def run_(self, action, params, *, trust=(), reviewer=False):
        """Plan, consent and execute; the finished job."""
        p = self.post(f"/api/plan/{action}", params)
        consent = {"plan_sha256": p["plan_sha256"], "run_checkers": True, "as_reviewer": reviewer, "trusted_subjects": list(trust)}
        return self.wait(self.post(f"/api/execute/{action}", {"params": params, "consent": consent}))

    def done(self, *a, **k):
        j = self.run_(*a, **k)
        self.assertEqual(j["status"], "DONE", j["error"])
        return j["result"]

    def make(self, example, name=None, upto="export", backends=None, trust=()):
        name = name or example
        # the name as operator: two studies of one second would otherwise be the same bytes, and the same package
        self.post("/api/workspaces", {"name": name, "example": example, "operator": name})
        steps = ["register", "acquire", "execute", "reconcile", "freeze", "report", "export"]
        for s in steps[1:steps.index(upto) + 1]:
            if s == "execute":
                self.done("workspace", {"workspace": name, "backends": backends or {}}, trust=trust)
            else:
                self.post(f"/api/workspace/{name}/{s}", {"source": "example"} if s == "acquire" else {})
        return self.get(f"/api/workspace/{name}")

    def chosen(self, *slots):
        by = {b["slot"]: b for b in self.get("/api/system")["backends"]}
        return {s: by[s]["sha256"] for s in slots}

    def rows(self, w):
        return {r["id"]: r for r in w["reconciliation"]["obligations"]}

    def need_kernel(self):
        if self.get("/api/system")["kernel"]["status"] != "PINNED":
            absent("no pinned RLT kernel")


def sandbox_missing() -> str | None:
    cp = subprocess.run([PY, "-c", "from rlt_rv.compare.sandbox import probe; probe()"], capture_output=True, text=True)
    return None if cp.returncode == 0 else cp.stderr.strip().splitlines()[-1]
