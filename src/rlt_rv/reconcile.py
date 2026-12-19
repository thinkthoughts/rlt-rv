"""Requirement-level reconciliation of reviewer claims and independent results.

I/O and bookkeeping live here; every decision is delegated to the pure
functions in :mod:`rlt_rv.semantics` (``aggregate``, ``effective_independent``,
``decide``, ``overall``). Each consolidated verdict carries a machine-readable
``explanation`` naming the rules that produced it and their inputs.

Independent-check modes
-----------------------
run     execute every registered check (default)
cached  reuse a cached PASS/FAIL whose binding is unchanged; execute the rest
none    execute nothing; reuse results whose binding is unchanged, mark the rest STALE

Provenance
----------
Each run is ``executed`` (run by this reconcile), ``cached`` (read back from
independent/results.json with an unchanged binding and an intact record
digest; cached records carry no authentication) or ``stale``. A requirement
whose result rests on any cached run has evidence basis ``cached``; overall
VERIFIED requires fresh execution (gate G8).
"""

from __future__ import annotations

import hashlib
import re

from . import binding as bnd
from .engines import Context, check_kind, get_engine
from .models import CONSOLIDATED
from .semantics import (
    DECISION_TABLE,
    EFFECTIVE_TABLE,
    ReqFacts,
    aggregate,
    decide,
    effective_independent,
    overall,
    profile,
)
from .util import HEX64_RE, RvError, atomic_write_text, canonical_json, dump_json, load_json, sha256_file
from .validate import evidence_problems, validate_workspace
from .workspace import Workspace

RECON_SCHEMA = "rlt-rv/reconciliation/v2"
RESULTS_SCHEMA = "rlt-rv/independent/v2"
MODES = ("run", "cached", "none")
_RULE_TEXT = {r.id: r.when for r in DECISION_TABLE + EFFECTIVE_TABLE}


def _load_previous(ws: Workspace) -> dict:
    p = ws.independent_dir / "results.json"
    if p.is_file():
        doc = load_json(p)
        if doc.get("schema") == RESULTS_SCHEMA:
            return doc.get("results", {})
    return {}


def record_digest(run: dict) -> str:
    """Digest of a stored run record (detects altered or truncated cache entries)."""
    keep = {k: run.get(k) for k in ("index", "engine", "kind", "status", "detail", "binding", "log_sha256", "evidence")}
    return bnd.digest(keep)


def _execute(ws: Workspace, rid: str, i: int, spec: dict, ctx: Context) -> dict:
    eng = get_engine(spec["engine"])
    evidence = None
    try:
        res = eng.run(spec, ctx)
        status, detail, log, evidence = res.status, res.detail, res.log, res.evidence
        if status not in ("PASS", "FAIL", "BLOCKED"):
            status, detail = "BLOCKED", f"engine returned unknown status {res.status!r}"
    except Exception as exc:  # an engine fault never becomes a result
        status, detail, log = "BLOCKED", f"engine error: {type(exc).__name__}: {exc}", ""
    entry = {"status": status, "detail": detail}
    if evidence:
        entry["evidence"] = evidence
    if log:
        safe = re.sub(r"[^A-Za-z0-9._-]", "_", rid)
        lp = ws.independent_dir / "logs" / f"{safe}.{i}.{eng.name}.log"
        atomic_write_text(lp, log)
        entry["log"] = ws.rel(lp)
        entry["log_sha256"] = sha256_file(lp)
    return entry


