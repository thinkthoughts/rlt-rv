# Verification semantics — decision tables

Generated from `src/rlt_rv/semantics.py` by `python -m rlt_rv.semantics`; the test suite
checks this file against the code. Every table is first-match; totality over its finite
domain is checked by exhaustive enumeration. Kernel-checked properties: `formal/README.md`.

## aggregate

Inputs: fail ∈ {False, True}; blocked ∈ {False, True}; stale ∈ {False, True}; nonempty ∈ {False, True}.

| Rule | When | Guard | Outcome |
|---|---|---|---|
| A1 | some run FAIL | `fail` | FAIL |
| A2 | some run BLOCKED or STALE | `(blocked or stale)` | BLOCKED |
| A3 | runs present (all PASS) | `nonempty` | PASS |
| A4 | no runs | `true` | NOT_CHECKED |

## effective

Inputs: required ∈ {integrity, semantic}; integrity ∈ {PASS, FAIL, BLOCKED, NOT_CHECKED}; semantic ∈ {PASS, FAIL, BLOCKED, NOT_CHECKED}.

| Rule | When | Guard | Outcome |
|---|---|---|---|
| S1 | required=semantic and semantic=FAIL | `(required=semantic and semantic=FAIL)` | FAIL |
| S2 | required=semantic and semantic=NOT_CHECKED | `(required=semantic and semantic=NOT_CHECKED)` | NOT_CHECKED |
| S3 | required=semantic and integrity in {FAIL, BLOCKED} | `(required=semantic and (integrity=FAIL or integrity=BLOCKED))` | BLOCKED |
| S4 | required=semantic and semantic=BLOCKED | `(required=semantic and semantic=BLOCKED)` | BLOCKED |
| S5 | required=semantic and semantic=PASS | `(required=semantic and semantic=PASS)` | PASS |
| I1 | required=integrity and corresponding integrity=FAIL | `(required=integrity and integrity=FAIL)` | FAIL |
| I2 | required=integrity and corresponding integrity=BLOCKED | `(required=integrity and integrity=BLOCKED)` | BLOCKED |
| I3 | required=integrity and corresponding integrity=PASS | `(required=integrity and integrity=PASS)` | PASS |
| I4 | required=integrity and corresponding integrity=NOT_CHECKED | `(required=integrity and integrity=NOT_CHECKED)` | NOT_CHECKED |

## decision

Inputs: e ∈ {PASS, FAIL, BLOCKED, NOT_CHECKED}; any ∈ {False, True}; pass ∈ {False, True}; fail ∈ {False, True}; blocked ∈ {False, True}; not_run ∈ {False, True}; not_applicable ∈ {False, True}; invalid ∈ {False, True}; defective ∈ {False, True}.

| Rule | When | Guard | Outcome |
|---|---|---|---|
| D1 | independent=PASS and some claim FAIL | `(e=PASS and fail)` | CONTRADICTORY |
| D2 | independent=FAIL and some claim PASS | `(e=FAIL and pass)` | CONTRADICTORY |
| D3 | independent=PASS | `e=PASS` | VERIFIED_PASS |
| D4 | independent=FAIL | `e=FAIL` | VERIFIED_FAIL |
| D5 | no claims | `not any` | MISSING |
| D6 | claims include PASS and FAIL | `(pass and fail)` | CONTRADICTORY |
| D7 | an invalid claim, or a PASS/FAIL claim with evidence problems | `(invalid or defective)` | UNRESOLVED |
| D8 | claims are PASS only | `(pass and not (blocked or not_run or not_applicable))` | CLAIMED_PASS |
| D9 | claims are FAIL only | `(fail and not (blocked or not_run or not_applicable))` | CLAIMED_FAIL |
| D10 | claims are NOT_APPLICABLE only | `(not_applicable and not (pass or fail or blocked or not_run))` | NOT_APPLICABLE |
| D11 | claims are BLOCKED, optionally with NOT_RUN | `(blocked and not (pass or fail or not_applicable))` | BLOCKED |
| D12 | any other combination | `true` | UNRESOLVED |

## overall

Inputs: mandatory ∈ {0, 1, 2, 3}; g2 ∈ {False, True}; g3 ∈ {False, True}; g4 ∈ {False, True}; g5 ∈ {False, True}; g6 ∈ {False, True}; g7 ∈ {False, True}; g8 ∈ {False, True}.

| Rule | When | Guard | Outcome |
|---|---|---|---|
| O1 | G2 fails (a mandatory requirement is VERIFIED_FAIL) | `not g2` | FAIL |
| O2 | G1 (mandatory count ≠ 0) and G2–G8 hold | `(not mandatory=0 and g2 and g3 and g4 and g5 and g6 and g7 and g8)` | VERIFIED |
| O3 | otherwise | `true` | INCOMPLETE |

## Gates behind the overall table

| Gate | Requires |
|---|---|
| G1 | at least one mandatory requirement is registered |
| G2 | no mandatory requirement is VERIFIED_FAIL |
| G3 | every mandatory requirement has a registered check of the required kind |
| G4 | every mandatory requirement is VERIFIED_PASS |
| G5 | no claims for unregistered requirements |
| G6 | validation reports no errors |
| G7 | no mandatory requirement rests on a stale (invalidated) result |
| G8 | every mandatory result was freshly executed (no cached verification) |

`mandatory` counts mandatory requirements (3 stands for 3 or more); G1 is `mandatory ≠ 0`.
