"""Requirement-level reconciliation of reviewer claims and independent results.

Rules (see models.CONSOLIDATED):

  independent PASS/FAIL, no opposite claim      -> VERIFIED_PASS / VERIFIED_FAIL
  independent PASS/FAIL, some claim opposite    -> CONTRADICTORY
  no claims                                     -> MISSING
  claims include both PASS and FAIL             -> CONTRADICTORY
  a PASS/FAIL claim with evidence problems      -> UNRESOLVED
  every claim PASS                              -> CLAIMED_PASS   (never VERIFIED_PASS)
  every claim FAIL                              -> CLAIMED_FAIL
  every claim NOT_APPLICABLE                    -> NOT_APPLICABLE
  claims only BLOCKED (and NOT_RUN)             -> BLOCKED
  anything else (e.g. PASS + BLOCKED, NOT_RUN)  -> UNRESOLVED

A reviewer-declared basis such as "VERIFIED" stays part of the claim.
"""

from __future__ import annotations

import hashlib
import re

from .engines import Context, get_engine
from .models import CONSOLIDATED
from .util import atomic_write_text, canonical_json, dump_json, sha256_file
from .validate import evidence_problems, validate_workspace
from .workspace import Workspace

RECON_SCHEMA = "rlt-rv/reconciliation/v1"
RESULTS_SCHEMA = "rlt-rv/independent/v1"


def run_independent(ws: Workspace, allow_exec: bool, only: set[str] | None = None) -> dict:
    checks = ws.checks()
    ctx = Context(workspace=ws.root, assets=ws.assets_dir, allow_exec=allow_exec, asset_hashes=checks.get("assets", {}))
    logs = ws.independent_dir / "logs"
    results: dict[str, dict] = {}
    for rid, items in sorted(checks.get("checks", {}).items()):
        if only and rid not in only:
            continue
        runs = []
        for i, spec in enumerate(items):
            eng = get_engine(spec["engine"])
            res = eng.run(spec, ctx)
            entry = {"engine": eng.name, "index": i, "status": res.status, "detail": res.detail}
            if spec.get("label"):
                entry["label"] = spec["label"]
            if res.log:
                safe = re.sub(r"[^A-Za-z0-9._-]", "_", rid)
                lp = logs / f"{safe}.{i}.{eng.name}.log"
                atomic_write_text(lp, res.log)
                entry["log"] = ws.rel(lp)
                entry["log_sha256"] = sha256_file(lp)
            runs.append(entry)
        st = [r["status"] for r in runs]
        if "FAIL" in st:
            agg = "FAIL"
        elif all(s == "PASS" for s in st):
            agg = "PASS"
        else:
            agg = "BLOCKED"
        results[rid] = {"status": agg, "runs": runs}
    doc = {"schema": RESULTS_SCHEMA, "allow_exec": allow_exec, "results": results}
    dump_json(doc, ws.independent_dir / "results.json")
    return doc


def _claim_view(c: dict) -> dict:
    problems = []
    for e in c["evidence"]:
        problems += [msg for code, sev, msg in evidence_problems(e) if sev == "error"]
    if c["status"] in ("PASS", "FAIL") and not c["evidence"]:
        problems.append("no evidence cited")
    if not c["status_valid"]:
        problems.append(f"invalid status {c['status_raw']!r}")
    return {
        "status": c["status"] if c["status_valid"] else "INVALID",
        "basis": c["basis"],
        "notes": c["notes"],
        "source": c["source"],
        "evidence": [
            {k: e.get(k) for k in ("ref", "kind", "path", "locator", "sha256", "integrity") if e.get(k) not in (None, "")}
            for e in c["evidence"]
        ],
        "evidence_problems": problems,
    }


def consolidate(independent: str, claims: dict[str, dict], reviewers: list[str]) -> tuple[str, list[str]]:
    status, issues = _consolidate(independent, claims, reviewers)
    if status in ("CONTRADICTORY", "UNRESOLVED", "BLOCKED") and claims:
        summary = ", ".join(f"{rv} {c['status']}" for rv, c in sorted(claims.items()))
        issues.insert(0, f"claims: {summary}")
        for rv, c in sorted(claims.items()):
            if c["status"] in ("BLOCKED", "NOT_RUN") and c["notes"]:
                issues.append(f"{rv} {c['status']}: {c['notes']}")
    return status, issues


