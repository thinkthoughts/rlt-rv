"""Running the RLT executable: timeouts, process groups, typed process failures."""

from __future__ import annotations

import os
import signal
import subprocess
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class Completed:
    argv: tuple[str, ...]
    returncode: int | None          # None when the process was killed for exceeding the timeout
    stdout: bytes
    stderr: bytes
    timed_out: bool
    seconds: float
    start_error: str | None = None  # the executable could not be started at all

    @property
    def failed_to_run(self) -> bool:
        return self.start_error is not None or self.timed_out or (self.returncode is not None and self.returncode < 0)


def run(argv: list[str], *, cwd: str, timeout: float, stdin: bytes | None = None,
        max_output: int = 64 << 20) -> Completed:
    """Run argv in its own process group; kill the whole group on timeout. Never raises."""
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "LC_ALL": "C.UTF-8", "LANG": "C.UTF-8"}
    t0 = time.monotonic()
    try:
        p = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, close_fds=True)
    except OSError as exc:
        return Completed(tuple(argv), None, b"", b"", False, 0.0, f"{type(exc).__name__}: {exc}")
    timed_out = False
    try:
        out, err = p.communicate(input=stdin, timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        out, err = p.communicate()
    return Completed(tuple(argv), None if timed_out else p.returncode, out[:max_output], err[:max_output],
                     timed_out, time.monotonic() - t0)
