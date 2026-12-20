# RLT-OXI-001 O1-F01 — Developer evidence for pinned replacement candidate `593b31d`

2026-12-20. Developer host only (Ubuntu 24.04.5 container, Python 3.13.18; OxiLean, Nanoda and the RLT kernel absent). This record supports the next step: independent VPS acceptance of the replacement candidate. O2 is held until then.

## Pins

| Item | Value |
|---|---|
| Independent review and O1-F01 registration | `0f41f58a62cb5a4e69d49e72d5f7418a431e04fb` |
| Superseded candidate (kept, with its evidence) | `94bd0643ee9a531fa2412355de06a05708ac8501`, engines.py `6d455ad1…36a1` |
| F01 control registration (before implementation) | `a8075c0` ([record](RLT-OXI-001-O1-F01.md)) |
| **Replacement candidate** | **`593b31d80ad12a246043ac2abe80a32040ee0778`, tree `f1caba4cb1d55a52ba8be5ecd2e59f9649043902`**, engines.py `8dbbacecc0c2ad506f2babf995b016858bcdf8e61903d35a1a2d2a6b8a0ac30f` |
| F01 evidence inventory | [f01/SHA256SUMS](evidence/rlt-oxi-001-integration/o1/f01/SHA256SUMS) `00ff0aa1b54754f9530c353cc8fcd288d344ca74221878014f41566cc290d51a` (12 files); the 94bd064 inventory (`1de4c248…3f21`) still verifies |

Change from `94bd064` to `593b31d` outside docs: `engines.py` (+8/−2). It adds `from collections import Counter` and the private helper `_duplicates(names)`, which returns `sorted(n for n, c in Counter(names).items() if c > 1)`. The two duplicate statements now read `dup = _duplicates(names)`. The new control `tests/test_o1_f01_duplicates.py` is unchanged since `a8075c0`.

## Results

| Check | `94bd064` | `593b31d` |
|---|---|---|
| F01 semantics (both engines, 5 sequences) | pass | pass |
| F01 structure: `list.count` calls on 20,024 names | 20,024 per engine (fail) | 0 per engine (pass) |
| Registered controls (roster `9d6ffac2…5199`) | 46/46 | 46/46 ([controls.jsonl](evidence/rlt-oxi-001-integration/o1/f01/candidate-593b31d/controls.jsonl)) |
| M01–M10 | all detected | reference 29/29, all detected, every patch applied once ([mutants.json](evidence/rlt-oxi-001-integration/o1/f01/candidate-593b31d/mutants.json)) |
| M11 (quadratic expression restored) | — | DETECTED: candidate passes the F01 tests, mutant fails both ([m11.json](evidence/rlt-oxi-001-integration/o1/f01/candidate-593b31d/m11.json)) |
| RLT-RV suite | 283, OK, 18 skipped | 285, OK, 18 skipped (the 2 F01 tests added; all other names and results identical) |
| SDK suite | 139, OK, 24 skipped | identical |
| Studio suite | 54, OK, 28 skipped | identical |

Benchmark of the whole admission path ([baseline](evidence/rlt-oxi-001-integration/o1/f01/baseline-94bd064/benchmark.json), [candidate](evidence/rlt-oxi-001-integration/o1/f01/candidate-593b31d/benchmark.json)). Values are the median of 3 runs on the developer container and are illustrative only. Run statuses match on every row.

| Names | Input | OxiLean 94bd064 → 593b31d (s) | Nanoda 94bd064 → 593b31d (s) |
|---:|---|---:|---:|
| 1,000 | distinct | 0.0146 → 0.0075 | 0.0161 → 0.0089 |
| 5,000 | distinct | 0.196 → 0.016 | 0.201 → 0.023 |
| 20,000 | distinct | 3.84 → 0.048 | 5.17 → 0.072 |
| 20,024 | planted duplicates | 4.81 → 0.048 | 5.52 → 0.076 |

## For the VPS acceptance

1. Pin `593b31d` and verify the tree and the engines.py digest.
2. Run the 46 controls, `mutants.py`, `f01/reverse-mutant.py` and the three suites (commands in [the O1 evidence](RLT-OXI-001-O1-EVIDENCE.md) and the script headers).
3. Run the live-backend tests too, which were skipped here: `RLT_SDK_OXILEAN_VERIFY`, `RLT_SDK_NANODA_PINNED`, `RLT_SDK_NANODA_PATCHED` and the RLT roots. That way real reports and `nanoda.run_regression` pass through admission.
