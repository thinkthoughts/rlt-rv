# RLT-RV-006C amendment 005: conditional approval and coordination

2026-12-24. Dan **conditionally approved** [amendment 005](RLT-RV-006C-AMENDMENT-005.md) at `42860a4210f3bd79d7dad1c0762ec4ed6a8d15a8`. Its text and controls stay byte-identical. **Implementation is not authorized.**

## Conditions

- 006C waits with 006B2: acceptance is [held](https://github.com/thinkthoughts/rlt-rv/blob/f4dcae49f49a61a7e44fd75c30ea71e094222eb5/docs/RLT-RV-006B2-ACCEPTANCE-HOLD.md) until both author observations are independently adjudicated.
- A1 and A2 are corrected in the RV-DEV-016 workstream, and only there.
- The freeze stands for the rest of the 006 series.

## Where the shared points now live

| Point | Home | 006C's part |
|---|---|---|
| A1, axioms by content | **RV-DEV-017**, branch `rv-dev-017-axiom-identity`, registered at `0f57dd4eae6c` | reads the basis that it reports |
| A2, constants behind literals | **RV-DEV-018**, ID reserved | reads the statement that a closure is complete |
| Theorem report format | RV-DEV-016; development approved, format undefined so far | reads it |
| Persistent contradiction history | [RLT-RV-009](https://github.com/thinkthoughts/rlt-rv/blob/43862350fd0788a9c97fba0eab2e2014f3d32a21/docs/RLT-RV-009-REGISTRATION.md), proposal | none; it would follow 006C |

## How RV-DEV-017's bases map to a link

Proposed here for that workstream's review. It makes IT04 and IT06 concrete and changes neither.

| Basis reported for an axiom | Link |
|---|---|
| `CANONICAL`, `REGISTERED` or `CHALLENGE`, for every axiom | INDEPENDENT is possible |
| `COUNTERFEIT` or `DIFFERS`, for any | DISAGREES |
| `NAME_ONLY` or `NOT_ESTABLISHED`, for any | UNLINKED |
| no basis shown, as in reports made before RV-DEV-017 | UNLINKED |

`DISAGREES` outranks `UNLINKED`. A name outside the permitted set, or `sorryAx`, gives DISAGREES.

## Effects on the repin

- RV-DEV-017 changes `backends/oxilean.py` and adds a module. 006C's base moves to its accepted candidate, and "byte-identical backends" then refers to those files.
- The package identity changes with it, so the registered checker identity is taken from the final build (IL05).
- RV-DEV-016 approved `FAIL` for a missing, changed or `sorry`-based theorem, while OxiLean gives `BLOCKED`. Links read the assessment, so both lead to the same result.

RV-DEV-013 stays open.
