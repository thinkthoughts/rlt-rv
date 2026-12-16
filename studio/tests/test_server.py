"""S01 and S05: the server itself. Loopback only, offline, and closed to everything but its own page."""

from __future__ import annotations

import io
import os
import re
import socket
import stat
import subprocess
import tarfile
import threading
import time
import unittest
import warnings
import zipfile
from pathlib import Path

from common import PY, StudioCase


class Process(StudioCase):  # S01
    def test_listens_on_loopback_only(self):
        pid = __import__("json").loads((self.root / "runtime/session.json").read_text())["pid"]
        inodes = {os.readlink(f)[8:-1] for f in Path(f"/proc/{pid}/fd").iterdir() if f.is_symlink() and os.readlink(f).startswith("socket:")}
        listening = [x.split() for t in ("tcp", "tcp6") if Path(f"/proc/net/{t}").exists() for x in Path(f"/proc/net/{t}").read_text().splitlines()[1:] if x.split()[3] == "0A" and x.split()[9] in inodes]
        self.assertEqual([x[1] for x in listening], [f"0100007F:{self.port:04X}"])
        self.assertNotIn("--host", self.cli("start", "--help").stdout)

    def test_session_files_are_private_and_the_key_is_not_in_the_page(self):
        self.assertEqual(stat.S_IMODE((self.root / "runtime/session.json").stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.root.stat().st_mode), 0o700)
        self.assertGreaterEqual(len(self.key), 40)
        for f in ("/", "/app.js", "/api.js"):
            self.assertNotIn(self.key.encode(), self.ask("GET", f, key=False).body)

    def test_one_server_for_one_root(self):
        self.assertIn("running since", self.cli("status").stdout)
        cp = self.cli("start", "--port", "0")
        self.assertEqual((cp.returncode, "ALREADY_RUNNING" in cp.stderr), (2, True))

    def test_start_stop_restart_keeps_workspaces_and_changes_the_key(self):
        self.make("evidence", "kept", upto="acquire")
        before = self.key
        self.assertEqual(self.cli("stop").returncode, 0)
        self.assertEqual(self.cli("status").returncode, 1)
        with self.assertRaises(OSError):
            socket.create_connection(("127.0.0.1", self.port), 1)
        self.assertFalse((self.root / "runtime/session.json").exists())
        type(self).start()
        self.assertNotEqual(self.key, before)
        self.assertEqual(self.get("/api/workspace/kept")["status"]["state"], "ACQUIRED")

    def test_stop_under_a_parent_that_collects_no_children(self):
        """As in a container whose first process never waits: the ended server stays in the process table."""
        code = ("import ctypes, subprocess, sys\n"
                "assert ctypes.CDLL(None).prctl(36, 1, 0, 0, 0) == 0  # PR_SET_CHILD_SUBREAPER\n"
                "run = lambda *a: subprocess.run([sys.executable, '-m', 'rlt_studio', '--root', sys.argv[1], *a], timeout=100).returncode\n"
                "print(run('start', '--detach', '--port', '0'), run('stop'), run('status'), run('start', '--detach', '--port', '0'), run('stop'))")
        cp = subprocess.run([PY, "-c", code, str(self.dir / "uncollected")], capture_output=True, text=True, env=self.env)
        self.assertEqual(cp.stdout.strip().splitlines()[-1], "0 0 1 0 0", cp.stdout + cp.stderr)

    def test_unsafe_roots_are_refused(self):
        other = self.dir / "others"
        other.mkdir(exist_ok=True)
        (other / "file").write_text("x")
        link = self.dir / "link"
        link.symlink_to(self.root)
        for r in (other, link):
            cp = self.cli("status", root=r)
            self.assertEqual((cp.returncode, "UNSAFE_ROOT" in cp.stderr), (2, True), cp.stderr)
        self.assertEqual(sorted(p.name for p in other.iterdir()), ["file"])
        home = subprocess.run([PY, "-c", "from rlt_sdk.discovery import sdk_home; print(sdk_home())"], capture_output=True, text=True, env=self.env).stdout.strip()
        cp = self.cli("status", root=Path(home) / "studio")
        self.assertIn("UNSAFE_ROOT", cp.stderr)

    def test_nothing_in_the_page_names_another_host(self):
        seen = set()
        todo = ["/"]
        while todo:
            p = todo.pop()
            if p in seen:
                continue
            seen.add(p)
            r = self.ask("GET", p, key=False)
            self.assertEqual(r.status, 200, p)
            body = r.body.decode()
            urls = set(re.findall(r"(?:https?:)?//[a-z0-9.-]+\.[a-z]{2,}[^\s\"')]*", body)) - {"http://www.w3.org/2000/svg"}
            self.assertEqual(urls, set(), p)
            todo += [x for x in re.findall(r"(?:href|src)=\"(/[^\"#]+)\"", body)]
            todo += ["/views/" + x if p.startswith("/views/") and not up else "/" + x for up, x in re.findall(r"from \"\.(\.)?/([^\"]+)\"", body)]
        self.assertTrue({"/app.js", "/ui.js", "/views/prove.js", "/views/system.js", "/app.css"} <= seen)

    def test_no_dependency_beyond_the_sdk(self):
        code = "import importlib.metadata as m; print(m.requires('rlt-studio')); print(m.requires('rlt-rv') or [])"
        cp = subprocess.run([PY, "-c", code], capture_output=True, text=True, env=self.env)
        if cp.returncode:
            self.skipTest("rlt-studio runs from source here")
        self.assertEqual(cp.stdout.split("\n")[:2], ["['rlt-sdk==0.1.0.dev3']", "[]"])


