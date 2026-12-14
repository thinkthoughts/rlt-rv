"""Isolated execution of untrusted subject code (RLT-RV-004; mount handling RLT-RV-005).

Subject repositories and their harnesses are untrusted. They run only when the
caller authorizes execution explicitly, and only inside an isolation backend
that this module can establish and verify. There is no unisolated fallback.

Backend `unshare` (Linux user namespaces): a fresh user, network, PID and
mount namespace per run. The first process inside is the in-namespace
initializer (`nsinit.py`, run by the sandbox's own interpreter), which uses
mount(2) directly:

* every inherited mount reachable through its path is made read-only: mounts
  already read-only are kept, writable ones are remounted read-only with their
  kernel-locked per-mount flags (nosuid, nodev, noexec, atime) preserved, and
  the result is proved by mount ID; a mount that cannot be secured, or a
  mountinfo record that cannot be read unambiguously, aborts the run (fail
  closed). Mounts unreachable by path (stacked under other mounts, or under a
  directory the user cannot look up) are left alone, being unreachable for
  the subject too;
* /proc is a fresh procfs of the new PID namespace (or an empty read-only
  tmpfs where procfs cannot be mounted), /dev/shm is a private tmpfs, the
  network has only an unconfigured loopback;
* /home, /root, /var/tmp and /run/user are replaced by empty read-only tmpfs
  mounts and /tmp by an empty 64 MiB scratch tmpfs (with /dev/shm, the only
  writable places); when the interpreter itself is
  installed under one of them, only its executable and installation prefix
  are bound back read-only, at their own paths (a virtual environment is not
  needed: the sandbox runs the environment's base interpreter);
* the run directory is bound read-only at /mnt/rv/work;
* every capability is dropped (bounding, ambient, inheritable, permitted and
  effective sets) and no_new_privs is set before the subject starts, so the
  subject cannot unmount, remount or otherwise undo any of the above.

The process tree also gets a scrubbed environment, closed stdin, CPU,
address-space, file-size, open-file and process-count limits, a wall-clock
timeout that kills the whole namespace, and output capture that stores at most
the cap while draining the rest (RLT-SDK-001 hardening).

What remains visible: read-only system directories (/usr, /etc, …). That is
recorded in every provenance record as `residual_exposure`.
"""

from __future__ import annotations

import json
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


def _hidden(p: str) -> bool:
    return any(p == h or p.startswith(h + "/") for h in HIDDEN)


def interpreter() -> str:
    """The interpreter that runs inside the sandbox: the real executable (a virtual environment's base)."""
    return os.path.realpath(sys.executable)


def exposed_interpreter_files() -> list[dict]:
    """Interpreter files under hidden directories that are bound back (read-only) inside the sandbox.

    Only the executable and its installation prefix (standard library, shared library) are
    required, plus pyvenv.cfg for an executable copied into a virtual environment; the rest of
    a virtual environment is not, since `interpreter()` resolves to the executable that actually
    runs (for a symlinked environment, the base interpreter). Paths outside the hidden
    directories stay visible anyway.
    """
    exe = interpreter()
    prefixes = []
    for p in sorted({os.path.realpath(sys.base_prefix), os.path.realpath(sys.base_exec_prefix)}):
        if _hidden(p) and not any(p.startswith(q + "/") for q in prefixes):
            prefixes.append(p)
    out = [{"path": p, "kind": "dir"} for p in prefixes]
    if _hidden(exe) and not any(exe.startswith(p + "/") for p in prefixes):
        out.append({"path": exe, "kind": "file"})
        # An executable copied into a virtual environment (`venv --copies`) locates its standard
        # library through the environment's pyvenv.cfg: that one file is required too.
        venv = os.path.realpath(sys.prefix)
        cfg = os.path.join(venv, "pyvenv.cfg")
        if exe.startswith(venv + "/") and os.path.isfile(cfg):
            out.append({"path": cfg, "kind": "file"})
    return out


def _python_paths() -> list[str]:
    """Paths of `exposed_interpreter_files()` (compatibility with RLT-RV-004 callers)."""
    return [k["path"] for k in exposed_interpreter_files()]


_NSINIT = (Path(__file__).with_name("nsinit.py")).read_text(encoding="utf-8")


