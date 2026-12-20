"""The capture seam and the per-execution worker (registration 002 §1–§2).

The seam is the module attribute ``rlt_rv.backends.engines.run_backend``. Inside one worker process it is
wrapped by a recorder that calls the accepted ``oxilean.run_backend`` unchanged and keeps what the process
did; the adapter (``engines.run_oxilean`` / ``engines.run_nanoda``) receives the very same result and maps
it exactly as accepted. One worker process runs exactly one engine on one export, in a fresh working
directory, so resource usage is that execution's own.
"""

from __future__ import annotations

import os
import resource
import shutil
import traceback
from contextlib import contextmanager
from pathlib import Path

from . import registration as R
from .util import sha256_bytes, sha256_file, write_json, dumps

_PROC_KEYS = ("started", "error", "exit_code", "timed_out", "wall_s", "max_rss_kib_children")


@contextmanager
def seam(engine: str, calls: list):
    from rlt_rv.backends import engines
    accepted = engines.run_backend

    def recorder(argv, *, wall_timeout_s, memory_mib):
        cfg = None
        if engine != R.OXILEAN and len(argv) > 1 and os.path.isfile(argv[1]):
            cfg = Path(argv[1]).read_bytes()  # the configuration the accepted run_nanoda wrote
        r = accepted(argv, wall_timeout_s=wall_timeout_s, memory_mib=memory_mib)
        calls.append({"argv": [str(a) for a in argv], "wall_timeout_s": wall_timeout_s, "memory_mib": memory_mib,
                      "config": cfg, "result": r})
        return r

    engines.run_backend = recorder
    try:
        yield
    finally:
        engines.run_backend = accepted


def nanoda_members(stdout: bytes, exp) -> list[dict]:
    """Every raw Nanoda emission, line by line, joined to the roster record when the name is declared."""
    from rlt_rv.strictjson import loads
    out = []
    for i, text in enumerate(stdout.decode(errors="replace").splitlines(), 1):
        try:
            x = loads(text)
        except ValueError:
            out.append({"line": i, "parsed": False, "text_sha256": sha256_bytes(text.encode())})
            continue
        if not isinstance(x, dict):
            out.append({"line": i, "parsed": True, "object": False})
            continue
        name = x.get("name")
        rec = exp.record_of(name) if isinstance(name, str) and name in exp.declarations else None
        out.append({"line": i, "parsed": True, "name": name, "kind": x.get("kind"), "verdict": x.get("verdict"),
                    "detail": x.get("detail"), "at": x.get("at"), "record": rec, "declared": rec is not None})
    return out


def run_worker(job: dict) -> int:
    """Run one registered execution and write its observation. Exit 0 when the observation is written."""
    from rlt_rv.backends import engines, lean_export
    from .identity import installed_files
    out = Path(job["out_dir"])
    out.mkdir(parents=True, exist_ok=False)
    work = out / "work"
    work.mkdir()
    engine, export = job["engine"], job["export_path"]
    obs = {"format": R.OBSERVATION_FORMAT, "id": out.name, "engine": engine, "evidence_basis": engines.EXPORT_REPLAY,
           "synthetic": bool(job.get("synthetic")), "export": {"path": job["export_rel"], "registered_sha256": job["export_sha256"]},
           "executable": {"path": job["executable"], "sha256": None},
           "parameters": {"timeout_s": job["timeout_s"], "memory_mib": job["memory_mib"],
                          **({"stack_bytes": job["stack_bytes"]} if engine != R.OXILEAN else {"extra_args": list(R.OXILEAN_EXTRA_ARGS)})},
           "adapter": installed_files()[0], "harness_exception": None}
    os.chdir(work)
    obs["executable"]["sha256"] = sha256_file(job["executable"])
    obs["export"]["sha256_before"] = sha256_file(export)
    calls: list = []
    run = None
    try:
        exp = lean_export.read(export)
        with seam(engine, calls):
            if engine == R.OXILEAN:
                run = engines.run_oxilean(job["executable"], export, exp, args=R.OXILEAN_EXTRA_ARGS,
                                          timeout_s=job["timeout_s"], memory_mib=job["memory_mib"])
            else:
                run = engines.run_nanoda(job["executable"], export, exp, timeout_s=job["timeout_s"],
                                         memory_mib=job["memory_mib"], stack_bytes=job["stack_bytes"], name=engine)
    except Exception:  # kept as evidence: a harness or adapter exception yields no cells
        obs["harness_exception"] = traceback.format_exc()
    obs["export"]["sha256_after"] = sha256_file(export)
    ru = resource.getrusage(resource.RUSAGE_CHILDREN)
    obs["rusage_children"] = {"max_rss_kib": ru.ru_maxrss, "utime_s": round(ru.ru_utime, 3), "stime_s": round(ru.ru_stime, 3)}
    obs["calls"] = len(calls)
    if calls:
        c = calls[0]
        r = c["result"]
        stdout, stderr = r.get("stdout") or b"", r.get("stderr") or b""
        (out / "stdout.bin").write_bytes(stdout)
        (out / "stderr.bin").write_bytes(stderr)
        proc = {k: r.get(k) for k in _PROC_KEYS if k in r}
        proc.update({"argv": c["argv"], "wall_timeout_s": c["wall_timeout_s"], "memory_mib": c["memory_mib"],
                     "stdout_sha256": sha256_bytes(stdout), "stdout_bytes": len(stdout),
                     "stderr_sha256": sha256_bytes(stderr), "stderr_bytes": len(stderr)})
        if r.get("started") and isinstance(r.get("exit_code"), int) and r["exit_code"] < 0:
            proc["signal"] = -r["exit_code"]
        if c["config"] is not None:
            (out / "config.json").write_bytes(c["config"])
            proc["config_sha256"] = sha256_bytes(c["config"])
        obs["process"] = proc
        if engine != R.OXILEAN and run is not None:
            obs["raw_members"] = nanoda_members(stdout, exp)
    else:
        obs["process"] = None
    if run is not None:
        obs["run"] = {"status": run.status, "detail": run.detail, "resources": run.resources, "identity": run.identity}
        obs["cells"] = {rec: run.records[rec] for rec, _ in exp.records}
    else:
        obs["run"], obs["cells"] = None, None
    left = sorted(p.relative_to(work).as_posix() for p in work.rglob("*") if p.is_file())
    obs["work_dir_files"] = [{"path": p, "sha256": sha256_file(work / p)} for p in left]
    os.chdir(out)
    if not left:
        shutil.rmtree(work)
    write_json(out / "observation.json", obs)
    return 0


def unavailable_observation(out_dir: Path, engine: str, entry, reason: str) -> dict:
    """An engine that is not configured: its cells are NOT_RUN/engine_unavailable (registered subkind)."""
    from rlt_rv.backends import engines
    out_dir.mkdir(parents=True, exist_ok=False)
    c = engines.cell("NOT_RUN", None, f"engine not configured: {reason}", "engine_unavailable")
    obs = {"format": R.OBSERVATION_FORMAT, "id": out_dir.name, "engine": engine, "evidence_basis": engines.EXPORT_REPLAY,
           "synthetic": False, "export": {"path": entry.path, "registered_sha256": entry.sha256},
           "executable": None, "unavailable": reason, "calls": 0, "process": None, "harness_exception": None,
           "run": {"status": "not_run", "detail": reason, "resources": {}, "identity": {}},
           "cells": {r["record"]: dict(c) for r in entry.records}}
    write_json(out_dir / "observation.json", obs)
    return obs


__all__ = ["seam", "run_worker", "unavailable_observation", "nanoda_members", "dumps"]