def run_independent(ws: Workspace, allow_exec: bool, mode: str = "run") -> dict:
    if mode not in MODES:
        raise ValueError(mode)
    checks = ws.checks()
    assets = checks.get("assets", {})
    ctx = Context(workspace=ws.root, assets=ws.assets_dir, allow_exec=allow_exec, asset_hashes=assets)
    reqs = {r["id"]: r for r in ws.requirements()}
    previous = _load_previous(ws)
    results: dict[str, dict] = {}
    for rid, items in sorted(checks.get("checks", {}).items()):
        req = reqs.get(rid)
        if req is None:
            continue  # reported by validation as CHECK_UNKNOWN_REQUIREMENT
        old_runs = {r.get("index"): r for r in previous.get(rid, {}).get("runs", [])}
        runs = []
        for i, spec in enumerate(items):
            eng = get_engine(spec["engine"])
            b = bnd.compute(ws, req, spec, assets, ctx)
            old = old_runs.get(i)
            changed = bnd.differences(old.get("binding") if old else None, b)
            if old is not None and not changed and old.get("record_sha256") != record_digest(old):
                changed = ["cached record altered (record digest mismatch)"]
            base = {"engine": eng.name, "index": i, "kind": check_kind(eng, spec), "binding": b}
            if spec.get("label"):
                base["label"] = spec["label"]
            reusable = not changed and old is not None
            if mode == "none" or (mode == "cached" and reusable and old["status"] in ("PASS", "FAIL")):
                if reusable:
                    entry = {k: old[k] for k in ("status", "detail", "log", "log_sha256", "evidence") if k in old}
                    entry["provenance"] = "cached"
                    entry["authenticated"] = False
                else:
                    entry = {"status": "STALE", "detail": "result invalidated: " + "; ".join(changed), "provenance": "stale"}
            else:
                entry = _execute(ws, rid, i, spec, ctx)
                entry["provenance"] = "executed"
            run = {**base, **entry}
            run["record_sha256"] = record_digest(run)
            runs.append(run)
        results[rid] = {"runs": runs}
    doc = {"schema": RESULTS_SCHEMA, "allow_exec": allow_exec, "mode": mode, "results": results}
    if mode != "none":
        dump_json({k: v for k, v in doc.items() if k != "mode"}, ws.independent_dir / "results.json")
    return doc


# --------------------------------------------------------------------------- roster binding (RLT-SDK-004B, B2)

BINDING_SCOPE = ("requirements/requirements.json and requirements/checks.json, as read once at the start of this "
                 "reconciliation; check assets are bound through the digests the checks registry records")
BINDING_MEANING = {"BOUND": "every registry present was pinned by an independently supplied digest",
                   "PARTIAL": "some registry present was not pinned: this reconciliation is not independently roster-bound"}


def bind_roster(ws: Workspace, expect_requirements: str | None = None, expect_checks: str | None = None) -> dict:
    """Pin the registries to independently supplied SHA-256 digests before anything else reads them.

    Each registry is read once; its bytes are checked against the pin, parsed strictly and validated, and then
    served by `ws` for the rest of the reconciliation, so the bytes interpreted are the bytes pinned. Any
    mismatch, malformed pin, absent registry or invalid pinned roster is a refusal (RvError, CLI exit 2) raised
    before any check runs or any cached result is read."""
    from .requirements import CHECKS_SCHEMA, REQ_SCHEMA, normalise_requirement
    from .strictjson import loads

    if expect_requirements is None and expect_checks is None:
        raise RvError("ROSTER_PIN_MALFORMED: no pin given")
    for name, pin in (("requirements", expect_requirements), ("checks", expect_checks)):
        if pin is not None and not HEX64_RE.fullmatch(pin):
            raise RvError(f"ROSTER_PIN_MALFORMED: --expect-{name} must be 64 lowercase hexadecimal digits, got {pin!r}")
    entries = {}
    for name, pin, path in (("requirements", expect_requirements, ws.requirements_file), ("checks", expect_checks, ws.checks_file)):
        if pin is None:
            continue
        if not path.is_file() or path.is_symlink():
            raise RvError(f"ROSTER_ABSENT: --expect-{name} given, but {ws.rel(path)} is not a regular file")
        data = path.read_bytes()
        observed = hashlib.sha256(data).hexdigest()
        if observed != pin:
            raise RvError(f"ROSTER_MISMATCH: {ws.rel(path)} has SHA-256 {observed}; the independently supplied pin is {pin}")
        try:
            doc = loads(data)
        except ValueError as exc:
            raise RvError(f"ROSTER_INVALID: {ws.rel(path)}: invalid JSON ({exc})") from None
        if name == "requirements":
            if not isinstance(doc, dict) or doc.get("schema") != REQ_SCHEMA or not isinstance(doc.get("requirements"), list):
                raise RvError(f"ROSTER_INVALID: {ws.rel(path)} is not an {REQ_SCHEMA} registry")
            seen: set = set()
            for i, r in enumerate(doc["requirements"]):
                n = normalise_requirement(r, f"{ws.rel(path)}#requirements[{i}]")
                if n["id"] in seen:
                    raise RvError(f"ROSTER_INVALID: {ws.rel(path)} registers requirement {n['id']} twice")
                seen.add(n["id"])
            if not seen:
                raise RvError(f"ROSTER_INVALID: {ws.rel(path)} registers no requirement")
        elif not isinstance(doc, dict) or doc.get("schema") != CHECKS_SCHEMA or not isinstance(doc.get("checks"), dict) \
                or not isinstance(doc.get("assets", {}), dict):
            raise RvError(f"ROSTER_INVALID: {ws.rel(path)} is not an {CHECKS_SCHEMA} registry")
        entries[name] = {"doc": doc, "sha256": observed}
    ws.pinned.update(entries)
    checks_present = "checks" in entries or ws.checks_file.is_file()
    status = "BOUND" if "requirements" in entries and ("checks" in entries or not checks_present) else "PARTIAL"
    return {
        "status": status,
        "meaning": BINDING_MEANING[status],
        "scope": BINDING_SCOPE,
        "requirements": {"pinned": "requirements" in entries, "expected": expect_requirements,
                         "observed": ws.registry_sha256("requirements") if ws.requirements_file.is_file() or "requirements" in entries else None},
        "checks": {"pinned": "checks" in entries, "present": checks_present, "expected": expect_checks,
                   "observed": ws.registry_sha256("checks") if checks_present else None},
    }


