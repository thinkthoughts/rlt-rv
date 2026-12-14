"""Optional independent Lean verification backends (RLT-OXI-001 candidate).

The SDK's own mathematics comes from the pinned RLT executable; nothing here touches it.
This module adds an *optional* way to check Lean proofs that arrive as lean4export NDJSON
files, using OxiLean's ``oxilean-verify`` held to account by RLT-RV
(:mod:`rlt_rv.backends.oxilean`), and to compare independent engines declaration by
declaration (:mod:`rlt_rv.backends.engines`). It runs locally, offline, with no AI model.

Nothing is imported or required unless you call it. Without OxiLean installed,
:func:`oxilean_status` reports why, and every other SDK function works as before.

    from rlt_sdk.lean_backends import OxiLean
    ox = OxiLean()                                   # locate + identify (raises if absent)
    r = ox.verify("solution.ndjson", ["simple_add"], challenge="challenge.ndjson")
    r.assessment        # VERIFIED_PASS | PROOF_REJECTED | NOT_ESTABLISHED | UNRESOLVED | INVALID
    r.passed            # True only for VERIFIED_PASS
    r.requirements      # each SATISFIED / FAILED / UNRESOLVED, with details

Locating the backend: ``executable=`` argument, else ``RLT_SDK_OXILEAN_VERIFY``, else
``oxilean-verify`` on PATH. Its build provenance (written by ``rlt-oxi-001/baseline.sh``):
``provenance=``, else ``RLT_SDK_OXILEAN_PROVENANCE``, else ``build-provenance.json`` beside
the executable. The provenance must record the pinned source commit, lockfile digest and
toolchain (see :mod:`rlt_sdk._pins`), and the executable's own SHA-256.
"""

from __future__ import annotations

import json
import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Mapping

from . import _pins
from .discovery import MissingDependency, SDKError


@dataclass(frozen=True)
class BackendStatus:
    available: bool
    executable: str | None
    provenance: str | None
    detail: str

    def to_dict(self) -> dict:
        return {"available": self.available, "executable": self.executable, "provenance": self.provenance,
                "detail": self.detail}


@dataclass
class LeanBackendResult:
    """A typed view of one rlt-rv/lean-backend-report/1 document."""
    report: dict = field(repr=False)

    @property
    def assessment(self) -> str:
        return self.report["assessment"]

    @property
    def passed(self) -> bool:
        return self.report["assessment"] == "VERIFIED_PASS"

    @property
    def requirements(self) -> dict:
        out = dict(self.report["requirements"])
        for t, reqs in self.report["targets"].items():
            for k, v in reqs.items():
                out[f"{t}:{k}"] = v
        return out

    @property
    def failed(self) -> list[str]:
        return sorted(k for k, v in self.requirements.items() if v["status"] == "FAILED")

    @property
    def unresolved(self) -> list[str]:
        return sorted(k for k, v in self.requirements.items() if v["status"] == "UNRESOLVED")

    @property
    def report_sha256(self) -> str:
        return self.report["report_sha256"]

    def to_dict(self) -> dict:
        return self.report

    def summary(self) -> str:
        lines = [f"OxiLean backend: {self.assessment}"]
        if self.assessment == "PROOF_REJECTED":
            lines.append("  (a rejection of the proof as written; the statement's truth is not decided by it)")
        for k, v in self.requirements.items():
            mark = {"SATISFIED": "✓", "FAILED": "✗", "UNRESOLVED": "?"}[v["status"]]
            lines.append(f"  {mark} {k}: {v['detail']}")
        for d in self.report.get("disagreements", []):
            lines.append(f"  ! disagreement ({d['kind']}): RLT {d.get('rlt')} / backend {d.get('backend')}")
        lines.append(f"  report sha256 {self.report_sha256}")
        return "\n".join(lines)


def _locate(executable=None, provenance=None) -> tuple[str | None, str | None, str]:
    exe = executable or os.environ.get("RLT_SDK_OXILEAN_VERIFY") or shutil.which("oxilean-verify")
    if not exe:
        return None, None, ("oxilean-verify not found (optional). Build it from thinkthoughts/oxilean branch "
                            "rlt-oxi-001 with rlt-oxi-001/baseline.sh and set RLT_SDK_OXILEAN_VERIFY")
    explicit = executable is not None
    exe = str(Path(exe).resolve())
    beside = Path(exe).parent / "build-provenance.json"
    # An explicitly given executable pairs with the provenance beside it before the environment's,
    # which describes the environment's executable.
    prov = provenance or (str(beside) if explicit and beside.is_file() else None) \
        or os.environ.get("RLT_SDK_OXILEAN_PROVENANCE") or (str(beside) if beside.is_file() else None)
    return exe, (str(Path(prov).resolve()) if prov else None), ""


def oxilean_status(executable=None, provenance=None) -> BackendStatus:
    """Is the optional OxiLean backend installed and identified? Never raises."""
    exe, prov, why = _locate(executable, provenance)
    if exe is None:
        return BackendStatus(False, None, None, why)
    if not (Path(exe).is_file() and os.access(exe, os.X_OK)):
        return BackendStatus(False, exe, prov, f"{exe} is not an executable file")
    if prov is None:
        return BackendStatus(False, exe, None, "no build provenance (set RLT_SDK_OXILEAN_PROVENANCE)")
    try:
        p = json.loads(Path(prov).read_text())
    except (OSError, json.JSONDecodeError) as exc:
        return BackendStatus(False, exe, prov, f"build provenance unreadable: {exc}")
    want = {"source_commit": _pins.OXILEAN_SOURCE_COMMIT, "cargo_lock_sha256": _pins.OXILEAN_CARGO_LOCK_SHA256,
            "rust_toolchain": _pins.OXILEAN_RUST_TOOLCHAIN, "version": _pins.OXILEAN_VERSION,
            "lean4export_commit": _pins.OXILEAN_LEAN4EXPORT_COMMIT}
    diff = sorted(k for k, v in want.items() if p.get(k) != v)
    if diff:
        return BackendStatus(False, exe, prov, f"build provenance differs from the SDK pins on {diff}")
    from rlt_rv.backends.oxilean import sha256_file
    if sha256_file(exe) != p.get("executable_sha256"):
        return BackendStatus(False, exe, prov, "executable digest differs from its build provenance")
    return BackendStatus(True, exe, prov, f"oxilean-verify {_pins.OXILEAN_VERSION} from {_pins.OXILEAN_SOURCE_COMMIT[:12]} "
                                          f"(sha256 {p['executable_sha256'][:16]}…)")


