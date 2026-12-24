# RLT-RV-006B3: amendment 001

Registered 2026-12-23, **before implementation**. Dan approved the direction of the [registration](RLT-RV-006B3-REGISTRATION.md) at `054ed62ad9c14a7fd00ddfa113c87507e6b84543`, subject to these changes. The registration and its controls stay byte-identical. Where they differ, this amendment applies.

## 1. Exit status 0 for a completed protocol

| Status of `report` | Meaning |
|---|---|
| **0** | a complete report is in place, with a verdict **or a refusal** |
| 64 | usage |
| 70 | the checker failed and could say so |
| anything else | the checker failed and could not say so |

**No exit status establishes a mathematical verdict, and 0 is no exception.** A contradiction, an agreement, an open result and a refusal all exit 0. Only the validated report, bound to the invocation, says which it is. A refusal carries no verdict.

- Condition B05 now reads: *the exit status is 0*. Its code stays `UNEXPECTED_STATUS`.
- Condition B12, `STATUS_MISMATCH`, is retired, since there is one status left. **Twelve conditions remain.**
- Consequence: a caller that breaks the contract and treats 0 as agreement would be wrong. The registration's status 20 guarded against that; now the caller's validation is the only guard.

## 2. The older `check` command

It keeps its output and its statuses. **Reading its exit status alone is deprecated and unsuitable for acceptance-grade verification.** Its help text says so.

An unexpected exception exits 70 where the program can still act. **Nothing relies on that:** a killed process, an abort, or a failed import cannot report its own failure. The caller therefore treats every ending without a valid, bound report as an execution failure.

## 3. 006C depends on an accepted 006B3

Approved. 006C's [amendment 003](https://github.com/thinkthoughts/rlt-rv/blob/rlt-rv-006c-registration/docs/RLT-RV-006C-AMENDMENT-003.md) registers it, with controls against bypassing the caller.

## 4. Known limitations and accepted guarantees

- **Finding 002 stays open for 006B and 006B2**, also after a successful reproduction.
- Its injected-error reproduction confirms the known limitation. A genuine record or export that triggers it is a new finding, major at minimum, and holds acceptance of 006B2.
- The developer evidence of 006B3 lists guarantees and known limitations in separate sections. The guarantees take effect only with independent acceptance.

## Controls

[amendment.json](evidence/rlt-rv-006b3/amendment-001/amendment.json) replaces the expectation of 20 controls, adds 11, retires mutant Y11, rewords two mutants and adds two. The [combined list](evidence/rlt-rv-006b3/amendment-001/effective.json) is what the implementation must meet:

| | Registered | With amendment 001 |
|---|---|---|
| Controls | 108 | **119** |
| Mutants | 26 | **27** |
| Conditions | 13 | **12** |

| New control | Covers |
|---|---|
| AA01 | four kinds of record, one exit status, four outcomes |
| AA02–AA04 | exit 0 without a genuine report: a masking wrapper, an old report, another program |
| AA05–AA07 | failures the checker cannot report itself |
| AA08 | a refusal with exit 0 has no verdict |
| AA09 | the deprecation notice; output and statuses of `check` unchanged |
| AA10 | nothing in the repository reads a verdict from an exit status |
| AA11 | limitations and guarantees kept apart |

[check_amendment.py](evidence/rlt-rv-006b3/amendment-001/check_amendment.py) tried all 4,096 combinations of the twelve conditions. One lets the report decide: the one where all hold.

The registration's boundary, limits and other acceptance criteria hold. After implementation the work **stops at a pinned developer candidate** for independent acceptance.
