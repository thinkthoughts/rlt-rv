# RLT-SDK-013: amendment 003, after RLT-SDK-018

Registered 2026-12-24. **For review, not implemented.** Dan placed RLT-SDK-018, the dependency assessment in the SDK, before this work and asked for this amendment. The registration and amendments 001 and 002 stay byte-identical; this file applies where they differ.

## 1. A new prerequisite

**D14: [RLT-SDK-018](https://github.com/thinkthoughts/rlt-rv/blob/5029f47787d2c27749877505725325ce9338e22b/docs/RLT-SDK-018-AMENDMENT-001.md) is independently accepted.** Both change `core.py`, `model.py`, `render.py` and `_pins.py`.

`RV-DEV-017` → `RV-DEV-018` → `RLT-SDK-018` ┐
`006B2` → `006B3` → `006C` ─────────────────┴→ `RLT-SDK-013` → its acceptance → `RV-DEV-013 may close`, once RLT-RV-009 is accepted too

The base is one tree that holds the accepted 006C and the accepted RLT-SDK-018. `ops.py` and the policies stay byte-identical to that base.

## 2. The execution lane becomes format 4

RLT-SDK-018 publishes workspace format 3, which is format 2 with a `dependencies` dimension. A published format is immutable. **So every "format 3", `registration/3` and `schemas-3` in this work's earlier documents reads as format 4.** Format 3 links no theorem to a run, and is treated as an old format for correspondence. The planned extension by RLT-RV-008 stage B follows format 4.

## 3. Dependencies in links and in strict mode

- **A theorem link needs `COMPLETE`.** Without it a theorem neither supports an entry nor establishes a contradiction: the entry is `NOT_ESTABLISHED` or `CONTRADICTION_OPEN`.
- **No option excludes dependencies.** `--exclude-correspondence` excuses correspondence alone.
- A contradiction still outranks everything, with exit 1.

| `--strict` on a satisfied, pinned workspace | Alone | With `--exclude-correspondence` |
|---|---|---|
| format 1 or 2, resting on Lean exports | DEPENDENCIES_NOT_ASSESSED, 3 | **DEPENDENCIES_NOT_ASSESSED, 3** (was 0) |
| format 1 or 2, RLT kernel certificates only | CORRESPONDENCE_NOT_ASSESSED, 3 | SATISFIED_EXCLUDING_CORRESPONDENCE, 0 |
| format 3, `COMPLETE` | CORRESPONDENCE_NOT_ASSESSED, 3 | SATISFIED_EXCLUDING_CORRESPONDENCE, 0 |
| format 4, `COMPLETE` | SATISFIED, 0 | refused, 2 |
| format 3 or 4, any other dependency state | UNRESOLVED, 3 | 3, or refused in format 4 |

In default mode, formats 1 to 3 behave as in the accepted RLT-SDK-018.

## Controls

[amendment.json](evidence/rlt-sdk-013/amendment-003/amendment.json) adds 13 controls and 5 mutants, for **169 controls and 54 mutants** in all, every one NOT_RUN. It lists the expectations that it replaces. DE01 to DE13 join gate SG-6.

The [self-check](evidence/rlt-sdk-013/amendment-003/check_amendment.py) covers 144 strict cases. Exit 0 occurs in 6, each satisfied, pinned and with dependencies complete or not applicable. Exit 1 occurs exactly for a contradiction. Three of the five mutants are caught by the named controls; DX01 and DX05 need code.

[dependencies-current.json](evidence/rlt-sdk-013/dependencies-current.json) is updated.

## Standing

No code exists. The hold on 006B2 and its dependents is unchanged, and RV-DEV-013 stays open. Work stops here for Dan's review.
