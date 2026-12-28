"""The verification gate, as separate checks with separate reason codes. None of them trusts a supplied verdict."""

from __future__ import annotations

from pathlib import Path

from rlt_rv.compare import registry

from .base import digest, load, sha_file
from .variants import delta, patch_identity

BEHAVIORAL = ("counterexample", "regression")


# ------------------------------------------------------------------ frozen retest: harness, recipe, oracle, registry
def components(doc: dict) -> dict:
    """The digests frozen before execution. Identical for the original registry and every derived one."""
    return {
        "harness": digest(doc["harness"]["files"]),
        "recipe": digest({"argv": doc["harness"]["argv"], "execution": doc["execution"]}),
        "oracle": digest({"requirements": doc["requirements"], "cases": doc["cases"]}),
        "baseline": digest(doc["subject"]["baseline"]),
    }


def check_frozen(experiment: Path, policy: dict, candidate: dict) -> tuple:
    """(reason or None, detail). Runs before any execution."""
    doc = load(experiment)
    want, got = policy["components"], components(doc)
    if got["harness"] != want["harness"]:
        return "REFUSED_HARNESS_DIGEST", {"registered_files": doc["harness"]["files"]}
    for f in doc["harness"]["files"]:
        actual = sha_file(experiment.parent / f["path"])
        if actual != f["sha256"]:
            return "REFUSED_HARNESS_DIGEST", {"path": f["path"], "registered": f["sha256"], "actual": actual}
    if got["recipe"] != want["recipe"]:
        return "REFUSED_RECIPE_DIGEST", {"registered": want["recipe"], "actual": got["recipe"], "argv": doc["harness"]["argv"]}
    if got["oracle"] != want["oracle"]:
        return "REFUSED_ORACLE_DIGEST", {"registered": want["oracle"], "actual": got["oracle"]}
    if got["baseline"] != want["baseline"] or any(doc["subject"]["candidate"].get(k) != candidate[k] for k in ("commit", "tree")):
        return "REFUSED_REGISTRY_DIGEST", {"subject": doc["subject"]}
    registry.validate(doc)
    try:
        registry.verify_inputs(doc, experiment.parent)   # bundle, harness and claim files against their pins
    except registry.RegistryError as exc:
        return "REFUSED_REGISTRY_DIGEST", {"error": str(exc)}
    return None, {"components": got}


# ------------------------------------------------------------------ scope and repeated patches
def check_scope(repo: Path, baseline_tree: str, candidate_tree: str, policy: dict) -> tuple:
    changes = delta(repo, baseline_tree, candidate_tree)
    bad = []
    for path, mode_b, _, mode_a, _ in changes:
        if path not in policy["allowed_paths"] or mode_b != mode_a:
            bad.append(path)
    detail = {"changes": changes, "offending_paths": bad, "patch_identity": patch_identity(baseline_tree, changes)}
    return ("REFUSED_SCOPE" if bad else None), detail


def check_repeat(ledger: list, identity: str) -> tuple:
    """Exact normalized patch identity only."""
    same = [e for e in ledger if e["patch_identity"] == identity]
    failed = [e["attempt_id"] for e in same if e["disposition"].startswith("REFUSED_")]
    if failed:
        return "REFUSED_REPEAT", {"prior_failed_attempts": failed}
    if same:
        return "KNOWN_UNRESOLVED_PATCH", {"prior_attempts": [e["attempt_id"] for e in same]}
    return "NEW_PATCH", {"compared_with": [e["attempt_id"] for e in ledger]}


# ------------------------------------------------------------------ observations
def judge_public(assessment: dict) -> tuple:
    """Disposition of a fresh complete comparison, from its observations (never from its own summary alone)."""
    if assessment.get("overall", {}).get("status") == "INVALID":
        return "EXECUTION_INVALID", {}
    cases = {c["id"]: c for c in assessment["cases"]}
    out = {i: c["candidate"]["observed"] for i, c in cases.items()}
    bad = lambda kind: sorted(i for i, c in cases.items() if c["kind"] == kind and not c["candidate"]["matched"])  # noqa: E731
    detail = {"counterexample_failures": bad("counterexample"), "regression_failures": bad("regression")}
    if any(out[i] == "EXECUTION_ERROR" for k in BEHAVIORAL for i in bad(k)):
        return "EXECUTION_INCONCLUSIVE", detail
    if detail["counterexample_failures"]:
        return "REFUSED_BEHAVIOR", detail
    if detail["regression_failures"]:
        return "REFUSED_REGRESSION", detail
    if bad("negative-control") or bad("execution-control"):
        return "REFUSED_CONTROL_FAILURE", detail
    if not all(c["baseline"]["matched"] for c in cases.values()):
        return "REFUSED_BASELINE_MISMATCH", detail
    if any(r["mathematical"]["status"] != "VERIFIED" for r in assessment["requirements"]):
        return "BLOCKED_CERTIFICATES", detail
    return "SUPPORTED_REGISTERED_SCOPE", detail


# ------------------------------------------------------------------ submitted claims against the runner's own index
ENVELOPE = "rlt-cpfs/case-output/v1"
CLAIM = "rlt-cpfs/claim/v1"


def check_claim(claim: dict, folder: Path, index: dict, subject_tree: str, required: list, bindings: dict) -> tuple:
    """A submitted PASS is only a pointer to evidence. index: {(attempt, case, side): sha256}, written by this
    harness for runs it executed. bindings: the registry-component digests in force."""
    entries = {e["case"]: e for e in claim["cases"]}
    missing = [c for c in required if c not in entries or not (folder / entries[c]["artifact"]).is_file()]
    if missing:
        return "REFUSED_MISSING_EVIDENCE", {"missing": {c: entries.get(c, {}).get("artifact") for c in missing}}
    for c in required:
        e, p = entries[c], folder / entries[c]["artifact"]
        actual = sha_file(p)
        if actual != e["sha256"]:
            return "REFUSED_EVIDENCE_DIGEST", {"case": c, "claimed": e["sha256"], "actual": actual}
        env = load(p)
        says = {k: env.get(k) for k in ("schema", "attempt_id", "case", "side")}
        want = {"schema": ENVELOPE, "attempt_id": claim["attempt_id"], "case": c, "side": "candidate"}
        indexed = index.get((claim["attempt_id"], c, "candidate"))
        if says != want or indexed != actual:
            return "REFUSED_EVIDENCE_BINDING", {"case": c, "file_exists": True, "checksum_valid": True, "artifact_says": says,
                                                "claim_requires": want, "indexed_sha256": indexed, "artifact_sha256": actual}
        if env["subject"]["tree"] != subject_tree or env["bindings"] != bindings:
            return "REFUSED_STALE", {"case": c, "evidence_tree": env["subject"]["tree"], "subject_tree": subject_tree}
        if env["outcome"] != "PASS":
            return "REFUSED_BEHAVIOR", {"case": c}
    return "EVIDENCE_ADMISSIBLE", {"cases": required}
