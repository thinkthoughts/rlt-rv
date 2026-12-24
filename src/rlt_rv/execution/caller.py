"""RLT-RV-006B3: the only supported way for a program to learn the checker's verdict.

    outcome = classify("record.json", registered_sha256)

A verdict comes only from a complete report bound to this invocation, the registered record and the expected checker. Every
other ending is an EXECUTION_FAILURE. No exit status establishes a verdict (docs/RLT-RV-006B3-REGISTRATION.md, amendment 001).
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import secrets
import selectors
import signal
import stat
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from .. import __version__
from ..correspondence.result import _validate, canonical
from ..strictjson import loads
from . import record as checker
from .axioms import CLASSES, listing

REPORT = "rlt-rv/execution-report/1"
VERDICT, REFUSED, EXECUTION_FAILURE = "VERDICT", "REFUSED", "EXECUTION_FAILURE"
PACKAGE = Path(__file__).resolve().parents[1]
MAX_REPORT, TAIL = 64 << 20, 4096


@dataclass(frozen=True)
class Outcome:
    """`verdict` is set for VERDICT only. `code` is the checker's refusal code or the caller's failure code."""

    kind: str
    verdict: str | None
    code: str | None
    detail: str
    invocation: str
    record_sha256: str
    checker: dict
    process: dict = field(default_factory=dict)
    report: dict | None = None

    def __bool__(self):
        raise TypeError("an outcome is neither true nor false: compare its kind and its verdict")


class Failure(Exception):
    def __init__(self, code: str, detail: str):
        super().__init__(detail)
        self.code = code


def _need(ok, code: str, detail: str) -> None:
    if not ok:
        raise Failure(code, detail)


def identity() -> dict:
    """Version and digest of the installed package: every Python and JSON file, by name."""
    files = sorted((p.relative_to(PACKAGE).as_posix(), p) for p in PACKAGE.rglob("*") if p.suffix in (".py", ".json") and p.is_file())
    pairs = [[n, hashlib.sha256(p.read_bytes()).hexdigest()] for n, p in files]
    return {"version": __version__, "source_sha256": hashlib.sha256(json.dumps(pairs).encode()).hexdigest()}


def digest(report: dict) -> str:
    return hashlib.sha256(canonical({k: v for k, v in report.items() if k != "report_sha256"})).hexdigest()


def classify(record, registered_sha256: str, *, timeout: float = 600, command: list[str] | None = None, expected: dict | None = None) -> Outcome:
    """Run the checker once on `record` and judge what it leaves. Raises ValueError for unusable arguments only."""
    if not (isinstance(registered_sha256, str) and re.fullmatch("[0-9a-f]{64}", registered_sha256)) or not 0 < timeout < float("inf"):
        raise ValueError("a registered SHA-256 in lower-case hexadecimal and a positive, finite time limit are needed")
    invocation, process = secrets.token_hex(32), {}
    about = {"invocation": invocation, "record_sha256": registered_sha256, "checker": expected or {}, "process": process}
    try:
        about["checker"] = expected = expected or identity()
        path = Path(os.path.abspath(record))
        data = path.read_bytes() if path.is_file() else b""
        _need(hashlib.sha256(data).hexdigest() == registered_sha256, "RECORD_DIFFERS", "the record is missing or differs from its registered digest")
        with tempfile.TemporaryDirectory(prefix="rlt-rv-report-", ignore_cleanup_errors=True) as folder:
            place = Path(folder) / "report.json"
            command = command or [sys.executable, "-B", "-m", "rlt_rv.execution", "report"]
            _run([*command, str(path), "--invocation", invocation, "--to", str(place)], folder, timeout, process)
            report = _parse(_read(place))
        _need(digest(report) == report["report_sha256"], "DAMAGED_REPORT", "the report differs from its own digest")
        _need(report["invocation"] == invocation, "OTHER_INVOCATION", "the report belongs to another invocation")
        _need(report["record_sha256"] == registered_sha256, "OTHER_INPUTS", "the report is about another record")
        _need(report["checker"] == expected, "OTHER_CHECKER", "the report comes from another checker")
        if report["outcome"] == REFUSED:
            return Outcome(REFUSED, None, report["refusal"]["code"], report["refusal"]["message"], report=report, **about)
        result = report["result"]
        _need(canonical(_rebuilt(result, loads(data), registered_sha256)) == canonical(result), "CONTRADICTORY_REPORT",
              "the result disagrees with itself, with the rules or with the record")
        return Outcome(VERDICT, result["result"], None, f"{result['scope']}, decided by {', '.join(result['decided_by'])}", report=report, **about)
    except Failure as exc:
        return Outcome(EXECUTION_FAILURE, None, exc.code, str(exc), **about)
    except Exception as exc:  # noqa: BLE001 - whatever goes wrong here is a failure to classify, never a verdict
        return Outcome(EXECUTION_FAILURE, None, "CALLER_ERROR", f"{type(exc).__name__}: {exc}", **about)


def _run(argv: list[str], folder: str, timeout: float, seen: dict) -> None:
    """Run argv in its own process group until it ends and closes standard error. Standard output is thrown away."""
    env = {"PATH": os.environ.get("PATH", os.defpath), "LC_ALL": "C.UTF-8", "PYTHONPATH": str(PACKAGE.parent)}
    start, tail, late = time.monotonic(), b"", False
    _need(os.name == "posix", "NOT_STARTED", "process groups need a POSIX system")
    try:
        p = subprocess.Popen(argv, cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, start_new_session=True)
    except (OSError, ValueError) as exc:
        raise Failure("NOT_STARTED", f"{type(exc).__name__}: {exc}") from None
    try:
        with p.stderr, selectors.DefaultSelector() as ready:
            ready.register(p.stderr, selectors.EVENT_READ)
            while not late:
                left = start + timeout - time.monotonic()
                late = left <= 0 or not ready.select(left)
                chunk = b"" if late else os.read(p.stderr.fileno(), 1 << 16)
                if not chunk:
                    break
                tail = (tail + chunk)[-TAIL:]
        if not late:
            try:
                p.wait(max(0, start + timeout - time.monotonic()))
            except subprocess.TimeoutExpired:
                late = True
    finally:
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(p.pid, signal.SIGKILL)  # also ends what the checker may have left behind
        p.wait()
        seen.update(exit_status=p.returncode if p.returncode >= 0 else None, signal=-p.returncode if p.returncode < 0 else None,
                    seconds=round(time.monotonic() - start, 3), stderr=tail.decode("utf-8", "replace"))
    _need(not late, "TIMEOUT", f"the checker was stopped after {timeout} seconds")
    _need(p.returncode >= 0, "TERMINATED", f"the checker was ended by signal {-p.returncode}")
    _need(p.returncode == 0, "UNEXPECTED_STATUS", f"the checker exited with status {p.returncode}")


def _read(place: Path) -> bytes:
    try:
        fd = os.open(place, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError as exc:
        raise Failure("NO_REPORT", f"no report was left: {exc.strerror}") from None
    try:
        _need(stat.S_ISREG(os.fstat(fd).st_mode), "NO_REPORT", "the report path holds something other than a regular file")
        with open(fd, "rb", closefd=False) as f:
            data = f.read(MAX_REPORT + 1)
    finally:
        os.close(fd)
    _need(len(data) <= MAX_REPORT, "MALFORMED_REPORT", "the report exceeds the size limit")
    return data


def _parse(data: bytes) -> dict:
    try:
        doc = loads(data)
        for name, part in (("report-1", doc), ("correspondence-2", isinstance(doc, dict) and doc.get("result"))):
            if name == "report-1" or part is not None:
                root = json.loads((checker.DATA / f"execution-{name}.schema.json").read_text(encoding="utf-8"))
                _validate(part, root, root, name)
        canonical(doc)  # raises for text without a UTF-8 form
        verdict = doc["outcome"] == VERDICT
        if (doc["result"] is None) is verdict or (doc["refusal"] is None) is not verdict:
            raise ValueError("a report holds a result or a refusal, as its outcome says")
    except (ValueError, RecursionError) as exc:
        raise Failure("MALFORMED_REPORT", f"{type(exc).__name__}: {exc}"[:500]) from None
    return doc


def _rebuilt(got: dict, claim: dict, record_sha256: str) -> dict:
    """The result that the record and rules X1 to X7 require, given what only the checker can know.

    Taken from the report: closure outcomes, axiom names, the reading of the termination theorem and why a case stays open.
    """
    p, total = claim["proof"], claim["contract"]["mode"] == "total"
    program = {"declaration": claim["program"]["declaration"], "source_sha256": claim["program"]["source"]["sha256"]}
    kind = "export" if p["basis"] == "export_replay" else "source"
    names, outcomes = p["axioms"] if kind == "source" else [a for c in CLASSES for a in got["proof"]["axioms"][c]], set(got["proof"]["closure_outcomes"].values())
    status = "REJECTED" if "sorryAx" in names or "FAIL" in outcomes else "ACCEPTED" if outcomes == {"PASS"} else "UNSETTLED"
    proof = {"theorem": p["theorem"], "basis": p["basis"], "document_sha256": p["document"]["sha256"], f"{kind}_sha256": p[kind]["sha256"],
             "closure_outcomes": got["proof"]["closure_outcomes"], "status": status, "axioms": listing(names),
             "axioms_and_program_from": "read from the export" if kind == "export" else "stated by the operator"}
    contract = {**got["contract"], "stated_mode": claim["contract"]["mode"]}
    if total:
        contract["theorem"] = claim["contract"]["termination_theorem"]
    elif "termination" in claim:
        contract["evidence_sha256"] = claim["termination"]["sha256"]
    readable = (total or "termination" in claim) and kind == "export" and contract["form"] is not None and contract["reason"] is None and claim["format"] == checker.CLAIM
    unnamed = all(x["rule"] == "X1" for x in got["cases"])  # the theorem never names the program: seen in the export, for all cases alike
    open_because, rows = {x["id"]: x["returns_open_because"] for x in got["cases"]}, []
    for c in claim["cases"]:
        run, says, line, missing = c["run"], c["theorem_says"], c["run"].get("printed"), open_because.get(c["id"], "absent from the report")
        if missing is None and not readable:
            missing = "the termination theorem was never read as a returned result"
        value = line and line["value"]
        equal = value == says["value"]
        result, rule, why = checker.decide({
            "same_program": not unnamed and p["program"] == program == run["program"], "proof": status, "run": "RETURNED" if run["status"] == "RETURNED" else "NO_VALUE",
            "relation": ("SATISFIED" if equal else "VIOLATED") if says["relation"] == "equals" else "VIOLATED" if equal else "NOT_EXCLUDED",
            "contract": "unstated" if total and missing is not None else claim["contract"]["mode"], "termination": not total and missing is None})
        rows.append({"id": c["id"], "result": result, "rule": rule, "reason": why, "theorem_says": says, "inputs": c.get("inputs"), "returns_established": missing is None,
                     "returns_open_because": missing, "run_status": run["status"], "value": value, "line": line and line["prefix"] + line["value"] + line["suffix"],
                     "program": run["program"], "log_sha256": run["log"]["sha256"] if "log" in run else None})
    result = next(r for r in (checker.CONTRADICTED, checker.NOT_ESTABLISHED, checker.CONSISTENT) if any(x["result"] == r for x in rows))
    doc = {"format": checker.RESULT, "id": claim["id"], "record_sha256": record_sha256, "result": result, "exit": checker.EXIT[result],
           "scope": f"{len(rows)} case{'s' if len(rows) != 1 else ''}", "decided_by": [x["id"] for x in rows if x["result"] == result], "program": program,
           "proof": proof, "contract": contract, "reading": {**claim["reading"], "checked": False}, "cases": rows, "limits": list(checker.LIMITS)}
    return {**doc, "result_sha256": hashlib.sha256(canonical(doc)).hexdigest()}
