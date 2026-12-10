"""Machine-readable requirement registry and independent-check registry.

requirements/requirements.json  (schema rlt-rv/requirements/v1)
  {"schema": ..., "requirements": [{"id", "title", "mandatory", "acceptance", "fields", "source"}]}

requirements/checks.json  (schema rlt-rv/checks/v1)
  {"schema": ..., "checks": {"<requirement id>": [{"engine": "...", ...}]},
   "assets": {"<relpath>": "<sha256>"}}

Independent checks come only from files the workspace owner registers with
``rlt-rv import checks``. Submissions never contribute checks.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from .adapters import Adapter, _truthy, requirements_from_table
from .util import RvError, check_id, load_json, resolve_within, sha256_file

REQ_SCHEMA = "rlt-rv/requirements/v1"
CHECKS_SCHEMA = "rlt-rv/checks/v1"


def normalise_requirement(d: Any, where: str) -> dict:
    if not isinstance(d, dict):
        raise RvError(f"{where}: requirement must be an object")
    rid = str(d.get("id", "")).strip()
    check_id(rid, f"requirement id at {where}")
    mand = d.get("mandatory", True)
    if isinstance(mand, str):
        mand = _truthy(mand)
    fields = d.get("fields", {})
    if not isinstance(fields, dict):
        raise RvError(f"{where}: 'fields' must be an object")
    verification = str(d.get("verification", "semantic")).strip().lower()
    if verification not in ("semantic", "integrity"):
        raise RvError(f"{where}: verification must be 'semantic' or 'integrity'")
    artifacts = d.get("artifacts", [])
    if not isinstance(artifacts, list) or not all(isinstance(a, str) and a for a in artifacts):
        raise RvError(f"{where}: 'artifacts' must be a list of workspace-relative paths")
    out = {
        "id": rid,
        "verification": verification,
        "title": str(d.get("title", "")).strip(),
        "mandatory": bool(mand),
        "acceptance": str(d.get("acceptance", "")).strip(),
        "fields": {str(k): str(v) for k, v in sorted(fields.items())},
        "source": str(d.get("source", where)),
    }
    if artifacts:
        out["artifacts"] = sorted(set(artifacts))
    return out


def load_requirements_source(path: Path, adapter: Adapter | None, display: str) -> list[dict]:
    """Load requirements from a JSON registry file or a TSV/CSV table."""
    if path.suffix.lower() == ".json":
        data = load_json(path)
        items = data.get("requirements") if isinstance(data, dict) else data
        if not isinstance(items, list):
            raise RvError(f"{display}: expected a 'requirements' list")
        if isinstance(data, dict) and data.get("schema") not in (None, REQ_SCHEMA):
            raise RvError(f"{display}: unsupported schema {data.get('schema')!r}")
        reqs = [normalise_requirement(r, f"{display}#requirements[{i}]") for i, r in enumerate(items)]
    else:
        if adapter is None:
            from .adapters import BUILTIN

            adapter = BUILTIN["generic-tsv"]
            if path.suffix.lower() == ".csv":
                adapter = Adapter(name="generic-csv", format="csv")
        raw = requirements_from_table(adapter, path.read_text(encoding="utf-8-sig"), display)
        reqs = [normalise_requirement(r, r["source"]) for r in raw]
    seen: set[str] = set()
    for r in reqs:
        if r["id"] in seen:
            raise RvError(f"{display}: duplicate requirement id {r['id']}")
        seen.add(r["id"])
    if not reqs:
        raise RvError(f"{display}: no requirements found")
    return reqs


def merge_requirements(existing: list[dict], new: list[dict], replace: bool) -> list[dict]:
    if replace:
        return sorted(new, key=lambda r: r["id"])
    by_id = {r["id"]: r for r in existing}
    for r in new:
        old = by_id.get(r["id"])
        if old is not None and {k: v for k, v in old.items() if k != "source"} != {
            k: v for k, v in r.items() if k != "source"
        }:
            raise RvError(f"requirement {r['id']} already registered with different content (use --replace)")
        by_id.setdefault(r["id"], r)
    return sorted(by_id.values(), key=lambda r: r["id"])


def load_checks_source(path: Path, assets_dest: Path, display: str) -> dict:
    """Validate a checks file and copy its declared assets into the workspace."""
    from .engines import spec_errors

    data = load_json(path)
    if not isinstance(data, dict) or data.get("schema") not in (None, CHECKS_SCHEMA):
        raise RvError(f"{display}: expected schema {CHECKS_SCHEMA}")
    checks = data.get("checks", {})
    if not isinstance(checks, dict):
        raise RvError(f"{display}: 'checks' must map requirement id -> list of checks")
    norm: dict[str, list[dict]] = {}
    for rid, items in sorted(checks.items()):
        check_id(rid, f"requirement id in {display}")
        if not isinstance(items, list) or not items:
            raise RvError(f"{display}: checks for {rid} must be a non-empty list")
        for i, spec in enumerate(items):
            errs = spec_errors(spec)
            if errs:
                raise RvError(f"{display}: checks[{rid}][{i}]: " + "; ".join(errs))
        norm[rid] = items
    assets: dict[str, str] = {}
    base = path.parent
    for rel in sorted(data.get("assets", [])):
        src = resolve_within(base, rel)
        if not src.is_file():
            raise RvError(f"{display}: asset {rel!r} not found")
        dst = resolve_within(assets_dest, rel)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        dst.chmod(0o644)
        assets[rel] = sha256_file(dst)
    return {"schema": CHECKS_SCHEMA, "checks": norm, "assets": assets}
