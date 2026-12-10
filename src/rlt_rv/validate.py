"""Structural and integrity validation of a workspace."""

from __future__ import annotations

import hashlib

from .engines import check_inputs, check_kind, get_engine, spec_errors
from .integrity import manifest
from .util import RvError, canonical_json, sha256_file, walk_files
from .workspace import Workspace

SEV_ORDER = {"error": 0, "warning": 1, "info": 2}


def _f(sev: str, code: str, scope: str, message: str, requirement: str | None = None) -> dict:
    d = {"severity": sev, "code": code, "scope": scope, "message": message}
    if requirement:
        d["requirement"] = requirement
    return d


def validate_workspace(ws: Workspace) -> list[dict]:
    out: list[dict] = []
    reqs = ws.requirements()
    req_ids = {r["id"] for r in reqs}
    mandatory = {r["id"] for r in reqs if r.get("mandatory", True)}
    if not reqs:
        out.append(_f("error", "NO_REQUIREMENTS", "requirements", "no requirements registered (rlt-rv import requirements ...)"))

    checks = ws.checks()
    by_id = {r["id"]: r for r in reqs}
    for r in reqs:
        if r.get("verification") == "integrity" and not r.get("artifacts"):
            out.append(_f("error", "INTEGRITY_ARTIFACTS_UNDECLARED", "requirements",
                          f"integrity requirement {r['id']} declares no artifacts; no check can correspond to it", r["id"]))
    for rid, items in sorted(checks.get("checks", {}).items()):
        if rid not in req_ids:
            out.append(_f("error", "CHECK_UNKNOWN_REQUIREMENT", "checks", f"checks registered for unknown requirement {rid}", rid))
        req = by_id.get(rid, {})
        for i, spec in enumerate(items):
            errs = spec_errors(spec)
            for e in errs:
                out.append(_f("error", "CHECK_INVALID", "checks", f"{rid}[{i}]: {e}", rid))
            if errs or req.get("verification") != "integrity":
                continue
            eng = get_engine(spec["engine"])
            if check_kind(eng, spec) != "integrity":
                out.append(_f("error", "CHECK_KIND_MISMATCH", "checks",
                              f"{rid}[{i}]: semantic check registered for an integrity requirement (it can never establish it)", rid))
            elif not set(req.get("artifacts", [])) <= set(check_inputs(eng, spec)):
                out.append(_f("warning", "CHECK_NOT_CORRESPONDING", "checks",
                              f"{rid}[{i}]: integrity check binds {check_inputs(eng, spec)}, not every declared artifact {req.get('artifacts', [])}", rid))
    for rel, digest in sorted(checks.get("assets", {}).items()):
        p = ws.assets_dir / rel
        if not p.is_file() or sha256_file(p) != digest:
            out.append(_f("error", "ASSET_TAMPERED", "checks", f"check asset {rel} missing or modified since registration"))

    reviewers = ws.reviewers()
    if not reviewers:
        out.append(_f("warning", "NO_SUBMISSIONS", "submissions", "no submissions imported"))
    for rv in reviewers:
        out.extend(validate_submission(ws, rv, req_ids, mandatory))
    return sorted(out, key=lambda d: (SEV_ORDER[d["severity"]], d["scope"], d.get("requirement", ""), d["code"], d["message"]))


