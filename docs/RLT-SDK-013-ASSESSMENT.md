# RLT-SDK-013: assessment of the SDK path for RV-DEV-013

2026-12-24. Developer-side assessment, held for Dan's review. No accepted code was changed and nothing ran on the VPS.

| Pin | Commit |
|---|---|
| Accepted SDK 0.1.0.dev5 and RLT-RV, as audited | `5b8a95e3541be478cee18e3a52305681daa41641` |
| 006B3 candidate, frozen, independently unverified | `ddc92bc129598c18226c4cfd149d57b24615c6d5` |
| 006C registration with amendments 001 to 004, unimplemented | `3249722952d68fb5bb3f7ffc4dd817bfc700b86c` |

## Answer

**006B3 and 006C together leave the SDK exactly where it is today.** The SDK has its own reconciler and imports none of the files that 006C changes. In the accepted SDK, a theorem and a run that contradicts it still give exit 0, and an independent replay then reports `REPRODUCED` (S01).

Copying 006C into the SDK would also be wrong in four places, because the two reconcilers work differently:

| | RLT-RV | SDK | Consequence |
|---|---|---|---|
| When checks run | during `reconcile` | during `execute`; `reconcile` is recomputed by six commands, up to three times each, and some of them promise to execute nothing (S06) | 006C's rule "never reuse a stored outcome" needs an SDK form |
| What counts | every entry | required obligations only (S02) | an optional contradiction gives exit 0 |
| Expected outcome | none | registered; a control that expects a negative result is satisfied by it (S03) | a contradiction could be registered as success |
| History | one reconciliation | many attempts in one workspace | an attempt can be repeated or left out |

## What 006B3 leaves open

| | Finding | Evidence |
|---|---|---|
| **A1** | **The checker's identity is compared with itself unless the caller's user supplies it.** I altered a copy of the installed package so that contradictions read as agreement. Its default call returned `CONSISTENT` for Velvet C16. With the registered identity it returned `OTHER_CHECKER`. **Corrected the same day:** a checker that also states the registered identity still passes, so naming it is too weak ([006C amendment 005](https://github.com/thinkthoughts/rlt-rv/blob/rlt-rv-006c-registration/docs/RLT-RV-006C-AMENDMENT-005.md)) | B03 |
| **A2** | A stored outcome has no public full test. I edited one from `CONTRADICTED` to `CONSISTENT` and renewed its digests; the public digest check passed. Only a private function sees the change | B05 |
| **A3** | Its identity covers the whole `rlt_rv` package, so any added file gives a new one. The pin therefore belongs to one accepted build | B04 |
| **A4** | Its registered limits stay: a hostile process of the same user can forge a report, and the operator's reading of the main theorem is unchecked | trust boundary |

A1 follows from the documented limit that "the checker states its own identity". It becomes a defect when an integration relies on the default.

## What the registered 006C leaves open

| | Finding | Evidence |
|---|---|---|
| **C1** | No control says where the expected checker identity comes from. A1 therefore reaches RLT-RV as well | B03, text search |
| **C2** | Its bypass gate CG2 scans `src/rlt_rv` only. The SDK is unscanned | XC10 |
| **C3** | It keeps the version label. Today the accepted RLT-RV and the one with the checker both install as `0.4.0+sdk004c`, and the SDK requires exactly that label | S10, B01 |
| **C4** | "Reproduced" means *run again in this reconciliation*, by the same operator on the same machine. In the SDK, `REPRODUCED` already means *a reviewer's replay agrees* | amendment 001 |
| **C5** | Its entry rules and its test of stored results have no interface that the SDK could import | registration |

## Termination semantics

- 006B2's correction holds through the 006B3 caller: theorems of nontermination, theorems about another input and mere mentions all stay `NOT_ESTABLISHED` (B06).
- The SDK can run no registered program and keep its output. Every run would stay recorded only, so **no entry could be settled**, in either direction (S08).
- The accepted sandbox can do it unchanged, if Lean lies outside the home folders and gets 8 GiB of address space. At 4 GiB it fails to start (S11).
- `lean --run` interprets. Calling that *compiled execution* would be wrong.
- Velvet C16 imports Velvet, so repeating it needs a built Velvet as well. Until then it stays an open contradiction.
- `TIMEOUT` already has four meanings in this path, and the SDK turns its own into a kernel outcome (S09).
- Questions about the frozen 006B2 candidate itself are handled apart: [acceptance hold](RLT-RV-006B2-ACCEPTANCE-HOLD.md).

## Propagation

On a workspace with a contradicted obligation, `reconcile`, `report` and `replay` exit 1. `freeze`, `verify`, `export` and `inspect` exit 0, as documented, and `verify` never mentions the contradiction (S07).

## What already holds

- The accepted SDK refuses unknown fields, workflows and formats (S04). Older SDKs therefore fail closed on a new format.
- A replay hands the reviewer inputs only, never the developer's outcomes.
- The caller classifies Velvet C16 correctly (B02).

## Method

19 probes, of which one is withheld: 7 gaps, 8 facts the design must allow for, 3 properties that already hold, no errors. Two complete runs gave identical bytes. [Probes](evidence/rlt-sdk-013/probes/probes.py), [SDK results](evidence/rlt-sdk-013/probes/results-sdk-5b8a95e.json), [checker results](evidence/rlt-sdk-013/probes/results-checker-ddc92bc.json).

The probes used synthetic and public fixtures and replayed no proof. OxiLean and Nanoda were absent. The accepted test suites were left unrun, since no code changed. The author of 006B to 006C also wrote this assessment.
