"""Verification semantics as small, pure, total functions over finite enums.

Every decision is a first-match table whose guards are *data* (a tiny
expression language: Eq, Flag, And, Or, Not, TRUE). The same tables are

* evaluated here (``Table.evaluate``),
* rendered to docs/DECISION_TABLE.md (``render_tables``),
* exported to RLT formulas, about which the RLT kernel checks proofs
  (``rlt_rv.formal``), and
* compared with an independently written reference model
  (``rlt_rv.reference``) over their complete finite input spaces.

Nothing here performs I/O.

Vocabularies
------------
Outcome  (aggregated over runs of one kind): PASS | FAIL | BLOCKED | NOT_CHECKED
Kind     (what a check establishes):         integrity | semantic
Claim    (reviewer status, normalised):      PASS | FAIL | BLOCKED | NOT_RUN | NOT_APPLICABLE | INVALID
Verdict  (consolidated):                     see VERDICTS
Overall:                                     VERIFIED | FAIL | INCOMPLETE
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable, Union

OUTCOMES = ("PASS", "FAIL", "BLOCKED", "NOT_CHECKED")
KINDS = ("integrity", "semantic")
RUN_STATUSES = ("PASS", "FAIL", "BLOCKED", "STALE")
CLAIM_VALUES = ("PASS", "FAIL", "BLOCKED", "NOT_RUN", "NOT_APPLICABLE", "INVALID")
VERDICTS = (
    "VERIFIED_PASS", "VERIFIED_FAIL", "CONTRADICTORY", "CLAIMED_PASS", "CLAIMED_FAIL",
    "BLOCKED", "UNRESOLVED", "MISSING", "NOT_APPLICABLE",
)
OVERALL = ("VERIFIED", "FAIL", "INCOMPLETE")

# --------------------------------------------------------------------------- guard language

Value = Union[str, int]


@dataclass(frozen=True)
class Eq:
    var: str
    value: Value


@dataclass(frozen=True)
class Flag:
    var: str


@dataclass(frozen=True)
class Not:
    arg: "Expr"


@dataclass(frozen=True)
class And:
    args: tuple


@dataclass(frozen=True)
class Or:
    args: tuple


@dataclass(frozen=True)
class TrueE:
    pass


Expr = Union[Eq, Flag, Not, And, Or, TrueE]
TRUE = TrueE()


def AND(*xs: Expr) -> Expr:
    return And(tuple(xs))


def OR(*xs: Expr) -> Expr:
    return Or(tuple(xs))


def holds(e: Expr, env: dict) -> bool:
    if isinstance(e, Eq):
        return env[e.var] == e.value
    if isinstance(e, Flag):
        return env[e.var] is True
    if isinstance(e, Not):
        return not holds(e.arg, env)
    if isinstance(e, And):
        return all(holds(a, env) for a in e.args)
    if isinstance(e, Or):
        return any(holds(a, env) for a in e.args)
    if isinstance(e, TrueE):
        return True
    raise TypeError(e)


def show(e: Expr) -> str:
    if isinstance(e, Eq):
        return f"{e.var}={e.value}"
    if isinstance(e, Flag):
        return e.var
    if isinstance(e, Not):
        return f"not {show(e.arg)}"
    if isinstance(e, And):
        return "(" + " and ".join(show(a) for a in e.args) + ")"
    if isinstance(e, Or):
        return "(" + " or ".join(show(a) for a in e.args) + ")"
    return "true"


@dataclass(frozen=True)
class Row:
    id: str
    when: str
    guard: Expr
    outcome: str

    def to_dict(self) -> dict:
        return {"id": self.id, "when": self.when, "guard": show(self.guard), "outcome": self.outcome}


@dataclass(frozen=True)
class Table:
    name: str
    inputs: tuple  # ((var, domain), ...); domain "bool" or a tuple of values
    outcomes: tuple
    rows: tuple

    def domain(self, var: str):
        d = dict(self.inputs)[var]
        return (False, True) if d == "bool" else d

    def evaluate(self, env: dict) -> tuple[str, str]:
        """(outcome, rule id) of the first row whose guard holds."""
        for var, _ in self.inputs:
            if env[var] not in self.domain(var):
                raise ValueError(f"{self.name}: {var}={env[var]!r} outside its domain")
        for r in self.rows:
            if holds(r.guard, env):
                return r.outcome, r.id
        raise AssertionError(f"{self.name} is not exhaustive at {env}")  # excluded by the tests


# --------------------------------------------------------------------------- tables

AGGREGATE = Table(
    "aggregate",
    (("fail", "bool"), ("blocked", "bool"), ("stale", "bool"), ("nonempty", "bool")),
    OUTCOMES,
    (
        Row("A1", "some run FAIL", Flag("fail"), "FAIL"),
        Row("A2", "some run BLOCKED or STALE", OR(Flag("blocked"), Flag("stale")), "BLOCKED"),
        Row("A3", "runs present (all PASS)", Flag("nonempty"), "PASS"),
        Row("A4", "no runs", TRUE, "NOT_CHECKED"),
    ),
)

SEM, INT = Eq("required", "semantic"), Eq("required", "integrity")
EFFECTIVE = Table(
    "effective",
    (("required", KINDS), ("integrity", OUTCOMES), ("semantic", OUTCOMES)),
    OUTCOMES,
    (
        Row("S1", "required=semantic and semantic=FAIL", AND(SEM, Eq("semantic", "FAIL")), "FAIL"),
        Row("S2", "required=semantic and semantic=NOT_CHECKED", AND(SEM, Eq("semantic", "NOT_CHECKED")), "NOT_CHECKED"),
        Row("S3", "required=semantic and integrity in {FAIL, BLOCKED}",
            AND(SEM, OR(Eq("integrity", "FAIL"), Eq("integrity", "BLOCKED"))), "BLOCKED"),
        Row("S4", "required=semantic and semantic=BLOCKED", AND(SEM, Eq("semantic", "BLOCKED")), "BLOCKED"),
        Row("S5", "required=semantic and semantic=PASS", AND(SEM, Eq("semantic", "PASS")), "PASS"),
        # integrity requirements: only corresponding integrity checks count; semantic results never substitute
        Row("I1", "required=integrity and corresponding integrity=FAIL", AND(INT, Eq("integrity", "FAIL")), "FAIL"),
        Row("I2", "required=integrity and corresponding integrity=BLOCKED", AND(INT, Eq("integrity", "BLOCKED")), "BLOCKED"),
        Row("I3", "required=integrity and corresponding integrity=PASS", AND(INT, Eq("integrity", "PASS")), "PASS"),
        Row("I4", "required=integrity and corresponding integrity=NOT_CHECKED",
            AND(INT, Eq("integrity", "NOT_CHECKED")), "NOT_CHECKED"),
    ),
)

_P, _F = Flag("pass"), Flag("fail")
_B, _NR, _NA = Flag("blocked"), Flag("not_run"), Flag("not_applicable")
DECISION = Table(
    "decision",
    (("e", OUTCOMES), ("any", "bool"), ("pass", "bool"), ("fail", "bool"), ("blocked", "bool"),
     ("not_run", "bool"), ("not_applicable", "bool"), ("invalid", "bool"), ("defective", "bool")),
    VERDICTS,
    (
        Row("D1", "independent=PASS and some claim FAIL", AND(Eq("e", "PASS"), _F), "CONTRADICTORY"),
        Row("D2", "independent=FAIL and some claim PASS", AND(Eq("e", "FAIL"), _P), "CONTRADICTORY"),
        Row("D3", "independent=PASS", Eq("e", "PASS"), "VERIFIED_PASS"),
        Row("D4", "independent=FAIL", Eq("e", "FAIL"), "VERIFIED_FAIL"),
        Row("D5", "no claims", Not(Flag("any")), "MISSING"),
        Row("D6", "claims include PASS and FAIL", AND(_P, _F), "CONTRADICTORY"),
        Row("D7", "an invalid claim, or a PASS/FAIL claim with evidence problems",
            OR(Flag("invalid"), Flag("defective")), "UNRESOLVED"),
        Row("D8", "claims are PASS only", AND(_P, Not(OR(_B, _NR, _NA))), "CLAIMED_PASS"),
        Row("D9", "claims are FAIL only", AND(_F, Not(OR(_B, _NR, _NA))), "CLAIMED_FAIL"),
        Row("D10", "claims are NOT_APPLICABLE only", AND(_NA, Not(OR(_P, _F, _B, _NR))), "NOT_APPLICABLE"),
        Row("D11", "claims are BLOCKED, optionally with NOT_RUN", AND(_B, Not(OR(_P, _F, _NA))), "BLOCKED"),
        Row("D12", "any other combination", TRUE, "UNRESOLVED"),
    ),
)

GATE_FLAGS = ("g2", "g3", "g4", "g5", "g6", "g7", "g8")
OVERALL_TABLE = Table(
    "overall",
    (("mandatory", (0, 1, 2, 3)),) + tuple((g, "bool") for g in GATE_FLAGS),
    OVERALL,
    (
        Row("O1", "G2 fails (a mandatory requirement is VERIFIED_FAIL)", Not(Flag("g2")), "FAIL"),
        Row("O2", "G1 (mandatory count ≠ 0) and G2–G8 hold",
            AND(Not(Eq("mandatory", 0)), *(Flag(g) for g in GATE_FLAGS)), "VERIFIED"),
        Row("O3", "otherwise", TRUE, "INCOMPLETE"),
    ),
)

TABLES = (AGGREGATE, EFFECTIVE, DECISION, OVERALL_TABLE)
DECISION_TABLE = DECISION.rows
EFFECTIVE_TABLE = EFFECTIVE.rows

# --------------------------------------------------------------------------- functions


def aggregate(runs: Iterable[str]) -> str:
    """FAIL dominates; then BLOCKED or STALE; all PASS -> PASS; no runs -> NOT_CHECKED."""
    st = list(runs)
    for s in st:
        if s not in RUN_STATUSES:
            raise ValueError(f"unknown run status {s!r}")
    env = {"fail": "FAIL" in st, "blocked": "BLOCKED" in st, "stale": "STALE" in st, "nonempty": bool(st)}
    return AGGREGATE.evaluate(env)[0]


def effective_independent(required: str, integrity: str, semantic: str) -> tuple[str, str]:
    """(effective outcome, rule id). For an integrity requirement, `integrity` must be the
    aggregate over *corresponding* integrity checks only (see reconcile)."""
    return EFFECTIVE.evaluate({"required": required, "integrity": integrity, "semantic": semantic})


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
        any=bool(c), pass_="PASS" in st, fail="FAIL" in st, blocked="BLOCKED" in st,
        not_run="NOT_RUN" in st, not_applicable="NOT_APPLICABLE" in st, invalid="INVALID" in st,
        defective=any(d for s, d in c if s in ("PASS", "FAIL")),
    )


def decide(effective: str, prof: Profile) -> tuple[str, str]:
    """(consolidated verdict, rule id)."""
    return DECISION.evaluate({"e": effective, **prof.to_dict()})


@dataclass(frozen=True)
class ReqFacts:
    id: str
    mandatory: bool
    verdict: str
    has_required_check: bool  # a registered check able to establish the required kind
    stale: bool = False
    fresh: bool = True  # every run behind the verdict was executed in this reconcile


OVERALL_GATES = (
    ("G1", "at least one mandatory requirement is registered"),
    ("G2", "no mandatory requirement is VERIFIED_FAIL"),
    ("G3", "every mandatory requirement has a registered check of the required kind"),
    ("G4", "every mandatory requirement is VERIFIED_PASS"),
    ("G5", "no claims for unregistered requirements"),
    ("G6", "validation reports no errors"),
    ("G7", "no mandatory requirement rests on a stale (invalidated) result"),
    ("G8", "every mandatory result was freshly executed (no cached verification)"),
)


def gate_failures(reqs: Iterable[ReqFacts], unregistered_claims: int, validation_errors: int) -> dict[str, list[str]]:
    mand = [r for r in reqs if r.mandatory]
    return {
        "G1": [] if mand else ["(none registered)"],
        "G2": [r.id for r in mand if r.verdict == "VERIFIED_FAIL"],
        "G3": [r.id for r in mand if not r.has_required_check],
        "G4": [r.id for r in mand if r.verdict != "VERIFIED_PASS"],
        "G5": [f"{unregistered_claims} claim(s)"] if unregistered_claims else [],
        "G6": [f"{validation_errors} error(s)"] if validation_errors else [],
        "G7": [r.id for r in mand if r.stale],
        "G8": [r.id for r in mand if not r.fresh],
    }


def overall(reqs: Iterable[ReqFacts], unregistered_claims: int, validation_errors: int) -> dict:
    """Gate computation over the requirement list, then the OVERALL table."""
    rs = list(reqs)
    failing = gate_failures(rs, unregistered_claims, validation_errors)
    env = {"mandatory": min(sum(r.mandatory for r in rs), 3)}  # 3 stands for "3 or more"
    env.update({g.lower(): not failing[g] for g in ("G2", "G3", "G4", "G5", "G6", "G7", "G8")})
    status, rule = OVERALL_TABLE.evaluate(env)
    gates = [{"id": g, "holds": not failing[g], "requires": text, "failing": failing[g]} for g, text in OVERALL_GATES]
    mand = [r for r in rs if r.mandatory]
    if status == "FAIL":
        reason = f"mandatory requirement(s) independently established as FAIL: {', '.join(failing['G2'])}"
    elif status == "VERIFIED":
        reason = "every mandatory requirement is independently established as PASS by freshly executed checks, and every gate holds"
    else:
        done = sum(r.verdict == "VERIFIED_PASS" for r in mand)
        open_gates = [g["id"] for g in gates if not g["holds"]]
        reason = f"{done} of {len(mand)} mandatory requirements independently established as PASS; open gates {', '.join(open_gates)}"
    return {"status": status, "rule": rule, "reason": reason, "gates": gates}


# --------------------------------------------------------------------------- documentation


def render_tables() -> str:
    """Markdown rendering of every table (docs/DECISION_TABLE.md)."""
    L = [
        "# Verification semantics — decision tables",
        "",
        "Generated from `src/rlt_rv/semantics.py` by `python -m rlt_rv.semantics`; the test suite",
        "checks this file against the code. Every table is first-match; totality over its finite",
        "domain is checked by exhaustive enumeration. Kernel-checked properties: `formal/README.md`.",
        "",
    ]
    for t in TABLES:
        dom = "; ".join(f"{v} ∈ {{{', '.join(map(str, t.domain(v)))}}}" for v, _ in t.inputs)
        L += [f"## {t.name}", "", f"Inputs: {dom}.", "", "| Rule | When | Guard | Outcome |", "|---|---|---|---|"]
        L += [f"| {r.id} | {r.when} | `{show(r.guard)}` | {r.outcome} |" for r in t.rows]
        L.append("")
    L += ["## Gates behind the overall table", "", "| Gate | Requires |", "|---|---|"]
    L += [f"| {g} | {t} |" for g, t in OVERALL_GATES]
    L += ["", "`mandatory` counts mandatory requirements (3 stands for 3 or more); G1 is `mandatory ≠ 0`.", ""]
    return "\n".join(L)


if __name__ == "__main__":  # pragma: no cover
    print(render_tables(), end="")
