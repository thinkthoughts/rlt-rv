"""Declaration-level comparison of independent Lean verification engines (RLT-OXI-001 §C).

Implements the registered outcome vocabulary and comparison rules of RLT-OXI-001
(thinkthoughts/oxilean, branch rlt-oxi-001, ``rlt-oxi-001/registry/outcomes.json``,
registered in commit f0a3e76f140ce839593b000da255081e91867496 before the registered run).

Every cell holds a common outcome with identical definitions for every engine, beside the
engine's native verdict and diagnostic:

    PASS         the exact registered declaration and proof are accepted
    FAIL         the checker explicitly rejects the proof
    UNSUPPORTED  no verdict: unsupported feature or deterministic resource limit
    TIMEOUT      the execution exceeded its registered wall-clock limit
    ERROR        malformed input, export incompatibility or execution failure
    NOT_RUN      verification was not attempted

A declaration's outcome comes only from a declaration-level verdict naming it; a successful
process exit is never evidence of PASS. Records are joined via RLT's own lean4export reader;
closure outcomes use RLT's dependency closure. Row classes separate kernel disagreements from
coverage differences, export failures, execution errors and resource limitations.
"""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from .. import outcomes as _spec_mod
from . import lean_export
from .oxilean import run_backend
from ..strictjson import loads as strict_loads_json

# What an engine's outcome is evidence of. Lean's native check reads the source; only the others
# replay the serialized export, and they all read the same bytes (RLT-SDK-003).
NATIVE_SOURCE = "native_source"
EXPORT_REPLAY = "export_replay"
TRUST_BOUNDARY = ("Engines replaying the export read the same bytes: their agreement does not establish that the export is "
                  "faithful to its source. A native source check is a separate observation and replays no export.")
NANODA_PATCHED = "nanoda-patched-candidate"  # engine name of the RLT-NANODA-001 candidate, never "nanoda"


def evidence_basis(engine: str) -> str:
    return NATIVE_SOURCE if engine == "lean" else EXPORT_REPLAY

# The vocabulary, closure rule and row classes come from the RLT-RV specification
# spec/verification-outcomes.json (rlt_rv.outcomes), loaded and verified at use; the
# study-specific engine profiles of RLT-OXI-001 were registered in its registry/outcomes.json.
REGISTRY_COMMIT = "f0a3e76f140ce839593b000da255081e91867496"
REGISTRY_SHA256 = "8952b0c49e0b925738b24c37b5b22b8e337514853e79722b5f01f7971f041cb2"
_SPEC: _spec_mod.OutcomeSpec | None = None


def spec() -> _spec_mod.OutcomeSpec:
    global _SPEC
    if _SPEC is None:
        _SPEC = _spec_mod.load_spec()
    return _SPEC


def use_spec(s: _spec_mod.OutcomeSpec) -> None:
    """Run comparisons under a given (verified) specification."""
    global _SPEC
    _SPEC = s


OUTCOMES = _spec_mod.IMPLEMENTED[_spec_mod.CURRENT_VERSION]["outcomes"]
ROW_CLASSES = tuple(n for n, _ in _spec_mod.IMPLEMENTED[_spec_mod.CURRENT_VERSION]["row_classes"])
_RESOURCE_WORDS = ("resource limit", "deadline", "fuel", "overflowed its stack", "memory allocation", "out of memory")


def cell(outcome: str, native=None, diagnostic=None, subkind=None) -> dict:
    spec().check_outcome(outcome, subkind)
    c = {"outcome": outcome, "native_verdict": native, "diagnostic": diagnostic}
    if subkind:
        c["subkind"] = subkind
    return c


@dataclass
class EngineRun:
    engine: str
    status: str  # completed | refused | timeout | aborted | failed | not_run
    detail: str = ""
    records: dict = field(default_factory=dict)  # record -> cell
    resources: dict = field(default_factory=dict)
    identity: dict = field(default_factory=dict)


def _all(exp, c) -> dict:
    return {rec: dict(c) for rec, _ in exp.records}


def _res(r) -> dict:
    return {k: r.get(k) for k in ("exit_code", "wall_s", "max_rss_kib_children", "timed_out")}