def _command(workdir: Path, argv: list[str], keep: list[dict], faults: dict | None = None) -> list[str]:
    cfg = {"workdir": str(workdir), "work_mount": WORK_MOUNT, "hidden": list(HIDDEN), "keep": keep,
           "argv": list(argv)}
    if faults:
        cfg["faults"] = faults
    return _base_cmd() + [interpreter(), "-I", "-S", "-B", "-c", _NSINIT, json.dumps(cfg)]


def _base_cmd() -> list[str]:
    return ["unshare", "--user", "--map-root-user", "--net", "--pid", "--fork", "--mount",
            "--propagation", "private", "--kill-child"]


def _env() -> dict:
    return {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/tmp", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
            "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1", "TZ": "UTC"}


PROBE = r"""import ctypes, json, os, socket, sys
ok, why = True, []
def leak(msg):
    global ok
    ok = False
    why.append(msg)
keep = [k["path"] for k in json.load(open("keep.json"))]
anc = {os.path.dirname(k) for k in keep}
for k in keep:
    while k not in ("/", ""):
        k = os.path.dirname(k); anc.add(k)
if os.getpid() != 1: leak("pid")
try:
    socket.create_connection(("192.0.2.1", 9), timeout=1); leak("network")
except OSError: pass
def only_skeleton(d):
    for e in os.listdir(d):
        p = os.path.join(d, e)
        if p in keep: continue
        if p in anc and os.path.isdir(p) and not os.path.islink(p): only_skeleton(p)
        else: leak("visible: " + p)
for h in HIDDEN:
    if os.path.isdir(h): only_skeleton(h)
try:
    open("/mnt/rv/work/x", "w"); leak("work writable")
except OSError: pass
targets = ["/", "/usr", "/etc", "/var", "/dev/shm/..", "/mnt", "/mnt/rv"]
targets += [h for h in HIDDEN if h != "/tmp" and os.path.isdir(h)]
exe_dir = os.path.dirname(os.path.realpath(sys.executable))
if not (exe_dir == "/tmp" or exe_dir.startswith("/tmp/")):  # /tmp is the designated scratch
    targets.append(exe_dir)
targets += [k for k in keep if os.path.isdir(k)] + sorted(a for a in anc if not (a == "/tmp" or a.startswith("/tmp/")) and a != "/")
for d in targets:
    try:
        open(os.path.join(d, ".rv-probe"), "w"); leak("writable: " + d)
    except OSError: pass
for k in keep:
    if os.path.isfile(k):
        try:
            open(k, "ab"); leak("writable: " + k)
        except OSError: pass
if os.path.isdir("/dev/shm") and os.listdir("/dev/shm"): leak("/dev/shm")
if os.path.isdir("/proc") and len([p for p in os.listdir("/proc") if p.isdigit()]) > 8: leak("host processes")
st = dict(l.split(":", 1) for l in open("/proc/self/status") if ":" in l)
for c in ("CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb"):
    if c in st and int(st[c].strip(), 16): leak("capabilities: " + c)
if st.get("NoNewPrivs", "1").strip() != "1": leak("no_new_privs")
libc = ctypes.CDLL(None, use_errno=True)
for p in ("/", "/mnt/rv/work", "/usr"):
    if libc.mount(None, p.encode(), None, 0x20 | 0x1000, None) == 0: leak("remounted writable: " + p)
for p in ("/tmp", "/home", "/proc"):
    if os.path.ismount(p) and libc.umount2(p.encode(), 2) == 0: leak("unmounted: " + p)
print("ISOLATED" if ok else "LEAK " + "; ".join(why))
"""


