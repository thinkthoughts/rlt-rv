"""RLT-RV-004 execution: materialize both versions and run identical cases.

Order of operations, each failing closed:

1. validate the registry and verify every pinned input (bundle, harness
   files, RLT claims) — on any problem nothing is executed (INVALID);
2. require explicit execution authorization and a working isolation backend;
3. clone the bundle with git hooks disabled, confirm each registered commit
   (and tree) exists exactly, export each tree with `git archive`;
4. run every case against the baseline and the candidate from a fresh copy,
   with byte-identical case input files, inside the sandbox;
5. classify each observation (PASS, FAIL or EXECUTION_ERROR) and audit the
   registered RLT claims.
"""

from __future__ import annotations

import io
import json
import os
import platform
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

from ..util import sha256_bytes
from . import rltbridge, sandbox
from .registry import RegistryError, canonical, digest, load, resolve_file, verify_inputs

HARNESS_SCHEMA = "rlt-rv/harness-result/v1"
SIDES = ("baseline", "candidate")


class NotAuthorized(Exception):
    pass


def _git_env() -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update({"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0"})
    return env


def _git(args: list[str], cwd: Path | None = None) -> bytes:
    cp = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "protocol.allow=never",
                         "-c", "protocol.file.allow=always", *args], cwd=cwd, capture_output=True,
                        env=_git_env(), timeout=300, stdin=subprocess.DEVNULL)
    if cp.returncode != 0:
        raise RegistryError(f"git {' '.join(args[:2])}: {cp.stderr.decode('utf-8', 'replace').strip()[:400]}")
    return cp.stdout


def _safe_extract(data: bytes, dest: Path) -> int:
    n = 0
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as tf:
        for m in tf.getmembers():
            parts = PurePosixPath(m.name).parts
            if m.name.startswith("/") or ".." in parts:
                raise RegistryError(f"subject archive member {m.name!r} escapes the tree")
            if m.issym() or m.islnk() or not (m.isfile() or m.isdir()):
                raise RegistryError(f"subject archive member {m.name!r}: only regular files and directories")
            target = dest.joinpath(*parts) if parts else dest
            if m.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            f = tf.extractfile(m)
            target.write_bytes(f.read() if f else b"")
            os.chmod(target, 0o644)
            n += 1
    return n


def materialize(bundle: Path, sides: dict, work: Path) -> dict:
    """Export each registered commit's tree; return identities per side."""
    repo = work / "repo.git"
    _git(["clone", "-q", "--bare", "--no-tags", str(bundle), str(repo)])
    out = {}
    for side in SIDES:
        want = sides[side]["commit"]
        got = _git(["rev-parse", "--verify", "--end-of-options", f"{want}^{{commit}}"], cwd=repo).decode().strip()
        if got != want:
            raise RegistryError(f"subject.{side}: commit {want} not found exactly (resolved {got})")
        tree = _git(["rev-parse", f"{want}^{{tree}}"], cwd=repo).decode().strip()
        if "tree" in sides[side] and sides[side]["tree"] != tree:
            raise RegistryError(f"subject.{side}: tree {tree} differs from registered {sides[side]['tree']}")
        tar = _git(["archive", "--format=tar", want], cwd=repo)
        dest = work / "src" / side
        dest.mkdir(parents=True)
        files = _safe_extract(tar, dest)
        out[side] = {"commit": want, "tree": tree, "archive_sha256": sha256_bytes(tar), "files": files}
    return out


def _argv(template: list[str], py: str) -> list[str]:
    m = {"{python}": py, "{harness}": "harness", "{subject}": "subject", "{case}": "case.json"}
    out = []
    for a in template:
        for k, v in m.items():
            a = a.replace(k, v)
        out.append(a)
    return out


def classify(run: sandbox.RunResult, oracle) -> dict:
    """One observation. Only a completed harness run can PASS or FAIL."""
    base = {"exit": run.returncode, "timed_out": run.timed_out,
            "stdout_sha256": sha256_bytes(run.stdout), "stderr_sha256": sha256_bytes(run.stderr)}

    def err(reason: str) -> dict:
        return {**base, "outcome": "EXECUTION_ERROR", "reason": reason, "observed": None}

    if run.timed_out:
        return err("timeout")
    if run.stdout_truncated or run.stderr_truncated:
        return err("output exceeded the registered limit")
    if run.returncode != 0:
        return err(f"harness exited with status {run.returncode}")
    try:
        doc = rltbridge_json(run.stdout)
    except ValueError as exc:
        return err(f"harness output: {exc}")
    if set(doc) != {"schema", "observed"} or doc["schema"] != HARNESS_SCHEMA:
        return err("harness output is not a rlt-rv/harness-result/v1 document")
    obs = doc["observed"]
    outcome = "PASS" if canonical(obs) == canonical(oracle) else "FAIL"
    return {**base, "outcome": outcome, "reason": None, "observed": obs,
            "observed_sha256": digest(obs)}