def corresponds(req: dict, run: dict) -> bool:
    """An integrity check corresponds to an integrity requirement when it is an
    integrity check whose bound inputs include every artifact the requirement declares."""
    arts = req.get("artifacts") or []
    bound = set((run.get("binding") or {}).get("inputs", {}))
    return run.get("kind") == "integrity" and bool(arts) and set(arts) <= bound


# --------------------------------------------------------------------------- claims


def claim_views(sub: dict) -> dict[str, dict]:
    """Per-requirement claim view for one submission. Duplicate claims become INVALID."""
    grouped: dict[str, list[dict]] = {}
    for c in sub["claims"]:
        grouped.setdefault(c["requirement"], []).append(c)
    out = {}
    for rid, cs in grouped.items():
        c = cs[0]
        problems = []
        for e in c["evidence"]:
            problems += [msg for code, sev, msg in evidence_problems(e) if sev == "error"]
        if c["status"] in ("PASS", "FAIL") and not c["evidence"]:
            problems.append("no evidence cited")
        status = c["status"] if c["status_valid"] else "INVALID"
        if not c["status_valid"]:
            problems.append(f"invalid status {c['status_raw']!r}")
        if len(cs) > 1:
            status = "INVALID"
            problems.append(f"{len(cs)} claims for this requirement ({', '.join(x['status_raw'] for x in cs)}; {', '.join(x['source'] for x in cs)})")
        out[rid] = {
            "status": status,
            "basis": c["basis"],
            "notes": c["notes"],
            "source": c["source"],
            "evidence": [
                {k: e.get(k) for k in ("ref", "kind", "path", "locator", "sha256", "integrity") if e.get(k) not in (None, "")}
                for e in c["evidence"]
            ],
            "evidence_problems": problems,
        }
    return out


