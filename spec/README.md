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