def _consolidate(independent: str, claims: dict[str, dict], reviewers: list[str]) -> tuple[str, list[str]]:
    issues: list[str] = []
    statuses = {rv: c["status"] for rv, c in claims.items()}
    decisive = {s for s in statuses.values() if s in ("PASS", "FAIL")}
    for rv in reviewers:
        if rv not in claims:
            issues.append(f"{rv}: no claim")
    for rv, c in sorted(claims.items()):
        for p in c["evidence_problems"]:
            issues.append(f"{rv}: {p}")

    if independent in ("PASS", "FAIL"):
        opposite = "FAIL" if independent == "PASS" else "PASS"
        against = sorted(rv for rv, s in statuses.items() if s == opposite)
        if against:
            issues.append(f"independent result {independent} contradicts claim {opposite} from {', '.join(against)}")
            return "CONTRADICTORY", issues
        return f"VERIFIED_{independent}", issues
    if independent == "BLOCKED":
        issues.append("independent check blocked")
    if not claims:
        return "MISSING", issues
    if decisive == {"PASS", "FAIL"}:
        return "CONTRADICTORY", issues
    if any(c["evidence_problems"] for c in claims.values() if c["status"] in ("PASS", "FAIL", "INVALID")):
        return "UNRESOLVED", issues
    sts = set(statuses.values())
    if sts == {"PASS"}:
        return "CLAIMED_PASS", issues
    if sts == {"FAIL"}:
        return "CLAIMED_FAIL", issues
    if sts == {"NOT_APPLICABLE"}:
        return "NOT_APPLICABLE", issues
    if "BLOCKED" in sts and sts <= {"BLOCKED", "NOT_RUN"}:
        return "BLOCKED", issues
    return "UNRESOLVED", issues


def reconcile(ws: Workspace, allow_exec: bool = False, run_checks: bool = True) -> dict:
    findings = validate_workspace(ws)
    if run_checks:
        indep = run_independent(ws, allow_exec)
    else:
        p = ws.independent_dir / "results.json"
        from .util import load_json

        indep = load_json(p) if p.is_file() else {"schema": RESULTS_SCHEMA, "allow_exec": False, "results": {}}
    reqs = ws.requirements()
    reviewers = ws.reviewers()
    subs = {rv: ws.submission(rv) for rv in reviewers}
    claims_by_req: dict[str, dict[str, dict]] = {}
    for rv, sub in subs.items():
        seen = set()
        for c in sub["claims"]:
            if c["requirement"] in seen:
                continue  # duplicates reported by validation; first claim wins
            seen.add(c["requirement"])
            claims_by_req.setdefault(c["requirement"], {})[rv] = _claim_view(c)

    rows = []
    for r in reqs:
        rid = r["id"]
        ind = indep["results"].get(rid, {"status": "NOT_CHECKED", "runs": []})
        claims = claims_by_req.get(rid, {})
        status, issues = consolidate(ind["status"], claims, reviewers)
        rows.append(
            {
                "id": rid,
                "title": r.get("title", ""),
                "mandatory": r.get("mandatory", True),
                "consolidated": status,
                "independent": ind,
                "claims": claims,
                "coverage": f"{len(claims)}/{len(reviewers)}",
                "issues": issues,
            }
        )
    unknown = sorted(
        {(rv, c["requirement"]) for rv, s in subs.items() for c in s["claims"] if c["requirement"] not in {r["id"] for r in reqs}}
    )
    counts = {s: 0 for s in CONSOLIDATED}
    for row in rows:
        counts[row["consolidated"]] += 1
    inputs = {
        "requirements_sha256": sha256_file(ws.requirements_file),
        "checks_sha256": sha256_file(ws.checks_file) if ws.checks_file.is_file() else None,
        "independent_sha256": sha256_file(ws.independent_dir / "results.json") if (ws.independent_dir / "results.json").is_file() else None,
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
        "counts": counts,
        "requirements": rows,
        "unregistered_claims": [{"reviewer": rv, "requirement": rid} for rv, rid in unknown],
        "validation": findings,
    }
    dump_json(doc, ws.reports_dir / "reconciliation.json")
    write_matrix(ws, doc)
    return doc


def _cell(c: dict | None) -> str:
    if c is None:
        return "—"
    s = c["status"]
    if c["evidence_problems"]:
        s += "!"
    return s


def write_matrix(ws: Workspace, doc: dict) -> None:
    rvs = doc["reviewers"]
    head = ["requirement", "mandatory", *[f"claim:{r}" for r in rvs], "independent", "consolidated"]
    lines = ["\t".join(head)]
    md = ["| Requirement | Mandatory | " + " | ".join(f"{r} (claim)" for r in rvs) + " | Independent | Consolidated |",
          "|" + "---|" * (len(rvs) + 4)]
    for row in doc["requirements"]:
        cells = [_cell(row["claims"].get(r)) for r in rvs]
        mand = "yes" if row["mandatory"] else "no"
        lines.append("\t".join([row["id"], mand, *cells, row["independent"]["status"], row["consolidated"]]))
        md.append(f"| {row['id']} | {mand} | " + " | ".join(cells) + f" | {row['independent']['status']} | **{row['consolidated']}** |")
    atomic_write_text(ws.reports_dir / "matrix.tsv", "\n".join(lines) + "\n")
    legend = "\n\n`!` marks a claim whose cited evidence has a problem; `—` marks no claim.\n"
    atomic_write_text(ws.reports_dir / "matrix.md", "\n".join(md) + legend)
