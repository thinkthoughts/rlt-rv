"""Inherited RLT roots (Correction 001 P02): the three commits and executables accepted in O1."""

from __future__ import annotations

import subprocess
from pathlib import Path

from . import registration as R
from .util import sha256_file


def check(kernels_dir) -> dict:
    k = Path(kernels_dir)
    roots, problems = {}, []
    for name, want in R.KERNELS.items():
        d = k / name
        exe = d / R.KERNEL_EXECUTABLE
        head = None
        if d.is_dir():
            try:
                head = subprocess.run(["git", "-C", str(d), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=30).stdout.strip() or None
            except (OSError, subprocess.TimeoutExpired):
                head = None
        sha = sha256_file(exe) if exe.is_file() else None
        roots[name] = {"path": str(d), "commit": head, "executable": str(exe), "executable_sha256": sha,
                       "registered_commit": want["commit"], "registered_executable_sha256": want["executable_sha256"]}
        if not d.is_dir():
            problems.append(f"{name}: root {d} is missing")
            continue
        if head != want["commit"]:
            problems.append(f"{name}: HEAD {head!r} is not the O1-accepted {want['commit']}")
        if sha != want["executable_sha256"]:
            problems.append(f"{name}: {R.KERNEL_EXECUTABLE} SHA-256 {sha} is not the O1-accepted {want['executable_sha256']}")
    return {"format": "rlt-rv/oxi-001-o2-kernels/1", "status": "FAIL" if problems else "PASS", "roots": roots, "problems": problems}
