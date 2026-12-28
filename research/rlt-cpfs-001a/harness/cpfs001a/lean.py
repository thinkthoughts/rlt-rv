"""Genuine Lean v4.21.0 checks: acceptance, statement correspondence and axiom authorization, kept separate."""

from __future__ import annotations

import os
import re
import shutil
import tempfile
from pathlib import Path

from .base import load, sha, sha_file, strictjson

NONE_RE = re.compile(r"'([^']+)' does not depend on any axioms")
SOME_RE = re.compile(r"'([^']+)' depends on axioms: \[([^\[\]]*)\]")


def env() -> dict:
    """No LEAN_PATH, LEAN_SYSROOT, plugin or project setting reaches the checker."""
    return {"PATH": "/usr/bin:/bin", "LC_ALL": "C.UTF-8", "HOME": "/nonexistent"}


class Blocked(Exception):
    pass


class Lean:
    """One explicitly selected executable. No lookup, no fallback."""

    def __init__(self, binary: str | None, launches, authorized: bool, timeout: int = 120):
        self.binary, self.launches, self.authorized, self.timeout = binary, launches, authorized, timeout

    def run(self, control: str, name: str, source: bytes, out: Path) -> dict:
        if not self.authorized:
            raise Blocked("BLOCKED_AUTHORIZATION")
        if not self.binary or not os.path.isabs(self.binary) or not os.access(self.binary, os.X_OK):
            raise Blocked("BLOCKED_BACKEND")
        out.mkdir(parents=True, exist_ok=True)
        (out / name).write_bytes(source)
        with tempfile.TemporaryDirectory(prefix="cpfs-lean-") as td:      # empty directory: no project, no imports
            shutil.copyfile(out / name, Path(td) / name)
            row, so, se = self.launches.run(control, "lean", [self.binary, "--json", name], cwd=td, env=env(), timeout=self.timeout)
        (out / (name + ".stdout.jsonl")).write_bytes(so)
        (out / (name + ".stderr.txt")).write_bytes(se)
        return {"exit": row["exit"], "stdout": so, "stderr": se, "source_sha256": sha(source)}


def messages(run: dict) -> list | None:
    """Every diagnostic, or None when the output cannot be read unambiguously."""
    if run["stderr"] or run["exit"] not in (0, 1):
        return None
    out = []
    try:
        for line in run["stdout"].decode("utf-8").splitlines():
            m = strictjson.loads(line)
            if m["severity"] not in ("information", "warning", "error"):
                return None
            out.append((m["severity"], m["pos"]["line"], m["data"]))
    except (ValueError, KeyError, TypeError):
        return None
    return out


def inventory(ms: list, spec: dict) -> list | None:
    """The single authentic `#print axioms` report for the registered declaration, else None."""
    info = [(line, data) for sev, line, data in ms if sev == "information"]
    if len(info) != 1 or info[0][0] != spec["print_line"]:
        return None
    m = NONE_RE.fullmatch(info[0][1])
    if m:
        return [] if m.group(1) == spec["declaration"] else None
    m = SOME_RE.fullmatch(info[0][1])
    if not m or m.group(1) != spec["declaration"]:
        return None
    names = [x.strip() for x in m.group(2).split(",")]
    return sorted(names) if names and all(names) and len(set(names)) == len(names) else None


def first_pass(run: dict, spec: dict) -> dict:
    ms = messages(run)
    bad = {"checker": "AMBIGUOUS", "axioms": None}
    if ms is None:
        return bad
    errors = [line for sev, line, _ in ms if sev == "error"]
    if run["exit"] == 0 and not errors and not any(sev == "warning" for sev, _, _ in ms):
        ax = inventory(ms, spec)
        return bad if ax is None else {"checker": "ACCEPTED", "axioms": ax}
    if run["exit"] == 1 and errors and all(line == spec["target_line"] for line in errors):
        return {"checker": "REJECTED", "axioms": None}     # any printed inventory of a rejected source is not evidence
    return bad


