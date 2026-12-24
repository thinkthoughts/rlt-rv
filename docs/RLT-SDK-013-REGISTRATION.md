# RLT-SDK-013: execution correspondence in the SDK's verdict (registration 001)

2026-12-24. **REGISTERED FOR REVIEW, NOT IMPLEMENTED.** This is gate `G-SDK-013` of the Studio roadmap, the step between 006C and Studio 005. It has its own acceptance and changes no document of the 006 series. Reasons are in the [assessment](RLT-SDK-013-ASSESSMENT.md).

The ID follows the gate and RV-DEV-013. SDK-004D stays on hold and is unrelated.

## What changes for a user

A new registration format, `rlt-ws/registration/3`, lets a workspace link a theorem to runs of its program.

- **An established contradiction exits 1, and any unresolved contradiction exits 3**, in required and optional entries alike.
- **An entry can hold back success and can never create it.**
- The theorem's own result stays as it was.
- Registration/1 and /2 workspaces keep their exact results.

## Requirements

| ID | Requirement |
|---|---|
| **Q1** | A contradiction, an unread outcome or a missing attempt, in any entry, excludes exit 0 |
| **Q2** | Every verdict comes from the 006B3 caller, called with the **registered** checker identity |
| **Q3** | A stored outcome is judged again in full whenever it is read, without starting a process |
| **Q4** | Recorded, run again here, and independently replayed are three different states |
| **Q5** | Termination counts only as 006B2 and 006C define it. A timeout is evidence of nothing |
| **Q6** | Every surface that shows a result names the contradiction |
| **Q7** | On inputs that RLT-RV and the SDK share, both give the same answer |

## Design

### Entries

`execution` is a list of its own, beside the obligations. An entry names a record and its files (all registered artifacts), the obligation that checks the theorem, the one that checks termination, and optionally the command that runs the program again.

**An entry has no `expect` and no `role`.** Registering `CONTRADICTED` as the expected result would otherwise turn it into success.

The registration also names the checker's version and source digest. A theorem link needs an engine obligation whose current attempt gives closure `PASS` for the same export. A satisfied control that expects a rejected proof gives none.

### Two steps

1. **`execute`** calls the caller, runs the engines, and runs the program again if authorized. It stores the complete outcome.
2. **`reconcile`** starts no process. It judges the stored outcome again and applies the rules.

This is the SDK form of 006C's rule against reused outcomes: a stored outcome counts only in the workspace that produced it, only while bound in its event chain, and only after the full test. **A replay never receives one.**

### Entry rules

The first match decides.

| Rule | When | Result |
|---|---|---|
| **SX1** | the stored outcome fails when read back | BLOCKED |
| SX2 | the caller gave no verdict | BLOCKED |
| **SX3** | the current attempt left the entry out | BLOCKED |
| SX4 | the checker refuses the record | BLOCKED |
| SX5 | proof document and engine disagree | BLOCKED |
| SX6 | the program run here printed something else | BLOCKED |
| SX7 | contradiction, theorem checked here, run repeated here | CONTRADICTED |
| SX8 | any other contradiction | CONTRADICTION_OPEN |
| **SX9** | an earlier attempt showed a contradiction | CONTRADICTION_OPEN |
| SX10 | the checker leaves the record open | NOT_ESTABLISHED |
| SX11 | the theorem is unchecked here | NOT_ESTABLISHED |
| SX12 | termination is unchecked here, or concerns another input | NOT_ESTABLISHED |
| SX13 | the run is recorded only | NOT_ESTABLISHED |
| SX14 | otherwise | CONSISTENT |

Bold rules are new. The others are 006C's KX0 and KA1 to KA10, and use its implementation.

### Overall rules

| Rule | When | `overall.status` | Exit |
|---|---|---|---|
| SE1 | an ordinary obligation is contradicted | OBLIGATIONS_CONTRADICTED | 1 |
| SE2 | an entry is CONTRADICTED | CORRESPONDENCE_CONTRADICTED | 1 |
| SE3 | an entry is CONTRADICTION_OPEN | CORRESPONDENCE_UNRESOLVED | 3 |
| SE4 | an entry is BLOCKED | CORRESPONDENCE_UNRESOLVED | 3 |
| SE5 | a required entry is NOT_ESTABLISHED | CORRESPONDENCE_UNRESOLVED | 3 |
| SE6 | an ordinary obligation is unresolved | OBLIGATIONS_UNRESOLVED | 3 |
| SE7 | no digest came from outside | PIN_REQUIRED | 3 |
| SE8 | otherwise | OBLIGATIONS_SATISFIED | 0 |

`OBLIGATIONS_SATISFIED` appears only with exit 0, so a program that reads the word alone is safe. The accepted obligation word keeps a field of its own. The stored document holds the unpinned result; a command shows SE8 only when it receives the pin.

### Three states of a run

| State | Means | Shown as |
|---|---|---|
| Recorded | a log with an unchanged digest | `recorded` |
| Run again here | this workspace ran the program and saw the recorded line | `run again here`, with `interpreted` or `native` |
| Replayed | a reviewer's own workspace repeated the caller, the engine check and the run | `reproduced`, with independence **as stated by the operator** |

Independence is `NOT_STATED` unless the operator states it with a basis. The role `reviewer` alone proves nothing, since anyone can replay their own package.

### Surfaces

Twelve surfaces carry the entries: reconciliation, `report.json`, `report.md`, freeze manifest, package, `inspect`, `verify`, `status`, replay, impact, the Python results and the printed output. `freeze`, `verify`, `export` and `inspect` keep exit 0 for *done*; their first line names a contradiction.