def _issues(verdict: str, claims: dict[str, dict], reviewers: list[str], ind: dict) -> list[str]:
    issues: list[str] = []
    if verdict in ("CONTRADICTORY", "UNRESOLVED", "BLOCKED") and claims:
        issues.append("claims: " + ", ".join(f"{rv} {c['status']}" for rv, c in sorted(claims.items())))
    if verdict == "CONTRADICTORY" and ind["status"] in ("PASS", "FAIL"):
        opp = "FAIL" if ind["status"] == "PASS" else "PASS"
        against = sorted(rv for rv, c in claims.items() if c["status"] == opp)
        issues.append(f"independent result {ind['status']} contradicts claim {opp} from {', '.join(against)}")
    for rv in reviewers:
        if rv not in claims:
            issues.append(f"{rv}: no claim")
    for rv, c in sorted(claims.items()):
        for p in c["evidence_problems"]:
            issues.append(f"{rv}: {p}")
        if c["status"] in ("BLOCKED", "NOT_RUN") and c["notes"]:
            issues.append(f"{rv} {c['status']}: {c['notes']}")
    for r in ind["runs"]:
        if r["status"] != "PASS":
            issues.append(f"independent {r['kind']} check {r['engine']}[{r['index']}] {r['status']}: {r['detail']}")
    for r in ind["runs"]:
        if r.get("corresponds") is False:
            issues.append(f"integrity check {r['engine']}[{r['index']}] binds none or only part of the requirement's declared artifacts; excluded")
        if r.get("provenance") == "cached":
            issues.append(f"check {r['engine']}[{r['index']}] result is cached (unauthenticated), not freshly executed")
    if ind["status"] == "NOT_CHECKED":
        if ind["required"] == "semantic" and ind["integrity"] != "NOT_CHECKED":
            issues.append("integrity checks only; a semantic check is required to establish this requirement")
        elif ind["required"] == "integrity" and ind["semantic"] != "NOT_CHECKED":
            issues.append("semantic checks only; an integrity requirement needs a corresponding integrity check")
        elif not ind["runs"]:
            issues.append("no independent check registered")
    return issues


# --------------------------------------------------------------------------- reconcile


def reconcile(ws: Workspace, allow_exec: bool = False, mode: str = "run", roster_binding: dict | None = None) -> dict:
    """`roster_binding` is the record returned by :func:`bind_roster` for this same `ws` (RLT-SDK-004B); without
    it the reconciliation is the legacy, unpinned one and its document carries no binding."""
    findings = validate_workspace(ws)
    indep = run_independent(ws, allow_exec, mode)
    reqs = ws.requirements()
    req_ids = {r["id"] for r in reqs}
    reviewers = ws.reviewers()
    subs = {rv: ws.submission(rv) for rv in reviewers}
    by_req: dict[str, dict[str, dict]] = {}
    for rv, sub in subs.items():
        for rid, view in claim_views(sub).items():
            by_req.setdefault(rid, {})[rv] = view

    rows, facts = [], []
    for r in reqs:
        rid = r["id"]
        required = r.get("verification", "semantic")
        runs = indep["results"].get(rid, {}).get("runs", [])
        for x in runs:
            if required == "integrity" and x["kind"] == "integrity":
                x["corresponds"] = corresponds(r, x)
        if required == "integrity":
            used = [x for x in runs if x["kind"] == "integrity" and x["corresponds"]]
            i_out = aggregate(x["status"] for x in used)
            s_out = aggregate(x["status"] for x in runs if x["kind"] == "semantic")
        else:
            used = runs
            i_out = aggregate(x["status"] for x in runs if x["kind"] == "integrity")
            s_out = aggregate(x["status"] for x in runs if x["kind"] == "semantic")
        eff, erule = effective_independent(required, i_out, s_out)
        fresh = all(x.get("provenance") == "executed" for x in used)
        basis = "none" if not used else ("fresh" if fresh else "cached")
        claims = by_req.get(rid, {})
        prof = profile((c["status"], bool(c["evidence_problems"])) for c in claims.values())
        verdict, drule = decide(eff, prof)
        if required == "integrity":
            has_required = any(x["kind"] == "integrity" and x.get("corresponds") for x in runs)
        else:
            has_required = any(x["kind"] == "semantic" for x in runs)
        stale = any(x["status"] == "STALE" for x in used)
        ind = {"status": eff, "required": required, "integrity": i_out, "semantic": s_out, "runs": runs}
        rows.append(
            {
                "id": rid,
                "title": r.get("title", ""),
                "mandatory": r.get("mandatory", True),
                "consolidated": verdict,
                "independent": ind,
                "claims": claims,
                "coverage": f"{len(claims)}/{len(reviewers)}",
                "evidence_basis": basis,
                "issues": _issues(verdict, claims, reviewers, ind),
                "explanation": {
                    "verdict": verdict,
                    "rule": drule,
                    "rule_text": _RULE_TEXT[drule],
                    "independent": {
                        "required": required,
                        "integrity": i_out,
                        "semantic": s_out,
                        "effective": eff,
                        "rule": erule,
                        "rule_text": _RULE_TEXT[erule],
                        "run_statuses": [f"{x['kind']}:{x['status']}" for x in runs],
                    },
                    "claim_profile": prof.to_dict(),
                    "claims": {rv: {"status": c["status"], "evidence_defective": bool(c["evidence_problems"])} for rv, c in sorted(claims.items())},
                    "has_required_check": has_required,
                    "stale": stale,
                    "evidence_basis": basis,
                },
            }
        )
        facts.append(ReqFacts(rid, r.get("mandatory", True), verdict, has_required, stale, fresh))

    unknown = sorted({(rv, c["requirement"]) for rv, s in subs.items() for c in s["claims"] if c["requirement"] not in req_ids})
    errors = sum(f["severity"] == "error" for f in findings)
    verdict_all = overall(facts, len(unknown), errors)
    counts = {s: 0 for s in CONSOLIDATED}
    for row in rows:
        counts[row["consolidated"]] += 1
    results_file = ws.independent_dir / "results.json"
    inputs = {
        "requirements_sha256": ws.registry_sha256("requirements"),
        "checks_sha256": ws.registry_sha256("checks"),
        "independent_sha256": hashlib.sha256(canonical_json(indep["results"]).encode()).hexdigest(),
        "submissions": {
            rv: {"source": s["source"]["name"], "archive_sha256": s["source"]["sha256"], "tree_sha256": s["tree_sha256"], "adapter": s["adapter"]["name"]}
            for rv, s in subs.items()
        },
    }
    inputs["digest"] = hashlib.sha256(canonical_json(inputs).encode()).hexdigest()
    doc = {
        "schema": RECON_SCHEMA,
        "title": ws.config.get("title", ""),
        "reviewers": reviewers,
        "inputs": inputs,
        "allow_exec": indep.get("allow_exec", False),
        "independent_mode": mode,
        "results_file_present": results_file.is_file(),
        "counts": counts,
        "overall": verdict_all,
        "requirements": rows,
        "unregistered_claims": [{"reviewer": rv, "requirement": rid} for rv, rid in unknown],
        "validation": findings,
    }
    if roster_binding is not None:
        doc["roster_binding"] = roster_binding
    dump_json(doc, ws.reports_dir / "reconciliation.json")
    write_matrix(ws, doc)
    return doc


