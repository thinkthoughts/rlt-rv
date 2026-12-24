# RLT-RV-006B3: execution-result classification (registration 001)

Registered 2026-12-23, **before implementation, and stopped here for review**. No code exists.

| Pin | Commit |
|---|---|
| Builds on the frozen 006B2 candidate, unchanged | `3ba94cb77ba236e1ba57ca4bbb77c2c0b9b530ba` |
| Corrects the open part of [finding 002](RLT-RV-006B-FINDING-002.md), which stays as written | recorded at `0d57836f538f0417362d418f732112623fccad40` |

## The correction

Finding 002 showed that a crash can be read as `CONTRADICTED`, because both exit 1. A new exit number alone would leave the real problem in place: **callers draw a mathematical verdict from the way a process ended.**

006B3 sets a contract between the checker and its caller. **A verdict comes only from a complete report that is bound to this invocation and to the registered inputs. Everything else is an execution failure.**

## Three outcomes

| Outcome | Meaning | Carries a verdict |
|---|---|---|
| `VERDICT` | `CONSISTENT`, `CONTRADICTED` or `NOT_ESTABLISHED`, from a valid report | yes |
| `REFUSED` | the checker ran properly and refused the record, with its code | none |
| `EXECUTION_FAILURE` | anything else, with a code that says what went wrong | none |

`NOT_ESTABLISHED` stays a finding about the evidence. A failed run is never reported as one.

## How a call works

1. The caller holds the **registered SHA-256 of the record**. The record in turn fixes every input file by digest.
2. It makes a random 256-bit identifier and a new private folder for this invocation.
3. It starts `python -m rlt_rv.execution report RECORD --invocation ID --to FILE`, with a time limit.
4. The checker writes the report under a temporary name, flushes it to disk, and then puts it in place in one step. An existing file is never replaced.
5. The caller judges what it finds, using the conditions below.

The report, `rlt-rv/execution-report/1`, holds the identifier, the record digest, the checker's version and source digest, and its own digest. Inside is either the unchanged `execution-correspondence/2` result or a refusal code.

## The conditions

**All must hold, tested in this order. The first that fails names the failure.**

| | Condition | Failure code |
|---|---|---|
| B01 | before the start, the record on disk has the digest that the caller registered | `RECORD_DIFFERS` |
| B02 | the checker process started | `NOT_STARTED` |
| B03 | the process ended within the time limit | `TIMEOUT` |
| B04 | the process ended by itself, without a signal | `TERMINATED` |
| B05 | the exit status is 20 or 21 | `UNEXPECTED_STATUS` |
| B06 | a regular file stands at the report path, which was empty when this invocation began | `NO_REPORT` |
| B07 | the file is within the size limit, one strict JSON document, and valid under execution-report-1.schema.json | `MALFORMED_REPORT` |
| B08 | the report's own digest matches its contents | `DAMAGED_REPORT` |
| B09 | the report names the identifier made for this invocation | `OTHER_INVOCATION` |
| B10 | the report names the registered record digest, which in turn fixes every input file | `OTHER_INPUTS` |
| B11 | the report names the checker version and source digest that the caller expects | `OTHER_CHECKER` |
| B12 | status 20 comes with a verdict and status 21 with a refusal | `STATUS_MISMATCH` |
| B13 | the contents agree with each other, with rules X1 to X7 and with the registered record | `CONTRADICTORY_REPORT` |

An unexpected error inside the caller gives `CALLER_ERROR`.

**B13, contradictory contents:** the caller recomputes each case's result from rules X1 to X7, the overall result from the cases, and the inner digest. It compares cases, values, readings and inputs with the record.

**A failure wins over a good report.** When a process is killed or runs out of time after writing a valid report, the outcome is still a failure.

## Exit statuses

| Status of the new `report` command | Meaning |
|---|---|
| 20 | a report with a verdict is in place: read it |
| 21 | a report with a refusal is in place: read it |
| 64 | usage |
| 70 | the checker failed, and there is no report |

- **All three verdicts share status 20**, so the status cannot tell them apart.
- **Success is never 0.** A caller that ignores this contract and reads only the status sees neither agreement (0) nor contradiction (1).
- Python itself uses 1 for a crash, and shells use 126 and above. The new statuses avoid both.

