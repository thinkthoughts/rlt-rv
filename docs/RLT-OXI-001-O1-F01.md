# RLT-OXI-001 O1-F01 — One-pass duplicate detection: control registration (before implementation)

Registered 2026-12-20, after the [independent review](RLT-OXI-001-O1-INDEPENDENT-REVIEW.md) (`0f41f58a62cb5a4e69d49e72d5f7418a431e04fb`). Every file below runs against the unchanged candidate `94bd0643ee9a531fa2412355de06a05708ac8501` (engines.py `6d455ad10f52bb9078b49f71bc698396544c539fbf74bbd8332ba88c7e2836a1`). `94bd064` and its developer evidence stay as they are.

## Control

`tests/test_o1_f01_duplicates.py` (SHA-256 `014c0c113180057be63bc5abf8056dd3926e088bedcbcdd37992bc622d9194d8`) has two checks, and both cover OxiLean and Nanoda admission:

- **Semantics** (`DuplicateSemantics`). On the sequences empty, unique `a b c`, repeated `a a`, multiply duplicated `b a b c a a b d`, and over the limit (15 names each doubled plus one unique, given in reverse order), the run's "more than once" diagnostic must equal the `94bd064` expression `sorted({n for n in names if names.count(n) > 1})[:10]`. That expression is evaluated in the test on these small inputs only. When the list is empty, the diagnostic must hold no such text. Prefixes, ordering and the limit of ten are preserved.
- **Structure** (`DuplicateScaling`). The input is deterministic: 20,000 distinct names `decl.00000000…` with 12 planted names, each given 1–3 extra copies at spread positions, 20,024 entries in all. Admission must make **zero** `list.count` calls, an operation count observed with `sys.setprofile` rather than a wall-clock threshold. It must still report the planted duplicates in sorted order, first ten, with every record ERROR/execution_failure.

On `94bd064` ([baseline-94bd064/f01-tests.txt](evidence/rlt-oxi-001-integration/o1/f01/baseline-94bd064/f01-tests.txt)), semantics passes on both engines and structure fails on both: 20,024 `list.count` calls for 20,024 names. Exit 1.

## Benchmark (illustrative, not an acceptance threshold)

[benchmark.py](evidence/rlt-oxi-001-integration/o1/f01/benchmark.py) (`3bcaabf0…aba`) times the whole `run_oxilean`/`run_nanoda` admission with the process replaced. It covers 1,000, 5,000 and 20,000 names, distinct and with the planted duplicates, taking the median of 3 runs. The baseline result is [baseline-94bd064/benchmark.json](evidence/rlt-oxi-001-integration/o1/f01/baseline-94bd064/benchmark.json). At 20,000 distinct names it takes about 3.8 s for OxiLean and 5.2 s for Nanoda, with `list.count` calls equal to the number of names (developer container, Python 3.13).

## Mutation

- M01–M10 (`mutants.py`, unchanged) must still apply and be detected. The correction keeps the `if dup:` statements their patches target.
- M11 ([reverse-mutant.py](evidence/rlt-oxi-001-integration/o1/f01/reverse-mutant.py), `5d4cdf55…829`) swaps the replacement call `dup = _duplicates(names)` (two occurrences) back to the quadratic expression. `tests.test_o1_f01_duplicates` must fail on the mutated copy and pass on the corrected candidate.

## Correction boundary

- `src/rlt_rv/backends/engines.py` only. Add one private helper, `_duplicates(names)`, which returns the sorted names that occur more than once, counted in one pass with `collections.Counter`. Both duplicate statements call it. Diagnostic text, the `[:10]` limit, the position of the check among the problems, the partial-abort policy, outcomes and every other admission check are unchanged.
- The 46 registered controls (roster `9d6ffac2…5199`) keep their expectations and must pass 46/46. The RLT-RV, SDK and Studio regression suites must show the same results as `94bd064`, plus the 2 new tests.
- No change to the outcome specification, native kernels, sandbox, scope or historical evidence. O2 has not begun.
