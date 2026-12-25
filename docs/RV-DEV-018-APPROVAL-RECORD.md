# RV-DEV-018: approval record

2026-12-24. **Registration approved by Dan, P0. Implementation waits for gate 1.** The approved files stay byte-identical.

| Document | Approved at |
|---|---|
| [Registration](RV-DEV-018-REGISTRATION.md) | `6e07ebea516165b0c1a298c616eb5fc35df7f40f` |
| [Amendment 001](RV-DEV-018-AMENDMENT-001.md) and [plan](RV-DEV-018-PLAN.md) | `439270a731ed931c8a0c77dd614ebce3a5acedeb` |
| [Amendment 002](RV-DEV-018-AMENDMENT-002.md), with its reporting files | `3fdacf6e8d5f823550f841239618318cc8752318` |

**Files approved for change:** `backends/lean_export.py`, `backends/oxilean.py`, `backends/engines.py`, `correspondence/lean4export.py`, `correspondence/compare.py`, `correspondence/result.py` and `spec/README.md`. **New:** `correspondence-result-2.schema.json`, in `spec/` and in `src/rlt_rv/data/`.

## Legacy version 1 documents

Dan's requirement: **they remain dependency-unassessed and never establish unqualified verification.** This holds for stored and new documents, whatever their status word.

| Legacy document | Reads as |
|---|---|
| `correspondence-result/1`, `declaration-correspondence/1` | `NOT_ASSESSED` |
| adapter reports and engine comparisons without the field | `NOT_ASSESSED` |
| any of these with a field added afterwards | refused, or `NOT_ASSESSED` |

The documents and the exits of RLT-RV's own version 1 commands stay as accepted: exit 0 there answers whether two structures correspond. The message line then names the open dependencies. A dependency statement comes only from the exports, through version 2.

To tell reports apart, the adapter report also names the engine version that made it.

[Controls](evidence/rv-dev-018/approval/legacy-controls.json): LV01 to LV07 and mutants LG01 to LG03, all NOT_RUN. **In all: 59 controls and 25 mutants.**

## Conditions on exit codes (Dan, 2026-12-24)

| | Required before acceptance |
|---|---|
| **1. Migration instructions** | A document for callers that read exit codes, delivered with the candidate. For each affected command it gives the old exit, the new exit, what each one means, and what a caller has to change |
| **2. Explicit tests** | Tests that run the commands as a calling script does and check the exits, for legacy and new documents alike |
| **3. Meaning of a legacy exit 0** | Exit 0 for `CORRESPONDS` says that two structures correspond. **It is never a dependency assessment and never a full verification.** The instructions say so, and tests check that no consumer reads it so |

A candidate that lacks any of these fails its acceptance. They are conditions on the implementation, and change no approved file.

Here this concerns the version 1 commands of RLT-RV, whose exits stay as accepted.

## Gate 1

A scope-qualified independent acceptance of RV-DEV-017, by its [handoff](https://github.com/thinkthoughts/rlt-rv/blob/0a175bffe38d54a5dec6198c699b62ff72d259fe/docs/RV-DEV-017-HANDOFF.md): part A for the axiom identities, part B leaving the literal defect open. The candidate `1b4ef3c50cbfa02b5714814b8f5ebe0acb38b18a` stays frozen.
