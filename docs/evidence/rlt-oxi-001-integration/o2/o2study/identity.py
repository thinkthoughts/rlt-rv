"""Backend and adapter identity preflight (registration 001 §2). Nothing found through PATH is ever used."""

from __future__ import annotations

import importlib
import json
import subprocess
from pathlib import Path

from . import registration as R
from .util import sha256_bytes, sha256_file


def installed_files() -> tuple[dict, list[str]]:
    """Digests of the accepted adapter, specification and SDK identity files as imported here."""
    facts, problems = {}, []
    roots = {"rlt_rv": Path(importlib.import_module("rlt_rv").__file__).parent}
    try:
        roots["rlt_sdk"] = Path(importlib.import_module("rlt_sdk").__file__).parent
    except ImportError:
        problems.append("rlt_sdk is not importable (needed for the SDK provenance check)")
    for table in (R.ADAPTER_SHA256, R.SDK_SHA256):
        for rel, want in table.items():
            pkg, _, sub = rel.partition("/")
            if pkg not in roots:
                continue
            p = roots[pkg] / sub
            got = sha256_file(p) if p.is_file() else None
            facts[rel] = {"path": str(p), "sha256": got}
            if got != want:
                problems.append(f"{rel}: SHA-256 {got} differs from the accepted {want}")
    return facts, problems


def _unavailable(engine: str, reason: str) -> dict:
    return {"engine": engine, "available": False, "reason": reason, "executable": None, "executable_sha256": None,
            "identity": {}, "synthetic": False}


def _oxilean(env) -> tuple[dict, list[str]]:
    from rlt_rv.backends import oxilean
    reg = R.IDENTITIES[R.OXILEAN]
    exe, prov = env.get(R.ENV[R.OXILEAN]), env.get(R.OXILEAN_PROVENANCE_ENV)
    if not exe:
        return _unavailable(R.OXILEAN, f"{R.ENV[R.OXILEAN]} not set"), []
    problems = []
    exe = str(Path(exe).resolve())
    if not Path(exe).is_file():
        return _unavailable(R.OXILEAN, f"{exe} is not a file"), [f"oxilean: {exe} is not a file"]
    sha = sha256_file(exe)
    out = {"engine": R.OXILEAN, "available": True, "executable": exe, "executable_sha256": sha, "synthetic": False,
           "identity": {}}
    if sha != reg["executable_sha256"]:
        problems.append(f"oxilean: executable SHA-256 {sha} differs from the registered {reg['executable_sha256']}")
    if not prov:
        problems.append(f"oxilean: {R.OXILEAN_PROVENANCE_ENV} not set (the build provenance is required)")
        return out, problems
    prov = str(Path(prov).resolve())
    psha = sha256_file(prov) if Path(prov).is_file() else None
    out["identity"]["provenance"] = prov
    out["identity"]["provenance_sha256"] = psha
    if psha != reg["provenance_sha256"]:
        problems.append(f"oxilean: provenance SHA-256 {psha} differs from the registered {reg['provenance_sha256']}")
        return out, problems
    p = json.loads(Path(prov).read_text())
    out["identity"]["provenance_document"] = p
    for k, want in (("version", reg["version"]), ("source_commit", reg["source_commit"]),
                    ("lean4export_commit", reg["lean4export_commit"]), ("rust_toolchain", reg["rust_toolchain"]),
                    ("executable_sha256", reg["executable_sha256"])):
        if p.get(k) != want:
            problems.append(f"oxilean: provenance {k} {p.get(k)!r} differs from the registered {want!r}")
    try:
        from rlt_sdk.lean_backends import oxilean_status
        st = oxilean_status(exe, prov)
        out["identity"]["sdk_status"] = {"available": st.available, "detail": st.detail}
        if not st.available:
            problems.append(f"oxilean: SDK provenance check: {st.detail}")
    except ImportError as exc:
        problems.append(f"oxilean: SDK unavailable for its provenance check: {exc}")
    block = {"executable": exe, "sha256": reg["executable_sha256"], "version": reg["version"],
             "lean4export_commit": reg["lean4export_commit"], "provenance": prov,
             "source": {"repository": p.get("source_repository"), "commit": p.get("source_commit"),
                        "cargo_lock_sha256": p.get("cargo_lock_sha256"), "rust_toolchain": p.get("rust_toolchain")}}
    chk = oxilean.check_identity(block)
    out["identity"]["check_identity"] = chk
    if chk["status"] != oxilean.SATISFIED:
        problems.append(f"oxilean: check_identity: {chk['detail']}")
    try:
        cp = subprocess.run([exe, "--version"], capture_output=True, timeout=30)
        out["identity"]["version_output"] = cp.stdout.decode(errors="replace")
        out["identity"]["version_output_sha256"] = sha256_bytes(cp.stdout)
        out["identity"]["version_exit"] = cp.returncode
    except (OSError, subprocess.TimeoutExpired) as exc:
        problems.append(f"oxilean: --version failed: {exc}")
    return out, problems


