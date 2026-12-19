"""The RLT client: a conventional Python interface to `rlt` and `rlt-rv compare`.

Every mathematical verdict comes from the RLT executable (its kernel, prover and
`rlt audit`); nothing here decides whether a statement holds. The SDK builds
versioned requests, runs the pinned executable with time limits, recomputes
response digests independently and returns typed results.

    from rlt_sdk import RLT
    rlt = RLT()                                     # convention NAT-DEC, axiom set PEANO-ARITH
    r = rlt.prove("30 = 2 × 3 × 5")                 # bounded discovery + kernel replay
    r.status, r.checked_goal, r.obligations
    rlt.audit("claim.json")                          # any rlt-claim/1 request
    rlt.compare("experiment.json", allow_exec=True)  # RLT-RV-004 comparative verification
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Iterable, Mapping

from . import _pins, _process
from .discovery import IdentityError, Identity, identify, locate
from .results import AuditResult, CheckResult, CompareResult

_ID_OK = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _audit_digest(doc: dict) -> str:
    # The same canonical serialization RLT uses (rlt_rv's independent Python implementation).
    from rlt_rv.compare.rltbridge import audit_digest
    return audit_digest(doc)


_CHECK_EXIT = {0: "ACCEPT", 1: "REJECT", 2: "MALFORMED", 4: "EXPLORATORY"}


def _check_verdict(report: str, code: int | None, path: str) -> tuple[str, str]:
    """(verdict, detail) of one completed `rlt check` run (RLT-SDK-004B, B5)."""
    from rlt_rv.rltkernel import parse_check_report, verdict_of

    reports = parse_check_report(report)
    if len(reports) != 1:
        return "OUTPUT_ERROR", f"expected exactly one check report, found {len(reports)} (exit {code})"
    r = reports[0]
    if r.get("file", "").strip() != path:
        return "OUTPUT_ERROR", f"the report concerns {r.get('file', '').strip()!r}, not the requested {path!r}"
    verdict_lines = [ln for ln in report.splitlines() if ln[:16].strip() == "verdict" and not ln.startswith(" ")]
    if len(verdict_lines) != 1:
        return "OUTPUT_ERROR", f"expected exactly one verdict line, found {len(verdict_lines)} (exit {code})"
    word = verdict_of(r)
    if word not in _CHECK_EXIT.values():
        return "OUTPUT_ERROR", f"unrecognised verdict {r.get('verdict', '').strip()!r} (exit {code})"
    if _CHECK_EXIT.get(code) != word:
        return "OUTPUT_ERROR", f"report verdict {word} disagrees with exit status {code}"
    return word, ""


class RLT:
    """A handle on one identified RLT installation.

    Parameters
    ----------
    root, binary : RLT checkout and executable (default: discovered; see rlt_sdk.discovery).
    strict       : refuse to run unless the installation matches the pinned identity.
    timeout      : seconds per RLT process (killed with its process group when exceeded).
    convention, axiom_set, mode : the default mathematical context for `claim`/`prove`/`verify`.
                   They are always written into the request and reported in every result.
    """

    def __init__(self, root: str | os.PathLike | None = None, binary: str | os.PathLike | None = None, *,
                 strict: bool = True, timeout: float = 300.0, convention: str = "NAT-DEC",
                 axiom_set: str = "PEANO-ARITH", mode: str = "unconditional") -> None:
        self.root, self.binary, manifest = locate(root, binary)
        self.identity: Identity = identify(self.root, self.binary, manifest)
        if strict and not self.identity.pinned:
            raise IdentityError("; ".join(self.identity.problems) + " (pass strict=False to run anyway; results then "
                                "carry identity status UNPINNED)")
        self.timeout = timeout
        self.context = {"convention": convention, "axiom_set": axiom_set, "mode": mode}
        self._n = 0

    # ------------------------------------------------------------------ registries
    def axiom_sets(self) -> dict[str, dict]:
        """Registered axiom sets (spec/axioms.yaml of the identified checkout): id -> {file, sha256}."""
        sets: dict[str, dict] = {}
        cur: dict | None = None
        for line in (self.root / "spec" / "axioms.yaml").read_text(encoding="utf-8").splitlines():
            m = re.match(r"^\s*-\s+id:\s*(\S+)\s*$", line)
            if m:
                cur = sets.setdefault(m.group(1), {})
                continue
            m = re.match(r"^\s+(file|sha256):\s*(\S+)\s*$", line)
            if m and cur is not None and m.group(1) not in cur:
                cur[m.group(1)] = m.group(2)
            if re.match(r"^\S", line):
                cur = None
        return sets

    def conventions(self) -> list[str]:
        return sorted(p.stem.upper() for p in (self.root / "conventions").glob("*.yaml"))

    # ------------------------------------------------------------------ requests
    def claim(self, written: str, *, id: str | None = None, convention: str | None = None,
              axiom_set: str | None = None, mode: str | None = None,
              assumptions: Iterable[Mapping[str, str] | tuple[str, str]] | None = None,
              definitions: str | os.PathLike | None = None, certificate: str | os.PathLike | None = None,
              discover: bool = False, bounds: Mapping[str, int] | None = None,
              evidence: Mapping | None = None, note: str | None = None) -> dict:
        """Build an rlt-claim/1 request. Pins (axiom set, definitions, certificate) are computed from bytes."""
        conv = convention or self.context["convention"]
        ax = axiom_set or self.context["axiom_set"]
        sets = self.axiom_sets()
        if ax not in sets:
            raise ValueError(f"axiom set {ax!r} is not registered in {self.root}/spec/axioms.yaml "
                             f"(registered: {', '.join(sorted(sets))})")
        asm = [dict(a) if isinstance(a, Mapping) else {"name": a[0], "written": a[1]} for a in (assumptions or [])]
        md = mode or ("conditional" if asm else self.context["mode"])
        if asm and md != "conditional":
            raise ValueError("assumptions require mode='conditional'")
        self._n += 1
        cid = id or f"SDK-{self._n:04d}-{_sha(written.encode())[:12]}"
        if not _ID_OK.match(cid):
            raise ValueError(f"claim id {cid!r} must match {_ID_OK.pattern}")
        st: dict = {"written": written, "convention": conv, "mode": md}
        if asm:
            st["assumptions"] = asm
        if definitions is not None:
            st["definitions"] = self._root_ref(definitions, "definitions")
        req: dict = {"format": _pins.CLAIM_FORMAT, "id": cid, "statement": st,
                     "axiom_set": {"id": ax, "sha256": sets[ax]["sha256"]}}
        if certificate is not None:
            data = Path(certificate).read_bytes()
            if len(data) > 1 << 20:
                raise ValueError("certificate larger than the 1 MiB inline limit of rlt-claim/1")
            req["certificate"] = {"inline": data.decode("utf-8"), "sha256": _sha(data)}
        if discover or bounds:
            for k, v in (bounds or {}).items():
                if k not in _pins.DISCOVERY_CEILINGS or not isinstance(v, int) or not 0 <= v <= _pins.DISCOVERY_CEILINGS[k]:
                    raise ValueError(f"discovery bound {k}={v!r} outside 0..{_pins.DISCOVERY_CEILINGS.get(k)}")
            req["discovery"] = {"bounds": dict(bounds)} if bounds else {}
        if evidence:
            req["evidence"] = dict(evidence)
        if note:
            req["note"] = note
        req["submitted_by"] = {"kind": "tool", "name": f"rlt-sdk {_pins.SDK_VERSION}"}
        return req

    def _root_ref(self, path: str | os.PathLike, what: str) -> dict:
        p = Path(path)
        full = (p if p.is_absolute() else self.root / p).resolve()
        try:
            rel = full.relative_to(self.root)
        except ValueError:
            raise ValueError(f"{what} {full} must be a file inside the RLT checkout {self.root} "
                             "(rlt-claim/1 references are root-relative)") from None
        return {"path": rel.as_posix(), "sha256": _sha(full.read_bytes())}

    # ------------------------------------------------------------------ verbs
    def prove(self, written: str, *, bounds: Mapping[str, int] | None = None, **context) -> AuditResult:
        """Bounded proof discovery; any proof found is replayed by the kernel.

        NOT_VERIFIED with discovery NOT_FOUND_WITHIN_BOUNDS means only that no proof was found within the
        bounds; nothing follows about the statement's truth."""
        return self.audit(self.claim(written, discover=True, bounds=bounds, **context))

    def verify(self, written: str, certificate: str | os.PathLike, **context) -> AuditResult:
        """Independent checking of a supplied certificate for exactly this statement (no search)."""
        return self.audit(self.claim(written, certificate=certificate, **context))

    def audit(self, claim: str | os.PathLike | Mapping) -> AuditResult:
        """Run `rlt audit` on one rlt-claim/1 request (a file path or a dict). Never raises for audit outcomes."""
        if isinstance(claim, Mapping):
            data = json.dumps(claim, ensure_ascii=False).encode("utf-8")
            req = dict(claim)
        else:
            data = Path(claim).read_bytes()
            try:
                req = json.loads(data)
            except ValueError:
                req = {}
        cp = _process.run([str(self.binary), "--root", str(self.root), "audit", "-"], cwd=str(self.root),
                          timeout=self.timeout, stdin=data)
        res = AuditResult(status="PROCESS_ERROR", exit=cp.returncode, claim=req if isinstance(req, dict) else {},
                          stderr=cp.stderr.decode("utf-8", "replace")[-4000:], seconds=cp.seconds,
                          identity=self.identity.to_dict())
        if cp.start_error:
            res.detail = f"cannot start {self.binary}: {cp.start_error}"
            return res
        if cp.timed_out:
            res.status, res.detail = "TIMEOUT", f"rlt audit exceeded {self.timeout}s and was killed"
            return res
        if cp.returncode is not None and cp.returncode < 0:
            res.detail = f"rlt audit killed by signal {-cp.returncode}"
            return res
        try:
            doc = json.loads(cp.stdout.decode("utf-8"))
            assert isinstance(doc, dict) and doc.get("format") == _pins.AUDIT_FORMAT
        except (UnicodeDecodeError, ValueError, AssertionError):
            res.status, res.detail = "OUTPUT_ERROR", f"rlt audit exit {cp.returncode}: output is not an {_pins.AUDIT_FORMAT} response"
            return res
        recomputed = _audit_digest(doc)
        res.environment = doc.pop("environment", None)
        res.document, res.result_sha256 = doc, doc.get("result_sha256")
        res.digest_verified = recomputed == doc.get("result_sha256") and doc.get("exit") == cp.returncode
        res.status = doc.get("status", "OUTPUT_ERROR") if res.digest_verified else "DIGEST_MISMATCH"
        if not res.digest_verified:
            res.detail = "result_sha256 or exit disagrees with the response content"
        return res

    def verify_result(self, audit: str | os.PathLike | Mapping) -> bool:
        """Recompute an rlt-audit/1 result_sha256 twice: in Python and with `rlt audit --verify-result`.

        A match shows the document is internally consistent. It does not replay the proof and does not
        authenticate the document's origin; fields outside the digest (environment) are not covered."""
        if isinstance(audit, Mapping):
            doc = dict(audit)
            path = None
        else:
            path = Path(audit).resolve()
            doc = json.loads(path.read_text(encoding="utf-8"))
        py_ok = _audit_digest(doc) == doc.get("result_sha256")
        if path is None:
            import tempfile
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
                json.dump(doc, f, ensure_ascii=False)
            path = Path(f.name)
            try:
                cp = _process.run([str(self.binary), "--root", str(self.root), "audit", "--verify-result", str(path)],
                                  cwd=str(self.root), timeout=self.timeout)
            finally:
                path.unlink()
        else:
            cp = _process.run([str(self.binary), "--root", str(self.root), "audit", "--verify-result", str(path)],
                              cwd=str(self.root), timeout=self.timeout)
        return py_ok and cp.returncode == 0

    def check(self, *files: str | os.PathLike) -> list[CheckResult]:
        """Replay proof files with the kernel (`rlt check`), one process per file.

        A verdict is taken only from exactly one well-formed check report for the requested file whose verdict
        agrees with the exit status (0 ACCEPT, 1 REJECT, 2 MALFORMED, 4 EXPLORATORY). Anything else that ran to
        completion is OUTPUT_ERROR, kept apart from a mathematical REJECT; the native output is always kept."""
        out = []
        for f in files:
            path = str(Path(f).resolve())
            cp = _process.run([str(self.binary), "--root", str(self.root), "check", path], cwd=str(self.root), timeout=self.timeout)
            report, stderr = cp.stdout.decode("utf-8", "replace"), cp.stderr.decode("utf-8", "replace")
            if cp.timed_out:
                verdict, detail = "TIMEOUT", f"rlt check exceeded {self.timeout}s and was killed"
            elif cp.failed_to_run:
                verdict = "PROCESS_ERROR"
                detail = cp.start_error and f"cannot start {self.binary}: {cp.start_error}" or f"rlt check killed by signal {-cp.returncode}"
            else:
                verdict, detail = _check_verdict(report, cp.returncode, path)
            out.append(CheckResult(str(f), verdict, cp.returncode, report, stderr, detail))
        return out

    def compare(self, experiment: str | os.PathLike, out: str | os.PathLike | None = None, *,
                allow_exec: bool = False, skip_rlt: bool = False) -> CompareResult:
        """RLT-RV-004 comparative verification of a registered baseline and candidate.

        Subject code runs only with allow_exec=True, and only inside the isolation sandbox (Linux user
        namespaces); without it, or without working isolation, the result is INVALID and nothing runs.
        Developer preview: run trusted local fixtures only (see docs/RLT-SDK-001.md, security boundaries)."""
        from rlt_rv.compare import execute
        from rlt_rv.compare.assess import assessment_digest
        a = execute(Path(experiment), Path(out) if out is not None else None, allow_exec=allow_exec,
                    rlt_root=str(self.root), rlt_bin=str(self.binary), skip_rlt=skip_rlt)
        o = a["overall"]
        ok = "assessment_sha256" not in a or assessment_digest(a) == a.get("assessment_sha256")
        return CompareResult(o["status"], o["exit"], a, ok, str(out) if out is not None else None)