## Controls and counterexamples

[controls.json](evidence/rlt-sdk-013/controls.json) holds the literal expectations.

| Group | Controls | Covers |
|---|---|---|
| ST | 31 | entry and overall verdicts |
| SR | 9 | identity and reading back |
| SP | 12 | repeated runs, replay, independence |
| SV | 16 | propagation to every surface |
| SG | 6 | the word `TIMEOUT`; bypassing the caller |
| SB | 12 | old formats, downgrades, compatibility |
| **Total** | **86** | |
| SM | 28 | deliberately wrong versions |

[counterexamples.json](evidence/rlt-sdk-013/counterexamples.json) holds 14 ways to a wrong success, each tied to controls. Eight are reproduced on pinned code, one is already handled by 006B3, and five come from analysing this design.

The [self-check](evidence/rlt-sdk-013/check_registration.py) confirms:

- all 31 table controls follow from the rules, and the 18 table mutants change exactly the controls named; the other 10 mutants need code;
- of 5,184 single-entry cases, 17 exit 0, and none of them holds a contradiction, a failure or a missing attempt;
- an added entry never improves a result, over 6,660 combinations;
- all 168 inputs shared with 006C give the same answer.

## Acceptance gates

Each needs independent evidence. A developer's pass prepares a gate and never passes one.

| Gate | Passes when | Controls |
|---|---|---|
| **SG-1** | the meanings of `TIMEOUT` stay apart (SDK part of CG1) | SG01, SG02, ST12 |
| **SG-2** | no path around the caller (SDK part of CG2) | SG03–SG06, SR08 |
| **SG-3** | altered checkers and altered outcomes are refused | SR01–SR04, SR07, ST20 |
| **SG-4** | every surface fails closed | SV01–SV16, ST03, ST15 |
| **SG-5** | a replay on another machine repeats everything itself | SP06–SP12 |

If SG-1 or SG-2 fails, the conditions on A07 or K03 stay unmet for the SDK.

## Dependencies

`006B2 → 006B3 → 006C with I1 to I4 → SDK-013 → its acceptance → RV-DEV-013 may close → Studio 005`

| | Needs | State |
|---|---|---|
| D01, D02 | independent acceptance of 006B2 and 006B3 | waiting, frozen |
| **D03** | **four interface items in 006C, below** | **unregistered; Dan decides** |
| D04 | 006C repinned, implemented, accepted with CG1 and CG2 | registered only |
| D05 | rulings on OXI O3 and F1, before acceptance; the C16 fixtures come from O3 | waiting |
| D06 | an engine that reports on a named theorem | OxiLean only; native Lean needs RV-DEV-016 |
| D07 | a Lean toolchain outside the home folders, 8 GiB of address space | feasible |
| D08 | Studio 002 to 004 on the unchanged SDK dev5, before Studio 005 | waiting |
| D09 | Dan's approval | pending |

| Item | What 006C must offer | Why |
|---|---|---|
| **I1** | a public, pure function that judges a stored outcome in full | `reconcile` starts no process |
| **I2** | its entry rules as an importable table | two implementations could drift |
| **I3** | the expected checker identity taken from the pinned registry | the default compares the checker with itself. **RLT-RV needs this too** |
| **I4** | a new version label for a build with the checker | two different builds share one label today |

These would be amendment 005 of 006C. It is **left unwritten**, since the series is frozen.

## Boundary

- **New:** one lane module in `sdk/src/rlt_sdk/workspace/`, schemas in `schemas-3/`, tests, a frozen corpus of format 1 and 2 workspaces, documents.
- **May change:** `core.py`, `model.py`, `package.py`, `render.py`, `cli.py` in the same folder, `_pins.py`, and version labels.
- **Byte-identical:** all of `src/rlt_rv/` as accepted with 006C, `studio/`, `ops.py`, `semantic.py`, policies, `schemas/`, `schemas-2/`, existing tests.
- At most 900 added source lines, standard library only.
- Base: the accepted 006C candidate. It is repinned, and these controls checked again, before any code.
- **Outside:** Studio code, VPS work, merging, release, RV-DEV-014 and 015.

## Sequence, after the go-ahead

1. Repin; repeat the probes and the self-check.
2. Freeze the format 1 and 2 corpus from accepted code.
3. Implement; meet 86 controls and detect 28 mutants. Deviations stay recorded.
4. Run the accepted suites; same results.
5. **Stop** at a pinned developer candidate. Reproduction, reviewer challenge and final acceptance stay separate.

## Limits

- The operator's reading of the main theorem is unchecked (RV-DEV-011).
- The operator registers the command that repeats a run. A command that only prints the expected line would pass, so registering it is a reviewed act.
- A repeated run shows one machine's behaviour once.
- A hostile process of the same user can still forge evidence.
- A replay needs the pinned RLT-RV build, since any other build has another identity.
- A contradiction clears only through an amended registration, which names its parent.
- `Option` results, `Nat` and `String` inputs, and Lean 4.35.0 definitions remain the only supported termination evidence.

## Decisions for Dan

1. **Approve this registration**, to take effect after 006C is accepted.
2. **Lift the freeze for 006C amendment 005 only** (I1 to I4)? Recommended: yes. Without I3, an accepted 006C could trust an altered checker.
3. **Should an earlier contradiction stay in force until the registration is amended** (SX9)? Recommended: yes. Otherwise repeating an attempt can remove it.
4. **Should `freeze`, `verify`, `export` and `inspect` keep exit 0 on a contradicted workspace?** Recommended: yes, with the contradiction on the first line, since scripts use that status for *done*.
