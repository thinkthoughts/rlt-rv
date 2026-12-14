"""Declaration-level comparison of independent Lean verification engines (RLT-OXI-001 §C).

Engines are run on the *same* export file and their verdicts are joined per declaration
record (the unit OxiLean reports: one record per definition/theorem/axiom, one per inductive
bundle), using RLT's own reader to map each engine's names onto records.

For every engine and record RLT derives two verdicts:

    local    what the engine said about the record itself
    closure  "verified" only if the record AND every record in its dependency closure
             (computed by RLT) were verified locally; "rejected" if any was rejected;
             otherwise unresolved

Engines differ in how they treat dependents of a bad declaration: OxiLean refuses them
itself ("depends on rejected declaration"), Nanoda checks each declaration against the
environment of all exported declarations. Comparing closure verdicts makes the two
commensurable; a difference only in local verdicts is classed as dependency propagation.

Row classes (the reconciliation vocabulary):

    agree_verified, agree_rejected       closure verdicts agree
    dependency_propagation               local verdicts differ, closure verdicts agree
    missing_feature                      an engine reports a named unsupported feature
    resource_limit                       an engine ran out of fuel, time or memory
    export_compatibility                 an engine refused the file (or a record) as input
    execution_error                      an engine crashed or produced no usable output
    possible_kernel_disagreement         closure verdicts: verified on one side, rejected on the other
    single_engine                        only one engine produced a verdict
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import lean_export
from .oxilean import decl_outcome, run_backend

V, R, U = "verified", "rejected", "unresolved"


@dataclass
class EngineRun:
    engine: str
    status: str  # ok | refused | error | timeout
    detail: str = ""
    records: dict = field(default_factory=dict)  # record -> {"verdict": v|r|unsupported, "detail", "class"}
    resources: dict = field(default_factory=dict)
    identity: dict = field(default_factory=dict)


def run_oxilean(exe: str, export: str, exp: lean_export.Export, *, args=(), timeout_s=600, memory_mib=4096) -> EngineRun:
    argv = [exe, "--no-color", "--quiet", "--json", "-", "--json-full", *args, export]
    r = run_backend(argv, wall_timeout_s=timeout_s, memory_mib=memory_mib)
    res = {k: r.get(k) for k in ("exit_code", "wall_s", "max_rss_kib_children", "timed_out")}
    if not r["started"]:
        return EngineRun("oxilean", "error", r["error"], resources=res)
    if r["timed_out"]:
        return EngineRun("oxilean", "timeout", f"killed after {timeout_s} s", resources=res)
    if r["exit_code"] == 2:
        return EngineRun("oxilean", "refused", r["stderr"].decode(errors="replace").strip()[-300:], resources=res)
    try:
        doc = json.loads(r["stdout"])
    except json.JSONDecodeError:
        return EngineRun("oxilean", "error", f"exit {r['exit_code']}, no JSON report", resources=res)
    out = {}
    for d in doc["decls"]:
        o = decl_outcome(d["verdict"], d["detail"])
        out[d["name"]] = {"verdict": d["verdict"], "detail": d["detail"], "outcome": o}
    return EngineRun("oxilean", "ok", f"exit {r['exit_code']}", out, res, {"version": doc["tool"]["version"]})


def run_nanoda(exe: str, export: str, exp: lean_export.Export, *, timeout_s=600, memory_mib=4096,
               stack_bytes=512 * 1024 * 1024) -> EngineRun:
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
    res = {k: r.get(k) for k in ("exit_code", "wall_s", "max_rss_kib_children", "timed_out")}
    if not r["started"]:
        return EngineRun("nanoda", "error", r["error"], resources=res)
    if r["timed_out"]:
        return EngineRun("nanoda", "timeout", f"killed after {timeout_s} s", resources=res)
    if r["exit_code"] == 2:
        return EngineRun("nanoda", "refused", r["stderr"].decode(errors="replace").strip()[-300:], resources=res)
    per_decl = {}
    for line in r["stdout"].decode(errors="replace").splitlines():
        try:
            x = json.loads(line)
            per_decl[x["name"]] = x
        except (json.JSONDecodeError, KeyError):
            return EngineRun("nanoda", "error", f"unparseable output line {line[:80]!r}", resources=res)
    if r["exit_code"] not in (0, 1):
        tail = r["stderr"].decode(errors="replace").strip()[-300:]
        limit = any(x in tail for x in ("overflowed its stack", "memory allocation", "out of memory"))
        return EngineRun("nanoda", "resource_limit" if limit else "error",
                         f"exit {r['exit_code']} after {len(per_decl)} declarations: {tail}", resources=res)
    out = {}
    for rec, _kind in exp.records:
        members = [n for n in exp.declarations if exp.record_of(n) == rec] if rec in exp.declarations and exp.declarations[rec].bundle else [rec]
        seen = [per_decl.get(m) for m in members]
        if any(s is None for s in seen):
            out[rec] = {"verdict": "absent", "detail": "no verdict for " + ", ".join(m for m, s in zip(members, seen) if s is None),
                        "outcome": "ABSENT"}
        elif any(s["verdict"] == "rejected" for s in seen):
            bad = next(s for s in seen if s["verdict"] == "rejected")
            out[rec] = {"verdict": R, "detail": f"{bad['name']}: {bad['detail']} [{bad.get('at')}]", "outcome": "REJECTED"}
        elif any(s["verdict"] == "error" for s in seen):
            bad = next(s for s in seen if s["verdict"] == "error")
            out[rec] = {"verdict": "error", "detail": f"{bad['name']}: internal panic {bad['detail']!r} at {bad.get('at')}",
                        "outcome": "EXECUTION_ERROR"}
        else:
            out[rec] = {"verdict": V, "detail": None, "outcome": "VERIFIED"}
    return EngineRun("nanoda", "ok", f"exit {r['exit_code']}", out, res)


def closure_verdicts(exp: lean_export.Export, run: EngineRun) -> dict[str, str]:
    """record -> closure verdict (verified / rejected / unresolved) for one engine run."""
    rec_closure: dict[str, set] = {}
    for rec, _ in exp.records:
        names, missing = exp.closure({rec})
        rec_closure[rec] = {exp.record_of(n) for n in names} | ({"<missing>"} if missing else set())
    out = {}
    for rec, members in rec_closure.items():
        loc = [run.records.get(m, {}).get("verdict") for m in members]
        if "<missing>" in members or R in loc:
            out[rec] = R
        elif all(x == V for x in loc):
            out[rec] = V
        else:
            out[rec] = U
    return out


def classify(rec: str, runs: list[EngineRun], closures: dict[str, dict]) -> tuple[str, dict]:
    cells = {}
    for run in runs:
        if run.status != "ok":
            cells[run.engine] = {"local": run.status, "closure": run.status}
        else:
            loc = run.records.get(rec, {})
            cells[run.engine] = {"local": loc.get("verdict", "absent"), "closure": closures[run.engine].get(rec),
                                 **({"detail": loc["detail"]} if loc.get("detail") else {}),
                                 **({"outcome": loc["outcome"]} if "outcome" in loc else {})}
    ok = [e for e in cells if cells[e]["local"] in (V, R, "unsupported")]
    if any(cells[e]["local"] == "refused" for e in cells):
        return "export_compatibility", cells
    if any(cells[e].get("outcome") == "EXECUTION_ERROR" for e in cells):
        return "execution_error", cells
    if any(cells[e]["local"] in ("error", "timeout", "resource_limit") for e in cells):
        return ("resource_limit" if any(cells[e]["local"] in ("timeout", "resource_limit") for e in cells)
                else "execution_error"), cells
    if len(ok) < 2:
        return "single_engine", cells
    outs = [cells[e].get("outcome", "") for e in ok]
    if any(o == "RESOURCE_LIMIT" for o in outs):
        return "resource_limit", cells
    if any(o == "UNSUPPORTED_FEATURE" for o in outs):
        return "missing_feature", cells
    closures_ = {cells[e]["closure"] for e in ok}
    if closures_ == {V}:
        return ("agree_verified" if {cells[e]["local"] for e in ok} == {V} else "dependency_propagation"), cells
    if closures_ == {R}:
        return ("agree_rejected" if len({cells[e]["local"] for e in ok}) == 1 else "dependency_propagation"), cells
    if V in closures_ and R in closures_:
        return "possible_kernel_disagreement", cells
    if {cells[e]["local"] for e in ok} == {V}:
        return "dependency_propagation", cells  # locally verified everywhere; a dependency is unresolved somewhere
    return ("resource_limit" if any(o == "UNSUPPORTED_DEPENDENCY" for o in outs) else "missing_feature"), cells


def compare_engines(export: str, engines: dict[str, str], *, oxilean_args=(), timeout_s=600, memory_mib=4096) -> dict:
    """Run every available engine on one export; return the declaration-level reconciliation."""
    exp = lean_export.read(export)
    runs = []
    if engines.get("oxilean"):
        runs.append(run_oxilean(engines["oxilean"], export, exp, args=oxilean_args, timeout_s=timeout_s, memory_mib=memory_mib))
    if engines.get("nanoda"):
        runs.append(run_nanoda(engines["nanoda"], export, exp, timeout_s=timeout_s, memory_mib=memory_mib))
    closures = {r.engine: closure_verdicts(exp, r) if r.status == "ok" else {} for r in runs}
    rows = []
    for rec, kind in exp.records:
        cls, cells = classify(rec, runs, closures)
        rows.append({"record": rec, "kind": kind, "class": cls, "engines": cells})
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["class"]] = counts.get(row["class"], 0) + 1
    return {"export": {"path": export, "sha256": exp.sha256, "records": len(exp.records),
                       "lean_version": exp.lean_version, "format": exp.format_version},
            "engines": [{"engine": r.engine, "status": r.status, "detail": r.detail, "resources": r.resources,
                         "identity": r.identity} for r in runs],
            "classes": dict(sorted(counts.items())), "rows": rows}