def rltbridge_json(b: bytes):
    lines = [x for x in b.decode("utf-8").splitlines() if x.strip()]
    if len(lines) != 1:
        raise ValueError("expected exactly one JSON line on stdout")
    from .registry import strict_loads
    try:
        doc = strict_loads(lines[0].encode())
    except RegistryError as exc:
        raise ValueError(str(exc)) from exc
    if not isinstance(doc, dict):
        raise ValueError("expected a JSON object")
    return doc


def run_experiment(path: Path, *, allow_exec: bool, rlt_root: str | None = None, rlt_bin: str | None = None,
                   skip_rlt: bool = False) -> dict:
    """Run a registered experiment; return the raw run record (input to assess)."""
    path = path.resolve()
    base = path.parent
    doc, exp_digest = load(path)
    inputs = verify_inputs(doc, base)
    if not allow_exec:
        raise NotAuthorized("execution of subject code was not authorized (pass --allow-exec)")
    iso = sandbox.probe()
    ex = doc["execution"]
    py = sandbox.interpreter()
    with tempfile.TemporaryDirectory(prefix="rv004-") as td:
        work = Path(td)
        bundle = resolve_file(base, doc["subject"]["bundle"]["path"], "subject.bundle")
        versions = materialize(bundle, doc["subject"], work)
        harness = {f["path"]: resolve_file(base, f["path"], "harness").read_bytes() for f in doc["harness"]["files"]}
        cases = []
        for c in doc["cases"]:
            case_bytes = (canonical({"id": c["id"], "input": c["input"]}) + "\n").encode()
            obs = {}
            for side in SIDES:
                rd = work / "runs" / f"{c['id']}.{side}"
                shutil.copytree(work / "src" / side, rd / "subject")
                for rel, data in harness.items():
                    t = rd / "harness" / rel
                    t.parent.mkdir(parents=True, exist_ok=True)
                    t.write_bytes(data)
                (rd / "case.json").write_bytes(case_bytes)
                r = sandbox.run_isolated(rd, _argv(doc["harness"]["argv"], py), timeout=ex["timeout_seconds"],
                                         memory_mb=ex["memory_mb"], max_output=ex["max_output_bytes"])
                obs[side] = classify(r, c["oracle"])
                obs[side]["seconds"] = round(r.seconds, 3)
            cases.append({"id": c["id"], "input_sha256": sha256_bytes(case_bytes), "observations": obs})
    # RLT mathematical certificates.
    audits = {}
    rlt_id = None
    claims = [(r["id"], cl) for r in doc["requirements"] for cl in r.get("rlt_claims", [])]
    if claims and not skip_rlt:
        try:
            root, binary = rltbridge.locate(rlt_root, rlt_bin)
            rlt_id = rltbridge.identity(root, binary)
            for rid, cl in claims:
                audits[f"{rid}:{cl['path']}"] = rltbridge.audit(root, binary, resolve_file(base, cl["path"], "rlt_claim"))
        except FileNotFoundError as exc:
            for rid, cl in claims:
                audits[f"{rid}:{cl['path']}"] = {"status": "AUDIT_ERROR", "detail": str(exc)}
    elif claims:
        for rid, cl in claims:
            audits[f"{rid}:{cl['path']}"] = {"status": "NOT_RUN", "detail": "skipped by --skip-rlt"}
    return {
        "experiment": doc,
        "experiment_sha256": exp_digest,
        "inputs": inputs,
        "versions": versions,
        "cases": cases,
        "rlt_audits": audits,
        "environment": {
            "isolation": iso,
            "python": platform.python_version(),
            "python_implementation": platform.python_implementation(),
            "platform": platform.platform(),
            "git": subprocess.run(["git", "--version"], capture_output=True, text=True).stdout.strip(),
            "rlt": rlt_id,
            "rlt_rv": __import__("rlt_rv").__version__,
        },
    }


def dumps(obj) -> str:
    return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"

