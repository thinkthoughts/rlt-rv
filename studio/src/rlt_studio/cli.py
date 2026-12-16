"""`rlt-studio`: start, stop and inspect a local Studio server, and register optional checkers.

Exit status: 0 done; 1 not running; 2 refused; 64 usage.
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import signal
import subprocess
import sys
import time
from pathlib import Path

from . import __version__
from .store import Store, StudioError, default_root, now


def _birth(pid: int) -> str | None:
    """The kernel's start time of a live process: with the pid it names one process, also after the pid is reused.

    A process that ended and was not collected by its parent (a container's first process may never do so) is not live."""
    try:
        stat = Path("/proc", str(pid), "stat").read_text().rsplit(")", 1)[1].split()
        return None if stat[0] in "ZX" else stat[19]
    except (OSError, IndexError):
        return None


def running(store: Store) -> dict | None:
    s = store.session()
    return s if s and _birth(s["pid"]) == s["birth"] else None


def address(s: dict) -> str:
    return f"http://127.0.0.1:{s['port']}/#key={s['key']}"


def _tell(s: dict) -> None:
    print(f"RLT Studio {__version__} is running\n  open   {address(s)}\n  root   {s['root']}\n"
          f"  from another machine: ssh -N -L {s['port']}:127.0.0.1:{s['port']} USER@HOST, then open the same address there\n"
          f"  stop   rlt-studio --root {s['root']} stop", flush=True)


def serve(store: Store, port: int) -> int:
    from . import backends
    from .server import Server
    from .service import Service
    os.umask(0o077)
    lock = store.lock()
    backends.quiet_environment()
    service = Service(store)
    key = secrets.token_urlsafe(32)
    try:
        server = Server(port, service, key)
    except OSError as exc:
        raise StudioError(409, "PORT_UNAVAILABLE", f"127.0.0.1:{port}: {exc.strerror}; choose another with --port (0 picks a free one)") from None
    s = {"pid": os.getpid(), "birth": _birth(os.getpid()), "port": server.server_address[1], "key": key, "root": str(store.root), "started": now()}
    f = store.root / "runtime" / "session.json"
    f.unlink(missing_ok=True)
    with os.fdopen(os.open(f, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as w:
        json.dump(s, w)

    def stop(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGHUP, stop)
    _tell(s)
    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        server.server_close()
        service.jobs.close()
        f.unlink(missing_ok=True)
        lock.close()
    print("RLT Studio stopped", flush=True)
    return 0


def detach(a, store: Store) -> int:
    log = store.root / "runtime" / "server.log"
    with open(log, "ab") as f:
        p = subprocess.Popen([sys.executable, "-m", "rlt_studio", "--root", str(store.root), "start", "--port", str(a.port)], stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=f, start_new_session=True, close_fds=True)
    for _ in range(300):
        s = running(store)
        if s and s["pid"] == p.pid:
            _tell(s)
            return 0
        if p.poll() is not None:
            break
        time.sleep(0.1)
    raise StudioError(500, "START_FAILED", f"the server did not start; see {log}: " + log.read_bytes()[-600:].decode("utf-8", "replace").strip())


def stop(store: Store) -> int:
    s = running(store)
    if not s:
        print("RLT Studio is not running for this root")
        return 1
    os.kill(s["pid"], signal.SIGTERM)
    for _ in range(300):
        if not running(store) and _birth(s["pid"]) != s["birth"]:
            print("RLT Studio stopped")
            return 0
        time.sleep(0.1)
    raise StudioError(500, "STOP_FAILED", f"process {s['pid']} is still there")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="rlt-studio", description="A local research interface over the RLT SDK. It listens on 127.0.0.1 only.")
    ap.add_argument("--version", action="version", version=f"rlt-studio {__version__}")
    ap.add_argument("--root", default=None, help="where research data is kept (default: $RLT_STUDIO_ROOT, else ~/.local/share/rlt-studio)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("start", help="serve until interrupted")
    p.add_argument("--port", type=int, default=8730, help="loopback port (default 8730; 0 picks a free one)")
    p.add_argument("--detach", action="store_true", help="keep serving in the background")
    sub.add_parser("stop", help="stop the server of this root, and what it is running")
    sub.add_parser("status", help="is a server running for this root?")
    sub.add_parser("url", help="print the address, with this session's key")
    b = sub.add_parser("backend", help="optional Lean checkers of this root").add_subparsers(dest="what", required=True)
    r = b.add_parser("register", help="name one executable for a slot and record its digest; runs nothing")
    r.add_argument("slot", choices=("oxilean", "nanoda", "nanoda-patched-candidate"))
    r.add_argument("executable")
    r.add_argument("--provenance", help="OxiLean's build-provenance.json, when it is not beside the executable")
    b.add_parser("remove", help="forget a registration; the file stays").add_argument("slot")
    b.add_parser("list", help="registered checkers, their identity, and what PATH would offer")
    a = ap.parse_args(argv)
    try:
        store = Store(a.root or default_root())
        if a.cmd == "start":
            return detach(a, store) if a.detach else serve(store, a.port)
        if a.cmd == "stop":
            return stop(store)
        if a.cmd in ("status", "url"):
            s = running(store)
            if not s:
                print("RLT Studio is not running for this root", file=sys.stderr if a.cmd == "url" else sys.stdout)
                return 1
            print(address(s) if a.cmd == "url" else f"running since {s['started']}, process {s['pid']}, http://127.0.0.1:{s['port']}/, root {s['root']}")
            return 0
        from . import backends
        backends.quiet_environment()
        if a.what == "register":
            d = backends.register(store, a.slot, a.executable, a.provenance)
            print(f"registered {d['slot']}: {d['executable']}\n  sha256   {d['sha256']}\n  identity {d['identity']}: {d['detail']}")
            if d["identity"] != "ESTABLISHED":
                print("  it is listed and cannot be selected until its identity is established")
        elif a.what == "remove":
            backends.remove(store, a.slot)
            print(f"removed {a.slot}")
        else:
            for s in backends.status(store).values():
                print(f"{s['slot']}: {s['identity']}" + (f", {s['executable']} (sha256 {s['sha256']})" if s["registered"] else "") + f"\n  {s['detail']}")
            for x in backends.ambient(store):
                print(f"found by {x['found_by']}, not used: {x['executable']} ({x['identity']})")
        return 0
    except StudioError as exc:
        print(f"rlt-studio: {exc.code}: {exc}", file=sys.stderr)
        return 2
