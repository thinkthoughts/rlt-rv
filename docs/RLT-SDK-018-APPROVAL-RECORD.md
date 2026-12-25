# RLT-SDK-018: approval record

2026-12-24. **Registration and amendment 001 approved by Dan, P0. Implementation is not authorized.** The approved files stay byte-identical.

| Document | Approved at |
|---|---|
| [Registration](RLT-SDK-018-REGISTRATION.md) | `4bc33a6ff23d6582905c99fde3fc627b05d2d27f` |
| [Amendment 001](RLT-SDK-018-AMENDMENT-001.md): workspace format 3, legacy documents, **exit 3 when legacy dependency evidence is unassessed** | `5029f47787d2c27749877505725325ce9338e22b` |

## Conditions on exit codes (Dan, 2026-12-24)

| | Required before acceptance |
|---|---|
| **1. Migration instructions** | A document for callers that read exit codes, delivered with the candidate. For each affected command it gives the old exit, the new exit, what each one means, and what a caller has to change |
| **2. Explicit tests** | Tests that run the commands as a calling script does and check the exits, for legacy and new documents alike |
| **3. Meaning of a legacy exit 0** | Exit 0 for `CORRESPONDS` says that two structures correspond. **It is never a dependency assessment and never a full verification.** The instructions say so, and tests check that no consumer reads it so |

A candidate that lacks any of these fails its acceptance. They are conditions on the implementation, and change no approved file.

The commands with a changed exit are `reconcile`, `report` and `replay`, on format 1 and 2 workspaces whose success rests on Lean exports: 0 becomes 3.

## Order

`RV-DEV-017 accepted, scope-qualified` → `RV-DEV-018 accepted` → `RLT-SDK-018` → `RLT-SDK-013`. No further amendment or implementation before the independent acceptance of RV-DEV-017. Historical evidence, frozen candidates and acceptance holds are preserved.
