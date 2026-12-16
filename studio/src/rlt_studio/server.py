"""A small HTTP server on the loopback interface.

Every request: the Host must name this machine's loopback, so that a page on another site cannot reach Studio through
its own name (DNS rebinding). Every API request, reading included: the session key, in a header that a form or an image
cannot send. Every change: an Origin equal to the Host, and JSON (or, for an upload, bytes). No CORS header is ever sent.
Evidence is served as JSON text or as a download, never as a page. Bodies, time and connections are bounded.
"""

from __future__ import annotations

import hmac
import json
import re
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from rlt_sdk.workspace import WorkspaceError
from rlt_sdk.workspace._io import parse

from . import __version__
from .service import Service
from .store import MAX_UPLOAD, StudioError

STATIC = Path(__file__).resolve().parent / "static"
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml"}
HOST = re.compile(r"(127\.0\.0\.1|localhost|\[::1\])(:\d{1,5})?", re.I)  # any port: an SSH tunnel may use another one locally
MAX_JSON = 16 << 20
MAX_CONNECTIONS = 32
SOCKET_TIMEOUT = 30
HEADERS = {
    "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; "
                               "base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY", "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin", "Permissions-Policy": "camera=(), microphone=(), geolocation=()", "Cache-Control": "no-store"}
CONFLICT = {"ALREADY_EXISTS", "BUSY", "FROZEN", "INVALID_TRANSITION", "STALE_RESULT", "NOT_FROZEN", "PARENT_MISMATCH", "PARENT_REQUIRED"}
NAME = r"([a-z0-9-]{1,64})"

ROUTES = [  # (method, path, handler(service, match groups, query, body))
    ("GET", r"/api/system", lambda s, m, q, b: s.system()),
    ("GET", r"/api/options", lambda s, m, q, b: s.options()),
    ("GET", r"/api/workspaces", lambda s, m, q, b: s.workspaces()),
    ("POST", r"/api/workspaces", lambda s, m, q, b: s.create(b)),
    ("GET", rf"/api/(workspace|replay)/{NAME}", lambda s, m, q, b: s.workspace(m[1], m[0])),
    ("GET", rf"/api/(workspace|replay)/{NAME}/files", lambda s, m, q, b: s.files(m[1], m[0])),
    ("GET", rf"/api/(workspace|replay)/{NAME}/file", lambda s, m, q, b: s.file(m[1], m[0], q.get("path"))),
    ("GET", rf"/api/workspace/{NAME}/amendment", lambda s, m, q, b: s.amendment(m[0])),
    ("POST", rf"/api/workspace/{NAME}/(acquire|reconcile|freeze|report|export|verify)", lambda s, m, q, b: s.step(m[0], m[1], b)),
    ("GET", rf"/api/replay/{NAME}/comparison", lambda s, m, q, b: s.replay_document(m[0])),
    ("GET", r"/api/packages", lambda s, m, q, b: {"packages": s.packages()}),
    ("POST", r"/api/packages/inspect", lambda s, m, q, b: s.inspect(b)),
    ("POST", r"/api/impact", lambda s, m, q, b: s.impact(b)),
    ("GET", r"/api/uploads", lambda s, m, q, b: {"uploads": s.store.uploads()}),
    ("GET", r"/api/proofs", lambda s, m, q, b: {"records": [s.proof(r["id"]) for r in s.store.records("proof")]}),
    ("GET", rf"/api/proofs/{NAME}", lambda s, m, q, b: s.proof(m[0])),
    ("GET", r"/api/comparisons", lambda s, m, q, b: {"records": s.store.records("structure", "replay", "export")}),
    ("GET", rf"/api/comparisons/{NAME}", lambda s, m, q, b: s.store.record(m[0])),
    ("GET", rf"/api/records/{NAME}/file", lambda s, m, q, b: s.record_file(m[0], q.get("path"))),
    ("POST", r"/api/saved-result", lambda s, m, q, b: s.inspect_saved(b)),
    ("POST", r"/api/structure", lambda s, m, q, b: s.structure(b)),
    ("GET", r"/api/readings", lambda s, m, q, b: {"readings": s.readings()}),
    ("POST", r"/api/readings", lambda s, m, q, b: s.add_reading(b)),
    ("POST", r"/api/plan/(proof|engines|lean-verify|doctor|workspace|package)", lambda s, m, q, b: s.planned(m[0], b)),
    ("POST", r"/api/execute/(proof|engines|lean-verify|doctor|workspace|package)",
     lambda s, m, q, b: s.execute(m[0], b.get("params"), b.get("consent") or {}) if set(b) <= {"params", "consent"} else _unknown()),
    ("GET", r"/api/jobs", lambda s, m, q, b: {"jobs": s.jobs.views()}),
    ("GET", r"/api/jobs/([0-9a-f]{16})", lambda s, m, q, b: s.progress(s.jobs.get(m[0]))),
    ("POST", r"/api/jobs/([0-9a-f]{16})/cancel", lambda s, m, q, b: s.jobs.cancel(m[0]).view()),
]
ROUTES = [(m, re.compile(p), h) for m, p, h in ROUTES]
DOWNLOADS = [
    (re.compile(rf"/api/download/(workspace|replay)/{NAME}"), lambda s, m, q: (s.file(m[1], m[0], q.get("path"), whole=True), Path(q.get("path", "file")).name)),
    (re.compile(rf"/api/download/record/{NAME}"), lambda s, m, q: (s.record_file(m[0], q.get("path"), whole=True), Path(q.get("path", "file")).name)),
    (re.compile(rf"/api/download/package/{NAME}"), lambda s, m, q: (s.package_bytes(m[0]), f"{m[0]}.zip")),
]


