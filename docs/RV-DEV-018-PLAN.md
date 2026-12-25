# RV-DEV-018: implementation plan

2026-12-24. **P0, by Dan's instruction. Prepared, not implemented.** Dan kept gate 1: no source changes until RV-DEV-017 is independently accepted. This plan, the expected results and the harness are ready for that moment.

| Pin | Value |
|---|---|
| [Registration](RV-DEV-018-REGISTRATION.md) | `6e07ebea516165b0c1a298c616eb5fc35df7f40f` |
| [Amendment 001](RV-DEV-018-AMENDMENT-001.md) | on this branch |
| Base for the code | the accepted candidate of RV-DEV-017, now `1b4ef3c50cbfa02b5714814b8f5ebe0acb38b18a` |

## What the code has to do

| Requirement | How | Controls |
|---|---|---|
| Literals count as dependencies | the readers add the registered constants as edges, in statements, values and recursor rules | LC01, LC02, LC04 to LC10, LC18 |
| No false acceptance | the axiom, safety and verdict checks run over the longer closure | LC04 to LC10, LC14 to LC16 |
| Fail closed | a missing constant gives `INCOMPLETE`; an unlisted version gives `NOT_ASSESSED` | LC11 to LC13, LC17, LA02 |
| The state is visible | `dependencies: {status, missing}` in the report | all |
| Consumers cannot be misled | one function reads the field; absent means `NOT_ASSESSED`; a false `COMPLETE` is refused | LC20, LC21 |
| Accepted identities keep their value | `statement_closure_sha256` keeps the old edges | LC03, LC19 |
| Old results are not reused | engine version 2 becomes 3 | LC22 |

## Changes by file

| File | Change |
|---|---|
| `backends/lean_export.py` | the literal constants and version table; edges for literals; the old closure kept, for the statement digest alone; `dependencies(roots)` |
| `backends/oxilean.py` | the field, its effect on `dependency_closure`, `dependency_status(report, target, export=None)`, version 3 |
| `correspondence/lean4export.py` | the same edges in `references` |

**The field goes inside `dependency_closure`.** The SDK reads every entry of a target as a requirement with a status, so a new entry beside it would break accepted SDK code.

| `dependencies` | `dependency_closure` |
|---|---|
| `COMPLETE` | as before |
| `INCOMPLETE` | FAILED, as for any undeclared constant today |
| `NOT_ASSESSED` | UNRESOLVED, unless something else failed |

The edges are added for every Lean version, listed or not. They can only reveal more, so `sorryAx` is still found under an unlisted version.

## Expected results

[expected.json](evidence/rv-dev-018/preparation/expected.json) holds them literally: 24 controls, two of them from amendment 001. It was committed before the harness.

## Decisions for the approval

1. **The three files.** The registration asks that the approval name them.
2. **Theorems without literals, under an unlisted Lean version.** Rule 3 makes these `NOT_ASSESSED` as well, and the plan follows it. A new run of RLT-LEANQEC-CONTRIB-001B (Lean 4.30.0) would then give `UNRESOLVED`. Stored results stay as they are. Adding a version takes a source check like the one in amendment 001.
3. **Comparison and correspondence.** `backends/engines.py`, `correspondence/compare.py` and `correspondence/result.py` use the same closures, and the registration keeps them byte-identical. Their results would improve, while their documents could show neither the rule nor `NOT_ASSESSED`. Either those files join the boundary, or the gap is recorded as a limit.
4. **SDK workspaces.** By reading the code: a result that is `UNRESOLVED` only because of `NOT_ASSESSED` would still show `proof_replay: ACCEPTED` there, beside an assessment that is no pass. A correction would be its own SDK step.

## Order of work once gate 1 opens

1. Move this branch's files onto the accepted RV-DEV-017 candidate.
2. Write the code. Run the harness and all ten mutants on Python 3.10 and 3.13, with the stand-in and with pinned OxiLean.
3. Run the accepted RLT-RV, SDK and Studio suites.
4. Pin the candidate, replay it from a clean clone, and stop for independent acceptance.
