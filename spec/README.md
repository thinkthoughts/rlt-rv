# RLT-RV specifications

## `verification-outcomes.json` — declaration-level verification outcomes (version 1.0.0)

The common vocabulary every RLT-RV comparison of independent proof checkers uses:
PASS, FAIL, UNSUPPORTED, TIMEOUT, ERROR, NOT_RUN (with subkinds), the evidence rule (a process
exit is never evidence of PASS), the closure rule, and the ordered row classes that separate
kernel disagreements (kind `contradiction`) from coverage, export, execution, resource and
incomplete differences. Engine-neutral: a study registers its engine profiles (how each
checker's native verdicts map onto these outcomes) beside it.

* Consumers load it through `rlt_rv.outcomes.load_spec()` — the engine comparison
  (`rlt_rv.backends.engines`), the OxiLean adapter (`rlt_rv.backends.oxilean`) and the report
  generator (`python -m rlt_rv.outcome_report`) — and record `{spec, version, sha256}` in every
  assessment.
* Fail closed: a version must be published (`rlt_rv.outcomes.PINNED`), its file must have the
  pinned SHA-256, and it must define exactly the outcomes, subkinds, closure precedence and row
  classes the code implements, each with a definition. Tests: `tests/test_outcome_spec.py`.
* Versions are immutable. `history/verification-outcomes-<version>.json` keeps every published
  version (also shipped as package data); evidence is read under the version it records
  (`rlt_rv.outcomes.for_evidence`), so a later revision cannot redefine earlier results. A change
  is a new version: add the history file, its digest to `PINNED`, and its implementation to
  `IMPLEMENTED`.

| Version | SHA-256 | First registered |
|---|---|---|
| 1.0.0 | `dc77329df900cfbcdd7ae556afd5290df44db9af3913b699e7d40da5cc05ec0c` | RLT-OXI-001 (thinkthoughts/oxilean `f0a3e76f`, `registry/outcomes.json`; same definitions) |

## `correspondence-result-1.schema.json` — `rlt-rv/correspondence-result/1`

JSON Schema (draft 2020-12) of the structural correspondence result of RLT-SDK-003, also shipped as package
data. `rlt_rv.correspondence.check_result` validates a document against it, then its digest and its status.
The version is immutable: a change is a new format version with its own file. Correspondence statuses are a
separate vocabulary from the verification outcomes above.

## `workspace/*.schema.json` — `rlt-ws/<name>/1`

JSON Schemas (draft 2020-12) of the research workspace formats of RLT-SDK-002: registration, workspace, procedures,
event, run, execution, reconciliation, freeze, report, package, replay, impact. The SDK ships the same files and
validates every document it reads or writes against them. In a registration, `obligations[].spec` is validated
against the `$defs` entry named after its workflow (`spec-RLT-OP-003-<action>` for RLT-OP-003). Rules a schema
cannot express (unique identities, resolvable references, expectations a workflow can produce) are in
`rlt_sdk.workspace.validate_registration`. Published versions are immutable.