def probe() -> dict:
    """Establish that the backend works and actually isolates; raise otherwise."""
    if not sys.platform.startswith("linux"):
        raise IsolationUnavailable("isolated execution requires Linux user namespaces")
    import tempfile
    with tempfile.TemporaryDirectory(prefix="rv-probe-") as td:
        Path(td, "probe.py").write_text(f"HIDDEN = {HIDDEN!r}\n" + PROBE)
        Path(td, "keep.json").write_text(json.dumps(exposed_interpreter_files()))
        try:
            r = run_isolated(Path(td), [interpreter(), "-I", "-B", "probe.py"], timeout=20,
                             memory_mb=512, max_output=4096, _probe=True)
        except OSError as exc:
            raise IsolationUnavailable(f"cannot start unshare: {exc}") from exc
    if r.returncode != 0 or r.stdout.strip() != b"ISOLATED":
        detail = (r.stderr.decode("utf-8", "replace").strip() or r.stdout.decode("utf-8", "replace").strip())[:400]
        raise IsolationUnavailable(
            "user/network/mount namespaces are unavailable or do not isolate "
            f"(rc {r.returncode}; {detail}). On Ubuntu 24.04 enable "
            "unprivileged user namespaces (sysctl kernel.apparmor_restrict_unprivileged_userns=0).")
    return describe()


def describe() -> dict:
    return {"backend": BACKEND, "namespaces": ["user", "network", "pid", "mount"], "network": "denied",
            "inherited_mounts": "read-only (fail closed): already read-only mounts kept, writable ones remounted "
                                "read-only with their locked per-mount flags, every reachable mount proved by mount ID; "
                                "mounts unreachable by path are left unreachable",
            "privileges": "all capabilities dropped and no_new_privs set before the subject starts",
            "interpreter_exposure": [k["path"] for k in exposed_interpreter_files()],
            "proc": "fresh procfs of the run's PID namespace",
            "dev_shm": "private tmpfs (16 MiB)", "process_limit": "RLIMIT_NPROC: processes of this user + 256",
            "hidden": list(HIDDEN), "work": f"{WORK_MOUNT} (read-only)", "scratch": "/tmp (tmpfs, 64 MiB)",
            "environment": sorted(_env()), "residual_exposure": RESIDUAL}


def run_isolated(workdir: Path, argv: list[str], *, timeout: int, memory_mb: int, max_output: int,
                 _probe: bool = False, _faults: dict | None = None) -> RunResult:
    """Run argv inside the sandbox. `_faults` exists only for the registered negative controls."""
    cmd = _command(workdir.resolve(), argv, exposed_interpreter_files(), _faults)

    def limits() -> None:
        os.setsid()
        resource.setrlimit(resource.RLIMIT_CPU, (timeout + 1, timeout + 1))
        resource.setrlimit(resource.RLIMIT_AS, (memory_mb << 20, memory_mb << 20))
        resource.setrlimit(resource.RLIMIT_FSIZE, (64 << 20, 64 << 20))
        resource.setrlimit(resource.RLIMIT_NOFILE, (256, 256))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        resource.setrlimit(resource.RLIMIT_NPROC, (nproc, nproc))

    nproc = _user_processes() + 256
    t0 = time.monotonic()
    p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         env=_env(), preexec_fn=limits, close_fds=True)
    readers = [_Capped(p.stdout, max_output), _Capped(p.stderr, max_output)]
    timed_out = False
    try:
        p.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
    # The namespace's init has exited (or timed out); kill whatever is left of the process group.
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    p.wait()
    for r in readers:
        r.join(5)
    secs = time.monotonic() - t0
    out, err = readers
    return RunResult(None if timed_out else p.returncode, timed_out, bytes(out.buf), bytes(err.buf),
                     out.truncated, err.truncated, secs)


class _Capped:
    """Drain a pipe completely, keeping at most `cap` bytes (bounded host memory)."""

    def __init__(self, stream, cap: int) -> None:
        import threading
        self.buf = bytearray()
        self.truncated = False
        self._s, self._cap = stream, cap
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()

    def _run(self) -> None:
        try:
            while True:
                chunk = self._s.read1(65536) if hasattr(self._s, "read1") else self._s.read(65536)
                if not chunk:
                    break
                room = self._cap - len(self.buf)
                if room > 0:
                    self.buf += chunk[:room]
                if len(chunk) > max(room, 0):
                    self.truncated = True
        finally:
            self._s.close()

    def join(self, t: float) -> None:
        self._t.join(t)


def _user_processes() -> int:
    uid = os.getuid()
    n = 0
    try:
        for e in os.scandir("/proc"):
            if e.name.isdigit():
                try:
                    n += e.stat().st_uid == uid
                except OSError:
                    pass
    except OSError:
        return 4096
    return n
