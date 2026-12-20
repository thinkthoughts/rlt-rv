"""Native-source companion (registration 001 §3; Correction 001 P03/P04): official Lean checking the three
registered sources, module-scoped, basis ``native_source``, separate from the replay matrices.

``supplement``  captures the pre-execution identity supplement (Lean and leanexport executables, version output,
                optional release archive, RLT root commit, the registered source roster and the exact commands).
                It checks no source.
``observe``     runs only with that supplement and its reviewer-verified SHA-256. It first holds the supplement to
                its contract (``supplement_problems``) and re-establishes every identity now; any problem refuses
                before a source is checked. OBSERVED requires exactly the three registered module observations, in
                order, each with source SHA-256 before = after = registered, exit 0 and no timeout.
``validate_native``  independent check of an observation directory against the approved supplement digest:
                manifest, supplement contract, commands, raw stdout/stderr digests, digests and exit codes.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import time
from pathlib import Path

from . import registration as R
from .util import check_seal, read_json, seal, sha256_bytes, sha256_file, write_json

SCOPE = ("module-scoped source checks of the three registered sources; separate from the replay matrices; "
         "no declaration attribution; no claim of export fidelity")
MODULE_OK = "module checked: exit 0"


class NativeRefusal(ValueError):
    pass


def _version(exe) -> dict:
    try:
        cp = subprocess.run([exe, "--version"], capture_output=True, timeout=60)
        return {"exit": cp.returncode, "stdout": cp.stdout.decode(errors="replace"), "stdout_sha256": sha256_bytes(cp.stdout)}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"exit": None, "error": str(exc)}


def _head(root) -> str | None:
    if not root:
        return None
    try:
        return subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=30).stdout.strip() or None
    except (OSError, subprocess.TimeoutExpired):
        return None


def _version_ok(v) -> bool:
    out = (v or {}).get("stdout") or ""
    return (v or {}).get("exit") == 0 and f"version {R.LEAN_VERSION}," in out and R.LEAN_COMMIT in out


def _abspath(s: dict, checkout, rlt_root) -> str | None:
    base = Path(checkout) if s["root"] == "checkout" else (Path(rlt_root) if rlt_root else None)
    return str((base / s["path"]).resolve()) if base else None


def supplement(out, *, lean=None, leanexport=None, release_archive=None, rlt_root=None, checkout) -> dict:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    doc = {"format": R.SUPPLEMENT_FORMAT, "registration": R.REGISTRATION_COMMIT, "correction": R.CORRECTION_001_COMMIT,
           "evidence_basis": "native_source", "scope": SCOPE, "resource_qualification": R.NATIVE_RESOURCE_QUALIFICATION,
           "lean": None, "leanexport": None, "release_archive": None, "rlt_root": None, "sources": [], "commands": [],
           "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "problems": []}
    lean_ok = bool(lean) and Path(lean).is_file()
    if not lean_ok:
        doc["problems"].append("no Lean executable given (native-source companion gate stays open)")
    else:
        lean = str(Path(lean).resolve())
        v = _version(lean)
        doc["lean"] = {"path": lean, "sha256": sha256_file(lean), "version": v, "prefix": str(Path(lean).parent.parent)}
        if not _version_ok(v):
            doc["problems"].append(f"lean --version does not report {R.LEAN_VERSION} at commit {R.LEAN_COMMIT}")
    if not leanexport or not Path(leanexport).is_file():
        doc["problems"].append("no leanexport executable given (its identity is required for the official companion)")
    else:
        p = Path(leanexport).resolve()
        doc["leanexport"] = {"path": str(p), "sha256": sha256_file(p), "note": "identity only; no export is regenerated in O2"}
    if release_archive:
        p = Path(release_archive).resolve()
        got = sha256_file(p) if p.is_file() else None
        doc["release_archive"] = {"path": str(p), "name": p.name, "sha256": got, "registered_name": R.LEAN_RELEASE_ARCHIVE,
                                  "documented_sha256": R.LEAN_RELEASE_SHA256, "matches": got == R.LEAN_RELEASE_SHA256,
                                  "reviewer_note": "the reviewer checks the extracted bin/lean and bin/leanexport digests "
                                                   "against this archive before pass 2"}
        if got != R.LEAN_RELEASE_SHA256:
            doc["problems"].append("release archive SHA-256 differs from the documented official archive")
    if rlt_root:
        rr = Path(rlt_root).resolve()
        doc["rlt_root"] = {"path": str(rr), "head": _head(rr), "registered_commit": R.RLT_ROOT_COMMIT}
        if doc["rlt_root"]["head"] != R.RLT_ROOT_COMMIT:
            doc["problems"].append(f"RLT root HEAD {doc['rlt_root']['head']!r} is not {R.RLT_ROOT_COMMIT}")
    else:
        doc["problems"].append("no RLT root given (RLT001.lean lives there)")
    for s in R.NATIVE_SOURCES:
        ap = _abspath(s, checkout, rlt_root)
        got = sha256_file(ap) if ap and Path(ap).is_file() else None
        doc["sources"].append({"id": s["id"], "root": s["root"], "path": s["path"], "abspath": ap,
                               "registered_sha256": s["sha256"], "observed_sha256": got, "matches": got == s["sha256"],
                               "export_for_reference_only": s["export"]})
        if got != s["sha256"]:
            doc["problems"].append(f"source {s['id']}: SHA-256 {got} differs from the registered {s['sha256']}")
        if doc["lean"]:
            doc["commands"].append({"id": s["id"], "argv": [doc["lean"]["path"], ap], "cwd": "fresh empty directory",
                                    "timeout_s": R.LIMITS["timeout_s"], "memory_bound": None})
    doc["status"] = "NOT_RUN" if not lean_ok else ("READY" if not doc["problems"] else "NOT_READY")
    write_json(out / "supplement.json", doc)
    doc["supplement_sha256"] = sha256_file(out / "supplement.json")
    return doc


def supplement_problems(sup, *, now: bool) -> list[str]:
    """The supplement contract. now=True also re-establishes every identity on this host (before execution)."""
    p = []
    if not isinstance(sup, dict):
        return ["supplement: not an object"]
    if sup.get("format") != R.SUPPLEMENT_FORMAT or sup.get("registration") != R.REGISTRATION_COMMIT:
        p.append("supplement: format or registration differs")
    if sup.get("status") != "READY" or sup.get("problems"):
        p.append(f"supplement: status {sup.get('status')!r} with problems {sup.get('problems')}")
    lean = sup.get("lean") or {}
    if not lean.get("path") or not lean.get("sha256"):
        p.append("supplement: Lean identity missing")
    if not _version_ok(lean.get("version")):
        p.append(f"supplement: recorded lean --version does not report {R.LEAN_VERSION} at {R.LEAN_COMMIT}")
    le = sup.get("leanexport") or {}
    if not le.get("path") or not le.get("sha256"):
        p.append("supplement: leanexport identity missing")
    ra = sup.get("release_archive")
    if ra is not None and (ra.get("sha256") != R.LEAN_RELEASE_SHA256 or ra.get("documented_sha256") != R.LEAN_RELEASE_SHA256
                           or ra.get("matches") is not True):
        p.append("supplement: release archive digest is not the documented official archive")
    rr = sup.get("rlt_root") or {}
    if rr.get("head") != R.RLT_ROOT_COMMIT or rr.get("registered_commit") != R.RLT_ROOT_COMMIT:
        p.append(f"supplement: RLT root {rr.get('head')!r} is not {R.RLT_ROOT_COMMIT}")
    src, cmd = sup.get("sources") or [], sup.get("commands") or []
    want = [(s["id"], s["root"], s["path"], s["sha256"]) for s in R.NATIVE_SOURCES]
    got = [(s.get("id"), s.get("root"), s.get("path"), s.get("registered_sha256")) for s in src if isinstance(s, dict)]
    if got != want:
        p.append(f"supplement: source roster {[g[0] for g in got]} differs from the registered {[w[0] for w in want]} "
                 "(ids, roots, paths and digests, in order)")
    if len(cmd) != len(src) or len(cmd) != len(R.NATIVE_SOURCES):
        p.append(f"supplement: {len(src)} sources and {len(cmd)} commands (registered {len(R.NATIVE_SOURCES)} each)")
    for s, c in zip(src, cmd):
        if not isinstance(s, dict) or not isinstance(c, dict):
            p.append("supplement: malformed source or command")
            continue
        if s.get("observed_sha256") != s.get("registered_sha256") or s.get("matches") is not True:
            p.append(f"supplement: source {s.get('id')} was not the registered bytes")
        ap = s.get("abspath") or ""
        if not ap.endswith("/" + str(s.get("path"))) or (s.get("root") == "rlt" and rr.get("path")
                                                         and ap != str(Path(rr["path"]) / s["path"])):
            p.append(f"supplement: source {s.get('id')} path {ap!r} is not its registered location")
        if c.get("id") != s.get("id") or c.get("argv") != [lean.get("path"), ap] or c.get("timeout_s") != R.LIMITS["timeout_s"] \
                or "memory_bound" not in c or c.get("memory_bound") is not None or set(c) != {"id", "argv", "cwd", "timeout_s", "memory_bound"}:
            p.append(f"supplement: command for {s.get('id')} differs from the registered `lean SOURCE` command")
    if now and not p:
        if not Path(lean["path"]).is_file() or sha256_file(lean["path"]) != lean["sha256"]:
            p.append("Lean executable differs from the supplement")
        elif _version(lean["path"]).get("stdout_sha256") != lean["version"].get("stdout_sha256"):
            p.append("lean --version output differs from the supplement")
        if not Path(le["path"]).is_file() or sha256_file(le["path"]) != le["sha256"]:
            p.append("leanexport executable differs from the supplement")
        if ra is not None and (not Path(ra["path"]).is_file() or sha256_file(ra["path"]) != ra["sha256"]):
            p.append("release archive differs from the supplement")
        if _head(rr.get("path")) != R.RLT_ROOT_COMMIT:
            p.append(f"RLT root HEAD is now {_head(rr.get('path'))!r}, not {R.RLT_ROOT_COMMIT}")
    # A source whose bytes differ now is refused individually in observe (NOT_RUN; registration 002 O2-N03).
    return p


def _run_source(argv, *, timeout_s: int) -> dict:
    """Wall deadline only, process group killed on expiry (resource qualification in registration.py)."""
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


def _observation_ok(o: dict) -> bool:
    s = o.get("source") or {}
    return (o.get("exit_code") == 0 and o.get("timed_out") is False and o.get("module_verdict") == MODULE_OK
            and s.get("sha256_before") == s.get("sha256_after") == s.get("registered_sha256"))


def observe(out, *, supplement, expect_sha256: str) -> dict:
    sp = Path(supplement)
    got = sha256_file(sp)
    if got != expect_sha256:
        raise NativeRefusal(f"supplement SHA-256 {got} is not the reviewer-verified {expect_sha256}")
    sup = read_json(sp)
    problems = supplement_problems(sup, now=True)
    if problems:
        raise NativeRefusal("; ".join(problems[:8]))
    out = Path(out)
    if out.exists() and any(out.iterdir()):
        raise NativeRefusal(f"{out} must be empty")
    out.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(sp, out / "supplement.json")
    doc = {"format": R.NATIVE_FORMAT, "evidence_basis": "native_source", "supplement_sha256": got, "scope": sup["scope"],
           "resource_qualification": R.NATIVE_RESOURCE_QUALIFICATION, "observations": []}
    for s, cmd in zip(sup["sources"], sup["commands"]):
        o = {"id": s["id"], "evidence_basis": "native_source", "scope": "module", "argv": cmd["argv"],
             "timeout_s": cmd["timeout_s"], "memory_bound": cmd["memory_bound"],
             "source": {"path": s["path"], "abspath": s["abspath"], "registered_sha256": s["registered_sha256"]}}
        o["source"]["sha256_before"] = sha256_file(s["abspath"]) if Path(s["abspath"]).is_file() else None
        if o["source"]["sha256_before"] != s["registered_sha256"]:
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
        o["source"]["sha256_after"] = sha256_file(s["abspath"]) if Path(s["abspath"]).is_file() else None
        if not r["started"]:
            o.update({"module_verdict": "NOT_RUN", "reason": r["error"]})
        else:
            (d / "stdout.bin").write_bytes(r["stdout"])
            (d / "stderr.bin").write_bytes(r["stderr"])
            o.update({"exit_code": r["exit_code"], "timed_out": r["timed_out"], "wall_s": r["wall_s"],
                      "max_rss_kib_children": r["max_rss_kib_children"],
                      "stdout_sha256": sha256_bytes(r["stdout"]), "stdout_bytes": len(r["stdout"]),
                      "stderr_sha256": sha256_bytes(r["stderr"]), "stderr_bytes": len(r["stderr"]),
                      "module_verdict": "TIMEOUT" if r["timed_out"] else (MODULE_OK if r["exit_code"] == 0
                                                                         else f"module not accepted: exit {r['exit_code']}")})
            if o["source"]["sha256_after"] != o["source"]["sha256_before"]:
                o["finding"] = "source changed during the check"
        left = sorted(x.relative_to(work).as_posix() for x in work.rglob("*") if x.is_file())
        o["work_dir_files"] = left
        if not left:
            shutil.rmtree(work)
        doc["observations"].append(o)
    ok = len(doc["observations"]) == len(R.NATIVE_SOURCES) and all(_observation_ok(o) for o in doc["observations"])
    doc["status"] = "OBSERVED" if ok else "NOT_ACCEPTED"
    write_json(out / "native.json", doc)
    doc["manifest_sha256"] = seal(out)
    return doc


def validate_native(d, *, supplement_sha256: str) -> dict:
    """Independent check of a native observation directory bound to the reviewer-approved supplement digest."""
    d = Path(d)
    p = list(check_seal(d))
    sp = d / "supplement.json"
    if not sp.is_file() or sha256_file(sp) != supplement_sha256:
        p.append(f"supplement in the directory is not the approved one ({supplement_sha256})")
    try:
        sup, nat = read_json(sp), read_json(d / "native.json")
    except (OSError, ValueError) as exc:
        return {"verdict": "INCONSISTENT", "status": None, "observations": 0, "problems": p + [f"unreadable: {exc}"]}
    p += supplement_problems(sup, now=False)
    if nat.get("format") != R.NATIVE_FORMAT or nat.get("evidence_basis") != "native_source" or nat.get("supplement_sha256") != supplement_sha256:
        p.append("native.json: format, basis or supplement digest differs")
    if not nat.get("resource_qualification"):
        p.append("native.json: resource qualification missing")
    obs = nat.get("observations") or []
    if [o.get("id") for o in obs] != [s["id"] for s in R.NATIVE_SOURCES]:
        p.append(f"native.json: observations {[o.get('id') for o in obs]} are not the three registered modules in order")
    for o, c in zip(obs, sup.get("commands") or []):
        w = f"observation {o.get('id')}"
        if o.get("argv") != c.get("argv") or o.get("timeout_s") != c.get("timeout_s") or o.get("evidence_basis") != "native_source" \
                or o.get("scope") != "module":
            p.append(f"{w}: command, basis or scope differs from the supplement")
        if not _observation_ok(o):
            p.append(f"{w}: {o.get('module_verdict')!r}, exit {o.get('exit_code')}, digest before/after/registered "
                     f"{[str((o.get('source') or {}).get(k, ''))[:12] for k in ('sha256_before', 'sha256_after', 'registered_sha256')]}")
        for stream in ("stdout", "stderr"):
            f = d / str(o.get("id")) / f"{stream}.bin"
            if not f.is_file() or sha256_file(f) != o.get(f"{stream}_sha256") or f.stat().st_size != o.get(f"{stream}_bytes"):
                p.append(f"{w}: raw {stream} missing or differs from its recorded digest")
    recomputed = "OBSERVED" if len(obs) == len(R.NATIVE_SOURCES) and all(_observation_ok(o) for o in obs) else "NOT_ACCEPTED"
    if nat.get("status") != recomputed:
        p.append(f"native.json: status {nat.get('status')!r}, recomputed {recomputed!r}")
    return {"verdict": "VERIFIED" if not p else "INCONSISTENT", "status": recomputed, "observations": len(obs),
            "supplement_sha256": supplement_sha256, "problems": p}
