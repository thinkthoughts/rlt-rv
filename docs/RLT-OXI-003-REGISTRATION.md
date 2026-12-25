# RLT-OXI-003: reusable cross-kernel verification controls (registration 001)

2026-12-24. **Registered before implementation.** Ordered by Dan the same day as the next stage of the OxiLean and Nanoda integration. Literal expected results: [controls.json](evidence/rlt-oxi-003/controls.json), [corpus.json](evidence/rlt-oxi-003/corpus.json).

| Pin | Value |
|---|---|
| Base, the O2 acceptance head | `5b8a95e3541be478cee18e3a52305681daa41641` |
| Outcome specification | v1.0.0, `dc77329df900cfbcdd7ae556afd5290df44db9af3913b699e7d40da5cc05ec0c`, read and never extended |
| OxiLean | 0.1.7, `906967a92fe89636fbf6c03b4baba748c0d30345` |
| Nanoda | `7aa17cf6d5aca6a298db935f5a317076db2d1e25`, pinned and patched candidate |

## Where the programme stands

| Item | State | Effect here |
|---|---|---|
| O0, O1, O1-F01, O2 | accepted | adapters, corpus and results are reused, not repeated |
| O3 | developer evidence, 47 of 50; awaiting independent acceptance | read only |
| F1 | investigated; awaiting independent acceptance | OxiLean rejections at reduced fuel stay an open native defect; this stage runs at default limits |
| F1-C1 | registered, blocked | untouched |
| O4 | on hold | untouched. O4 is the fresh build, sealed run and acceptance of OXI-001 |
| SDK-004D | on hold | untouched. **It is registered as the independent acceptance of the SDK batch; backend integration is OXI-001 and RV-DEV-009** |
| RV-DEV-017, axiom identity | developer candidate, awaiting acceptance | axiom identity is reported as open |
| RV-DEV-018, literals | registered, unimplemented | dependency assessment is always `NOT_ASSESSED` |
| RV-DEV-016, native Lean theorems | blocked by 017 | Lean's module check is refused as declaration evidence |
| RLT-RV-006 series, SDK-013, RV-009 | frozen or registered | untouched |

This stage is new and separate from O4. It carries requirements RV-DEV-003, 004, 009, 010 and 012 into the comparison of kernels, and closes none of them.

## Findings on the accepted base

Reproduced on unmodified `5b8a95e` with pinned OxiLean and Nanoda ([probe](evidence/rlt-oxi-003/baseline/probe.py), [output](evidence/rlt-oxi-003/baseline/observed.txt)). The adapters corrected in O1 behave as accepted. The findings are in what reads their results.

| Id | Finding |
|---|---|
| **G1** | An SDK workspace reads a comparison document without asking which export it concerns. The document of a valid proof, read for an obligation on a rejected proof, gives `ACCEPTED` |
| **G2** | The same reader takes closures, row classes and engine status as written. A closure of PASS over a local FAIL is admitted |
| **G3** | A program that accepts everything, offered as Nanoda without a build record, gives `agree_pass`. The build is marked `unidentified`; the reading does not mention it. SDK-003 accepted the use of unidentified builds, so this is a visibility gap |
| **G4** | `rlt-sdk lean compare` ends with exit status 0 after a rejection, and after the only engine crashes |
| **G5** | The comparison says nothing about axioms. A proof resting on `sorryAx` is `agree_pass` |
| **G6** | An exported declaration-outcomes document holds local outcomes without closures or executable identity |

**Reach of G1 and G2.** Workspace evidence is bound by digests, so an uncoordinated edit is already refused as `EVIDENCE_ALTERED`. The gap concerns a wrong document that was recorded consistently.

## Part A · `rlt_rv.crosskernel`, new

A request names an export, targets, engines and permitted axioms. The answer is an evidence directory that can be checked again.

**Engine outcomes** are those of specification v1.0.0 with native verdicts and diagnostics kept. **Target status** follows, first match wins:

| Status | When | Exit |
|---|---|---|
| `DISAGREEMENT` | one engine's closure is PASS and another's is FAIL | 1 |
| `REJECTED` | a closure is FAIL and none is PASS. The proof is rejected; the statement stays undecided | 1 |
| `NOT_ESTABLISHED` | target absent, statement digest differs, `sorryAx` or an unpermitted axiom, or a reported axiom list that differs from the computed one | 1 |
| `INCOMPLETE` | a required engine has any other outcome, or an open item remains | 3 |
| `ACCEPTED` | every required engine accepts the target and its closure | 0 |

A request that breaks a rule is `INVALID`, exit 2. The overall status is the first in this order that any target has.