class OxiLean:
    """An identified oxilean-verify installation, used through the RLT-RV adapter."""

    def __init__(self, executable=None, provenance=None, *, limits: Mapping | None = None) -> None:
        st = oxilean_status(executable, provenance)
        if not st.available:
            raise MissingDependency(f"OxiLean backend unavailable: {st.detail}")
        self.status = st
        self.executable, self.provenance = st.executable, st.provenance
        self._prov = json.loads(Path(self.provenance).read_text())
        self.limits = dict(limits or {})

    def backend_block(self) -> dict:
        p = self._prov
        return {"executable": self.executable, "sha256": p["executable_sha256"], "version": p["version"],
                "lean4export_commit": p["lean4export_commit"], "provenance": self.provenance,
                "source": {"repository": p["source_repository"], "commit": p["source_commit"],
                           "cargo_lock_sha256": p["cargo_lock_sha256"], "rust_toolchain": p["rust_toolchain"],
                           "cargo_lock_origin": p.get("cargo_lock_origin", "rlt-generated")}}

    def request(self, export, targets: Iterable[str], *, challenge=None, statement_digests: Mapping[str, str] | None = None,
                permitted_axioms: Iterable[str] = _pins.LEAN_STANDARD_AXIOMS, kinds: Iterable[str] | None = None,
                limits: Mapping | None = None) -> dict:
        from rlt_rv.backends.oxilean import sha256_file
        export = str(Path(export).resolve())
        tl = []
        for t in targets:
            x = {"name": t}
            if statement_digests and t in statement_digests:
                x["statement_closure_sha256"] = statement_digests[t]
            tl.append(x)
        req = {"format": _pins.LEAN_BACKEND_REQUEST_FORMAT, "backend": self.backend_block(),
               "export": {"path": export, "sha256": sha256_file(export)}, "targets": tl,
               "permitted_axioms": list(permitted_axioms)}
        if challenge is not None:
            c = str(Path(challenge).resolve())
            req["challenge"] = {"path": c, "sha256": sha256_file(c)}
        if kinds is not None:
            req["kinds"] = list(kinds)
        lim = {**self.limits, **(limits or {})}
        if lim:
            req["limits"] = lim
        return req

    def verify(self, export, targets: Iterable[str], **kw) -> LeanBackendResult:
        """Verify `targets` of a lean4export file. Pass `challenge=` (an export stating the targets
        with sorry) or `statement_digests=` to establish what the targets state; without either,
        statement correspondence stays UNRESOLVED and the result is never VERIFIED_PASS."""
        from rlt_rv.backends.oxilean import verify as _verify
        return LeanBackendResult(_verify(self.request(export, targets, **kw)))

    def run(self, request: Mapping, base_dir=None) -> LeanBackendResult:
        """Run a complete rlt-rv/lean-backend-request/1 document (paths relative to base_dir)."""
        from rlt_rv.backends.oxilean import verify as _verify
        return LeanBackendResult(_verify(dict(request), base_dir=base_dir))


def statement_digest(export, target: str) -> str:
    """RLT's statement-closure digest of `target` in a lean4export file: the statement and
    every definition it rests on. Register it to pin what a later proof must state."""
    from rlt_rv.backends.lean_export import read
    return read(export).statement_closure_sha256(target)[0]


def nanoda_status(executable=None) -> BackendStatus:
    exe = executable or os.environ.get("RLT_SDK_NANODA_PERDECL") or shutil.which("rlt-oxi-nanoda-perdecl")
    if not exe:
        return BackendStatus(False, None, None, "rlt-oxi-nanoda-perdecl not found (optional comparison engine; "
                                                "build rlt-oxi-001/harness/nanoda-perdecl, set RLT_SDK_NANODA_PERDECL)")
    return BackendStatus(Path(exe).is_file() and os.access(exe, os.X_OK), str(Path(exe).resolve()), None,
                         "nanoda_lib per-declaration harness (research comparison engine)")


def compare_engines(export, *, oxilean=None, nanoda=None, oxilean_args: Iterable[str] = (), timeout_s: int = 600) -> dict:
    """Declaration-level reconciliation of the available independent engines on one export."""
    from rlt_rv.backends.engines import compare_engines as _cmp
    engines = {}
    o = oxilean_status(oxilean)
    if o.available:
        engines["oxilean"] = o.executable
    n = nanoda_status(nanoda)
    if n.available:
        engines["nanoda"] = n.executable
    if not engines:
        raise MissingDependency("no Lean verification engine available: " + o.detail + "; " + n.detail)
    return _cmp(str(export), engines, oxilean_args=tuple(oxilean_args), timeout_s=timeout_s, include_lean=True)


__all__ = ["OxiLean", "LeanBackendResult", "BackendStatus", "oxilean_status", "nanoda_status", "compare_engines",
           "statement_digest", "SDKError"]
