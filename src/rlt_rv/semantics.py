"""Verification semantics as small, pure, total functions over finite enums.

Nothing here performs I/O. Every function is a first-match decision table over
finite inputs, so the module can be transcribed rule by rule into the RLT kernel
or Lean. The tables are exported as data (``DECISION_TABLE``,
``EFFECTIVE_TABLE``, ``OVERALL_GATES``) and the tests enumerate every input.

Vocabularies
------------
Outcome  (one engine kind, aggregated):  PASS | FAIL | BLOCKED | NOT_CHECKED
Kind     (what a check establishes):     integrity | semantic
Claim    (reviewer status, normalised):  PASS | FAIL | BLOCKED | NOT_RUN | NOT_APPLICABLE | INVALID
Verdict  (consolidated):                 see models.CONSOLIDATED
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Callable, Iterable

OUTCOMES = ("PASS", "FAIL", "BLOCKED", "NOT_CHECKED")
KINDS = ("integrity", "semantic")
RUN_STATUSES = ("PASS", "FAIL", "BLOCKED", "STALE")
CLAIM_VALUES = ("PASS", "FAIL", "BLOCKED", "NOT_RUN", "NOT_APPLICABLE", "INVALID")


# --------------------------------------------------------------------------- aggregation


def aggregate(runs: Iterable[str]) -> str:
    """Combine run statuses of one kind.

    FAIL dominates; then BLOCKED (a STALE run counts as BLOCKED: its result was
    invalidated); all PASS -> PASS; no runs -> NOT_CHECKED.
    """
    st = list(runs)
    for s in st:
        if s not in RUN_STATUSES:
            raise ValueError(f"unknown run status {s!r}")
    if not st:
        return "NOT_CHECKED"
    if "FAIL" in st:
        return "FAIL"
    if any(s in ("BLOCKED", "STALE") for s in st):
        return "BLOCKED"
    return "PASS"


# --------------------------------------------------------------------------- effective independent result


@dataclass(frozen=True)
class Rule:
    id: str
    when: str
    outcome: str
    test: Callable[..., bool]

    def row(self) -> dict:
        return {"id": self.id, "when": self.when, "outcome": self.outcome}


EFFECTIVE_TABLE: tuple[Rule, ...] = (
    # semantic requirements: integrity alone establishes nothing
    Rule("S1", "required=semantic and semantic=FAIL", "FAIL", lambda k, i, s: k == "semantic" and s == "FAIL"),
    Rule("S2", "required=semantic and semantic=NOT_CHECKED", "NOT_CHECKED", lambda k, i, s: k == "semantic" and s == "NOT_CHECKED"),
    Rule("S3", "required=semantic and integrity in {FAIL, BLOCKED}", "BLOCKED", lambda k, i, s: k == "semantic" and i in ("FAIL", "BLOCKED")),
    Rule("S4", "required=semantic and semantic=BLOCKED", "BLOCKED", lambda k, i, s: k == "semantic" and s == "BLOCKED"),
    Rule("S5", "required=semantic and semantic=PASS", "PASS", lambda k, i, s: k == "semantic" and s == "PASS"),
    # integrity requirements: any registered check counts
    Rule("I1", "required=integrity and FAIL in {integrity, semantic}", "FAIL", lambda k, i, s: k == "integrity" and "FAIL" in (i, s)),
    Rule("I2", "required=integrity and both NOT_CHECKED", "NOT_CHECKED", lambda k, i, s: k == "integrity" and i == s == "NOT_CHECKED"),
    Rule("I3", "required=integrity and BLOCKED in {integrity, semantic}", "BLOCKED", lambda k, i, s: k == "integrity" and "BLOCKED" in (i, s)),
    Rule("I4", "required=integrity otherwise (some PASS, none FAIL/BLOCKED)", "PASS", lambda k, i, s: k == "integrity"),
)


def effective_independent(required: str, integrity: str, semantic: str) -> tuple[str, str]:
    """(effective outcome, rule id) for one requirement."""
    if required not in KINDS or integrity not in OUTCOMES or semantic not in OUTCOMES:
        raise ValueError(f"bad input {(required, integrity, semantic)}")
    for r in EFFECTIVE_TABLE:
        if r.test(required, integrity, semantic):
            return r.outcome, r.id
    raise AssertionError("EFFECTIVE_TABLE is not exhaustive")  # unreachable; enforced by tests


# --------------------------------------------------------------------------- claim profile and verdict


@dataclass(frozen=True)
class Profile:
    """Abstraction of the claims for one requirement (multiset -> booleans)."""

    any: bool = False
    pass_: bool = False
    fail: bool = False
    blocked: bool = False
    not_run: bool = False
    not_applicable: bool = False
    invalid: bool = False
    defective: bool = False  # a PASS/FAIL claim whose evidence has a problem

    def to_dict(self) -> dict:
        d = asdict(self)
        d["pass"] = d.pop("pass_")
        return d


def profile(claims: Iterable[tuple[str, bool]]) -> Profile:
    """claims: (status, evidence_defective) pairs."""
    c = list(claims)
    st = {s for s, _ in c}
    for s in st:
        if s not in CLAIM_VALUES:
            raise ValueError(f"unknown claim status {s!r}")
    return Profile(
        any=bool(c),
        pass_="PASS" in st,
        fail="FAIL" in st,
        blocked="BLOCKED" in st,
        not_run="NOT_RUN" in st,
        not_applicable="NOT_APPLICABLE" in st,
        invalid="INVALID" in st,
        defective=any(d for s, d in c if s in ("PASS", "FAIL")),
    )


DECISION_TABLE: tuple[Rule, ...] = (
    Rule("D1", "independent=PASS and some claim FAIL", "CONTRADICTORY", lambda e, p: e == "PASS" and p.fail),
    Rule("D2", "independent=FAIL and some claim PASS", "CONTRADICTORY", lambda e, p: e == "FAIL" and p.pass_),
    Rule("D3", "independent=PASS", "VERIFIED_PASS", lambda e, p: e == "PASS"),
    Rule("D4", "independent=FAIL", "VERIFIED_FAIL", lambda e, p: e == "FAIL"),
    Rule("D5", "no claims", "MISSING", lambda e, p: not p.any),
    Rule("D6", "claims include PASS and FAIL", "CONTRADICTORY", lambda e, p: p.pass_ and p.fail),
    Rule("D7", "an invalid claim, or a PASS/FAIL claim with evidence problems", "UNRESOLVED", lambda e, p: p.invalid or p.defective),
    Rule("D8", "claims are PASS only", "CLAIMED_PASS",
         lambda e, p: p.pass_ and not (p.blocked or p.not_run or p.not_applicable)),
    Rule("D9", "claims are FAIL only", "CLAIMED_FAIL",
         lambda e, p: p.fail and not (p.blocked or p.not_run or p.not_applicable)),
    Rule("D10", "claims are NOT_APPLICABLE only", "NOT_APPLICABLE",
         lambda e, p: p.not_applicable and not (p.pass_ or p.fail or p.blocked or p.not_run)),
    Rule("D11", "claims are BLOCKED, optionally with NOT_RUN", "BLOCKED",
         lambda e, p: p.blocked and not (p.pass_ or p.fail or p.not_applicable)),
    Rule("D12", "any other combination", "UNRESOLVED", lambda e, p: True),
)


def decide(effective: str, prof: Profile) -> tuple[str, str]:
    """(consolidated verdict, rule id). Total over OUTCOMES x Profile."""
    if effective not in OUTCOMES:
        raise ValueError(f"bad independent outcome {effective!r}")
    for r in DECISION_TABLE:
        if r.test(effective, prof):
            return r.outcome, r.id
    raise AssertionError("DECISION_TABLE is not exhaustive")


# --------------------------------------------------------------------------- overall assessment


@dataclass(frozen=True)
class ReqFacts:
    id: str
    mandatory: bool
    verdict: str
    has_required_check: bool  # a registered check able to establish the required kind
    stale: bool = False


OVERALL_GATES = (
    ("G1", "at least one mandatory requirement is registered"),
    ("G2", "no mandatory requirement is VERIFIED_FAIL"),
    ("G3", "every mandatory requirement has a registered check of the required kind"),
    ("G4", "every mandatory requirement is VERIFIED_PASS"),
    ("G5", "no claims for unregistered requirements"),
    ("G6", "validation reports no errors"),
    ("G7", "no mandatory requirement rests on a stale (invalidated) result"),
)


def overall(reqs: Iterable[ReqFacts], unregistered_claims: int, validation_errors: int) -> dict:
    """VERIFIED iff all gates hold; FAIL iff G2 fails; else INCOMPLETE."""
    rs = list(reqs)
    mand = [r for r in rs if r.mandatory]
    failing = {
        "G1": [] if mand else ["(none registered)"],
        "G2": [r.id for r in mand if r.verdict == "VERIFIED_FAIL"],
        "G3": [r.id for r in mand if not r.has_required_check],
        "G4": [r.id for r in mand if r.verdict != "VERIFIED_PASS"],
        "G5": [f"{unregistered_claims} claim(s)"] if unregistered_claims else [],
        "G6": [f"{validation_errors} error(s)"] if validation_errors else [],
        "G7": [r.id for r in mand if r.stale],
    }
    gates = [{"id": g, "holds": not failing[g], "requires": text, "failing": failing[g]} for g, text in OVERALL_GATES]
    if failing["G2"]:
        status = "FAIL"
        reason = f"mandatory requirement(s) independently established as FAIL: {', '.join(failing['G2'])}"
    elif all(g["holds"] for g in gates):
        status = "VERIFIED"
        reason = "every mandatory requirement is independently established as PASS and every gate holds"
    else:
        done = sum(r.verdict == "VERIFIED_PASS" for r in mand)
        open_gates = [g["id"] for g in gates if not g["holds"]]
        reason = f"{done} of {len(mand)} mandatory requirements independently established as PASS; open gates {', '.join(open_gates)}"
        status = "INCOMPLETE"
    return {"status": status, "reason": reason, "gates": gates}


# --------------------------------------------------------------------------- documentation


def render_tables() -> str:
    """Markdown rendering of every table in this module (docs/DECISION_TABLE.md)."""
    L = [
        "# Verification semantics — decision tables",
        "",
        "Generated from `src/rlt_rv/semantics.py` by `python -m rlt_rv.semantics`; the test suite",
        "checks this file against the code. All tables are first-match and total over their inputs.",
        "",
        "## 1. Aggregation of runs of one kind",
        "",
        "`aggregate(runs)`: any FAIL → FAIL; else any BLOCKED or STALE → BLOCKED; else non-empty → PASS; empty → NOT_CHECKED.",
        "",
        "## 2. Effective independent result",
        "",
        "Inputs: required kind (integrity | semantic), integrity outcome, semantic outcome.",
        "",
        "| Rule | When | Outcome |",
        "|---|---|---|",
    ]
    L += [f"| {r.id} | {r.when} | {r.outcome} |" for r in EFFECTIVE_TABLE]
    L += [
        "",
        "## 3. Consolidated verdict",
        "",
        "Inputs: effective independent outcome; claim profile (which claim statuses occur, and whether a",
        "PASS/FAIL claim has evidence problems). Duplicate or unrecognised claims enter as INVALID.",
        "",
        "| Rule | When | Verdict |",
        "|---|---|---|",
    ]
    L += [f"| {r.id} | {r.when} | {r.outcome} |" for r in DECISION_TABLE]
    L += [
        "",
        "Consequences checked by the tests: VERIFIED_PASS ⇔ rule D3 ⇔ independent PASS with no FAIL claim;",
        "VERIFIED_FAIL ⇔ rule D4 ⇔ independent FAIL with no PASS claim; reviewer claims alone reach CLAIMED_* at most.",
        "",
        "## 4. Overall assessment",
        "",
        "| Gate | Requires |",
        "|---|---|",
    ]
    L += [f"| {g} | {t} |" for g, t in OVERALL_GATES]
    L += ["", "VERIFIED iff every gate holds; FAIL iff G2 fails; otherwise INCOMPLETE.", ""]
    return "\n".join(L)


if __name__ == "__main__":  # pragma: no cover
    print(render_tables(), end="")