def validate_submission(ws: Workspace, rv: str, req_ids: set[str], mandatory: set[str]) -> list[dict]:
    out: list[dict] = []
    scope = f"submission:{rv}"
    sub = ws.submission(rv)
    sdir = ws.submission_dir(rv)
    files_dir = sdir / "files"

    # workspace pin: re-hash everything against the import manifest
    current = walk_files(files_dir)
    recorded = sub["manifest"]
    if set(current) != set(recorded):
        extra = sorted(set(current) - set(recorded))
        gone = sorted(set(recorded) - set(current))
        out.append(_f("error", "WORKSPACE_TAMPERED", scope, f"file set changed since import (added {extra}, removed {gone})"))
    now = manifest(files_dir, sorted(set(current) & set(recorded)))
    changed = sorted(f for f in now if now[f]["sha256"] != recorded[f]["sha256"])
    if changed:
        out.append(_f("error", "WORKSPACE_TAMPERED", scope, f"files modified since import: {changed}"))
    if hashlib.sha256(canonical_json(recorded).encode()).hexdigest() != sub["tree_sha256"]:
        out.append(_f("error", "WORKSPACE_TAMPERED", scope, "manifest digest differs from tree_sha256"))
    src = sub["source"]
    if src.get("copy"):
        p = sdir / src["copy"]
        if not p.is_file() or sha256_file(p) != src["sha256"]:
            out.append(_f("error", "ARCHIVE_TAMPERED", scope, f"pinned archive copy {src['copy']} missing or modified"))
    if src.get("pinned_sha256"):
        out.append(_f("info", "ARCHIVE_PINNED", scope, f"archive sha256 matched the pinned digest {src['pinned_sha256'][:16]}…"))
    else:
        out.append(_f("info", "ARCHIVE_UNPINNED", scope, f"archive imported without an expected digest; recorded {str(src.get('sha256') or sub['tree_sha256'])[:16]}…"))

    for pf in sub.get("parse_findings", []):
        if pf["severity"] in ("error", "warning"):
            out.append(_f(pf["severity"], pf["code"], scope, pf["message"], pf.get("requirement")))

    # embedded checksum lists
    for cl in sub.get("checksum_lists", []):
        for p in cl["mismatch"]:
            out.append(_f("error", "CHECKSUM_MISMATCH", scope, f"{p}: sha256 differs from {cl['list']}"))
        for p in cl["missing"]:
            out.append(_f("error", "CHECKSUM_LISTED_MISSING", scope, f"{p}: listed in {cl['list']} but absent"))
        for p in cl["unsafe"]:
            out.append(_f("error", "CHECKSUM_UNSAFE_PATH", scope, f"{cl['list']}: unsafe path {p!r}"))
        if cl["unparsed_lines"]:
            out.append(_f("warning", "CHECKSUM_UNPARSED", scope, f"{cl['list']}: unparsed lines {cl['unparsed_lines']}"))
    if not sub.get("checksum_lists"):
        out.append(_f("warning", "NO_CHECKSUM_LIST", scope, "submission carries no embedded checksum list"))

    seen: dict[str, str] = {}
    for c in sub["claims"]:
        rid = c["requirement"]
        if rid in seen:
            out.append(_f("error", "DUPLICATE_CLAIM", scope, f"{rid} claimed twice ({seen[rid]}, {c['source']})", rid))
            continue
        seen[rid] = c["source"]
        if rid not in req_ids:
            out.append(_f("error", "UNKNOWN_REQUIREMENT", scope, f"claim for unregistered requirement {rid} ({c['source']})", rid))
        if not c["status_valid"]:
            out.append(_f("error", "INVALID_STATUS", scope, f"{rid}: status {c['status_raw']!r} not in PASS/FAIL/BLOCKED/NOT_RUN/NOT_APPLICABLE", rid))
        if c["status"] in ("PASS", "FAIL") and not c["evidence"]:
            out.append(_f("error", "EVIDENCE_REQUIRED", scope, f"{rid}: {c['status']} claim cites no evidence", rid))
        for e in c["evidence"]:
            for code, sev, msg in evidence_problems(e):
                out.append(_f(sev, code, scope, f"{rid}: {msg}", rid))
    for rid in sorted(mandatory - set(seen)):
        out.append(_f("warning", "MISSING_CLAIM", scope, f"no claim for mandatory requirement {rid}", rid))
    return out


def evidence_problems(e: dict) -> list[tuple[str, str, str]]:
    """(code, severity, message) for one resolved evidence reference."""
    k = e["kind"]
    if k == "unresolved":
        return [("EVIDENCE_UNRESOLVED", "error", f"evidence {e['ref']!r} does not resolve to a submitted file")]
    if k == "ambiguous":
        return [("EVIDENCE_AMBIGUOUS", "error", f"evidence {e['ref']!r} matches several files {e['candidates']}")]
    if k == "unsafe":
        return [("EVIDENCE_UNSAFE", "error", f"evidence {e['ref']!r} is an unsafe path")]
    if k == "file" and e.get("integrity") == "mismatch":
        return [("EVIDENCE_HASH_MISMATCH", "error", f"evidence {e['path']} fails its embedded sha256")]
    if k == "file" and e.get("integrity") == "unlisted":
        return [("EVIDENCE_UNLISTED", "info", f"evidence {e['path']} is outside every embedded checksum list")]
    return []