class Requests(StudioCase):  # S05
    def test_host(self):
        for h in ("evil.example", f"evil.example:{self.port}", "127.0.0.1.evil.example", "0.0.0.0", "127.0.0.2", f"localhost.:{self.port}", "", "127.0.0.1:99999999", "localhost:80@evil.example"):
            for path in ("/", "/api/system"):
                with self.subTest(h, path=path):
                    r = self.ask("GET", path, host=h or " ", origin=False)
                    self.assertEqual((r.status, r.code), (421, "HOST_REFUSED"))
        for h in (f"localhost:{self.port}", "127.0.0.1:9999", "[::1]:8730", "LOCALHOST:1"):  # a tunnel may use another local port
            self.assertEqual(self.ask("GET", "/api/jobs", host=h, origin=False).status, 200, h)

    def test_origin(self):
        body = {"name": "x-origin", "example": "evidence"}
        for o in ("https://evil.example", "null", f"https://{self.host}", "http://127.0.0.1:1", f"http://{self.host}.evil.example", f"http://localhost:{self.port}"):
            for m, b in (("POST", body), ("GET", None)):
                r = self.ask(m, "/api/workspaces", b, origin=False, headers={"Origin": o})
                self.assertEqual((r.status, r.code), (403, "ORIGIN_REFUSED"), (m, o))
        self.assertEqual(self.ask("POST", "/api/workspaces", body, origin=False).code, "ORIGIN_REFUSED")
        for s in ("cross-site", "same-site"):
            self.assertEqual(self.ask("GET", "/api/system", headers={"Sec-Fetch-Site": s}).code, "ORIGIN_REFUSED")
        self.assertEqual(self.ask("GET", "/api/workspace/x-origin").status, 404)

    def test_key(self):
        for h in ({}, {"X-Studio-Key": ""}, {"X-Studio-Key": self.key[:-1]}, {"X-Studio-Key": self.key + "x"}, {"Cookie": f"X-Studio-Key={self.key}"}, {"Authorization": self.key}):
            for m, p in (("GET", "/api/system"), ("POST", "/api/workspaces"), ("GET", "/api/download/package/x-000000000000")):
                r = self.ask(m, p, {} if m == "POST" else None, key=False, headers=h)
                self.assertEqual((r.status, r.code), (401, "KEY_REFUSED"), (m, p, h))
        self.assertEqual(self.ask("GET", f"/api/system?key={self.key}", key=False).status, 401)

    def test_no_cors_and_strict_headers_everywhere(self):
        for p, kw in (("/", {}), ("/app.js", {}), ("/api/system", {}), ("/nothing", {}), ("/api/system", {"key": False}), ("/", {"host": "evil.example"})):
            r = self.ask("GET", p, origin=False, **kw)
            self.assertEqual([k for k in r.headers if k.lower().startswith("access-control")], [])
            self.assertNotIn("Set-Cookie", r.headers)
            csp = r.headers["Content-Security-Policy"]
            self.assertIn("default-src 'none'", csp)
            self.assertNotIn("unsafe", csp)
            self.assertEqual((r.headers["X-Content-Type-Options"], r.headers["X-Frame-Options"], r.headers["Referrer-Policy"]), ("nosniff", "DENY", "no-referrer"))
        for m in ("OPTIONS", "PUT", "DELETE", "TRACE", "PATCH", "CONNECT"):
            r = self.ask(m, "/api/workspaces")
            self.assertGreaterEqual(r.status, 400, m)
            self.assertNotIn("Access-Control-Allow-Origin", r.headers)

    def test_bodies(self):
        p = "/api/workspaces"
        for h, b, want in (({"Content-Type": "text/plain"}, b"{}", 415), ({"Content-Type": "application/x-www-form-urlencoded"}, b"name=x", 415),
                           ({"Content-Type": "application/json", "Content-Length": str(1 << 40)}, b"", 413), ({"Content-Type": "application/json", "Content-Length": "-1"}, b"", 411),
                           ({"Content-Type": "application/json", "Content-Length": "x"}, b"", 411), ({"Content-Type": "application/json", "Transfer-Encoding": "chunked"}, b"0\r\n\r\n", 411)):
            self.assertEqual(self.ask("POST", p, b, headers=h).status, want, h)
        for b in (b"[]", b"null", b"{", b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":1.5}', b"\xff", b'{"a":"\\ud800"}', b"[" * 100000, b'{"name":"x","example":"evidence","extra":1}', b'{"name":{},"example":"evidence"}', b'{"name":"x","example":["evidence"]}'):
            r = self.ask("POST", p, b, headers={"Content-Type": "application/json"})
            self.assertEqual(r.status, 422, (b[:40], r.body[:200]))
        self.assertEqual(self.get("/api/workspaces")["workspaces"], [w for w in self.get("/api/workspaces")["workspaces"] if w["name"] != "x"])
        self.assertEqual(self.ask("POST", "/api/uploads", b"", headers={"Content-Type": "application/octet-stream", "Content-Length": str((64 << 20) + 1)}).status, 413)

    def test_names_and_paths_stay_below_the_root(self):
        (self.dir / "secret").write_text("outside")
        self.make("evidence", "paths", upto="acquire")
        for n in ("..", "../x", "a/b", "/etc", "A", "a" * 49, "-a", "a\n", "a\0", "", "."):
            r = self.ask("POST", "/api/workspaces", {"name": n, "example": "evidence"})
            self.assertEqual(r.status, 422, repr(n))
        for q in ("..%2f..%2fstudio.json", "%2e%2e/x", "/etc/passwd", "%2Fetc%2Fpasswd", "inputs/../workspace.json", "inputs//x", "./workspace.json", ".lock", "inputs/record/raw%00", "inputs%5c..%5cx", "", "a" * 300):
            r = self.ask("GET", f"/api/workspace/paths/file?path={q}")
            self.assertIn(r.status, (404, 422), q)
            r = self.ask("GET", f"/api/download/workspace/paths?path={q}")
            self.assertIn(r.status, (404, 422), q)
        self.assertEqual(self.ask("GET", "/api/workspace/paths/file").status, 422)
        for p in ("/../studio.json", "/..%2f..%2fstudio.json", "/views/../../store.py", "/%2e%2e/store.py", "//etc/passwd", "/server.py", "/views", "/.git"):
            self.assertEqual(self.ask("GET", p).status, 404, p)
        for p in ("/api/workspace/..%2fpaths", "/api/workspace/../paths", "/api/download/package/..%2f..%2fstudio"):
            self.assertIn(self.ask("GET", p).status, (404, 422), p)

    def test_symbolic_links_are_not_followed(self):
        self.make("evidence", "links", upto="acquire")
        ws = self.root / "workspaces/links"
        (self.dir / "outside").mkdir(exist_ok=True)
        (self.dir / "outside/secret.txt").write_text("outside")
        (ws / "inputs/leak.txt").symlink_to(self.dir / "outside/secret.txt")
        (ws / "inputs/dir").symlink_to(self.dir / "outside")
        for q in ("inputs/leak.txt", "inputs/dir/secret.txt"):
            r = self.ask("GET", f"/api/workspace/links/file?path={q}")
            self.assertEqual(r.code, "SYMLINK")
            self.assertNotIn(b"outside\"", r.body)
        self.assertEqual(self.ask("GET", "/api/workspace/links/files").code, "SYMLINK")
        (self.root / "workspaces/linked").symlink_to(self.root / "workspaces/links")
        self.assertEqual(self.ask("GET", "/api/workspace/linked").code, "SYMLINK")
        self.assertNotIn("linked", [w["name"] for w in self.get("/api/workspaces")["workspaces"]])

    def test_uploads_are_kept_and_not_opened_or_run(self):
        mark, jobs = self.dir / "ran", len(self.get("/api/jobs")["jobs"])
        sha = self.upload(f"#!/bin/sh\ntouch {mark}\n".encode(), "..%2F..%2Fevil.sh")
        f = self.root / "uploads" / sha
        self.assertEqual(stat.S_IMODE(f.stat().st_mode) & 0o111, 0)
        doc = next(u for u in self.get("/api/uploads")["uploads"] if u["sha256"] == sha)
        self.assertEqual(doc["name"], "....evil.sh")
        self.assertEqual(self.upload(f.read_bytes(), "again"), sha)
        html = self.upload(b"<script>alert(1)</script>", "x.html")
        self.assertEqual(self.ask("GET", f"/uploads/{html}").status, 404)
        self.assertFalse(mark.exists())
        self.assertEqual(len(self.get("/api/jobs")["jobs"]), jobs)

    def archive(self, *members, kind="zip"):
        warnings.simplefilter("ignore", UserWarning)
        b = io.BytesIO()
        if kind == "zip":
            with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
                for name, data, mode in members:
                    i = zipfile.ZipInfo(name)
                    i.external_attr, i.compress_type = mode << 16, zipfile.ZIP_DEFLATED
                    z.writestr(i, data)
        else:
            with tarfile.open(fileobj=b, mode="w") as t:
                t.addfile(tarfile.TarInfo("inputs/x"), io.BytesIO(b""))
        return self.upload(b.getvalue(), "a." + kind)

    def test_unsafe_archives(self):
        self.make("evidence", "archives", upto="register")
        f = 0o100644
        for name, up in {"traversal": self.archive(("../../escaped", b"x", f)), "absolute": self.archive(("/tmp/rlt-studio-escaped", b"x", f)), "link": self.archive(("inputs/l", b"/etc/passwd", 0o120777)),
                         "bomb": self.archive(("inputs/b", b"\0" * (80 << 20), f)), "many": self.archive(*((f"inputs/{i}", b"", f) for i in range(5001))), "tar": self.archive(kind="tar"), "text": self.upload(b"not an archive"),
                         "twice": self.archive(("inputs/record/SHA256SUMS", b"a", f), ("inputs/record/SHA256SUMS", b"b", f))}.items():
            with self.subTest(name):
                self.refused("ARCHIVE_REFUSED", "/api/workspace/archives/acquire", {"source": up})
                r = self.ask("POST", "/api/packages/inspect", {"upload": up})
                if r.status == 200:
                    j = self.wait(r.json)
                    self.assertEqual(j["status"], "FAILED", name)
                    self.assertIn(j["error"]["code"], ("ARCHIVE_REFUSED", "PACKAGE_MALFORMED"))
        self.assertFalse(Path("/tmp/rlt-studio-escaped").exists())
        self.assertEqual([p for p in self.dir.rglob("escaped")], [])
        self.refused("DIGEST_MISMATCH", "/api/workspace/archives/acquire", {"source": self.archive(("inputs/record/SHA256SUMS", b"other bytes", f))})
        self.assertEqual(self.get("/api/workspace/archives")["status"]["state"], "REGISTERED")

    def test_connections_are_bounded_and_slow_ones_do_not_block(self):
        idle = [socket.create_connection(("127.0.0.1", self.port)) for _ in range(40)]
        time.sleep(0.5)
        for s in idle[:20]:
            s.close()
        time.sleep(0.5)
        self.assertEqual(self.ask("GET", "/api/jobs").status, 200)
        for s in idle[20:]:
            s.close()
        out = []
        ts = [threading.Thread(target=lambda: out.append(self.ask("GET", "/api/options").status)) for _ in range(10)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        self.assertEqual(out, [200] * 10)

    def test_duplicate_headers_and_query_fields(self):
        raw = f"GET /api/system HTTP/1.1\r\nHost: {self.host}\r\nHost: evil.example\r\nX-Studio-Key: {self.key}\r\n\r\n".encode()
        with socket.create_connection(("127.0.0.1", self.port)) as s:
            s.sendall(raw)
            self.assertIn(b" 400 ", s.recv(4096).split(b"\r\n")[0])
        self.assertEqual(self.ask("GET", "/api/workspace/x/file?path=a&path=b").status, 400)


class Storage(StudioCase):  # S08 preflight, at run time
    def test_writing_is_refused_below_the_reserve(self):
        code = ("import sys; from rlt_studio.store import Store, StudioError\n"
                "s = Store(sys.argv[1], reserve=1 << 60)\n"
                "try: s.keep_upload(b'x', 'x')\nexcept StudioError as e: print(e.status, e.code)")
        cp = subprocess.run([PY, "-c", code, str(self.dir / "small")], capture_output=True, text=True, env=self.env)
        self.assertEqual(cp.stdout.strip(), "507 STORAGE_LOW", cp.stderr)


if __name__ == "__main__":
    unittest.main()
