"""Result binding: ties every independent result to the exact registered
requirement, check specification, engine version, check assets, input
artifacts and external tool identity (e.g. the RLT kernel commit and binary)
it was computed from. A cached result whose binding differs from the current
one is stale and is never used as evidence.

Declared execution inputs (the binding boundary): the requirement record, the
check spec, the engine name/version/kind, every registered check asset, the
files the engine implies (sha256 `file`, lean `project/file`, rlt `proof`),
files listed in the check's `"inputs"`, the engine's declared environment, and
the rlt-rv version. Anything else a program reads at run time (environment
variables, network, other files, system libraries) lies outside the binding.
"""

from __future__ import annotations

import hashlib

from . import __version__
from .engines import check_environment, check_inputs, check_kind, get_engine
from .util import RvError, canonical_json, resolve_within, sha256_file
from .workspace import Workspace


def digest(obj) -> str:
    return hashlib.sha256(canonical_json(obj).encode()).hexdigest()


def requirement_digest(req: dict) -> str:
    """Digest of the requirement's content (its display location 'source' excluded)."""
    return digest({k: v for k, v in req.items() if k != "source"})


def input_digests(ws: Workspace, paths: list[str]) -> dict[str, str | None]:
    out: dict[str, str | None] = {}
    for rel in paths:
        try:
            p = resolve_within(ws.root, rel)
        except RvError:
            out[rel] = None
            continue
        out[rel] = sha256_file(p) if p.is_file() else None
    return out


def compute(ws: Workspace, req: dict, spec: dict, assets: dict[str, str], ctx=None) -> dict:
    eng = get_engine(spec["engine"])
    b = {
        "requirement": req["id"],
        "requirement_sha256": requirement_digest(req),
        "check_sha256": digest(spec),
        "engine": eng.name,
        "engine_version": str(getattr(eng, "version", "1")),
        "kind": check_kind(eng, spec),
        "assets_sha256": digest(assets),
        "inputs": input_digests(ws, check_inputs(eng, spec)),
        "environment": check_environment(eng, spec, ctx),
        "rlt_rv_version": __version__,
    }
    b["digest"] = digest(b)
    return b


def differences(old: dict | None, new: dict) -> list[str]:
    """Human-readable list of binding fields that changed (empty when identical)."""
    if not old:
        return ["no cached result"]
    if old.get("digest") == new["digest"]:
        return []
    out = []
    for k in sorted(set(old) | set(new)):
        if k == "digest":
            continue
        if k == "inputs":
            oi, ni = old.get("inputs", {}), new.get("inputs", {})
            for f in sorted(set(oi) | set(ni)):
                if oi.get(f) != ni.get(f):
                    out.append(f"input {f} changed")
        elif k == "environment" and old.get(k) != new.get(k):
            out.append("tool environment changed")
        elif old.get(k) != new.get(k):
            out.append(f"{k} changed")
    return out or ["binding digest changed"]
