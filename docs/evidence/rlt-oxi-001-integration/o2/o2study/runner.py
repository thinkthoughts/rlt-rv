"""The registered O2 same-export comparison runner (registration 001 §2, registration 002 §2)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from . import registration as R
from .corpus import CorpusError, load
from .identity import installed_files, preflight
from .study import build_matrix, matrix_tsv, registered_cases, summarize
from .util import read_json, seal, sha256_file, write_json

O2_PY = Path(__file__).resolve().parents[1] / "o2.py"
SYNTH_ENV = "RLT_O2_SYNTH_PLAN"


class UsageError(ValueError):
    pass


def _env_without_synthetic(env: dict) -> dict:
    return {k: v for k, v in env.items() if k != SYNTH_ENV}


def run(out, *, root, env=None, synthetic_dir=None, timeout_s=None, roster_sha256=R.ROSTER_SHA256) -> dict:
    """Execute the registered comparison into `out` (new or empty). Returns the run document."""
    env = dict(os.environ if env is None else env)
    live = synthetic_dir is None
    if live and (timeout_s is not None or env.get(SYNTH_ENV)):
        raise UsageError("live mode takes the registered limits only: no timeout override and no synthetic plan")
    if live and roster_sha256 != R.ROSTER_SHA256:
        raise UsageError("live mode validates the registered roster digest only")
    out = Path(out)
    if out.exists() and any(out.iterdir()):
        raise UsageError(f"{out} must be empty")
    out.mkdir(parents=True, exist_ok=True)
    root = Path(root).resolve()
    limits = dict(R.LIMITS)
    if timeout_s is not None:
        limits["timeout_s"] = int(timeout_s)
    synthetic = None
    if not live:
        sd = Path(synthetic_dir).resolve()
        synthetic = read_json(sd / "identities.json")
        env[SYNTH_ENV] = str(sd / "plan.json")
    else:
        env = _env_without_synthetic(env)
    from rlt_rv.backends import engines
    doc = {"format": R.RUN_FORMAT, "mode": "live" if live else "synthetic", "synthetic": not live,
           "registration": {"commit": R.REGISTRATION_COMMIT, "controls_commit": R.CONTROLS_COMMIT,
                            "accepted_source": R.ACCEPTED_SOURCE},
           "roster": {"path": R.ROSTER_PATH, "sha256": roster_sha256}, "outcome_spec": engines.spec().identity(),
           "limits": limits, "root": str(root), "python": sys.version.split()[0], "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    pre = {"corpus": None, "adapter": None, "backends": None, "problems": []}
    files, ap = installed_files()
    pre["adapter"] = files
    pre["problems"] += [f"adapter: {p}" for p in ap]
    entries = []
    try:
        _doc, entries = load(root, expect_sha256=roster_sha256)
        pre["corpus"] = {"status": "VALID", "exports": [{"index": e.index, "path": e.path, "sha256": e.sha256, "group": e.group,
                                                         "records": len(e.records)} for e in entries]}
        shutil.copyfile(root / R.ROSTER_PATH, out / "corpus.json")
    except CorpusError as exc:
        pre["corpus"] = {"status": "REFUSED", "problems": exc.problems}
        pre["problems"] += [f"corpus: {p}" for p in exc.problems]
    backends, bp = preflight(env, synthetic=synthetic)
    pre["backends"] = backends
    pre["problems"] += bp
    write_json(out / "preflight.json", pre)
    doc["preflight"] = {"status": "PASSED" if not pre["problems"] else "REFUSED", "problems": pre["problems"]}
    if pre["problems"]:
        doc["status"] = "INVALID"
        doc["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        write_json(out / "run.json", doc)
        doc["manifest_sha256"] = seal(out)
        return doc
    observations, failures = {}, []
    od = out / "observations"
    od.mkdir()
    for e in entries:
        for eng in R.ENGINES:
            oid = f"{e.index:02d}-{eng}"
            b = backends[eng]
            if not b["available"]:
                from .capture import unavailable_observation
                o = unavailable_observation(od / oid, eng, e, b["reason"])
                if not live:
                    o["synthetic"] = True
                    write_json(od / oid / "observation.json", o)
                observations[(e.index, eng)] = o
                continue
            job = {"engine": eng, "export_path": e.abspath, "export_rel": e.path, "export_sha256": e.sha256,
                   "executable": b["executable"], "timeout_s": limits["timeout_s"], "memory_mib": limits["memory_mib"],
                   "stack_bytes": limits["stack_bytes"], "out_dir": str(od / oid), "synthetic": not live}
            jp = out / "jobs" / f"{oid}.json"
            write_json(jp, job)
            t0 = time.monotonic()
            try:
                cp = subprocess.run([sys.executable, "-I", str(O2_PY), "worker", str(jp)], env=env, capture_output=True,
                                    timeout=limits["timeout_s"] + 300)
                code, err = cp.returncode, cp.stderr.decode(errors="replace")[-2000:]
            except subprocess.TimeoutExpired:
                code, err = None, "worker exceeded its own deadline"
            wall = round(time.monotonic() - t0, 3)
            op = od / oid / "observation.json"
            if code == 0 and op.is_file():
                o = read_json(op)
                observations[(e.index, eng)] = o
            else:
                failures.append({"observation": oid, "worker_exit": code, "stderr_tail": err})
            (out / "jobs" / f"{oid}.worker.json").write_text(json.dumps({"worker_exit": code, "worker_wall_s": wall,
                                                                         "stderr_tail": err}, indent=1) + "\n")
    doc["worker_failures"] = failures
    matrices = {k: build_matrix(k, entries, observations) for k in R.MATRICES}
    cases = registered_cases(entries, observations)
    summary = summarize(entries, observations, matrices, cases, preflight_ok=True)
    if failures and summary["status"] == "COMPLETE":
        summary["status"], summary["status_reasons"] = "INCOMPLETE", [f"worker failed: {f['observation']}" for f in failures]
    for k, m in matrices.items():
        write_json(out / f"matrix-{k}.json", m)
        (out / f"matrix-{k}.tsv").write_text(matrix_tsv(m), encoding="utf-8")
    write_json(out / "registered-cases.json", {"cases": cases})
    write_json(out / "summary.json", summary)
    doc["status"] = summary["status"]
    doc["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    write_json(out / "run.json", doc)
    doc["manifest_sha256"] = seal(out)
    return doc
