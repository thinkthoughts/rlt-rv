# RLT-RV-006C: amendment 004, two mandatory acceptance gates

Registered 2026-12-24 on Dan's approval. **006C stays unimplemented.** Earlier documents stay as written; this file applies where they differ.

## Rule

**A failure code always keeps its outcome type and its provenance.** Wherever RLT-RV or the SDK stores, shows or passes on a code of the 006B3 caller, it stands together with:

- the outcome type, `EXECUTION_FAILURE` or `REFUSED`;
- the invocation, the record digest, and the checker's version and source digest.

The reason is one shared word. `TIMEOUT` is a failure code of the caller and also an outcome of the accepted specification. On its own, the word would pass for the specification outcome.

## Controls

| Control | Covers |
|---|---|
| XC17 | three events named `TIMEOUT` in one reconciliation stay distinct in every report: the checker, a kernel engine, and the recorded program run |
| XC18 | every failure code keeps its type and provenance everywhere; a bare code is refused, and no specification outcome field holds one |

Two mutants go with them: MX10 copies the code alone, and MX11 drops the provenance. 006C now has **155 controls and 42 mutants**. The [machine-readable form](evidence/rlt-rv-006c/amendment-004/amendment.json) is authoritative.

## Mandatory gates

Two deviations of 006B3 were accepted on conditions that only 006C can meet. **006C is accepted only if both gates pass, with independent evidence.**

| Gate | Carries | Controls | If it fails |
|---|---|---|---|
| **CG1** | A07: downstream interpretation cannot confuse the two meanings of `TIMEOUT` | XC01, XC17, XC18 | 006C stays unaccepted, and the acceptance of A07 lapses |
| **CG2** | K03: 006C cannot bypass the caller | XC01 to XC16 | 006C stays unaccepted, and the acceptance of K03 lapses |

A pass by the developer prepares a gate. It never passes one.

## Freeze

Development of the 006 series is frozen. 006C starts only after independent acceptance of 006B2 and 006B3, a repin, a new check of its controls, and Dan's go-ahead. RV-DEV-013 stays open.
