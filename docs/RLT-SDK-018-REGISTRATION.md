# RLT-SDK-018: dependency assessment in the SDK (registration 001)

2026-12-24. **REGISTERED FOR REVIEW, NOT IMPLEMENTED.** Dan asked for this as a correction separate from [RV-DEV-018](https://github.com/thinkthoughts/rlt-rv/blob/3fdacf6e8d5f823550f841239618318cc8752318/docs/RV-DEV-018-AMENDMENT-002.md), which supplies the dependency state that the SDK has to present. Accepted base read: `5b8a95e3541be478cee18e3a52305681daa41641`.

## Rule

> A successful proof replay may stand beside an unresolved dependency assessment. It is never presented as an unqualified verification success.

1. **Two separate facts.** `proof_replay` says that the checker accepted the records. `dependencies` says whether everything the theorem rests on is known: `COMPLETE`, `INCOMPLETE` or `NOT_ASSESSED`.
2. **Shown together.** Wherever `ACCEPTED`, `PASS`, `agree_pass` or `CORRESPONDS` appears, the dependency state appears in the same row or line.
3. **Success needs `COMPLETE`.** Exit 0, `passed`, `corresponds` and a satisfied claim all require it.
4. **A missing field reads as `NOT_ASSESSED`.**
5. **Replay repeats a state and never improves it.**

## What the accepted SDK does

[Probe](evidence/rlt-sdk-018/probe-result.json) on unmodified code, with a report from a stand-in backend whose dependency closure is set to `UNRESOLVED`:

| | Shown |
|---|---|
| `assessment`, `passed` | `UNRESOLVED`, false. **This part is already right** |
| Workspace dimensions | `proof_replay: ACCEPTED`, `axiom_policy: SATISFIED`, and none for dependencies |
| Workspace closure field | `PASS` |
| Where the gap appears | one entry in the list of open items |

From reading the code:

- A workspace **comparison** claim succeeds on the native word `COMPARED`, which says nothing about dependencies.
- `lean compare` leaves `agree_pass` rows out of its table.
- `correspond` and `doctor` are pinned to version 1 of the correspondence result, whose `CORRESPONDS` leaves dependencies open.

## Changes

| File in `sdk/src/rlt_sdk/` | Change |
|---|---|
| `lean_backends.py`, `lean_cli.py` | the state in the result, its text and the comparison table |
| `correspondence.py`, `doctor.py`, `_pins.py` | version 2 of the correspondence result; version 1 documents stay readable |
| `workspace/ops.py`, `model.py`, `core.py`, `render.py` | the dimension `dependencies`, its fields, and its part in deciding a claim |
| `workspace/policies/` | new versions for verify, compare and correspond; the 1.0.0 files stay |
| workspace schemas | the dimension, in the next workspace format |

**Byte-identical:** `src/rlt_rv/` as accepted with RV-DEV-018, `studio/`, `spec/`, the workspace schemas of formats 1 and 2, the existing policies and all accepted evidence.

**Formats 1 and 2** have closed schemas, and their reports are recomputed and compared. They stay byte for byte as they are. A new run in such a workspace leaves the obligation unresolved and names the state as an open item.

## Controls

[controls.json](evidence/rlt-sdk-018/controls.json), all NOT_RUN.

| Group | Count | Covers |
|---|---|---|
| DV | 5 | verification results |
| DC | 7 | comparison and correspondence |
| DW | 9 | workspaces, reports and replay |
| DK | 6 | compatibility and false claims |
| **Total** | **27** | |
| DM | 10 | wrong versions |

## Dependencies

`RV-DEV-017 accepted, scope-qualified` → `RV-DEV-018 implemented, accepted` → `RLT-SDK-018 implemented, accepted` → Studio, in a step of its own after Studio 002.

- **RLT-SDK-013** also changes `core.py`, `model.py`, `render.py` and `_pins.py`, reserves workspace format 3, and keeps `ops.py` byte-identical. The two therefore need an agreed order. It stays unlinked here, because blind reviewers are asked to leave its history unread.
- The accepted OxiLean and Nanoda builds are unaffected.

## Decision for Dan

**Which SDK correction comes first?** Recommended: RLT-SDK-018. It waits only for 017 and 018, while RLT-SDK-013 is held with 006B2. Format 3 would then be defined once, with the `dependencies` dimension, and RLT-SDK-013 would build on it. That needs an amendment to RLT-SDK-013, which this page does not make.

## Limits

- The probe uses a stand-in report, and the rest of the assessment comes from reading code. No command line run was made.
- Studio colours `ACCEPTED` and `CORRESPONDS` as good. It inherits the gap until its own step.
- The list of accepted tests that have to change (DK06) belongs in the evidence before any code.

## Gates

1. RV-DEV-018 is independently accepted.
2. Dan approves this registration and the order above.
3. Controls and mutants run as registered; formats 1 and 2 recompute byte for byte.
4. **Stop** at a pinned candidate for independent acceptance.