def run_oxilean(exe, export, exp, *, args=(), timeout_s=900, memory_mib=4096) -> EngineRun:
    r = run_backend([exe, "--no-color", "--quiet", "--json", "-", "--json-full", *args, export],
                    wall_timeout_s=timeout_s, memory_mib=memory_mib)
    if not r["started"]:
        return EngineRun("oxilean", "failed", r["error"], _all(exp, cell("ERROR", None, r["error"], "execution_failure")))
    res = _res(r)
    err = r["stderr"].decode(errors="replace").strip()[-300:]
    if r["timed_out"]:
        return EngineRun("oxilean", "timeout", f"killed after {timeout_s} s",
                         _all(exp, cell("TIMEOUT", None, f"whole run killed after {timeout_s} s")), res)
    if r["exit_code"] == 2:
        return EngineRun("oxilean", "refused", err, _all(exp, cell("ERROR", "exit 2", err, "export_incompatibility")), res)
    try:
        doc = strict_loads_json(r["stdout"])
        decls = doc["decls"]
    except (json.JSONDecodeError, KeyError, TypeError):
        sub = "resource_limit" if any(w in err for w in _RESOURCE_WORDS) else "execution_failure"
        c = cell("UNSUPPORTED", f"exit {r['exit_code']}", err, sub) if sub == "resource_limit" else \
            cell("ERROR", f"exit {r['exit_code']}", err or "no JSON report", sub)
        return EngineRun("oxilean", "aborted" if sub == "resource_limit" else "failed", err, _all(exp, c), res)
    seen = {}
    for d in decls:
        v, det = d["verdict"], d["detail"]
        if v == "verified":
            seen[d["name"]] = cell("PASS", v, det)
        elif v == "rejected":
            seen[d["name"]] = cell("FAIL", v, det)
        else:
            sub = ("dependency" if "dependency on an unsupported declaration" in (det or "")
                   else "resource_limit" if any(w in (det or "") for w in _RESOURCE_WORDS) else "feature")
            seen[d["name"]] = cell("UNSUPPORTED", v, det, sub)
    out = {rec: seen.get(rec, cell("ERROR", None, "no declaration-level verdict in the report", "missing_evidence"))
           for rec, _ in exp.records}
    return EngineRun("oxilean", "completed", f"exit {r['exit_code']}", out, res, {"version": doc.get("tool", {}).get("version")})


def run_nanoda(exe, export, exp, *, timeout_s=900, memory_mib=4096, stack_bytes=512 * 1024 * 1024,
               name: str = "nanoda") -> EngineRun:
    cfg = {"export_file_path": str(Path(export).resolve()), "unsafe_permit_all_axioms": True,
           "unpermitted_axiom_hard_error": False, "nat_extension": True, "string_extension": True,
           "num_threads": 1, "stack_size_bytes": stack_bytes, "print_success_message": False}
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(cfg, f)
        cfg_path = f.name
    try:
        r = run_backend([exe, cfg_path], wall_timeout_s=timeout_s, memory_mib=memory_mib)
    finally:
        os.unlink(cfg_path)
    if not r["started"]:
        return EngineRun(name, "failed", r["error"], _all(exp, cell("ERROR", None, r["error"], "execution_failure")))
    res = _res(r)
    err = r["stderr"].decode(errors="replace").strip()[-300:]
    if r["exit_code"] == 2 and not r["timed_out"]:
        return EngineRun(name, "refused", err, _all(exp, cell("ERROR", "refused", err, "export_incompatibility")), res)
    lines = {}
    for line in r["stdout"].decode(errors="replace").splitlines():
        try:
            x = strict_loads_json(line)
            lines[x["name"]] = x
        except (json.JSONDecodeError, KeyError):
            continue  # a torn last line after an abort carries no verdict
    finished = not r["timed_out"] and r["exit_code"] in (0, 1)
    if finished:
        status, detail = "completed", f"exit {r['exit_code']}"
    elif r["timed_out"]:
        status, detail = "timeout", f"killed after {timeout_s} s"
    else:
        status = "aborted"
        detail = f"exit {r['exit_code']} after {len(lines)} declarations: {err}"
    resource_abort = status == "aborted" and any(w in err for w in _RESOURCE_WORDS)
    out, stopped = {}, False
    for rec, _kind in exp.records:
        d = exp.declarations.get(rec)
        members = [n for n in exp.declarations if exp.record_of(n) == rec] if d is not None and d.bundle else [rec]
        got = [lines.get(m) for m in members]
        if all(g is not None for g in got):
            bad = next((g for g in got if g["verdict"] == "rejected"), None)
            err_line = next((g for g in got if g["verdict"] == "error"), None)
            if bad:
                out[rec] = cell("FAIL", "rejected", f"{bad['name']}: {bad['detail']} [{bad.get('at')}]")
            elif err_line:
                out[rec] = cell("ERROR", "error", f"{err_line['name']}: internal panic {err_line['detail']!r} at {err_line.get('at')}",
                                "execution_failure")
            else:
                out[rec] = cell("PASS", "verified")
        elif finished:
            out[rec] = cell("ERROR", None, "no declaration-level verdict although the run finished", "missing_evidence")
        elif status == "timeout":
            out[rec] = cell("TIMEOUT", None, detail)
        elif not stopped:
            stopped = True  # the record being checked when the process stopped
            out[rec] = cell("UNSUPPORTED", f"exit {r['exit_code']}", err, "resource_limit") if resource_abort else \
                cell("ERROR", f"exit {r['exit_code']}", err, "execution_failure")
        else:
            out[rec] = cell("NOT_RUN", None, "after the process stopped", "after_abort")
    return EngineRun(name, status, detail, out, res)


