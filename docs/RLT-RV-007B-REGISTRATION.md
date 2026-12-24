# RLT-RV-007B: strength-of-evidence reconciliation (registration 001)

2026-12-24. **REGISTERED FOR REVIEW, NOT IMPLEMENTED.** Implementation needs Dan's approval of this document. Reasons and examples: [assessment 007A](RLT-RV-007A-ASSESSMENT.md).

Base: accepted code `5b8a95e3541be478cee18e3a52305681daa41641`, reached through the 006A audit branch at `77f6467`.

## What it does

A standalone checker reads one record: a claim, the strength it asks for, and the evidence. It answers one question: **does this evidence, as stated, reach this claim, and how strongly?**

| Result | Meaning |
|---|---|
| `SUFFICIENT` | the evidence covers the claim at the required strength or above |
| `INSUFFICIENT` | something is missing: a side of the bound (`CONTENT`), `STRENGTH`, or `EXISTENCE` |
| `EXCLUDED` | the evidence rules the claim out |
| `CONFLICTING` | the evidence contradicts itself, so nothing is settled |
| `REFUSED` | the record is malformed, or a basis cannot support its statement |

The first four words are new to accepted `src`, `sdk`, `studio` and `spec`. `REFUSED` keeps the meaning that it already has in the SDK. `CONTRADICTED` is avoided on purpose, since 006B uses it for a program run.

## Statements

| Form | Used for |
|---|---|
| `eq`, `le`, `lt`, `ge`, `gt`, `interval` with each end strict or not | a quantity, registered as `minimum`, `maximum` or `value`, over integers, rationals or reals |
| `exists` | a minimum or maximum has something to range over |
| `sound`, `complete`, `exact`, `unsound`, `incomplete` | a list against its target set |
| `approx` with a tolerance; `statistical` with a confidence | computed values |

Numbers are whole numbers or fractions in lowest terms, such as `393/1000`. Decimals, NaN and infinity are refused, so rounding is always visible.

## Strength follows from the basis

| Basis | Strength | Condition |
|---|---|---|
| `kernel` | `KERNEL_CHECKED` | all axioms listed and standard |
| `kernel`, with compiler-trusting axioms | `CERTIFICATE_CHECKED` | recognized by the naming rule from 006A |
| `certificate`, `completeness-certificate`, `witness` | `CERTIFICATE_CHECKED` | |
| `argument`, `enumeration` | `REVIEWED_ARGUMENT` | a review is recorded |
| `report` | `REPORTED_BY_SOURCE` | listed, and never counted |
| `computation` | none | never supports a proved bound |

The four words are Studio's. The order is that of QEC-002: K over V over R, with reports outside. A stated strength that differs from its basis is refused.

## Rules

| Rule | |
|---|---|
| **B1** | The checker does interval arithmetic on exact numbers. `≥ 8` and `≤ 10` give an interval, and never a value inside it |
| **B2** | Strict and non-strict ends differ. They are converted only for a quantity registered as an integer |
| **B3** | For a minimum, a `witness` gives `le` and `exists` only; for a maximum, `ge` and `exists` |
| **B4** | A claim about a minimum or maximum needs evidence that it exists |
| **B5** | Soundness and completeness are separate. An ordinary certificate cannot show completeness |
| **B6** | A result has the strength of its weakest necessary part, premises included. Where two proofs show the same thing, the stronger counts |
| **B7** | Only evidence about the same registered quantity or list counts |
| **B8** | A computation can support an `approx` claim and nothing else. A confidence interval supports neither |
| **B9** | Unreviewed, reported and unknown-axiom evidence is listed with its reason and set aside, and so is everything that rests on it |
| **B10** | Conflicting evidence settles nothing. A computation that disagrees with a proof is shown, and leaves the result alone |

## QEC-002 under these rules

| Claim | Required | Result |
|---|---|---|
| 8 ≤ d_X ≤ 10 | reviewed argument | `SUFFICIENT` at `REVIEWED_ARGUMENT` |
| 8 ≤ d_X ≤ 10 | certificate or kernel | `INSUFFICIENT`, `STRENGTH` |
| d_X ≤ 10; rank ∂2 = 41 | certificate | `SUFFICIENT` at `CERTIFICATE_CHECKED` |
| d_X = 10 | reviewed argument | `INSUFFICIENT`, lower side missing |
| d_X = 8 | reviewed argument | `INSUFFICIENT`, upper side missing |
| d_X > 8 | reviewed argument | `INSUFFICIENT`, lower side missing |
| d_X > 7 | reviewed argument | `SUFFICIENT`: the same as ≥ 8 for an integer |
| d_X = 14, with both cycles on record | certificate | `EXCLUDED` |
| d_X ≥ 8 from the upstream report | kernel | `INSUFFICIENT`, lower side missing |

