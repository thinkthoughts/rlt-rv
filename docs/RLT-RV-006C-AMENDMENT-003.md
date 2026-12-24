# RLT-RV-006C: amendment 003, one way to classify an execution

Registered 2026-12-23 on Dan's approval. **006C stays unimplemented.** Earlier documents stay as written; this file applies where they differ.

## Dependency

006C builds on an **independently accepted candidate of RLT-RV-006B3** ([registration](https://github.com/thinkthoughts/rlt-rv/blob/rlt-rv-006b3/docs/RLT-RV-006B3-REGISTRATION.md), [amendment 001](https://github.com/thinkthoughts/rlt-rv/blob/rlt-rv-006b3/docs/RLT-RV-006B3-AMENDMENT-001.md)). 006B3 in turn builds on 006B2, whose acceptance is decided on its own. After both, 006C is repinned, its controls are checked again, and Dan gives the go-ahead.

## Rule

**Every execution entry is classified through the 006B3 caller, and through nothing else.** RLT-RV never calls the checker's functions directly, never reads its exit status, and never takes a result document it finds on disk.

One rule comes before KA1 to KA10:

| Rule | When | Entry result |
|---|---|---|
| KX0 | the caller reports `EXECUTION_FAILURE`, or raises an error | BLOCKED |

By rule EA4 a blocked entry gives overall `INCOMPLETE`. **A failed check can hold back `VERIFIED` and can never cause `FAIL`.** `REFUSED` goes to KA1, as before.

## Controls against a bypass

[amendment.json](evidence/rlt-rv-006c/amendment-003/amendment.json) adds 16 controls and 9 mutants, for **153 controls and 40 mutants** in all.

| Group | Covers |
|---|---|
| XC01–XC05 | execution failures, refusals, and exits 0 and 1 without a report |
| XC06–XC08 | correct-looking or stored results offered while the caller fails |
| XC09–XC11 | a failing stand-in, imports, and process starts |
| XC12–XC16 | the source of the digest, stored results, hand-made outcomes, errors, and the older command |

XC09 is the strongest: with a caller that always fails, no path may settle an entry.

RV-DEV-013 stays open until both the RLT-RV and the SDK reconciliation paths are independently accepted.
