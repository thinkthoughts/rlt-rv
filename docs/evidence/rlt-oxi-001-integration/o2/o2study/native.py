"""Native-source companion (registration 001 §3): official Lean checking the three registered sources.

Two separate steps. ``supplement`` captures the pre-execution identity supplement and checks no source.
``observe`` runs only with that supplement and its reviewer-verified SHA-256, re-establishes every identity,
and records one module-scoped observation per source (basis ``native_source``). These observations are kept
out of the replay matrices, are never joined to export records and say nothing about export fidelity.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import time
from pathlib import Path

from . import registration as R
from .util import sha256_bytes, sha256_file, write_json, read_json, seal


class NativeRefusal(ValueError):
    pass


def _version(exe) -> dict:
    try:
        cp = subprocess.run([exe, "--version"], capture_output=True, timeout=60)
        return {"exit": cp.returncode, "stdout": cp.stdout.decode(errors="replace"), "stdout_sha256": sha256_bytes(cp.stdout)}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"exit": None, "error": str(exc)}


def _sources(checkout, rlt_root) -> list[dict]:
    out = []
    for s in R.NATIVE_SOURCES:
        base = Path(checkout) if s["root"] == "checkout" else (Path(rlt_root) if rlt_root else None)
        p = (base / s["path"]).resolve() if base else None
        got = sha256_file(p) if p and p.is_file() else None
        out.append({"id": s["id"], "root": s["root"], "path": s["path"], "abspath": str(p) if p else None,
                    "registered_sha256": s["sha256"], "observed_sha256": got, "matches": got == s["sha256"],
                    "export_for_reference_only": s["export"]})
    return out


def supplement(out, *, lean=None, leanexport=None, release_archive=None, rlt_root=None, checkout) -> dict:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    doc = {"format": R.SUPPLEMENT_FORMAT, "registration": R.REGISTRATION_COMMIT, "evidence_basis": "native_source",
           "scope": "module-scoped source checks of the three registered sources; separate from the replay matrices; "
                    "no declaration attribution; no claim of export fidelity",
           "lean": None, "leanexport": None, "release_archive": None, "rlt_root": None, "sources": [], "commands": [],
           "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "problems": []}
    if not lean or not Path(lean).is_file():
        doc["status"] = "NOT_RUN"
        doc["problems"].append("no Lean executable given (native-source companion gate stays open)")
    else:
        lean = str(Path(lean).resolve())
        v = _version(lean)
        doc["lean"] = {"path": lean, "sha256": sha256_file(lean), "version": v,
                       "prefix": str(Path(lean).parent.parent)}
        want = f"version {R.LEAN_VERSION}"
        if want not in v.get("stdout", "") or R.LEAN_COMMIT not in v.get("stdout", ""):
            doc["problems"].append(f"lean --version does not report {R.LEAN_VERSION} at commit {R.LEAN_COMMIT}")
    if leanexport:
        p = Path(leanexport).resolve()
        doc["leanexport"] = {"path": str(p), "sha256": sha256_file(p) if p.is_file() else None,
                             "note": "identity only; no export is regenerated in O2"}
    if release_archive:
        p = Path(release_archive).resolve()
        got = sha256_file(p) if p.is_file() else None
        doc["release_archive"] = {"path": str(p), "name": p.name, "sha256": got, "registered_name": R.LEAN_RELEASE_ARCHIVE,
                                  "documented_sha256": R.LEAN_RELEASE_SHA256, "matches": got == R.LEAN_RELEASE_SHA256}
        if got != R.LEAN_RELEASE_SHA256:
            doc["problems"].append("release archive SHA-256 differs from the documented official archive")
    if rlt_root:
        rr = Path(rlt_root).resolve()
        head = None
        try:
            head = subprocess.run(["git", "-C", str(rr), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=30).stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            pass
        doc["rlt_root"] = {"path": str(rr), "head": head, "registered_commit": R.RLT_ROOT_COMMIT}
        if head != R.RLT_ROOT_COMMIT:
            doc["problems"].append(f"RLT root HEAD {head!r} is not {R.RLT_ROOT_COMMIT}")
    doc["sources"] = _sources(checkout, rlt_root)
    for s in doc["sources"]:
        if not s["matches"]:
            doc["problems"].append(f"source {s['id']}: SHA-256 {s['observed_sha256']} differs from the registered {s['registered_sha256']}")
        if doc["lean"]:
            doc["commands"].append({"id": s["id"], "argv": [doc["lean"]["path"], s["abspath"]], "cwd": "fresh empty directory",
                                    "timeout_s": R.LIMITS["timeout_s"], "memory_bound": None})
    if "status" not in doc:
        doc["status"] = "READY" if not doc["problems"] else "NOT_READY"
    write_json(out / "supplement.json", doc)
    doc["supplement_sha256"] = sha256_file(out / "supplement.json")
    return doc


def _run_source(argv, *, timeout_s: int) -> dict:
    """Wall deadline only (process group killed on expiry). Lean's runtime cannot start its threads under the
    replay engines' 4096 MiB address-space bound (observed on the developer host), and registration 001 sets
    that bound for the replay engines only."""
    import resource
    import signal
    t0 = time.monotonic()
    try:
        p = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    except OSError as exc:
        return {"started": False, "error": str(exc)}
    timed_out = False
    try:
        o, e = p.communicate(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        o, e = p.communicate()
    ru = resource.getrusage(resource.RUSAGE_CHILDREN)
    return {"started": True, "exit_code": p.returncode, "timed_out": timed_out, "stdout": o, "stderr": e,
            "wall_s": round(time.monotonic() - t0, 3), "max_rss_kib_children": ru.ru_maxrss}


def observe(out, *, supplement, expect_sha256: str) -> dict:
    sp = Path(supplement)
    got = sha256_file(sp)
    if got != expect_sha256:
        raise NativeRefusal(f"supplement SHA-256 {got} is not the reviewer-verified {expect_sha256}")
    sup = read_json(sp)
    if sup.get("format") != R.SUPPLEMENT_FORMAT or sup.get("status") != "READY":
        raise NativeRefusal(f"supplement status {sup.get('status')!r}: identities were not established")
    lean = sup["lean"]["path"]
    if not Path(lean).is_file() or sha256_file(lean) != sup["lean"]["sha256"]:
        raise NativeRefusal("Lean executable differs from the supplement")
    if _version(lean).get("stdout_sha256") != sup["lean"]["version"].get("stdout_sha256"):
        raise NativeRefusal("lean --version output differs from the supplement")
    out = Path(out)
    if out.exists() and any(out.iterdir()):
        raise NativeRefusal(f"{out} must be empty")
    out.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(sp, out / "supplement.json")
    doc = {"format": R.NATIVE_FORMAT, "evidence_basis": "native_source", "supplement_sha256": got,
           "scope": sup["scope"], "observations": []}
    for s, cmd in zip(sup["sources"], sup["commands"]):
        o = {"id": s["id"], "evidence_basis": "native_source", "source": {"path": s["path"], "registered_sha256": s["registered_sha256"]},
             "argv": cmd["argv"], "scope": "module"}
        p = Path(s["abspath"])
        before = sha256_file(p) if p.is_file() else None
        o["source"]["sha256_before"] = before
        if before != s["registered_sha256"]:
            o.update({"module_verdict": "NOT_RUN", "reason": "source digest differs from registration"})
            doc["observations"].append(o)
            continue
        d = out / s["id"]
        work = d / "work"
        work.mkdir(parents=True)
        cwd = os.getcwd()
        os.chdir(work)
        try:
            r = _run_source(cmd["argv"], timeout_s=cmd["timeout_s"])
        finally:
            os.chdir(cwd)
        o["source"]["sha256_after"] = sha256_file(p)
        if not r["started"]:
            o.update({"module_verdict": "NOT_RUN", "reason": r["error"]})
        else:
            (d / "stdout.bin").write_bytes(r["stdout"])
            (d / "stderr.bin").write_bytes(r["stderr"])
            o.update({"exit_code": r["exit_code"], "timed_out": r["timed_out"], "wall_s": r["wall_s"],
                      "max_rss_kib_children": r["max_rss_kib_children"],
                      "stdout_sha256": sha256_bytes(r["stdout"]), "stderr_sha256": sha256_bytes(r["stderr"]),
                      "module_verdict": "TIMEOUT" if r["timed_out"] else ("module checked: exit 0" if r["exit_code"] == 0
                                                                         else f"module not accepted: exit {r['exit_code']}")})
        left = sorted(x.relative_to(work).as_posix() for x in work.rglob("*") if x.is_file())
        o["work_dir_files"] = left
        if not left:
            shutil.rmtree(work)
        doc["observations"].append(o)
    doc["status"] = "OBSERVED" if all(o.get("exit_code") == 0 and not o.get("timed_out") for o in doc["observations"]) else "NOT_ACCEPTED_OR_NOT_RUN"
    write_json(out / "native.json", doc)
    doc["manifest_sha256"] = seal(out)
    return doc