def _nanoda(env, engine: str) -> tuple[dict, list[str]]:
    from rlt_rv.backends import nanoda
    reg = R.IDENTITIES[engine]
    exe = env.get(R.ENV[engine])
    if not exe:
        return _unavailable(engine, f"{R.ENV[engine]} not set"), []
    exe = str(Path(exe).resolve())
    if not Path(exe).is_file():
        return _unavailable(engine, f"{exe} is not a file"), [f"{engine}: {exe} is not a file"]
    sha = sha256_file(exe)
    out = {"engine": engine, "available": True, "executable": exe, "executable_sha256": sha, "synthetic": False, "identity": {}}
    problems = []
    if sha != reg["executable_sha256"]:
        problems.append(f"{engine}: executable SHA-256 {sha} differs from the registered {reg['executable_sha256']}")
    try:
        ident = nanoda.identify(exe)
    except nanoda.NanodaIdentityError as exc:
        problems.append(f"{engine}: {exc}")
        return out, problems
    out["identity"]["identify"] = {"variant": ident.variant, "detail": ident.detail, **ident.to_dict()}
    if ident.provenance:
        out["identity"]["provenance"] = ident.provenance
        out["identity"]["provenance_sha256"] = sha256_file(ident.provenance)
        out["identity"]["provenance_document"] = json.loads(Path(ident.provenance).read_text())
    d = ident.to_dict()
    if ident.variant != reg["variant"]:
        problems.append(f"{engine}: identified as {ident.variant!r}, registered {reg['variant']!r}")
    for k in ("nanoda_commit", "nanoda_tree"):
        if d.get(k) != reg[k]:
            problems.append(f"{engine}: {k} {d.get(k)!r} differs from the registered {reg[k]!r}")
    return out, problems


def preflight(env, *, synthetic: dict | None = None) -> tuple[dict, list[str]]:
    """engine -> identity record, and the problems that make the run INVALID.

    `synthetic` (controls and developer tests only): engine -> {"executable", "executable_sha256"}; such
    identities are labelled synthetic and can never satisfy live validation."""
    out, problems = {}, []
    if synthetic is not None:
        for e in R.ENGINES:
            s = synthetic.get(e)
            if not s:
                out[e] = _unavailable(e, "synthetic plan has no such engine")
                continue
            got = sha256_file(s["executable"])
            out[e] = {"engine": e, "available": True, "executable": s["executable"], "executable_sha256": got,
                      "synthetic": True, "identity": {"synthetic_expected_sha256": s["executable_sha256"]}}
            if got != s["executable_sha256"]:
                problems.append(f"{e}: executable SHA-256 {got} differs from the expected {s['executable_sha256']}")
        return out, problems
    for e, fn in ((R.OXILEAN, lambda: _oxilean(env)), (R.NANODA, lambda: _nanoda(env, R.NANODA)),
                  (R.NANODA_PATCHED, lambda: _nanoda(env, R.NANODA_PATCHED))):
        rec, p = fn()
        out[e] = rec
        problems += p
    return out, problems