## Controls

[controls.json](evidence/rlt-rv-007b/controls.json) holds complete records and literal expected results.

| Group | Count | Covers |
|---|---|---|
| V01–V12 | 12 | exact values, upper and lower bounds |
| D01–D08 | 8 | strict ends, integer and real quantities |
| S01–S08 | 8 | soundness and completeness |
| X01–X04 | 4 | existence |
| N01–N10 | 10 | numerical results |
| L01–L13 | 13 | strength |
| Q01–Q03 | 3 | the same quantity |
| C01–C06 | 6 | exclusion and conflict |
| P01–P05 | 5 | premises |
| R01–R10 | 10 | refused and empty records |
| **Total** | **79** | 17 expect `SUFFICIENT`, so a checker that refuses everything fails |
| I01–I12 | 12 | digests, paths, exit status, limits, accepted code; **NOT_RUN**, they need code |
| M01–M21 | 21 | deliberately wrong rules, each caught by named controls |

Each of the 12 counterexamples and 4 open claims has a control that withholds `SUFFICIENT`.

[check_registration.py](evidence/rlt-rv-007b/check_registration.py) confirms this against [model.py](evidence/rlt-rv-007b/model.py), a reference model of the rules. It also tries 40,000 small cases and compares the rules with plain meaning, worked out by testing every possible value: 0 differences. **The model is a check of this document and no candidate.** The lists of controls that catch each wrong rule were computed from the model, then fixed.

## Boundary

- **New files only:** `src/rlt_rv/strength/`, two schemas (`rlt-rv/strength-record/1`, `rlt-rv/strength-result/1`), one test file, fixtures, documents. At most 500 source lines, standard library only, tests under 60 seconds.
- **Byte-identical:** everything accepted at the base; all 006 candidates, records and evidence; Studio 002; Studio 003 draft 3; QEC-002.
- **Reporting contract, as registered for 006B3:** exit 0 means that a complete report exists. A result is read only from a report that names the record's digest. The code is its own and imports nothing from the 006 series.
- **Outside this work:** RLT-RV's verdict, the SDK, Studio, requirement formats, server work, merges and releases.

## Sequence

| Step | Work | Gate |
|---|---|---|
| 1 | this registration | **Dan. Stop here** |
| 2 | 007B, standalone candidate | reproduction, a reviewer's own sealed cases, and final acceptance, each on its own |
| 3 | 007C, RLT-RV's verdict, with a new `requirements/v3` | own registration; after 007B **and** 006C are accepted |
| 4 | the SDK's reconciliation path | own registration and acceptance |
| 5 | Studio 005 shows the result in a place of its own | after 3 and 4, and after Studio 004 |

In step 3 a result can hold back `VERIFIED` and can never create it, as with 006C. **RV-DEV-015 stays open until both the RLT-RV and the SDK paths are independently accepted.** Studio's requirement R4 for QEC-002 stays `OPEN` until then.

## Limits

- **A person states what each piece of evidence shows.** Reading "≤ 10" as "≥ 10" for a `certificate` passes, and every report marks these readings as unchecked. Only the `witness` rule catches some of them.
- The rules cover order bounds and lists. Rates, asymptotic statements and general propositions are refused in this version.
- That two entries mean the same quantity rests on the registered name.
- `SUFFICIENT` leaves the truth of the written claim, and its correspondence, open.

## Proposed backlog change, held for approval

RV-DEV-015 on `main`, added to its text: *a claim about a minimum or maximum also records that the quantity exists; strictness and number domain are recorded; a computed value never supports a proved bound.* Status stays Assessed, with a link to 007A and 007B. `main` is unchanged.

## Decisions for Dan

1. **Approve the words and this registration now,** or wait for QSN-001's independent review? Recommended: now. Studio draft 3 and QSN-001 already share the strength words, and the format is versioned.
2. **Compiler-trusting axioms** lower a kernel proof to `CERTIFICATE_CHECKED`. Recommended: yes. The alternative keeps `KERNEL_CHECKED` with a warning.
3. **A certificate whose checker rests on a once-reviewed argument** stays `CERTIFICATE_CHECKED`, with the argument listed under what it trusts. Recommended: yes, as in QEC-001 section 7.1. The strict reading would lower k = 8 to a reviewed argument and change an accepted QEC-002 classification.
4. **When to implement.** 007B needs no 006 result. Recommended: after the open acceptance runs for Studio 002 and the 006 series, so that the queue stays short.