def lean_native_run(exp, native: dict | None) -> EngineRun:
    """Lean's native source check, joined on the declarations its module declares."""
    if native is None:
        return EngineRun("lean", "not_run", "no registered source",
                         _all(exp, cell("NOT_RUN", None, "no registered source", "not_in_scope")))
    own = set(native.get("declarations", []))
    out = {}
    for rec, _ in exp.records:
        if rec not in own:
            out[rec] = cell("NOT_RUN", None, "imported declaration (outside the module checked)", "not_in_scope")
        elif native["exit_code"] == 0:
            out[rec] = cell("PASS", "lean exit 0", f"{native['module']}.lean checked by Lean (source)")
        else:
            out[rec] = cell("ERROR", f"lean exit {native['exit_code']}", "source check failed (no declaration-level attribution)",
                            "execution_failure")
    return EngineRun("lean", "completed", f"exit {native['exit_code']}", out,
                     {"wall_s": native.get("wall_s"), "max_rss_kib": native.get("max_rss_kib")})


_ORDER = {"TIMEOUT": 0, "UNSUPPORTED": 1, "ERROR": 2, "NOT_RUN": 3}


def closure_outcomes(exp, run: EngineRun) -> dict[str, dict]:
    """record -> {"outcome", "subkind"} per the registered closure rule. Lean's native outcome
    concerns the module's source declaration; its closure outcome is its own outcome."""
    out = {}
    for rec, _ in exp.records:
        if run.engine == "lean":
            c = run.records[rec]
            out[rec] = {"outcome": c["outcome"], **({"subkind": c["subkind"]} if c.get("subkind") else {})}
            continue
        names, missing = exp.closure({rec})
        members = sorted({exp.record_of(n) for n in names})
        cells = [run.records.get(m) or cell("ERROR", None, "no cell for this record", "missing_evidence") for m in members]
        outs = [c["outcome"] for c in cells]
        if missing or "FAIL" in outs:
            out[rec] = {"outcome": "FAIL", **({"subkind": "undeclared_constant"} if missing and "FAIL" not in outs else {})}
        elif all(o == "PASS" for o in outs):
            out[rec] = {"outcome": "PASS"}
        else:
            worst = min((c for c in cells if c["outcome"] != "PASS"), key=lambda c: _ORDER[c["outcome"]])
            out[rec] = {"outcome": worst["outcome"], **({"subkind": worst["subkind"]} if worst.get("subkind") else {})}
    return out


def classify(cells: dict, closures: dict) -> str:
    """Row classes of the specification, first match wins. Unknown outcomes are refused."""
    sp = spec()
    for e in cells:
        sp.check_outcome(cells[e]["outcome"], cells[e].get("subkind"))
        sp.check_outcome(closures[e]["outcome"], closures[e].get("subkind"))
    name = _classify(cells, closures)
    sp.check_row_class(name)
    return name


def _classify(cells: dict, closures: dict) -> str:
    ran = [e for e in cells if cells[e]["outcome"] != "NOT_RUN" and closures[e]["outcome"] != "NOT_RUN"]
    cl = {e: closures[e]["outcome"] for e in ran}
    if "PASS" in cl.values() and "FAIL" in cl.values():
        return "kernel_disagreement"
    if len(ran) >= 2:
        loc = {cells[e]["outcome"] for e in ran}
        if set(cl.values()) == {"PASS"}:
            return "agree_pass" if loc == {"PASS"} else "dependency_propagation"
        if set(cl.values()) == {"FAIL"}:
            return "agree_fail" if len(loc) == 1 else "dependency_propagation"
    subs = [(cells[e]["outcome"], cells[e].get("subkind")) for e in cells] + \
           [(closures[e]["outcome"], closures[e].get("subkind")) for e in closures]
    if any(o == "ERROR" and s in ("export_incompatibility", "malformed_input") for o, s in subs):
        return "export_failure"
    if any(o == "ERROR" and s in ("execution_failure", "missing_evidence") for o, s in subs):
        return "execution_error"
    if any(o == "TIMEOUT" or (o == "UNSUPPORTED" and s == "resource_limit") for o, s in subs):
        return "resource_limitation"
    if any(o == "UNSUPPORTED" for o, _ in subs) and any(cl.get(e) in ("PASS", "FAIL") for e in ran):
        return "coverage_difference"
    return "not_run"


