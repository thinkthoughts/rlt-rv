# RLT-OXI-003: approval record

2026-12-24. **Dan approved the registrations of G3, G6 and G7. Implementation stays unauthorized.** The approved files, at `76dda31754b9539bc0d8b2f7469d5e564d06db1a`, stay byte-identical.

| Registration | Priority | Controls / mutants, amendment 001 included |
|---|---|---|
| [G7](RLT-OXI-003-G7-REGISTRATION.md) · verify reports bound to what they checked | **P0** | 23 / 7 |
| [G3](RLT-OXI-003-G3-REGISTRATION.md) · unidentified builds are diagnostic only | **P0** | 21 / 7 |
| [G6](RLT-OXI-003-G6-REGISTRATION.md) · outcome documents | **P1** | 11 / 4 |

## Decisions

| | Decision | Recorded in |
|---|---|---|
| 1 | Priorities as above | this page |
| 2 | The registered order stands. **G7 stays behind RLT-SDK-018** | [dependencies](evidence/rlt-oxi-003-corrections/amendment-001/dependencies.json) |
| 3 | Affected verification reports are **disqualified now** from satisfying an obligation by themselves. A fresh replay may establish the obligation separately and never validates the defective report | [amendment 001](RLT-OXI-003-AMENDMENT-001.md), section 1 |
| 4 | A matching build record is accepted for **provisional** identification when the executable's digest is independently measured. Build identity, builder-reported provenance and independently reproduced builds are kept apart | amendment 001, section 2 |
| 5 | **I1 and I2 are mandatory successor corrections.** No option waives an incomplete dependency assessment for a verification success | [I1 and I2](RLT-OXI-003-I1-I2-REGISTRATION.md) |
| 6 | L08 stays an unresolved deviation; 9 of 10 stands | [freeze record](RLT-OXI-003-FREEZE.md) |
| 7 | A historical impact assessment is registered for G3, G7, I1 and I2 | [impact assessment](RLT-OXI-003-IMPACT-REGISTRATION.md) |
| 8 | RLT-SDK-013 follows G3 and G7. Its amendment stays owed until RV-DEV-017 is independently accepted | dependencies |

## Order

`RV-DEV-017 accepted, scope-qualified` → `RV-DEV-018` → `RLT-SDK-018` → `successor of B (I1)` → `G7`, `G3` → `G6`, and `RLT-SDK-013` after G7 and G3. The successor of A (I2) follows RV-DEV-018 and an accepted A.

Both candidates stay frozen: A `62febda11adfcbf1abe5066507f76cf75d5b0f10`, B `893fb448a99930f79fb5047c90a409ff0d0ca083`. All holds stand.
