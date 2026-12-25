# RLT-SDK-018 amendment 001: order, format 3 and legacy documents

2026-12-24. The [registration](RLT-SDK-018-REGISTRATION.md) at `4bc33a6ff23d6582905c99fde3fc627b05d2d27f` is **approved by Dan at P0**, and comes before RLT-SDK-013. It stays byte-identical. **This amendment is registered for review. Nothing is implemented.**

## 1. Order and format

- RLT-SDK-018 publishes **workspace format 3**: format 2 with the `dependencies` dimension.
- RLT-SDK-013 follows, and builds its execution links on that as **format 4**. A published format is immutable, so the two need a number each.
- The other changes of the registration stand.

`RV-DEV-017 accepted, scope-qualified` → `RV-DEV-018 accepted` → `RLT-SDK-018 accepted` → `RLT-SDK-013`, which also waits for 006B2, 006B3 and 006C

## 2. Legacy documents never establish unqualified verification

This is Dan's requirement. A legacy document is a version 1 correspondence result, an adapter report or comparison without the dependency field, or a format 1 or 2 workspace whose success rests on one of these.

| | Rule |
|---|---|
| Stored bytes | unchanged, and recomputed exactly |
| State | `NOT_ASSESSED`; no option waives it |
| Python | `passed` and `corresponds` are false; the original word stays readable |
| `reconcile`, `report`, `replay` | `DEPENDENCIES_NOT_ASSESSED`, **exit 3** in place of 0 |
| `freeze`, `verify`, `export`, `inspect`, `status` | exit 0 for a completed operation; the state on the first line |
| A contradiction | exit 1, as before |
| Results that rest on RLT kernel certificates only | as accepted: `NOT_APPLICABLE` |

A legacy result is lifted only by running its exports again under the new rule.

**The exit is a deliberate change for users.** The registration kept old formats wholly as they are. A script that reads only the exit would then still take a legacy result for a full success.

## Controls

[controls.json](evidence/rlt-sdk-018/amendment-001/controls.json): DL01 to DL11 and mutants DN01 to DN05, all NOT_RUN. **In all: 38 controls and 15 mutants.** DL06 replaces the expectation of DV05. DK01 now covers stored documents, and DL02 their exits. DK06 stands: every accepted test that has to change is named in the evidence before any code.

## Gates

1. RV-DEV-018 is independently accepted.
2. Dan approves this amendment.
3. **Stop** at a pinned candidate for independent acceptance.
