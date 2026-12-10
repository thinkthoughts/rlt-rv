"""Status vocabularies.

Three vocabularies stay separate throughout the package:

* CLAIM_STATUSES   - what a reviewer *submitted* (a claim, never a verified fact)
* ENGINE_STATUSES  - what an independent verification engine *established*
* CONSOLIDATED     - the reconciled, requirement-level outcome
"""

from __future__ import annotations

CLAIM_STATUSES = ("PASS", "FAIL", "BLOCKED", "NOT_RUN", "NOT_APPLICABLE")

CLAIM_SYNONYMS = {
    "PASSED": "PASS",
    "OK": "PASS",
    "FAILED": "FAIL",
    "NOT_RUN": "NOT_RUN",
    "NOTRUN": "NOT_RUN",
    "SKIPPED": "NOT_RUN",
    "N/A": "NOT_APPLICABLE",
    "NA": "NOT_APPLICABLE",
    "NOT_APPLICABLE": "NOT_APPLICABLE",
}

ENGINE_STATUSES = ("PASS", "FAIL", "BLOCKED")
INDEPENDENT_STATUSES = ("PASS", "FAIL", "BLOCKED", "NOT_CHECKED")

# Ordered for display: established results first, then claims, then gaps.
CONSOLIDATED = (
    "VERIFIED_PASS",   # independent engine(s) established PASS; no claim contradicts
    "VERIFIED_FAIL",   # independent engine(s) established FAIL; no claim contradicts
    "CONTRADICTORY",   # reviewers disagree PASS/FAIL, or a claim contradicts the independent result
    "CLAIMED_PASS",    # reviewers who answered all claim PASS with resolvable evidence; not independently established
    "CLAIMED_FAIL",    # reviewers who answered all claim FAIL with resolvable evidence; not independently established
    "BLOCKED",         # reviewers (and any independent check) could not carry out the verification
    "UNRESOLVED",      # mixed/incomplete outcomes or evidence problems
    "MISSING",         # no reviewer submitted a claim
    "NOT_APPLICABLE",  # every claim marks the requirement not applicable
)

CONSOLIDATED_MEANING = {
    "VERIFIED_PASS": "independently established PASS",
    "VERIFIED_FAIL": "independently established FAIL",
    "CONTRADICTORY": "claims disagree with each other or with the independent result",
    "CLAIMED_PASS": "reviewer claim(s) of PASS; awaiting independent verification",
    "CLAIMED_FAIL": "reviewer claim(s) of FAIL; awaiting independent verification",
    "BLOCKED": "verification blocked",
    "UNRESOLVED": "mixed outcomes or evidence problems",
    "MISSING": "no claim submitted",
    "NOT_APPLICABLE": "marked not applicable by every reviewer",
}


def normalise_claim_status(raw: str) -> str:
    s = (raw or "").strip().upper().replace("-", "_").replace(" ", "_")
    return CLAIM_SYNONYMS.get(s, s)
