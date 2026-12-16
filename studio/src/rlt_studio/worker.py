"""One job in its own process: `python -c "from rlt_studio.worker import main; main()"`, started by jobs.py only.

The job arrives as one JSON line on standard input, which then stays open: when it closes (cancelled, or the server is
gone) this process ends everything it started and exits. The result is written to the file the job names. Each function
below calls one accepted SDK interface and returns its document unchanged.
"""

from __future__ import annotations

import json
import os
import resource
import signal
import sys
import tempfile
import threading
from pathlib import Path


def descendants(pid: int) -> list[int]:
    """Every live process below pid (checkers run in sessions of their own, so a process group is not enough)."""
    children: dict[int, list[int]] = {}
    for d in os.listdir("/proc"):
        if d.isdigit():
            try:
                stat = Path("/proc", d, "stat").read_text()
            except OSError:
                continue
            children.setdefault(int(stat.rsplit(")", 1)[1].split()[1]), []).append(int(d))
    out, todo = [], [pid]
    while todo:
        kids = children.get(todo.pop(), [])
        out += kids
        todo += kids
    return out


def kill_below(pid: int) -> None:
    for _ in range(3):  # a child may start another while the list is read
        for p in descendants(pid):
            try:
                os.kill(p, signal.SIGKILL)
            except ProcessLookupError:
                pass


def _watch(stream) -> None:
    while stream.read(4096):
        pass
    kill_below(os.getpid())
    os._exit(125)


# ------------------------------------------------------------------ jobs that run a checker
def audit(p: dict) -> dict:
    """`rlt audit` on one rlt-claim/1 request. A certificate it discovers is kept with the result."""
    from rlt_sdk import RLT
    from rlt_sdk.discovery import sha256_file
    rlt = RLT(timeout=p["timeout"])
    r = rlt.audit(p["claim"])
    out = {"result": r.to_dict(), "environment": r.environment, "seconds": round(r.seconds, 3), "stderr": r.stderr, "certificate": None}
    c = r.certificate or {}
    if r.verified and c.get("origin") == "discovered":
        f = rlt.root / c["path"]
        if sha256_file(f) == c["sha256"] and f.stat().st_size <= 1 << 20:
            out["certificate"] = f.read_text(encoding="utf-8")
    return out


def execute(p: dict) -> dict:
    from rlt_sdk.workspace import Workspace
    return {"run": Workspace(p["path"]).execute(allow_exec=True, trust_subjects=p["trusted_subjects"], only=p["only"], operator=p["operator"])}


def replay(p: dict) -> dict:
    from rlt_sdk.workspace import replay as run
    return run(p["package"], p["out"], allow_exec=True, trust_subjects=p["trusted_subjects"], only=p["only"], artifacts=p["artifacts"],
               expect_manifest=p["expect_manifest"], operator=p["operator"])


def engines(p: dict) -> dict:
    """Replay one Lean export on exactly the selected engines."""
    from rlt_sdk.lean_backends import compare_engines
    b = p["backends"]
    patched = "nanoda-patched-candidate" in b
    nano = b.get("nanoda-patched-candidate") or b.get("nanoda")
    return compare_engines(p["export"], oxilean=b["oxilean"]["executable"] if "oxilean" in b else None, nanoda=nano and nano["executable"],
                           nanoda_variant="patched-candidate" if patched else "pinned", timeout_s=p["timeout"])


def lean_verify(p: dict) -> dict:
    from rlt_sdk.lean_backends import OxiLean
    b = p["backends"]["oxilean"]
    return OxiLean(b["executable"], b["provenance"]).verify(p["export"], p["targets"], challenge=p["challenge"], permitted_axioms=p["permitted_axioms"],
                                                            limits={"wall_timeout_s": p["timeout"]}).to_dict()


def doctor(p: dict) -> dict:
    from rlt_sdk.doctor import run_checks
    return {"checks": run_checks(verify_lib=p["verify_lib"])}


# ------------------------------------------------------------------ jobs that run none
def inspect(p: dict) -> dict:
    from rlt_sdk.workspace import inspect as look
    return look(p["package"], expect_manifest=p["expect_manifest"])


def correspond(p: dict) -> dict:
    from rlt_sdk import correspond as compare
    return compare(p["left"], p["right"], profile=p["profile"], targets=p["targets"]).document


EXECUTING = {"audit": audit, "execute": execute, "replay": replay, "engines": engines, "lean-verify": lean_verify, "doctor": doctor}
READING = {"inspect": inspect, "correspond": correspond}


def _backends_hold(p: dict, when: str) -> None:
    from rlt_sdk.discovery import sha256_file
    for slot, b in (p.get("backends") or {}).items():
        if not Path(b["executable"]).is_file() or sha256_file(Path(b["executable"])) != b["sha256"]:
            raise RuntimeError(f"BACKEND_CHANGED: {slot} is no longer the selected executable ({when} the run)")


def main() -> None:
    stream = sys.stdin.buffer
    job = json.loads(stream.readline())
    threading.Thread(target=_watch, args=(stream,), daemon=True).start()
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    hard = resource.getrlimit(resource.RLIMIT_FSIZE)[1]
    cap = 1 << 30 if hard == resource.RLIM_INFINITY else min(1 << 30, hard)
    resource.setrlimit(resource.RLIMIT_FSIZE, (cap, cap))
    from rlt_sdk.discovery import SDKError
    from rlt_sdk.workspace import WorkspaceError
    fn = {**EXECUTING, **READING}[job["kind"]]
    try:
        _backends_hold(job["params"], "before")
        out = {"ok": True, "value": fn(job["params"])}
        _backends_hold(job["params"], "during")
    except WorkspaceError as exc:
        out = {"ok": False, "code": exc.code, "message": str(exc)}
    except SDKError as exc:
        out = {"ok": False, "code": type(exc).__name__, "message": str(exc)}
    except Exception as exc:  # reported as an execution error; never as an outcome
        code, _, rest = str(exc).partition(": ")
        out = {"ok": False, "code": code, "message": rest} if code == "BACKEND_CHANGED" else \
              {"ok": False, "code": "EXECUTION_ERROR", "message": f"{type(exc).__name__}: {exc}"[:2000]}
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(job["out"]))
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    os.replace(tmp, job["out"])
    sys.stdout.flush()
    os._exit(0)  # the watcher thread is still reading
