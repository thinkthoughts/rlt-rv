# RLT-RV-006B: amendment 001

Registered 2026-12-23, before any checker code. Dan approved implementation of the [registration](RLT-RV-006B-REGISTRATION.md) the same day, with two conditions. The original rules, 49 controls and 10 mutants stay exactly as registered. This adds 16 controls and 6 mutants in [amendment-001.json](evidence/rlt-rv-006b/amendment-001.json).

## Approved

- `CONTRADICTED` is the status for the backlog's "correspondence FAIL".
- IDs 006A and 006B are kept. RV-DEV-013, 014 and 015 are marked Assessed.
- Work stops at the independent acceptance gate.

## Condition 1: termination evidence belongs to the same program and contract

| Tie | Requirement |
|---|---|
| Program | the declaration name and source digest agree between the record, the theorem's source, the run and the evidence |
| Statement | in an export replay, the theorem's own statement names that declaration; the checker reads this from the export |
| Contract | the evidence names the same theorem, contract mode and proof document digest |
| Cases | the evidence lists the case it is used for |
| Termination theorem | it is in the same proof document, accepted by every engine that ran, and its statement names the same program |

Evidence that breaks a tie counts as absent. A total contract is held to the last tie too; if it breaks, the contract is treated as unstated. Termination evidence always rests on a theorem here. A reviewed argument would need the strength levels of RV-DEV-015.

## Condition 2: the limits of an operator's reading stay visible

A person says which value the theorem states or excludes. Every result repeats that reading, who gave it, and `"checked": false`. For a native Lean check there is no export, so its axioms and the program it names are the operator's statement as well, and are marked so.

## Status of RV-DEV-013

This candidate is a standalone checker. **RV-DEV-013 stays open** until the checker is integrated into RLT-RV's own verification path, which needs its own registration.