1. **Identity comes from outside.** The request pins the SHA-256 of every executable. The build record must also match the registered profile. Otherwise the program is never run, and its cells are `NOT_RUN`.
2. **Measured twice.** Executable and export are hashed before and after each run.
3. **Engine profiles are data.** Two engines of one family never count as two. An engine without a registered profile is refused. A profile supplied by the caller can be exercised and never yields `ACCEPTED`.
4. **Exit status proves nothing.** A whole-file checker that names no declaration gives `ERROR/missing_evidence`.
5. **Scope is stated.** In scope `full`, axiom identity (RV-DEV-017) and literal closure (RV-DEV-018) are open items, so **`full` cannot reach `ACCEPTED` until both are accepted**. In scope `kernel` the user excludes them and a missing statement digest, and the evidence says so. Known violations count in both scopes.
6. **Coverage is counted** per engine over all records of the export, with the uncovered ones named.

**Evidence**, `rlt-rv/cross-kernel-evidence/1`, **PROVISIONAL**: request, raw outputs, build records, results and `SHA256SUMS`. The checker rebuilds every result from the raw output through the adapters and requires equality.

## Part B · bounded correction in the SDK, on a branch of its own

Branch `rlt-oxi-003-c1`, on top of part A. Allowed files: `sdk/src/rlt_sdk/workspace/ops.py` (`_read_compare` and its call), `sdk/src/rlt_sdk/lean_cli.py`, `sdk/src/rlt_sdk/cli.py` (one option), and a new test file.

- **G1, G2:** the reader binds the document to the registered export digest and checks that closures, classes, counts and engine status agree with the cells. A mismatch is recorded as a problem, which leaves the obligation UNRESOLVED.
- **G3:** an unidentified build is listed as open. Its verdict stays as SDK-003 accepted it.
- **G4, G5:** `lean compare --verdict-exit`, opt-in like B4 of SDK-004B: 0 when at least two identified engines accept every record and no `sorryAx` is declared; 1 on a rejection, a disagreement or `sorryAx`; 3 otherwise. Without it, behaviour is unchanged.
- **G6** stays open: it needs a new document format.

## Controls

| Group | Count |
|---|---|
| Classification, missing results, identity, requests, aggregation, disagreement, axioms, statements | 44 |
| Evidence | 15 |
| SDK correction | 10 |
| Deliberately wrong versions | 15 |
| Corpus: 15 exports, 263 records, three engines | expected cells are **the accepted O2 matrix**, taken from its sealed archive |

E15 is a boundary: Nanoda's output carries no digest of its input (O3, F3), so a consistent substitution passes. Only running it again exposes that.

## Boundary

- Part A adds files under `src/rlt_rv/crosskernel/`, `tests/test_crosskernel*.py` and `docs/`. Every file at the base stays byte-identical.
- **Outside:** native kernels, adapters, the outcome specification, O4, SDK-004D, F1-C1, RV-DEV-016 to 018, the 006 series, Studio, server work, merges and releases.
- **Doppio** is unregistered here. Controls Q01, W01 and W02 show how a future engine is received.

## Gates

1. Every control gives its registered result, and every wrong version is caught by at least the controls named. A deviation stays recorded.
2. The corpus reproduces the accepted O2 cells with developer builds.
3. The accepted RLT-RV, SDK and Studio suites give the same results as at the base.
4. A fresh clone replays everything as an ordinary user.
5. **Stop** at pinned developer candidates for independent acceptance.

Agreement of kernels says that these programs accepted these bytes. It shows neither that the export matches its source nor that a kernel is correct.

## Amendment 001, 2026-12-24, before the live targets were run

[live.json](evidence/rlt-oxi-003/live.json) registers nine targets for the real kernels, L01 to L09. L09 offers the patched Nanoda under the name of the pinned one. `controls.json` and `corpus.json` are unchanged.

## Amendment 002, 2026-12-24, after the first run of the live targets

**L08 deviates and stays recorded.** It was registered as `NOT_ESTABLISHED` for an unpermitted axiom. Both kernels reject that proof, as the accepted O2 matrix already says, so `REJECTED` comes first. The error was in the registration. L10 covers the intended case and is registered before it is run: a record that both kernels accept and that is itself an unpermitted axiom.

## Amendment 003, 2026-12-24, found while reviewing the first implementation

Two rules of the accepted single-kernel adapter were missing from part A, and no registered control would have shown it: a target that is itself an axiom, and unsafe or partial declarations under a target. Both ended as `ACCEPTED`. [controls-amendment-003.json](evidence/rlt-oxi-003/controls-amendment-003.json) registers A06, A07, X16 and X17 before the correction. `controls.json` is unchanged.

Two further findings on the accepted base, [reproduced](evidence/rlt-oxi-003/findings/observed.txt) and **left uncorrected**:

| Id | Finding |
|---|---|
| **G7** | The workspace reader of `lean verify` reports has the gap of G1. A report on a valid proof, read for an obligation on a rejected one, gives `VERIFIED_PASS`. The report format holds no export digest to compare, so a correction needs a new format version |
| **G8** | Two theorems with different axioms, each `VERIFIED_PASS` alone, give `UNRESOLVED` when requested together: the adapter compares each target's axioms with OxiLean's list for all targets. This fails safe. The file is the one RV-DEV-017 changes, so it waits for that acceptance |
