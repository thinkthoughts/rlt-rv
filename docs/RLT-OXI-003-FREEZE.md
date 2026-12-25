# RLT-OXI-003: freeze record

2026-12-24, by Dan's decisions of this date. **Both candidates are frozen. No further implementation.** Neither is independently accepted.

| Candidate | Commit | Tree |
|---|---|---|
| **A**, cross-kernel controls | `62febda11adfcbf1abe5066507f76cf75d5b0f10` | `49f26f35847c4f43b6f97d1b4eb8e4cd9d5a4bdb` |
| **B**, SDK correction, on top of A | `893fb448a99930f79fb5047c90a409ff0d0ca083` | `819fc3588892e6495628f07cbfef9c719c9fd866` |
| Developer report and sealed evidence | `3f72ba2dd4d69b3654b0c31f802e10d58ff7e8a8` | manifest `3a30af0623797507f7df7999e7090843888f3bb5f51682f2c9c36a7214775795` |

Branches `rlt-oxi-003` and `rlt-oxi-003-c1` stay at these heads. This record and the registrations stand on `rlt-oxi-003-registrations`. A correction becomes a new candidate with its own pin.

## Decisions

| | Dan's decision | Where it is kept |
|---|---|---|
| 1 | Unidentified Nanoda builds may serve diagnostics and never satisfy an accepted obligation | [G3](RLT-OXI-003-G3-REGISTRATION.md) |
| 2 | G3, G6 and G7 are registered separately, in step with RV-DEV-018 and RLT-SDK-018 | [G3](RLT-OXI-003-G3-REGISTRATION.md), [G6](RLT-OXI-003-G6-REGISTRATION.md), [G7](RLT-OXI-003-G7-REGISTRATION.md) |
| 3 | G7 is **P0**, because it permits a false verification success | [G7](RLT-OXI-003-G7-REGISTRATION.md) |
| 4 | L08 stays a recorded deviation until it is independently adjudicated | below |
| 5 | Full verification stays blocked until RV-DEV-017 and RV-DEV-018 are independently accepted | below |

This replaces the request for rulings on L08 and G3 in the [acceptance instructions](RLT-OXI-003-ACCEPTANCE.md), which stay byte-identical.

## L08: pending adjudication

| | |
|---|---|
| Registered | `NOT_ESTABLISHED`, before the run, in [live.json](evidence/rlt-oxi-003/live.json) |
| Observed | `REJECTED`: OxiLean and Nanoda both reject `KGuardCollision.bad` |
| Accepted O2 matrix | the same: `FAIL` in every engine |
| Developer's reading | the registered expectation was wrong and the rule is right. **This is the author's opinion and decides nothing** |
| Result | stays 9 of 10 |

An adjudicator other than the developer decides between a registration error and a defect in the order of statuses. The replay script counts L08 as known; its `PASS` means that the deviation was reproduced, and nothing more.

## Two findings on the frozen candidates

Found while aligning with RLT-SDK-018, which was approved while these candidates were being built. [Probe](evidence/rlt-oxi-003-corrections/observed.txt).

| Id | Finding |
|---|---|
| **I1** | B: `lean compare --verdict-exit` ends with 0 for `simple_add`, whose dependencies are `NOT_ASSESSED`. RLT-SDK-018 asks for `COMPLETE` before any exit 0 |
| **I2** | A: in scope `kernel`, `Fx.target` of `LitSorry.ndjson` is **`ACCEPTED`, exit 0, although it rests on `sorryAx` behind a literal.** One engine was required; with pinned Nanoda added the result is `INCOMPLETE`, since Nanoda refuses the file. The evidence says `NOT_ASSESSED`, and the approved rule lets no option waive that |

**Meaning until corrected:** `ACCEPTED` in scope `kernel` and exit 0 of `--verdict-exit` say that the named kernels accepted the records. They satisfy no accepted obligation and are never a full verification. An acceptance of A or B has to be scope-qualified and name I1 or I2 as open.

Part B also lets a claim resting on an unidentified build succeed (control K07, registered so before decision 1). G3 replaces that rule.

## Prerequisites

[dependencies.json](evidence/rlt-oxi-003-corrections/dependencies.json)

`RV-DEV-017 accepted, scope-qualified` → `RV-DEV-018` → `RLT-SDK-018` → `successor of B (I1)` → `G7`, `G3` → `G6`

- The successor of A (I2) needs RV-DEV-018 and an accepted A.
- B, G3, G7 and RLT-SDK-018 all change `workspace/ops.py`, so each starts from the one accepted before it.
- **RLT-SDK-013** keeps `ops.py` byte-identical to its base. It has to follow G3 and G7, which needs an amendment there. By your ruling none is made before RV-DEV-017 is accepted; it is listed here as owed.
- **Full verification** needs the whole chain. In A, scope `full` stays `INCOMPLETE` by its code, also once 017 and 018 are accepted, until the successor of A is.

O3, F1, F1-C1, O4, SDK-004D, the 006 series and every other hold stand as they were. G8 stays open and fails safe.
