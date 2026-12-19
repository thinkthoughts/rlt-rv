"""Built-in verification engines."""

from __future__ import annotations

import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

from ..util import HEX64_RE, RvError, resolve_within, sha256_file
from ..strictjson import loads as strict_loads_json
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


def _interrupted(code: int | None, log: str) -> Result | None:
    """A process ended by a signal (negative return code) observed nothing: BLOCKED, never FAIL (RLT-SDK-004B, B3).

    The raw return code stays in the log ('--- exit -N') and in the run's evidence."""
    if code is None or code >= 0:
        return None
    import signal as _signal

    try:
        name = _signal.Signals(-code).name
    except ValueError:
        name = f"signal {-code}"
    return Result("BLOCKED", f"interrupted by {name} (exit {code}); the check did not complete", log,
                  {"process": {"exit": code, "signal": name}})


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
        stopped = _interrupted(code, log)
        if stopped:
            return stopped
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
        stopped = _interrupted(code, log)
        if stopped:
            return stopped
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
    """Structured RLT verification (RLT-RV-003).

    Proof mode:   {"engine": "rlt", "proof": "<workspace-relative .rlt file>", ...}
    Record mode:  {"engine": "rlt", "record": "<RLT-root-relative statement record>", ...}
    Common:       "statement": {checked_goal, kernel_form?, mode?, assumptions?, axiom_set, axiom_set_sha256?, convention?}
                  "kernel": {"commit": "<40-hex RLT commit>"}
                  "proof_sha256": "<hex>" (optional pin of the proof artifact)
                  "reject_as": "BLOCKED" (default) | "FAIL"

    PASS only when the pinned, unmodified RLT checkout ACCEPTs and the accepted
    statement equals the registered one field by field; an accepted proof of a
    different statement is BLOCKED. A kernel REJECT leaves the statement's truth
    undetermined, so it maps to BLOCKED unless the check says "reject_as": "FAIL"
    (for requirements of the form "this certificate is valid").
    Requires RLT_RV_RLT_ROOT (and optionally RLT_RV_RLT_BIN).
    """

    name = "rlt"
    requires_exec = True
    version = "2"
    kinds = ("semantic",)

    def inputs(self, spec: dict) -> list[str]:
        return [spec["proof"]] if isinstance(spec.get("proof"), str) else []

    def check_spec(self, spec: dict) -> list[str]:
        from ..rltkernel import STATEMENT_FIELDS

        errs = []
        if ("proof" in spec) == ("record" in spec):
            errs.append("rlt: exactly one of 'proof' (workspace-relative) or 'record' (RLT-root-relative) required")
        st = spec.get("statement")
        if not isinstance(st, dict) or not st.get("checked_goal") or not st.get("axiom_set"):
            errs.append("rlt: 'statement' with at least checked_goal and axiom_set required (registered statement identity)")
        elif set(st) - set(STATEMENT_FIELDS):
            errs.append(f"rlt: unknown statement fields {sorted(set(st) - set(STATEMENT_FIELDS))}")
        commit = (spec.get("kernel") or {}).get("commit", "")
        if not re.fullmatch(r"[0-9a-f]{40}", str(commit)):
            errs.append("rlt: 'kernel': {'commit': <40-hex RLT commit>} required")
        if "proof_sha256" in spec and not HEX64_RE.match(str(spec["proof_sha256"])):
            errs.append("rlt: proof_sha256 must be a 64-hex digest")
        if spec.get("reject_as", "BLOCKED") not in ("BLOCKED", "FAIL"):
            errs.append("rlt: reject_as must be BLOCKED or FAIL")
        return errs

    def environment(self, spec: dict, ctx: Context) -> dict:
        from ..rltkernel import kernel_identity, locate

        root, binary, why = locate()
        if root is None:
            return {"rlt": "unavailable", "reason": why}
        env = {"rlt": kernel_identity(root, binary)}
        if isinstance(spec.get("record"), str):
            try:
                rec = resolve_within(root, spec["record"])
                env["record_sha256"] = sha256_file(rec) if rec.is_file() else None
            except RvError:
                env["record_sha256"] = None
        return env

    def run(self, spec: dict, ctx: Context) -> Result:
        import json as _json

        from ..rltkernel import (
            kernel_identity, locate, mismatches, parse_check_report, registered_statement, run as rlt_run,
            statement_digest, statement_from_explain, statement_from_report, verdict_of,
        )

        if not ctx.allow_exec:
            return Result("BLOCKED", "execution not permitted (run reconcile with --allow-exec)")
        root, binary, why = locate()
        if root is None:
            return Result("BLOCKED", f"RLT unavailable: {why}")
        ident = kernel_identity(root, binary)
        pinned = spec["kernel"]["commit"]
        evidence = {"kernel": ident, "pinned_commit": pinned}
        if ident["commit"] != pinned:
            return Result("BLOCKED", f"RLT checkout at {ident['commit']} differs from pinned commit {pinned}", evidence=evidence)
        if ident["tree_clean"] is not True:
            return Result("BLOCKED", "RLT checkout has modified tracked files (kernel integrity unestablished)", evidence=evidence)
        required = registered_statement(spec["statement"])
        evidence["registered_statement"] = required
        evidence["registered_statement_sha256"] = statement_digest(required)
        timeout = int(spec.get("timeout", ctx.default_timeout))

        if "proof" in spec:
            try:
                proof = resolve_within(ctx.workspace, spec["proof"])
            except RvError as exc:
                return Result("BLOCKED", str(exc), evidence=evidence)
            if not proof.is_file():
                return Result("BLOCKED", f"proof {spec['proof']} not found", evidence=evidence)
            psha = sha256_file(proof)
            evidence["proof"] = {"path": spec["proof"], "sha256": psha}
            if spec.get("proof_sha256") and psha != spec["proof_sha256"]:
                return Result("BLOCKED", f"proof sha256 {psha[:16]}… differs from pinned {spec['proof_sha256'][:16]}…", evidence=evidence)
            code, out, err = rlt_run(binary, root, ["check", str(proof)], timeout)
            log = f"$ rlt check {spec['proof']}\n--- stdout\n{out}--- stderr\n{err}--- exit {code}\n"
            reports = parse_check_report(out)
            if code is None or len(reports) != 1:
                return Result("BLOCKED", err or "unreadable rlt check report", log, evidence)
            rep = reports[0]
            verdict = verdict_of(rep)
            actual = statement_from_report(rep)
            evidence.update({"verdict": verdict, "verdict_line": rep.get("verdict", "").strip(), "exit": code,
                             "proof_id": rep.get("proof id", "").strip(), "axioms_used": rep.get("axioms used", "").strip(),
                             "report_sha256": hashlib.sha256(out.encode()).hexdigest()})
        else:
            code, out, err = rlt_run(binary, root, ["explain", spec["record"], "--format", "json"], timeout)
            log = f"$ rlt explain {spec['record']} --format json\n--- stdout\n{out}--- stderr\n{err}--- exit {code}\n"
            try:
                doc = strict_loads_json(out)
            except ValueError:
                return Result("BLOCKED", err or "unreadable rlt explain output", log, evidence)
            k = doc.get("kernel", {}) or {}
            verdict = k.get("verdict", "UNKNOWN")
            actual = statement_from_explain(doc)
            state = (doc.get("record") or {}).get("state")
            evidence.update({"verdict": verdict, "exit": code, "record": {"path": spec["record"], "state": state,
                             "id": (doc.get("record") or {}).get("id")},
                             "proof": {"path": k.get("proof"), "sha256": k.get("sha256")},
                             "report_sha256": hashlib.sha256(out.encode()).hexdigest()})
            if spec.get("proof_sha256") and k.get("sha256") != spec["proof_sha256"]:
                return Result("BLOCKED", "record's proof differs from the pinned proof sha256", log, evidence)
            if verdict == "ACCEPT" and code != 0:
                return Result("BLOCKED", f"record not current (rlt explain exit {code}, state {state})", log, evidence)
        evidence["statement"] = actual
        evidence["statement_sha256"] = statement_digest({k: actual.get(k) for k in required})
        if verdict == "ACCEPT" and code == 0:
            diff = mismatches(required, actual)
            if diff:
                return Result("BLOCKED", "kernel accepted a different statement: " + "; ".join(diff), log, evidence)
            return Result("PASS", f"RLT kernel ACCEPT of the registered statement at {pinned[:12]}", log, evidence)
        if verdict == "REJECT":
            st = spec.get("reject_as", "BLOCKED")
            return Result(st, "RLT kernel REJECT (the statement's truth stays undetermined)", log, evidence)
        if verdict == "EXPLORATORY":
            return Result("BLOCKED", "RLT EXPLORATORY result (unregistered definitions; never authoritative)", log, evidence)
        return Result("BLOCKED", f"RLT verdict {verdict} (exit {code})", log, evidence)


from ..backends.oxilean import OxileanEngine  # noqa: E402  (RLT-OXI-001; optional backend, BLOCKED when absent)

BUILTIN_ENGINES = [Sha256Engine(), CommandEngine(), LeanEngine(), RltEngine(), OxileanEngine()]