def compare_engines(export: str, engines: dict[str, str], *, oxilean_args=(), timeout_s=900, memory_mib=4096,
                    lean_native: dict | None = None, include_lean: bool = False) -> dict:
    exp = lean_export.read(export)
    runs = []
    if engines.get("oxilean"):
        runs.append(run_oxilean(engines["oxilean"], export, exp, args=oxilean_args, timeout_s=timeout_s, memory_mib=memory_mib))
    if engines.get("nanoda") and engines.get(NANODA_PATCHED):
        raise ValueError("compare the pinned Nanoda or the patched candidate, not both: they are not independent engines")
    for name in ("nanoda", NANODA_PATCHED):
        if engines.get(name):
            runs.append(run_nanoda(engines[name], export, exp, timeout_s=timeout_s, memory_mib=memory_mib, name=name))
    if include_lean or lean_native is not None:
        runs.append(lean_native_run(exp, lean_native))
    closures = {r.engine: closure_outcomes(exp, r) for r in runs}
    rows = []
    for rec, kind in exp.records:
        cells = {r.engine: r.records[rec] for r in runs}
        cls = {r.engine: closures[r.engine][rec] for r in runs}
        # `class` is the registered row class over every engine, a native source check included;
        # `export_replay_class` is the same rule over the engines that read the export.
        replay = [r.engine for r in runs if evidence_basis(r.engine) == EXPORT_REPLAY]
        rows.append({"record": rec, "kind": kind, "class": classify(cells, cls),
                     "export_replay_class": classify({e: cells[e] for e in replay}, {e: cls[e] for e in replay}),
                     "cells": cells, "closure": cls})
    counts: dict[str, int] = {}
    replay_counts: dict[str, int] = {}
    for row in rows:
        counts[row["class"]] = counts.get(row["class"], 0) + 1
        replay_counts[row["export_replay_class"]] = replay_counts.get(row["export_replay_class"], 0) + 1
    basis = lambda b: [r.engine for r in runs if evidence_basis(r.engine) == b and r.status != "not_run"]
    return {"outcome_spec": spec().identity(),
            "study_registry": {"commit": REGISTRY_COMMIT, "sha256": REGISTRY_SHA256},
            "export": {"path": export, "sha256": exp.sha256, "records": len(exp.records),
                       "lean_version": exp.lean_version, "format": exp.format_version},
            "evidence_scope": {"shared_export_sha256": exp.sha256, "export_replay": basis(EXPORT_REPLAY),
                               "native_source": basis(NATIVE_SOURCE), "trust_boundary": TRUST_BOUNDARY},
            "engines": [{"engine": r.engine, "evidence_basis": evidence_basis(r.engine), "status": r.status, "detail": r.detail, "resources": r.resources,
                         "identity": r.identity} for r in runs],
            "classes": dict(sorted(counts.items())), "export_replay_classes": dict(sorted(replay_counts.items())),
            "rows": rows}


def declaration_outcomes(comparison: dict, engine: str, *, source_sha256: str | None = None) -> dict:
    """One engine's outcomes as an ``rlt-rv/declaration-outcomes/1`` document, with the basis that engine has.

    Lean's native outcomes need the digest of the source it checked; they cannot be issued as export replay."""
    from rlt_rv.correspondence.result import OUTCOMES_FORMAT
    if engine not in {e["engine"] for e in comparison["engines"]}:
        raise ValueError(f"engine {engine!r} is not part of this comparison")
    basis = evidence_basis(engine)
    if (basis == NATIVE_SOURCE) != (source_sha256 is not None):
        raise ValueError("source_sha256 is required for a native source check and only for it")
    bound = {"source_sha256": source_sha256} if basis == NATIVE_SOURCE else {"export_sha256": comparison["export"]["sha256"]}
    out = {}
    for row in comparison["rows"]:
        c = row["cells"][engine]
        out[row["record"]] = {"outcome": c["outcome"], **({"subkind": c["subkind"]} if c.get("subkind") else {})}
    return {"format": OUTCOMES_FORMAT, "basis": basis, "engine": engine, **bound,
            "outcome_spec": comparison["outcome_spec"], "outcomes": out}