def _unknown():
    raise StudioError(422, "UNKNOWN_FIELD", "expected params and consent")


class Handler(BaseHTTPRequestHandler):
    server_version, sys_version, timeout = f"rlt-studio/{__version__}", "", SOCKET_TIMEOUT
    server: "Server"

    def log_message(self, fmt, *args):  # no query strings, no keys; errors only, to standard error
        pass

    # ------------------------------------------------------------------ answers
    def _send(self, status: int, data: bytes, kind: str, extra: dict | None = None) -> None:
        self.send_response(status)
        for k, v in {**HEADERS, "Content-Type": kind, "Content-Length": str(len(data)), "Connection": "close", **(extra or {})}.items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _json(self, status: int, doc) -> None:
        self._send(status, json.dumps(doc, ensure_ascii=False).encode("utf-8", "replace"), "application/json; charset=utf-8")

    def send_error(self, code, message=None, explain=None):  # the base class would answer with a page
        self._json(code, {"error": {"code": "HTTP", "message": message or "request refused"}})

    # ------------------------------------------------------------------ guards
    def _one(self, name: str) -> str | None:
        got = self.headers.get_all(name) or []
        if len(got) > 1:
            raise StudioError(400, "BAD_REQUEST", f"more than one {name} header")
        return got[0] if got else None

    def _guard(self, changing: bool) -> None:
        host = self._one("Host")
        if host is None or not HOST.fullmatch(host):
            raise StudioError(421, "HOST_REFUSED", "this server answers to its loopback name only")
        origin, site = self._one("Origin"), self._one("Sec-Fetch-Site")
        if origin is not None and origin.lower() != f"http://{host}".lower():
            raise StudioError(403, "ORIGIN_REFUSED", "requests from another origin are refused")
        if site is not None and site not in ("same-origin", "none"):
            raise StudioError(403, "ORIGIN_REFUSED", "requests started by another site are refused")
        if changing and origin is None:
            raise StudioError(403, "ORIGIN_REFUSED", "a change needs an Origin header")

    def _key(self) -> None:
        if not hmac.compare_digest((self._one("X-Studio-Key") or "").encode("utf-8", "replace"), self.server.key.encode()):
            raise StudioError(401, "KEY_REFUSED", "open the address that `rlt-studio url` prints; it carries this session's key")

    def _body(self, limit: int) -> bytes:
        if self._one("Transfer-Encoding") is not None:
            raise StudioError(411, "LENGTH_REQUIRED", "a body needs a Content-Length")
        n = self._one("Content-Length")
        if n is None or not re.fullmatch(r"\d{1,18}", n):
            raise StudioError(411, "LENGTH_REQUIRED", "a body needs a Content-Length")
        if int(n) > limit:
            raise StudioError(413, "TOO_LARGE", f"larger than the limit of {limit >> 20} MiB")
        data = self.rfile.read(int(n))
        if len(data) != int(n):
            raise StudioError(400, "BAD_REQUEST", "the body ended early")
        return data

    # ------------------------------------------------------------------ dispatch
    def _answer(self) -> None:
        url = urlsplit(self.path)
        changing = self.command == "POST"
        self._guard(changing)
        if not url.path.startswith("/api/"):
            if changing:
                raise StudioError(405, "METHOD", "pages are read only")
            return self._static(url.path)
        self._key()
        pairs = parse_qs(url.query, keep_blank_values=True, max_num_fields=8)
        if any(len(v) > 1 for v in pairs.values()):
            raise StudioError(400, "BAD_REQUEST", "a query field appears twice")
        q = {k: v[0] for k, v in pairs.items()}
        s = self.server.service
        if changing and url.path == "/api/uploads":
            if self._one("Content-Type") != "application/octet-stream":
                raise StudioError(415, "CONTENT_TYPE", "an upload is application/octet-stream")
            return self._json(200, s.store.keep_upload(self._body(MAX_UPLOAD), unquote(self._one("X-File-Name") or "")))
        if not changing:
            for pattern, h in DOWNLOADS:
                if m := pattern.fullmatch(url.path):
                    data, name = h(s, m.groups(), q)
                    return self._send(200, data, "application/octet-stream", {"Content-Disposition": f'attachment; filename="{re.sub("[^A-Za-z0-9._-]", "_", name)}"'})
        for method, pattern, h in ROUTES:
            if method == self.command and (m := pattern.fullmatch(url.path)):
                body = None
                if changing:
                    if (self._one("Content-Type") or "").split(";")[0].strip() != "application/json":
                        raise StudioError(415, "CONTENT_TYPE", "a change is application/json")
                    body = parse(self._body(MAX_JSON), "request")
                    if not isinstance(body, dict):
                        raise StudioError(422, "INVALID_REQUEST", "expected an object")
                return self._json(200, h(s, m.groups(), q, body))
        raise StudioError(404, "NOT_FOUND", "no such resource")

    def _static(self, path: str) -> None:
        rel = "index.html" if path == "/" else path.lstrip("/")
        f = self.server.static.get(rel)
        if f is None:
            raise StudioError(404, "NOT_FOUND", "no such page")
        self._send(200, f.read_bytes(), TYPES[f.suffix])

    def _handle(self) -> None:
        try:
            self._answer()
        except StudioError as exc:
            self._json(exc.status, {"error": {"code": exc.code, "message": str(exc)}})
        except WorkspaceError as exc:
            self._json(409 if exc.code in CONFLICT else 422, {"error": {"code": exc.code, "message": str(exc)}})
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            pass
        except Exception:
            traceback.print_exc(file=sys.stderr)
            self._json(500, {"error": {"code": "INTERNAL", "message": "Studio failed on this request; the server's log has the details"}})

    do_GET = do_HEAD = do_POST = _handle


class Server(ThreadingHTTPServer):
    daemon_threads, allow_reuse_address, request_queue_size = True, True, 32

    def __init__(self, port: int, service: Service, key: str):
        self.service, self.key, self.slots = service, key, threading.BoundedSemaphore(MAX_CONNECTIONS)
        # the files there are, by name: a request can only pick one of them
        self.static = {p.relative_to(STATIC).as_posix(): p for p in STATIC.rglob("*") if p.is_file() and p.suffix in TYPES}
        super().__init__(("127.0.0.1", port), Handler)

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
            super().handle_error(request, client_address)
