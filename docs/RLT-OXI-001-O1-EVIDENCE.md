# RLT-OXI-001 O1 — Developer evidence for pinned corrected candidate `94bd064`

2026-12-20. Developer host only (Ubuntu 24.04.5 container, Python 3.13.18, no OxiLean, Nanoda or RLT kernel installed). **Not independent acceptance.** Work stops here for independent review and VPS acceptance. O2, SDK-004D, merges to main and native kernel changes are not started.

## Pins

| Item | Value |
|---|---|
| Accepted baseline | `59a69fb58921a924491b4fefa4c448f4a4f4c8ed`, tree `4d5fc6bd1f74619908379237ed48744566dda67e`, engines.py `b6bad7ef9476e8a8b0016a72cb17b1161ce369c48f598205bfa17e3ccb8914df` |
| O1 registration 001 | `d5d7463a26dee5b2d84344e5913dc81f27fa5766` |
| Reproduction | `224a311` ([record](RLT-OXI-001-O1-REPRODUCTION.md)) |
| Controls registration 002 (before code change) | `71215f4` ([record](RLT-OXI-001-O1-CONTROLS.md)), roster export `9d6ffac26ec85e462675a629c71d67fef2d18021748e80a3ba9eb3c1bdb25199` |
| **Corrected candidate** | **`94bd0643ee9a531fa2412355de06a05708ac8501`, tree `ab9da0c810cddf921893c068a28308d8366f1669`**, engines.py `6d455ad10f52bb9078b49f71bc698396544c539fbf74bbd8332ba88c7e2836a1` |
| Evidence inventory | [SHA256SUMS](evidence/rlt-oxi-001-integration/o1/SHA256SUMS) `1de4c24846ec8cbab85bb192be2f20b14a074d67ac34418a554222a86c1c3f21` (19 files) |

Code and tests changed from the baseline to the candidate: `src/rlt_rv/backends/engines.py` (+127/−10), plus the new `tests/o1_controls.py` and `tests/test_o1_report_admission.py`. Nothing changed in `sdk/`, `studio/`, `spec/`, `backends/` or any existing test. The specification stays v1.0.0 (`dc77329d…0c05ec0c`). Version labels and SDK-004C evidence are unchanged. The controls, roster and harness are identical between `71215f4` and `94bd064`.

## Results

**Registered findings.** The registered `o1-diagnostic.py` on the candidate ([candidate-94bd064/o1-diagnostic.jsonl](evidence/rlt-oxi-001-integration/o1/candidate-94bd064/o1-diagnostic.jsonl)):

| ID | Baseline | Candidate |
|---|---|---|
| O1-P01 | PASS / PASS | PASS / PASS |
| O1-P02 | PASS / PASS | PASS / PASS |
| O1-N01 | PASS / PASS | ERROR/execution_failure; `input.sha256 … is not the export read`; native `verified` kept |
| O1-N02 | PASS / PASS | ERROR/execution_failure; totals, rejected list, duplicate, order and exit problems listed; native `rejected \| verified` |
| O1-N03 | PASS / PASS | ERROR/execution_failure; `exit status 99 inconsistent with the report (expected 0)` |
| O1-N04 | PASS / PASS | ERROR/execution_failure; `unknown native verdict 'nonsense'`; native `nonsense` kept |

**Registered controls** (46: 2 positive, 29 negative, 15 preserved). Baseline 17/46, with every negative failing. Candidate 46/46 ([baseline](evidence/rlt-oxi-001-integration/o1/baseline-59a69fb/controls.jsonl), [candidate](evidence/rlt-oxi-001-integration/o1/candidate-94bd064/controls.jsonl)). On the baseline, the new unit module `tests.test_o1_report_admission` fails (56 subtest failures, 2 errors). On the candidate it passes.

**Mutation controls** M01–M10 ([mutants.json](evidence/rlt-oxi-001-integration/o1/candidate-94bd064/mutants.json)). The unmodified candidate first passes all 29 assigned controls (every negative control). Each patch matches exactly once, and all 10 mutants are DETECTED: every assigned control fails, and for M04 control A05 raises an error.

**Regression** on clean detached worktrees, without backends or RLT roots:

| Suite | Baseline `59a69fb` | Candidate `94bd064` |
|---|---|---|
| RLT-RV (`unittest discover -s tests -t .`) | 278 run, OK, 18 skipped | 283 run, OK, 18 skipped (the 5 new O1 tests added) |
| SDK (`sdk/tests`) | 139 run, OK, 24 skipped | identical names and results |
| Studio (`test_server test_workflows test_backends test_sdk004c`) | 54 run, OK, 28 skipped | identical names and results |

Apart from the five new tests, the per-test results and skip lists are identical. The skips are the registered optional-environment skips: RLT kernel roots, live OxiLean, pinned and patched Nanoda, extra Pythons, and RLIMIT_NPROC under uid 0. Logs are in `candidate-94bd064/`.

## Amendment during implementation

[Amendment 001](RLT-OXI-001-O1-CONTROLS.md#amendment-001-2026-12-20-during-implementation-before-the-candidate-was-pinned): Nanoda `kind` is now optional. The first regression run caught it in two existing tests, whose stand-in harness omits `kind`. No control expectation changed.

## Qualifications for the reviewer

1. Developer host only. Live OxiLean, the pinned and patched Nanoda builds and the RLT kernel were absent, so their live tests were skipped on both sides. The independent run should include `RLT_SDK_OXILEAN_VERIFY`, `RLT_SDK_NANODA_PINNED`, `RLT_SDK_NANODA_PATCHED` and the RLT roots. Then the real reports and `nanoda.run_regression` pass through admission.
2. The subkind choice (ERROR/execution_failure for an inadmissible report, within v1.0.0) is a registered decision open for review. A dedicated subkind would need a specification version.
3. Out of this boundary: OxiLean tool-version and lean4export pins in comparison mode (no registered request exists there), and Nanoda lines naming declarations absent from the export (never joined to a record, so never PASS).
4. `controls.py` was added in the reproduction commit `224a311`, one commit earlier than the registration that cites it, and was not modified afterwards.

Reproduce from a clean candidate checkout:

```sh
python3 -I docs/evidence/rlt-oxi-001-integration/o1/controls.py --src src --controls . --out /tmp/o1-controls.jsonl
python3 -I docs/evidence/rlt-oxi-001-integration/o1/mutants.py --src src --controls . --out /tmp/o1-mutants.json
python3 -I docs/evidence/rlt-oxi-001-integration/o1/controls.py --src BASELINE/src --controls . --out /tmp/o1-baseline.jsonl   # expect exit 1, 17/46
PYTHONPATH=src python3 -m unittest discover -s tests -t .
```