def _cell(c: dict | None) -> str:
    if c is None:
        return "—"
    return c["status"] + ("!" if c["evidence_problems"] else "")


def write_matrix(ws: Workspace, doc: dict) -> None:
    rvs = doc["reviewers"]
    head = ["requirement", "mandatory", *[f"claim:{r}" for r in rvs], "integrity", "semantic", "independent", "consolidated", "rule"]
    lines = ["\t".join(head)]
    md = [
        "| Requirement | Mandatory | " + " | ".join(f"{r} (claim)" for r in rvs) + " | Integrity | Semantic | Independent | Consolidated | Rule |",
        "|" + "---|" * (len(rvs) + 7),
    ]
    for row in doc["requirements"]:
        cells = [_cell(row["claims"].get(r)) for r in rvs]
        mand = "yes" if row["mandatory"] else "no"
        ind = row["independent"]
        rule = f"{row['explanation']['independent']['rule']}/{row['explanation']['rule']}"
        lines.append("\t".join([row["id"], mand, *cells, ind["integrity"], ind["semantic"], ind["status"], row["consolidated"], rule]))
        md.append(f"| {row['id']} | {mand} | " + " | ".join(cells) + f" | {ind['integrity']} | {ind['semantic']} | {ind['status']} | **{row['consolidated']}** | {rule} |")
    atomic_write_text(ws.reports_dir / "matrix.tsv", "\n".join(lines) + "\n")
    legend = "\n\n`!` marks a claim whose cited evidence has a problem; `—` marks no claim. Rule = effective-independent rule / decision rule (see docs/DECISION_TABLE.md).\n"
    atomic_write_text(ws.reports_dir / "matrix.md", "\n".join(md) + legend)
