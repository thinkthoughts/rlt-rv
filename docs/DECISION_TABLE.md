# Verification semantics — decision tables

Generated from `src/rlt_rv/semantics.py` by `python -m rlt_rv.semantics`; the test suite
checks this file against the code. All tables are first-match and total over their inputs.

## 1. Aggregation of runs of one kind

`aggregate(runs)`: any FAIL → FAIL; else any BLOCKED or STALE → BLOCKED; else non-empty → PASS; empty → NOT_CHECKED.

## 2. Effective independent result

Inputs: required kind (integrity | semantic), integrity outcome, semantic outcome.

| Rule | When | Outcome |
|---|---|---|
| S1 | required=semantic and semantic=FAIL | FAIL |
| S2 | required=semantic and semantic=NOT_CHECKED | NOT_CHECKED |
| S3 | required=semantic and integrity in {FAIL, BLOCKED} | BLOCKED |
| S4 | required=semantic and semantic=BLOCKED | BLOCKED |
| S5 | required=semantic and semantic=PASS | PASS |
| I1 | required=integrity and FAIL in {integrity, semantic} | FAIL |
| I2 | required=integrity and both NOT_CHECKED | NOT_CHECKED |
| I3 | required=integrity and BLOCKED in {integrity, semantic} | BLOCKED |
| I4 | required=integrity otherwise (some PASS, none FAIL/BLOCKED) | PASS |

## 3. Consolidated verdict

Inputs: effective independent outcome; claim profile (which claim statuses occur, and whether a
PASS/FAIL claim has evidence problems). Duplicate or unrecognised claims enter as INVALID.

| Rule | When | Verdict |
|---|---|---|
| D1 | independent=PASS and some claim FAIL | CONTRADICTORY |
| D2 | independent=FAIL and some claim PASS | CONTRADICTORY |
| D3 | independent=PASS | VERIFIED_PASS |
| D4 | independent=FAIL | VERIFIED_FAIL |
| D5 | no claims | MISSING |
| D6 | claims include PASS and FAIL | CONTRADICTORY |
| D7 | an invalid claim, or a PASS/FAIL claim with evidence problems | UNRESOLVED |
| D8 | claims are PASS only | CLAIMED_PASS |
| D9 | claims are FAIL only | CLAIMED_FAIL |
| D10 | claims are NOT_APPLICABLE only | NOT_APPLICABLE |
| D11 | claims are BLOCKED, optionally with NOT_RUN | BLOCKED |
| D12 | any other combination | UNRESOLVED |

Consequences checked by the tests: VERIFIED_PASS ⇔ rule D3 ⇔ independent PASS with no FAIL claim;
VERIFIED_FAIL ⇔ rule D4 ⇔ independent FAIL with no PASS claim; reviewer claims alone reach CLAIMED_* at most.

## 4. Overall assessment

| Gate | Requires |
|---|---|
| G1 | at least one mandatory requirement is registered |
| G2 | no mandatory requirement is VERIFIED_FAIL |
| G3 | every mandatory requirement has a registered check of the required kind |
| G4 | every mandatory requirement is VERIFIED_PASS |
| G5 | no claims for unregistered requirements |
| G6 | validation reports no errors |
| G7 | no mandatory requirement rests on a stale (invalidated) result |

VERIFIED iff every gate holds; FAIL iff G2 fails; otherwise INCOMPLETE.