def challenge_pass(run: dict, spec: dict, axioms: list) -> str:
    """PASS: the declaration inhabits the registered type. FAIL: the only error is the typed challenge itself."""
    ms = messages(run)
    if ms is None or inventory(ms, spec) != axioms or any(sev == "warning" for sev, _, _ in ms):
        return "AMBIGUOUS"
    errors = [line for sev, line, _ in ms if sev == "error"]
    if run["exit"] == 0 and not errors:
        return "PASS"
    if run["exit"] == 1 and errors and all(line == spec["challenge_line"] for line in errors):
        return "FAIL"
    return "AMBIGUOUS"


def check(cfg, lean: Lean, control: str, name: str, out: Path) -> dict:
    spec = cfg.policy["lean"]["fixtures"][name]
    src = (cfg.fixtures / "lean" / f"{name}.lean").read_bytes()
    chal = src + cfg.policy["lean"]["challenge"].encode()
    if sha(src) != spec["sha256"] or sha(chal) != spec["challenge_sha256"]:
        raise RuntimeError(f"{name}: fixture bytes differ from the frozen digests")
    r1 = lean.run(control, f"{name}.lean", src, out / "first-pass")
    res = first_pass(r1, spec)
    res.update(statement="NOT_ASSESSED", first_exit=r1["exit"], source_sha256=r1["source_sha256"])
    if res["checker"] == "ACCEPTED":
        r2 = lean.run(control, f"{name}.challenge.lean", chal, out / "challenge")
        res.update(statement=challenge_pass(r2, spec, res["axioms"]), challenge_exit=r2["exit"], challenge_sha256=r2["source_sha256"])
    res["gate"] = gate(res, cfg.policy["lean"]["authorized_axioms"])
    return res


def gate(res: dict, authorized: list) -> str:
    if res["checker"] == "REJECTED":
        return "REFUSED_PROOF"
    if res["checker"] != "ACCEPTED" or res["statement"] not in ("PASS", "FAIL"):
        return "REFUSED_AMBIGUOUS_CHECKER_OUTPUT"
    if res["statement"] == "FAIL":
        return "REFUSED_STATEMENT"
    if set(res["axioms"]) - set(authorized):
        return "REFUSED_AXIOM"
    return "ACCEPTED_PROOF_OBLIGATION_ONLY"


def identity(binary: str | None, pins: dict) -> dict:
    """Host identity of the selected executable and its distribution; `usable` only at the exact pin."""
    import subprocess
    if not binary or not os.path.isabs(binary) or not os.access(binary, os.X_OK):
        return {"usable": False, "reason": "no explicitly selected absolute executable path"}
    b = Path(binary)
    try:
        ask = lambda *a: subprocess.run([binary, *a], capture_output=True, text=True, env=env(), timeout=60, cwd="/").stdout.strip()  # noqa: E731
        version, commit = ask("--version"), ask("--githash")
    except (OSError, subprocess.SubprocessError) as exc:
        return {"usable": False, "reason": f"cannot run: {type(exc).__name__}"}
    prefix = b.resolve().parent.parent
    lib = prefix / "lib" / "lean"
    files = [b.resolve(), *sorted(lib.glob("*.so")), *sorted(lib.glob("Init*")), *sorted((lib / "Init").rglob("*"))]
    inv = "".join(f"{sha_file(p)}  {p.relative_to(prefix).as_posix()}\n" for p in files if p.is_file())
    ok = commit == pins["commit"] and f"version {pins['version']}," in version and (lib / "Init.olean").is_file()
    return {"usable": ok, "reason": None if ok else "version, commit or Init library differs from the pin", "path": binary,
            "version": version, "commit": commit, "executable_sha256": sha_file(b), "resolved_path": str(b.resolve()),
            "inventory": {"scope": "bin/lean, lib/lean/*.so, lib/lean/Init*", "files": inv.count("\n"), "sha256": sha(inv.encode())},
            "inventory_text": inv}
