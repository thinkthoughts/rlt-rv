"""Reference model of the reconciliation relationships.

Written independently of ``semantics.py``: it takes *concrete* inputs (lists of
run statuses, lists of claims, lists of requirement facts) rather than abstract
profiles, and states each relationship directly as set conditions rather than
as a first-match table. The tests compare the two over their complete finite
input spaces (``tests/test_correspondence.py``).

This module is a specification: keep it short, explicit and free of shared code
with the implementation.
"""

from __future__ import annotations


def ref_aggregate(statuses: list[str]) -> str:
    present = set(statuses)
    if not present:
        return "NOT_CHECKED"
    if "FAIL" in present:
        return "FAIL"
    if present & {"BLOCKED", "STALE"}:
        return "BLOCKED"
    assert present == {"PASS"}
    return "PASS"


def ref_effective(required: str, integrity: str, semantic: str) -> str:
    """integrity: outcome over the checks admissible as integrity evidence for this
    requirement (for an integrity requirement: corresponding integrity checks only)."""
    if required == "integrity":
        # An integrity requirement is exactly what its corresponding integrity checks show.
        return integrity
    # A semantic requirement needs a semantic result; integrity checks are preconditions.
    if semantic == "FAIL":
        return "FAIL"
    if semantic == "NOT_CHECKED":
        return "NOT_CHECKED"
    if integrity in ("FAIL", "BLOCKED") or semantic == "BLOCKED":
        return "BLOCKED"
    return "PASS"


def ref_verdict(independent: str, claims: list[tuple[str, bool]]) -> str:
    """claims: (status, evidence_defective). Status INVALID covers malformed and duplicate claims."""
    statuses = {s for s, _ in claims}
    if independent == "PASS":
        return "CONTRADICTORY" if "FAIL" in statuses else "VERIFIED_PASS"
    if independent == "FAIL":
        return "CONTRADICTORY" if "PASS" in statuses else "VERIFIED_FAIL"
    # independent BLOCKED or NOT_CHECKED: claims decide, never beyond CLAIMED_*
    if not claims:
        return "MISSING"
    if {"PASS", "FAIL"} <= statuses:
        return "CONTRADICTORY"
    decisive_defect = any(d for s, d in claims if s in ("PASS", "FAIL"))
    if "INVALID" in statuses or decisive_defect:
        return "UNRESOLVED"
    if statuses == {"PASS"}:
        return "CLAIMED_PASS"
    if statuses == {"FAIL"}:
        return "CLAIMED_FAIL"
    if statuses == {"NOT_APPLICABLE"}:
        return "NOT_APPLICABLE"
    if "BLOCKED" in statuses and statuses <= {"BLOCKED", "NOT_RUN"}:
        return "BLOCKED"
    return "UNRESOLVED"


def ref_overall(reqs: list[dict], unregistered_claims: int, validation_errors: int) -> str:
    """reqs: dicts with mandatory, verdict, has_required_check, stale, fresh."""
    mandatory = [r for r in reqs if r["mandatory"]]
    if any(r["verdict"] == "VERIFIED_FAIL" for r in mandatory):
        return "FAIL"
    every_mandatory_established = all(
        r["verdict"] == "VERIFIED_PASS" and r["has_required_check"] and not r["stale"] and r["fresh"]
        for r in mandatory
    )
    if mandatory and every_mandatory_established and unregistered_claims == 0 and validation_errors == 0:
        return "VERIFIED"
    return "INCOMPLETE"


def ref_corresponds(requirement_artifacts: list[str], check_kind: str, check_inputs: list[str]) -> bool:
    """An integrity check corresponds to an integrity requirement when it is an
    integrity check and binds every artifact the requirement declares."""
    return check_kind == "integrity" and bool(requirement_artifacts) and set(requirement_artifacts) <= set(check_inputs)
