# RLT-SDK-013: amendment 002, two clarifications

Registered 2026-12-24. **For review, not implemented.** Dan conditionally approved [amendment 001](RLT-SDK-013-AMENDMENT-001.md) at `d780793bb8e5d88a799ee71e418c3d8b9c2185b7` and asked for these. Earlier documents and controls stay byte-identical; this file applies where they differ.

## 1. Strict mode on formats 1 and 2

These formats link no theorem to a run, so correspondence is unassessed. Amendment 001 let strict mode exit 0 beside a note. **Now success requires that the user excludes correspondence explicitly, and the result says so.**

| Command on a satisfied, pinned workspace | `verification` | Exit |
|---|---|---|
| format 1 or 2, `--strict` | CORRESPONDENCE_NOT_ASSESSED | 3 |
| format 1 or 2, `--strict --exclude-correspondence` | SATISFIED_EXCLUDING_CORRESPONDENCE | 0 |
| format 3, `--strict` | SATISFIED | 0 |
| format 3, `--strict --exclude-correspondence` | refused | 2 |

- The plain word `SATISFIED` belongs to format 3 alone.
- The excluding word appears in JSON, on the first line of text, and in Python.
- The option hides nothing: a contradicted obligation still exits 1, and an unresolved or unpinned one 3.
- Format 3 lists theorems that have no execution linked.

## 2. One meaning for each strict exit

Amendment 001 contradicted itself. Its strict table gave 3 for everything unresolved, and its replay table gave 1 for a replay that differs without a contradiction.

**Rule: the strict exit follows from the verification word alone.** The replay status is a separate field and sets no exit.

| Verification | Exit |
|---|---|
| SATISFIED, SATISFIED_EXCLUDING_CORRESPONDENCE | 0 |
| **CONTRADICTED** | **1** |
| UNRESOLVED, PIN_REQUIRED, CORRESPONDENCE_NOT_ASSESSED, NOT_RECONCILED | 3 |

An operation that is refused exits 2, and one that fails 70.

| Replay | Either side contradicted | Otherwise |
|---|---|---|
| REPRODUCED | CONTRADICTED, 1 | from both sides' own results |
| DIFFERS, INVALID | CONTRADICTED, 1 | **UNRESOLVED, 3** (was 1) |
| INCOMPLETE | CONTRADICTED, 1 | UNRESOLVED, 3 |

- In strict mode, exit 1 now means *contradicted* and nothing else.
- Format 3 uses the same exits in default mode for `reconcile`, `report` and `replay`.
- Formats 1 and 2 in default mode keep their accepted exits, including 1 for a differing replay.

## Coordination

| Item | State |
|---|---|
| A1 | [RV-DEV-017](https://github.com/thinkthoughts/rlt-rv/blob/0f57dd4eae6c880246a530a71ba0fc468b31f713/docs/RV-DEV-017-REGISTRATION.md), registered in the RV-DEV-016 workstream |
| A2 | [RV-DEV-018](https://github.com/thinkthoughts/rlt-rv/blob/6e07ebea516165b0c1a298c616eb5fc35df7f40f/docs/RV-DEV-018-REGISTRATION.md), registered there; follows RV-DEV-017 |
| Theorem report | [RV-DEV-016 amendment 001](https://github.com/thinkthoughts/rlt-rv/blob/b90572a44c5c27c2d9098d669f14b2940be9ce9e/docs/RV-DEV-016-AMENDMENT-001.md), which lists this path among its consumers |
| History in RLT-RV | [RLT-RV-009](https://github.com/thinkthoughts/rlt-rv/blob/43862350fd0788a9c97fba0eab2e2014f3d32a21/docs/RLT-RV-009-REGISTRATION.md), a proposal with the same resolution rule and record format |

**This work opens no correction of its own for A1 or A2.** It reads their results. [dependencies.json](evidence/rlt-sdk-013/amendment-002/dependencies.json) is current.

## Controls

[amendment.json](evidence/rlt-sdk-013/amendment-002/amendment.json) adds 16 controls and 5 mutants, for **156 controls and 49 mutants** in all. It replaces the expectations of AO04, AO06 and AO07, and the replay table of amendment 001.

The [self-check](evidence/rlt-sdk-013/amendment-002/check_amendment.py) confirms, over 24 verification inputs and 288 replay cases, that exit 1 occurs exactly for a contradiction, that exit 0 on an old format needs the option, and that DIFFERS and INVALID are the only replay exits that changed.

BL01 to BL09 and BR01 to BR07 join gate SG-6.

## Standing

No code exists. Work stops here for Dan's review. RV-DEV-013 stays open.
