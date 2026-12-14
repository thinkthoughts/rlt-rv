"""Isolated execution of untrusted subject code (RLT-RV-004).

Subject repositories and their harnesses are untrusted. They run only when the
caller authorizes execution explicitly, and only inside an isolation backend
that this module can establish and verify. There is no unisolated fallback.

Backend `unshare` (Linux user namespaces): a fresh user, network, PID and
mount namespace per run. Inside it the network has only an unconfigured
loopback; /home, /root, /tmp, /var/tmp and /run/user are replaced by empty
tmpfs mounts (the interpreter's own prefix is re-bound read-only if it lived
there); the run directory is bound read-only at /mnt/rv/work and a separate
empty tmpfs is the only writable scratch (/tmp). The process tree also gets a
scrubbed environment, closed stdin, CPU, address-space, file-size and
open-file limits, a wall-clock timeout that kills the whole namespace, and
capped output capture.

What remains visible: read-only system directories (/usr, /etc, …). That is
recorded in every provenance record as `residual_exposure`.
"""

from __future__ import annotations

import os
import resource
import shlex
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

HIDDEN = ("/home", "/root", "/tmp", "/var/tmp", "/run/user")
WORK_MOUNT = "/mnt/rv/work"
BACKEND = "unshare"
RESIDUAL = "read-only view of system directories (/usr, /etc, /opt, …); no network; no home or temporary directories of the host"


class IsolationUnavailable(Exception):
    pass


@dataclass
class RunResult:
    returncode: int | None
    timed_out: bool
    stdout: bytes
    stderr: bytes
    stdout_truncated: bool
    stderr_truncated: bool
    seconds: float


def _python_paths() -> list[str]:
    """Interpreter directories that must stay visible inside the sandbox."""
    cands = {os.path.realpath(sys.base_prefix), os.path.realpath(sys.prefix),
             os.path.dirname(os.path.realpath(sys.executable))}
    return sorted(p for p in cands if any(p == h or p.startswith(h + "/") for h in HIDDEN))


def interpreter() -> str:
    return os.path.realpath(sys.executable)


def _script(workdir: Path, argv: list[str], keep: list[str]) -> str:
    q = shlex.quote
    lines = ["set -e", "mount -t tmpfs -o mode=0755 rvroot /mnt", f"mkdir -p {WORK_MOUNT} /mnt/rv/keep",
             f"mount --bind {q(str(workdir))} {WORK_MOUNT}"]
    for i, k in enumerate(keep):
        lines += [f"mkdir -p /mnt/rv/keep/{i}", f"mount --bind {q(k)} /mnt/rv/keep/{i}"]
    for h in HIDDEN:
        lines.append(f"if [ -d {h} ]; then mount -t tmpfs -o mode=0700 rvhide {h}; fi")
    for i, k in enumerate(keep):
        lines += [f"mkdir -p {q(k)}", f"mount --bind /mnt/rv/keep/{i} {q(k)}",
                  f"mount -o remount,bind,ro {q(k)}"]
    lines += [f"mount -o remount,bind,ro {WORK_MOUNT}", "mount -t tmpfs -o mode=1777,size=64m rvtmp /tmp",
              f"cd {WORK_MOUNT}", "exec " + " ".join(q(a) for a in argv)]
    return "\n".join(lines)


def _base_cmd() -> list[str]:
    return ["unshare", "--user", "--map-root-user", "--net", "--pid", "--fork", "--mount",
            "--propagation", "private", "--kill-child"]


def _env() -> dict:
    return {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/tmp", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
            "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1", "TZ": "UTC"}


def probe() -> dict:
    """Establish that the backend works and actually isolates; raise otherwise."""
    if not sys.platform.startswith("linux"):
        raise IsolationUnavailable("isolated execution requires Linux user namespaces")
    check = ("import os,socket\n"
             "ok = os.getpid() == 1\n"
             "try:\n socket.create_connection(('192.0.2.1', 9), timeout=1); ok = False\nexcept OSError: pass\n"
             "for h in ('/home','/root'):\n"
             " if os.path.isdir(h) and os.listdir(h): ok = False\n"
             "try:\n open('/mnt/rv/work/x','w'); ok = False\nexcept OSError: pass\n"
             "print('ISOLATED' if ok else 'LEAK')\n")
    import tempfile
    with tempfile.TemporaryDirectory(prefix="rv-probe-") as td:
        Path(td, "probe.py").write_text(check)
        try:
            r = run_isolated(Path(td), [interpreter(), "-I", "-B", "probe.py"], timeout=20,
                             memory_mb=512, max_output=4096, _probe=True)
        except OSError as exc:
            raise IsolationUnavailable(f"cannot start unshare: {exc}") from exc
    if r.returncode != 0 or r.stdout.strip() != b"ISOLATED":
        raise IsolationUnavailable(
            "user/network/mount namespaces are unavailable or do not isolate "
            f"(rc {r.returncode}; {r.stderr.decode('utf-8', 'replace').strip()[:300]}). On Ubuntu 24.04 enable "
            "unprivileged user namespaces (sysctl kernel.apparmor_restrict_unprivileged_userns=0).")
    return describe()


def describe() -> dict:
    return {"backend": BACKEND, "namespaces": ["user", "network", "pid", "mount"], "network": "denied",
            "hidden": list(HIDDEN), "work": f"{WORK_MOUNT} (read-only)", "scratch": "/tmp (tmpfs, 64 MiB)",
            "environment": sorted(_env()), "residual_exposure": RESIDUAL}


def run_isolated(workdir: Path, argv: list[str], *, timeout: int, memory_mb: int, max_output: int,
                 _probe: bool = False) -> RunResult:
    keep = _python_paths()
    cmd = _base_cmd() + ["sh", "-c", _script(workdir.resolve(), argv, keep)]

    def limits() -> None:
        os.setsid()
        resource.setrlimit(resource.RLIMIT_CPU, (timeout + 1, timeout + 1))
        resource.setrlimit(resource.RLIMIT_AS, (memory_mb << 20, memory_mb << 20))
        resource.setrlimit(resource.RLIMIT_FSIZE, (64 << 20, 64 << 20))
        resource.setrlimit(resource.RLIMIT_NOFILE, (256, 256))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

    t0 = time.monotonic()
    p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         env=_env(), preexec_fn=limits, close_fds=True)
    timed_out = False
    try:
        out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        out, err = p.communicate()
    secs = time.monotonic() - t0
    return RunResult(None if timed_out else p.returncode, timed_out, out[:max_output], err[:max_output],
                     len(out) > max_output, len(err) > max_output, secs)
