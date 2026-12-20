# RLT-OXI-001 O1 — Report-admission controls and correction boundary (registration 002)

Registered 2026-12-20 on `rlt-oxi-001-integration`, after the [reproduction](RLT-OXI-001-O1-REPRODUCTION.md) and before any change to implementation. Extends [O1 registration 001](RLT-OXI-001-O1-REGISTRATION.md) (`d5d7463`). Its findings, IDs and required outcomes are unchanged.

## Registered outcome of an inadmissible report

A backend report that fails admission yields no declaration verdict. Every record of the run gets:

- outcome `ERROR`, subkind `execution_failure`. Specification v1.0.0 defines this subkind as "the checker crashed, failed internally or produced no usable report". An unbound, ambiguous, malformed or exit-inconsistent report is a report the adapter cannot use. The specification stays unchanged at v1.0.0 (SHA-256 `dc77329d…0c05ec0c`); no new subkind is introduced.
- run status `failed` and run detail `report not admitted: <problems>`
- diagnostic `report not admitted: <problems>`, with the native detail appended when the record has exactly one entry
- native verdict: the verdict text(s) the report gives for that record, unchanged. With several entries, they are joined in report order with ` | `. With none, `null`.

Wrong export identity is a report-admission failure (ERROR/execution_failure). It stays distinct from exporter incompatibility (ERROR/export_incompatibility, the backend refusing the export with exit 2), which is unchanged.

Open point for the reviewer: an alternative is a dedicated subkind such as `report_inadmissible`. That needs a new specification version (spec/history, new digest), which this registration does not authorize. Any later version keeps this evidence readable under v1.0.0.

## Admission checks (what the correction must establish before any cell is issued)

OxiLean (`run_oxilean`, plain `--json-full` report), reusing `oxilean.report_schema_errors` (expect_compare false) and the checks of `oxilean._consistency` that do not need a registered request:

| Check | Source |
|---|---|
| report schema and shape: exact keys and types, tool `oxilean-verify`, known verdicts, no compare section | `report_schema_errors` |
| identity: `input.sha256` equals the export RLT read (null is unbound); `input.size_bytes` equals its size | `_consistency` (bound to the export, not to a request) |
| totals, `rejected` list and `unsupported_features` sums agree with `decls` | `_consistency` |
| each record named at most once; every name is a record of the export; names in export file order | new for comparison; a weaker form of `_consistency`'s exact roster, kept so a missing record stays ERROR/missing_evidence |
| exit status compatible with the report: 1 when any record is rejected, otherwise 0 | `_consistency` (plain mode) |

Tool version and lean4export pins are not checked here. Comparison has no registered request; identity of the executable is out of this boundary.

Nanoda (`run_nanoda`, harness `backends/nanoda/harness/src/main.rs`: one line per declaration, exit 0 all verified, 1 some rejected or error, 2 refused):