The older `check` command keeps its output and its statuses 0, 1, 2 and 3, so that 006B2's controls still apply. One thing changes: an unexpected exception exits 70. An error before the program starts, such as a failed import, still exits 1. **The status of `check` therefore establishes no verdict**, and programs use the caller.

## Misuse made hard

- An outcome used as true or false raises an error. `if outcome:` cannot pass for agreement.
- A failure or refusal has an empty verdict field.
- Standard output never counts, even when it contains a valid report.
- The caller never retries by itself.

## Controls

[controls.json](evidence/rlt-rv-006b3/controls.json) holds the literal expected outcomes.

| Group | Count | Covers |
|---|---|---|
| V | 6 | genuine verdicts and refusals pass through |
| E | 7 | an exit status without a report, for 0, 1, 2, 3, 20, 21 and 70 |
| **S** | 10 | **stale results**: earlier reports, other records, other checkers, exchanged reports |
| M | 16 | malformed reports |
| D | 13 | reports that contradict themselves, the rules or the record |
| **I** | 9 | **exit status and report disagree** |
| **P** | 10 | **abnormal termination**: signals, time limit, no start, memory limit |
| **J** | 10 | **injected exceptions**, in the checker and in the caller |
| **W** | 7 | **interrupted writes** |
| A | 11 | properties of the outcome and the caller |
| K | 9 | compatibility |
| **Total** | **108** | |
| Y | 26 | deliberately wrong versions, 21 of the caller and 5 of the checker |

The [self-check](evidence/rlt-rv-006b3/check_registration.py) tried all 8,192 combinations of the thirteen conditions. **One lets a report decide: the one where all hold.** For nine conditions, dropping that condition alone would let a bad report decide. The conditions B01, B04 and B05 are each backed by a later one, and B02 has no process to judge.

These controls use stand-in processes and altered *reports*. **They contain no challenge for 006B2**, whose fixtures stay the reviewer's own and blind.

## Boundary

- **New:** one caller module, one schema in `spec/` and `src/rlt_rv/data/`, one test file, documents and evidence.
- **May change:** `src/rlt_rv/execution/__main__.py`, for the new command, exit 70 and complete writes.
- **Unchanged:** `record.py`, `statement.py`, `axioms.py`; all rules, record formats and result formats; every file of the accepted base `5b8a95e`; all documents, evidence and fixtures of 006A, 006B and 006B2.
- At most 850 lines in `src/rlt_rv/execution/` (555 today), standard library only, new test file under 120 seconds.
- POSIX systems. Elsewhere the caller reports `NOT_STARTED`.

## Acceptance criteria

1. All 108 controls match and all 26 mutants are detected by their registered controls, on Python 3.10 and 3.13.
2. The controls run real processes, apart from J10 and the A and K groups where a process adds nothing. Signals, time limits and full disks are produced for real where the system allows; any simulated one is listed.
3. 006B2's 64 controls and 17 mutants, 006B's 65 and 16, and the accepted RLT-RV and SDK suites give the same results.
4. Defects discovered after this registration are recorded apart from these counts.
5. **Stop** at a pinned developer candidate.

Reproduction, a reviewer challenge and final acceptance are then recorded separately, as for 006B2. One substantiated critical or major finding holds acceptance. For this contract the classes are:

| Observation | Class |
|---|---|
| A verdict after a failed run, or from a stale, foreign, malformed or contradictory report | Critical |
| A failure reported as `REFUSED`, or a genuine verdict reported as a failure | Major |
| The right outcome with the wrong failure code | Minor |

## For review

1. **Is a success status other than 0 acceptable?** It makes a naive caller fail closed. Shell scripts must then expect 20.
2. **Should `check` keep status 1 for `CONTRADICTED`?** Keeping it leaves 006B2's controls valid. Changing it would need a new result format, since the status is part of `execution-correspondence/2`.
3. **006C:** I propose that it build on an accepted 006B3 and use only this caller. Its registration is untouched until you decide.

## Limits

- **The contract detects accidents and stale or mixed-up files.** A hostile program running as the same user could forge a report, since the report carries no signature.
- The checker states its own version and source digest.
- The record digest is only as good as the place where the caller keeps it.
- A valid report says that this checker decided this record. The unchecked statements of the operator stay unchecked.
- A caller in another language, or a shell script, has to apply the same conditions itself.
- If the challenge of 006B2 leads to a new candidate, 006B3 is registered again on top of it.

006C stays unimplemented and RV-DEV-013 stays open.
