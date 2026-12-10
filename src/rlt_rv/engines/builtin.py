"""Built-in verification engines."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

from ..util import HEX64_RE, RvError, resolve_within, sha256_file
from . import Context, Result


def _subst(arg: str, ctx: Context) -> str:
    return (
        arg.replace("{python}", sys.executable)
        .replace("{workspace}", str(ctx.workspace))
        .replace("{assets}", str(ctx.assets))
    )


def _verify_assets(ctx: Context) -> str | None:
    for rel, digest in sorted(ctx.asset_hashes.items()):
        p = ctx.assets / rel
        if not p.is_file():
            return f"asset {rel} missing"
        if sha256_file(p) != digest:
            return f"asset {rel} modified since registration"
    return None


def _run(argv: list[str], cwd: Path, timeout: int) -> tuple[int | None, str, str]:
    try:
        cp = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
        return cp.returncode, cp.stdout, cp.stderr
    except subprocess.TimeoutExpired:
        return None, "", f"timeout after {timeout}s"
    except OSError as exc:
        return None, "", f"cannot execute: {exc}"


class Sha256Engine:
    """{"engine": "sha256", "file": "<workspace-relative path>", "expect": "<hex>"}"""

    name = "sha256"
    requires_exec = False
    version = "1"
    kinds = ("integrity",)

    def inputs(self, spec: dict) -> list[str]:
        return [spec["file"]] if isinstance(spec.get("file"), str) else []

    def check_spec(self, spec: dict) -> list[str]:
        errs = []
        if not isinstance(spec.get("file"), str):
            errs.append("sha256: 'file' (workspace-relative path) required")
        if not HEX64_RE.match(str(spec.get("expect", "")).lower()):
            errs.append("sha256: 'expect' must be a 64-hex digest")
        return errs

    def run(self, spec: dict, ctx: Context) -> Result:
        try:
            p = resolve_within(ctx.workspace, spec["file"])
        except RvError as exc:
            return Result("BLOCKED", str(exc))
        if not p.is_file():
            return Result("BLOCKED", f"{spec['file']} not found")
        actual = sha256_file(p)
        if actual == spec["expect"].lower():
            return Result("PASS", f"sha256({spec['file']}) matches {actual[:16]}…")
        return Result("FAIL", f"sha256({spec['file']}) = {actual[:16]}…, expected {spec['expect'][:16]}…")


class CommandEngine:
    """{"engine": "command", "argv": [...], "cwd": ".", "timeout": 900,
        "expect_exit": 0, "expect_stdout": "<regex>"}

    Placeholders in argv: {python} {workspace} {assets}. No shell is used.
    """

    name = "command"
    requires_exec = True
    version = "1"
    kinds = ("semantic", "integrity")

    def check_spec(self, spec: dict) -> list[str]:
        argv = spec.get("argv")
        if not isinstance(argv, list) or not argv or not all(isinstance(a, str) for a in argv):
            return ["command: 'argv' must be a non-empty list of strings"]
        if "expect_stdout" in spec:
            try:
                re.compile(spec["expect_stdout"])
            except re.error as exc:
                return [f"command: bad expect_stdout regex ({exc})"]
        return []

    def run(self, spec: dict, ctx: Context) -> Result:
        if not ctx.allow_exec:
            return Result("BLOCKED", "execution not permitted (run reconcile with --allow-exec)")
        bad = _verify_assets(ctx)
        if bad:
            return Result("BLOCKED", bad)
        try:
            cwd = resolve_within(ctx.workspace, spec.get("cwd", "."))
        except RvError as exc:
            return Result("BLOCKED", str(exc))
        argv = [_subst(a, ctx) for a in spec["argv"]]
        code, out, err = _run(argv, cwd, int(spec.get("timeout", ctx.default_timeout)))
        log = f"$ {' '.join(spec['argv'])}\n--- stdout\n{out}--- stderr\n{err}--- exit {code}\n"
        if code is None:
            return Result("BLOCKED", err, log)
        want = int(spec.get("expect_exit", 0))
        if code != want:
            return Result("FAIL", f"exit {code} (expected {want})", log)
        pat = spec.get("expect_stdout")
        if pat and not re.search(pat, out, re.MULTILINE):
            return Result("FAIL", f"exit {code}; stdout lacks /{pat}/", log)
        return Result("PASS", f"exit {code}" + (f"; stdout matched /{pat}/" if pat else ""), log)


class LeanEngine:
    """{"engine": "lean", "project": "<workspace-relative Lake project>", "file": "<path in project>",
        "forbid": ["sorry"], "expect_stdout": "<regex>", "timeout": 3600}

    Runs ``lake env lean FILE`` inside the project. BLOCKED when ``lake`` is absent.
    """

    name = "lean"
    requires_exec = True
    version = "1"
    kinds = ("semantic",)

    def inputs(self, spec: dict) -> list[str]:
        if isinstance(spec.get("project"), str) and isinstance(spec.get("file"), str):
            return [spec["project"].rstrip("/") + "/" + spec["file"]]
        return []

    def check_spec(self, spec: dict) -> list[str]:
        errs = []
        for k in ("project", "file"):
            if not isinstance(spec.get(k), str):
                errs.append(f"lean: '{k}' required")
        return errs

    def run(self, spec: dict, ctx: Context) -> Result:
        if not ctx.allow_exec:
            return Result("BLOCKED", "execution not permitted (run reconcile with --allow-exec)")
        lake = shutil.which(spec.get("lake", "lake"))
        if not lake:
            return Result("BLOCKED", "lake not found on PATH")
        try:
            proj = resolve_within(ctx.workspace, spec["project"])
            resolve_within(proj, spec["file"])
        except RvError as exc:
            return Result("BLOCKED", str(exc))
        code, out, err = _run([lake, "env", "lean", spec["file"]], proj, int(spec.get("timeout", 3600)))
        log = f"$ lake env lean {spec['file']}\n--- stdout\n{out}--- stderr\n{err}--- exit {code}\n"
        if code is None:
            return Result("BLOCKED", err, log)
        if code != 0:
            return Result("FAIL", f"lean exit {code}", log)
        for word in spec.get("forbid", ["sorry"]):
            if re.search(rf"\b{re.escape(word)}\b", out + err):
                return Result("FAIL", f"output mentions forbidden '{word}'", log)
        pat = spec.get("expect_stdout")
        if pat and not re.search(pat, out, re.MULTILINE):
            return Result("FAIL", f"stdout lacks /{pat}/", log)
        return Result("PASS", "lean exit 0" + (f"; stdout matched /{pat}/" if pat else ""), log)


class RltEngine:
    """{"engine": "rlt", "file": "<workspace-relative derivation>", "args": [...],
        "binary": "rlt", "expect_stdout": "<regex>"}

    Invokes the RLT checker (``rlt check FILE``) as an external program; the RLT
    kernel itself is used as-is. BLOCKED when the binary is absent.
    """

    name = "rlt"
    requires_exec = True
    version = "1"
    kinds = ("semantic",)

    def inputs(self, spec: dict) -> list[str]:
        return [spec["file"]] if isinstance(spec.get("file"), str) else []

    def check_spec(self, spec: dict) -> list[str]:
        return [] if isinstance(spec.get("file"), str) else ["rlt: 'file' required"]

    def run(self, spec: dict, ctx: Context) -> Result:
        if not ctx.allow_exec:
            return Result("BLOCKED", "execution not permitted (run reconcile with --allow-exec)")
        binary = shutil.which(spec.get("binary", "rlt"))
        if not binary:
            return Result("BLOCKED", f"{spec.get('binary', 'rlt')} not found on PATH")
        try:
            f = resolve_within(ctx.workspace, spec["file"])
        except RvError as exc:
            return Result("BLOCKED", str(exc))
        argv = [binary, "check", str(f), *[_subst(a, ctx) for a in spec.get("args", [])]]
        code, out, err = _run(argv, ctx.workspace, int(spec.get("timeout", ctx.default_timeout)))
        log = f"$ rlt check {spec['file']}\n--- stdout\n{out}--- stderr\n{err}--- exit {code}\n"
        if code is None:
            return Result("BLOCKED", err, log)
        if code != 0:
            return Result("FAIL", f"rlt exit {code}", log)
        pat = spec.get("expect_stdout")
        if pat and not re.search(pat, out, re.MULTILINE):
            return Result("FAIL", f"stdout lacks /{pat}/", log)
        return Result("PASS", "rlt exit 0", log)


BUILTIN_ENGINES = [Sha256Engine(), CommandEngine(), LeanEngine(), RltEngine()]