| Check | Rule |
|---|---|
| line shape | each line is a JSON object with exactly `name, kind, verdict, detail, at`; name, kind, verdict strings; detail, at string or null |
| torn tail | only when the process stopped (abort or timeout): the final line may fail to parse and is discarded; anywhere else an unparseable line is inadmissible |
| known verdict | `verified`, `rejected`, `error`; any other text is inadmissible (diagnostic `unknown native verdict '<text>'`) |
| uniqueness | each declaration named at most once |
| exit consistency, finished runs | exit 0 with any `rejected`/`error` line is inadmissible; exit 1 with every declaration of the export reported `verified` is inadmissible. Exit 1 with some declarations unreported stays admitted (the harness's join-failure path), and they remain ERROR/missing_evidence |

Nanoda reports carry no input digest, so identity binding does not apply to it. A line naming a declaration absent from the export is left as before: it is never joined to a record, so it cannot yield PASS. Name rendering may differ from RLT's reader on live corpora, so rejecting such lines would risk regressions this boundary cannot test.

Unchanged: timeouts, exit-2 refusal, unparseable/absent OxiLean report (incl. resource-limit classification), not-started, true rejection (FAIL), unsupported (UNSUPPORTED/feature), missing-evidence and the Nanoda partial-abort prefix (PASS before the stop, the stopped record UNSUPPORTED/resource_limit or ERROR/execution_failure, NOT_RUN/after_abort after it). Closure rule, row classes, `compare_engines`, `declaration_outcomes`, native kernels, sandbox, outcome specification, statement verification (`oxilean.verify`), version labels and SDK-004C evidence are unchanged.

## Controls

Defined in `tests/o1_controls.py` (SHA-256 `79a012d0ca66f6d2fe95d7efea1ee3b165e8a3dfde4df4598251e04d0fea1bf5`), exported as [controls-roster.json](evidence/rlt-oxi-001-integration/o1/controls-roster.json) (`9d6ffac26ec85e462675a629c71d67fef2d18021748e80a3ba9eb3c1bdb25199`, harness roster digest `46debfab…26917`). Run by `tests/test_o1_report_admission.py` (`93a8bba8…e5c8`) and by the harness [controls.py](evidence/rlt-oxi-001-integration/o1/controls.py) (`2271cc46…ae79`) against any source tree. Each replaces `engines.run_backend` with a synthetic process result on `simple_add.solution.ndjson` (A08, A13, A20: `simple_add.invalid-term.ndjson`). Every negative control expects the inadmissible outcome above for every record and closure ERROR/execution_failure for `simple_add`, plus the stated diagnostic fragment.

| ID | Engine | Synthetic result | Required | Role |
|---|---|---|---|---|
| O1-P01 | OxiLean | captured `pass.plain.json`, exit 0 | all PASS, closure PASS | positive (registered) |
| O1-P02 | Nanoda | all declarations verified, exit 0 | all PASS | positive (registered) |
| O1-N01 | OxiLean | `input.sha256` = 0…0 | inadmissible, `input.sha256` | negative (registered) |
| O1-N02 | OxiLean | target rejected, then verified | inadmissible, `more than once`, native `rejected \| verified` | negative (registered) |
| O1-N03 | OxiLean | valid report, exit 99 | inadmissible, `exit status 99` | negative (registered) |
| O1-N04 | Nanoda | every verdict `nonsense` | inadmissible, `unknown native verdict 'nonsense'`, native kept | negative (registered) |
| O1-A01 | OxiLean | `input.sha256` null | inadmissible, `input.sha256` | negative |
| O1-A02 | OxiLean | `input.size_bytes` + 1 | inadmissible | negative |
| O1-A03 | OxiLean | target listed twice, both verified | inadmissible, `more than once` | negative |
| O1-A04 | OxiLean | target verdict `maybe` | inadmissible (schema), native `maybe` | negative |
| O1-A05 | OxiLean | target entry without `verdict` | inadmissible (schema); baseline raises KeyError | negative |
| O1-A06 | OxiLean | `totals.verified` − 1 | inadmissible, `totals` | negative |
| O1-A07 | OxiLean | all verified, exit 1 | inadmissible, `exit status 1` | negative |
| O1-A08 | OxiLean | captured rejection report, exit 0 | inadmissible, `exit status 0` | negative |
| O1-A09 | OxiLean | extra verified record `bogus` | inadmissible, names `bogus` | negative |
| O1-A10 | OxiLean | first two records swapped | inadmissible, `file order` | negative |
| O1-A11 | OxiLean | compare section in a plain run | inadmissible | negative |
| O1-A12 | OxiLean | `tool.name` another checker | inadmissible | negative |
| O1-A13 | OxiLean | rejection report with empty `rejected` list, exit 1 | inadmissible, `rejected list` | negative |
| O1-A14 | OxiLean | unexpected top-level field | inadmissible | negative |
| O1-A15 | OxiLean | stdout `[]` | ERROR/execution_failure, status failed | preserved |
| O1-A20 | OxiLean | captured rejection report, exit 1 | target FAIL, closure FAIL, others PASS | preserved |
| O1-A21 | OxiLean | `instAddNat` absent (totals adjusted), exit 0 | `instAddNat` ERROR/missing_evidence, target PASS, closure ERROR/missing_evidence | preserved |
| O1-A22 | OxiLean | target unsupported (consistent report) | UNSUPPORTED/feature | preserved |
| O1-A23 | OxiLean | timed out | all TIMEOUT, status timeout | preserved |
| O1-A24 | OxiLean | exit 2 | all ERROR/export_incompatibility, status refused | preserved |
| O1-A25 | OxiLean | no report, exit 134, memory-allocation stderr | all UNSUPPORTED/resource_limit, status aborted | preserved |
| O1-A26 | OxiLean | process not started | all ERROR/execution_failure, status failed | preserved |
| O1-B01 | Nanoda | target verdict `nonsense`, others verified, exit 0 | inadmissible | negative |
| O1-B02 | Nanoda | target rejected line, then verified line, exit 1 | inadmissible, `more than once` | negative |
| O1-B03 | Nanoda | target verified twice, exit 0 | inadmissible | negative |
| O1-B04 | Nanoda | non-JSON line 3 in a finished run | inadmissible, `line 3` | negative |
| O1-B05 | Nanoda | target line with an extra field | inadmissible | negative |
| O1-B06 | Nanoda | target line without `verdict` | inadmissible; baseline raises KeyError | negative |
| O1-B07 | Nanoda | target rejected, exit 0 | inadmissible, `exit status 0` | negative |
| O1-B08 | Nanoda | every declaration verified, exit 1 | inadmissible, `exit status 1` | negative |
| O1-B09 | Nanoda | complete verified lines plus a torn tail, exit 0 | inadmissible | negative |
| O1-B10 | Nanoda | target verdict `true` (not a string) | inadmissible | negative |
| O1-B11 | Nanoda | aborted (exit 134) with a non-JSON line 2 inside the prefix | inadmissible, `line 2` | negative |
| O1-B20 | Nanoda | target rejected, exit 1 | target FAIL, closure FAIL | preserved |
| O1-B21 | Nanoda | target `error` (internal panic), exit 1 | ERROR/execution_failure, native `error` | preserved |
| O1-B22 | Nanoda | first record verified, exit 134, stack overflow | `Eq` PASS, `Nat` UNSUPPORTED/resource_limit, rest NOT_RUN/after_abort | preserved (existing test) |
| O1-B23 | Nanoda | first record verified plus torn line, exit 139 | `Eq` PASS, `Nat` ERROR/execution_failure, rest NOT_RUN/after_abort | preserved |
| O1-B24 | Nanoda | same prefix, timed out | `Eq` PASS, rest TIMEOUT | preserved |
| O1-B25 | Nanoda | exit 2 | all ERROR/export_incompatibility, status refused | preserved |
| O1-B26 | Nanoda | target line absent, exit 1 | target ERROR/missing_evidence, closure ERROR/missing_evidence | preserved |

A further invariant test: no negative control leaves any PASS cell or PASS closure.

Baseline run on the unchanged `59a69fb` ([baseline-59a69fb/controls.jsonl](evidence/rlt-oxi-001-integration/o1/baseline-59a69fb/controls.jsonl), engines.py `b6bad7ef…14df`): 17 of 46 pass, which are both positives and all 15 preserved controls. All 29 negatives fail. For `simple_add` the baseline issues a false PASS in 22 (N01–N04, A01–A03, A06, A07, A09–A12, A14, B01–B05, B08–B10), FAIL from an inadmissible report in 3 (A08, A13, B07), UNSUPPORTED in 1 (A04) and NOT_RUN/after_abort over a malformed prefix in 1 (B11). A05 and B06 raise KeyError.

## Mutation controls (registered intent; exact text patches are written against the candidate)

Each mutant removes one admission check from the corrected `engines.py`. It must make every control listed for it fail. The unmutated candidate must first pass them all.

| Mutant | Removes | Must be detected by |
|---|---|---|
| M01 | OxiLean identity binding (sha256, size) | N01, A01, A02 |
| M02 | OxiLean record uniqueness | N02, A03 |
| M03 | OxiLean exit consistency | N03, A07, A08 |
| M04 | OxiLean schema validation | A04, A05, A11, A12, A14 |
| M05 | OxiLean totals and list consistency | A06, A13 |
| M06 | OxiLean roster and order check | A09, A10 |
| M07 | Nanoda known-verdict check | N04, B01 |
| M08 | Nanoda uniqueness | B02, B03 |
| M09 | Nanoda exit consistency | B07, B08 |
| M10 | Nanoda line-shape and torn-tail rule (back to skipping malformed lines) | B04, B05, B06, B09, B10, B11 |

## Correction boundary

- Code: `src/rlt_rv/backends/engines.py` only (`run_oxilean`, `run_nanoda`, private helpers). `oxilean.report_schema_errors` is called, not changed.
- Tests: `tests/o1_controls.py`, `tests/test_o1_report_admission.py` (new). Existing tests unchanged.
- Callers affected only through inadmissible reports: `compare_engines` (and through it the SDK's `lean_backends.compare_engines`, workspace op RLT-OP-003-compare, Studio's comparison view) and `nanoda.run_regression`. Their registered fixtures produce admissible reports, so their recorded outcomes are expected to be unchanged. The full RLT-RV, SDK and Studio suites are the regression check.
- Not done in O1: O2 corpus registration, SDK-004D, merge to main, native kernel or sandbox changes, specification version change, version label changes.

## Amendment 001 (2026-12-20, during implementation, before the candidate was pinned)

The Nanoda line-shape rule above required exactly `name, kind, verdict, detail, at`. The first regression run of the implementation failed two existing tests, `test_nanoda_regression.Regression.test_each_variant_as_registered` and `EvidenceBasis.test_native_source_stays_apart`. Their stand-in harness emits `name, verdict, detail, at` without `kind`. The established contract therefore treats `kind` as descriptive and optional, and the adapter never reads it. Amended rule: `name, verdict, detail, at` are required, `kind` is optional (a string when present), and any other field makes the line inadmissible. Existing tests stay unchanged. No control expectation changes: B05 (an unknown extra field) and B06 (no `verdict`) still require an inadmissible report, and no control relied on `kind` being required. Mutant M10 covers the amended rule.
