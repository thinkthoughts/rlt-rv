# RV-DEV-018 amendment 002: Lean 4.30.0, and reporting inside the correction

2026-12-24. **By Dan's decisions of this date. Registered, not implemented.** The registration, amendment 001, the plan and their controls stay byte-identical. Where they differ, this page decides.

## Dan's decisions

| | Decision |
|---|---|
| 1 | The changes to `backends/lean_export.py`, `backends/oxilean.py` and `correspondence/lean4export.py` are **approved**. This meets gate 2 |
| 2 | Unlisted Lean versions stay `NOT_ASSESSED`, also for theorems without literals. 4.30.0 is registered after a source check |
| 3 | Comparison and correspondence reporting join the correction, with controls registered first |
| 4 | The SDK gets a correction of its own: [RLT-SDK-018](https://github.com/thinkthoughts/rlt-rv/blob/rlt-sdk-018-registration/docs/RLT-SDK-018-REGISTRATION.md) |
| 5 | **RV-DEV-018 is P0**, since verification and correspondence can both conceal unacceptable dependencies |

**Gate 1 is now: RV-DEV-017 has received a scope-qualified independent acceptance.** The record has to separate the corrected axiom identities from the literal-dependency defect that stays open. A plain "accepted" leaves the gate closed.

## Lean 4.30.0

[source-check.json](evidence/rv-dev-018/amendment-002/source-check.json) pins tag `v4.30.0` at commit `d024af099ca4bf2c86f649261ebf59565dc8c622`. The kernel builds literals from the same seven constants, gives them the same types and expands them with the same code as the four versions listed before.

The table is now **4.30.0, 4.32.0-rc1, 4.35.0, 4.37.0, 4.37.1**, compared as exact text.

RLT-LEANQEC-CONTRIB-001B is therefore within reach again. **Its new result is still to be observed** (LA04): the exports are absent here and have to be rebuilt to their recorded digests.

## What reporting conceals today

[Probe](evidence/rv-dev-018/amendment-002/probe-result.json), the same on `5b8a95e` and on the RV-DEV-017 candidate:

| Case | Reported today |
|---|---|
| Genuine export against one with `sorryAx` behind the literal | `CORRESPONDS`, exit 0, axioms "none" on both sides, in both profiles |
| The same pair in the research report | `STRUCTURALLY_IDENTICAL_STRICT` |
| One engine rejects `String.ofList`, another accepts it | `agree_pass` |

## Files

| File | Change |
|---|---|
| `backends/engines.py` | each row gains `dependencies`: status, missing constants, axioms. The document gains the rule's name and a count by status |
| `correspondence/result.py` | `correspondence-result/2`, on request |
| `correspondence/compare.py` | `declaration-correspondence/2`, on request, and the option `--dependencies` |
| `correspondence-result-2.schema.json` | new, in `spec/` and in `src/rlt_rv/data/` |
| `spec/README.md` | a section for the new schema |

**Checked, and byte-identical:** `axiom_identity.py`, which already counts literals; `nanoda.py`; `correspondence/__init__.py` and `controls.py`; the outcome specification; the version 1 schema; all of `sdk/` and `studio/`.

## Why a version 2

- The version 1 schema is closed and published as immutable, and the accepted SDK pins it.
- Accepted tests expect `CORRESPONDS` for exports from Lean 4.37.0-rc1, and for some without any version. Failing these closed in version 1 would break them.

So **version 1 keeps its shape and its meaning**, and gains the literal edges: it then reports a hidden `sorryAx` as a difference. **Version 2 states the dependency assessment:**

| Situation | Status | Exit |
|---|---|---|
| any difference | `DIFFERS` | 1 |
| no difference, and a side `INCOMPLETE` or `NOT_ASSESSED` | `NOT_ESTABLISHED` | 3 |
| no difference, both sides `COMPLETE` | `CORRESPONDS` | 0 |

**Every version 1 document, old or new, reads as `NOT_ASSESSED`.** Its `CORRESPONDS` is no statement about dependencies.

For engine comparisons the outcome words keep their specified meaning. `PASS` says that the engines accepted the records. The new field beside it says what those records rest on.

A count with the oracle over the 41 exports that the accepted correspondence tests read finds none whose closure the literal rule changes.

## Controls

[controls.json](evidence/rv-dev-018/amendment-002/controls.json), all NOT_RUN:

| Group | Count | Covers |
|---|---|---|
| LA | 3 | Lean 4.30.0 |
| CR | 11 | correspondence results |
| RR | 3 | the research report |
| EC | 9 | engine comparison |
| AX | 2 | RV-DEV-017 stays intact |
| **New** | **28** | with the 24 registered before: **52** |
| RM | 12 | wrong versions, with LM01 to LM10: **22** |

LA02's expectations are unchanged. LC22 now also means that version 1 documents stay byte-identical on accepted inputs.

## Limits

- Until RLT-SDK-018 is accepted, the SDK keeps showing version 1, and comparison results without the new field.
- The source check and the probe come from one developer session. The engine rows in the probe are stand-ins.
- RLT's own example export, `RLT001`, comes from Lean 4.37.0-rc1, which is unlisted. Version 2 will give it `NOT_ESTABLISHED` until that version has been checked and registered.

## Gates

1. Scope-qualified independent acceptance of RV-DEV-017.
2. Implementation on that candidate; 52 controls and 22 mutants; accepted suites with the same results.
3. **Stop** at a pinned candidate for independent acceptance.
