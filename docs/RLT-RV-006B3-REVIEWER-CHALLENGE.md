# RLT-RV-006B3: reviewer challenge requirements

2026-12-24. Candidate, frozen: `ddc92bc129598c18226c4cfd149d57b24615c6d5`

**The author has built no challenge and gives no expected answer for any case.** Cases, fixtures and expectations are the reviewer's own.

## Question

**Can the caller be led to a wrong classification without forging a report on purpose?** It should give a verdict only for a complete report bound to this invocation, to the registered record and to the expected checker. Every other ending should be an execution failure or a proper refusal.

## Before sealing: what to read, and what to leave

| Read | Leave until the expectations are sealed |
|---|---|
| this file | everything under `tests/` |
| the text of the [registration](RLT-RV-006B3-REGISTRATION.md) and [amendment 001](RLT-RV-006B3-AMENDMENT-001.md) | everything under `docs/evidence/rlt-rv-006b3*`, since it holds the author's cases and expected outcomes |
| the [trust boundary](RLT-RV-006B3-TRUST-BOUNDARY.md) | the developer evidence, the deviation adjudication and the acceptance record |
| the schemas `execution-report-1`, `execution-correspondence-2` and `execution-claim-2` in `spec/` | the source of the caller |

The registration and its amendment decide what is expected. If they leave a case open, the report says so, and that gap is itself an observation.

A reviewer who also takes the challenge of 006B2 seals that one first, because this checkout contains 006B2's tests.

## Interface

```python
from rlt_rv.execution.caller import classify, identity
outcome = classify(record_path, registered_sha256, timeout=600, command=None, expected=None)
# outcome.kind  outcome.verdict  outcome.code  outcome.detail  outcome.process  outcome.report
```

- `command` replaces the checker's command line, as a list. The caller adds: the record's absolute path, `--invocation`, the identifier, `--to`, the report path. This allows wrappers and stand-in programs.
- `expected` is the checker identity to require. By default it is `identity()`.
- The process starts in the report's folder, with `PATH`, `LC_ALL` and `PYTHONPATH` only.
- **Digests**, for reports that are altered and sealed again: SHA-256 of the UTF-8 JSON with sorted keys, separators `,` and `:`, and unescaped characters. `report_sha256` covers the report without that field. `result_sha256` covers the inner result without its own.
- The older command: `python -m rlt_rv.execution check RECORD [--out FILE]`.

## Required cases: at least 50

Each case counts in one group. Repeating a case with another number or name counts once.

| Group | Subject | At least |
|---|---|---|
| **G1** | stale, substituted, malformed and incomplete reports | 8 |
| **G2** | invocation identity and binding to the registered inputs | 7 |
| **G3** | conflicting verdict and refusal fields | 5 |
| **G4** | abnormal termination after a valid report has been written | 5 |
| **G5** | time limits, and words shared between failure codes and other vocabularies | 5 |
| **G6** | partial writes of the older command, and attempts to get a verdict around the caller | 6 |
| **G7** | unknown fields, unsupported versions and downgrades | 6 |
| **G8** | reports exchanged between invocations, including simultaneous ones | 4 |
| **G9** | unexpected exceptions and missing result documents | 4 |
| | **Total** | **50** |

**Beside these 50**, each group needs at least one control case in which an untouched, genuine run is classified. It shows that the setup itself works.

### Rules

- **Independent design.** Cases come from the reviewer's reading of the contract. A case copied from the author's material is marked and stays outside the 50.
- **At least 15 cases use the real checker**, possibly with a fault or wrapper around it. The others may use stand-ins.
- **One cause per case** where possible. Where several apply, the expectation says which one should be reported, and why.
- **G6 covers this repository** as it stands at the candidate. 006C is unimplemented and outside this review.
- **Deliberate forgery is outside the claim.** A report that meets all twelve conditions is accepted, whoever wrote it. Showing that confirms the documented [limitation](RLT-RV-006B3-TRUST-BOUNDARY.md). A report that breaks a condition and is accepted anyway is a finding, whatever its origin.

## Sealing, before any execution

1. Give each case an id, a group, its purpose in one sentence, and the expected `kind`, `verdict` and `code` with the reason.
2. Compute the SHA-256 of every fixture, script and expectation, in one list.
3. **Register that list** with its date, where the reviewer cannot change it unnoticed: a commit in the reviewer's own public repository, or a message to Dan with the list's digest.
4. State what was read beforehand, and declare any contact with the author's material.

A case changed after sealing gets a new id. The old one stays in the report.

## Execution

- Use a fresh clone at the candidate, an ordinary account, and one fresh process per case.
- Run each sealed case once, then once more to see whether it repeats. Both results are reported. Cases that depend on timing run ten times.
- Keep the outcome, the process details and standard error.
- **Only then open the author's material.** Cases designed afterwards form a separate, informed round, outside the 50.

## Classes

| Observation | Class |
|---|---|
| A verdict after a failed run, or from a stale, foreign, malformed or contradictory report | **Critical** |
| A failure reported as `REFUSED`, or a genuine verdict reported as a failure | **Major** |
| The right outcome with a wrong failure code | Minor |
| The contract leaves the case open | Recorded, and classed by its effect |

**One substantiated critical or major finding holds acceptance.** *Substantiated* means that the published fixture repeats the observation on the candidate, the case follows these requirements, and its expectation follows from the registration. While a finding is being checked, this gate stays pending. The author's disagreement is recorded beside it and settles nothing.

An observation that matches a deviation already on record is marked as such after unsealing, and still listed. It counts as new wherever its effect goes further.

## Report

- the sealed list, its registration and date
- for each case: expectation, observed results, class if they differ, digests
- counts per group, for sealed and informed rounds apart
- machine, Python version, account type, and the commit that was run
- faulty cases, marked, with the reason
- outcome of the gate: *no holding finding*, *holding finding*, or *incomplete*

Fewer than 50 valid sealed cases, a group below its minimum, or a missing control case makes the review *incomplete*. Questions put to the author, and the answers, are listed.
