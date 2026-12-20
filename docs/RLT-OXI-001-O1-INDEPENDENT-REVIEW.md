# RLT-OXI-001 O1 — Independent review and scalability correction registration

2026-12-20. Reviewer diagnostic host Python 3.12.16; not the independent VPS live-backend acceptance. Candidate `94bd0643ee9a531fa2412355de06a05708ac8501`, tree `ab9da0c810cddf921893c068a28308d8366f1669`; developer evidence head `433d2482367e82f5779ca80f408b1a79e1e57845`.

## Confirmed

- Clean detached candidate, baseline `59a69fb`, and developer evidence head. Candidate diff outside docs relative to accepted branch base: engines.py and the two registered new test files; no SDK, Studio, spec, native-backend or existing-test modification.
- Controls roster file hash `9d6ffac26ec85e462675a629c71d67fef2d18021748e80a3ba9eb3c1bdb25199`. The controls runner records a different canonical roster representation digest; the same value appears on both baseline and candidate (46debfab…26917). No mutation of the registered roster detected.
- Developer 19-file SHA256SUMS verifies when run from its own directory; manifest digest `1de4c24846ec8cbab85bb192be2f20b14a074d67ac34418a554222a86c1c3f21`.
- Replayed the registered controls and mutation commands from the candidate as specified in developer evidence: baseline exit 1, 17/46 pass (all 29 negatives fail); candidate exit 0, 46/46; mutant exit 0, M01–M10 all detected. Reproduction records in [evidence/o1/reviewer-94bd064](evidence/rlt-oxi-001-integration/o1/reviewer-94bd064/).
- Reviewer accepts ERROR/execution_failure for inadmissible report under the existing immutable v1.0.0 spec. Reviewer accepts amendment 001 (Nanoda kind optional, because existing harness contract allows absence and no control expectation changes).

## O1-F01 — newly introduced quadratic duplicate detection (hold before VPS)

Both OxiLean and Nanoda admission checks in `src/rlt_rv/backends/engines.py` use the identical expression `dup = sorted({n for n in names if names.count(n) > 1})` (candidate lines 147, 252). This performs a full list scan for every name, even with all distinct names. O(n²) work is newly introduced outside the native backend wall-time budget; the duplicate list is only needed in sorted order for diagnostics. This is materially relevant to the large export corpus intended for O2.

Isolated expression benchmark, distinct synthetic names `decl.{i:08d}`, local Python 3.12.16, single observations measured with perf_counter; no claim of full-report or VPS throughput:

| Names | Candidate seconds | Counter-based alternative seconds |
|---:|---:|---:|
| 1,000 | 0.019259 | 0.000416 |
| 5,000 | 0.444690 | 0.002489 |
| 10,000 | 1.960542 | 0.002779 |
| 20,000 | 7.225389 | 0.004471 |

The alternative `sorted(n for n, c in Counter(names).items() if c > 1)` produced exactly the same empty duplicate list at every measured size. Timing is illustrative, not a fixed acceptance threshold.

## Registered correction boundary

Before implementation, register a scalable duplicate-detection regression control covering both engine paths; verify sorted duplicate names match old semantics on empty, unique, repeated and multiply duplicated sequences. A large deterministic synthetic input must also detect planted duplicates without repeated full-list scans (avoid brittle absolute wall-clock thresholds; use an operation-count or structural guard plus measured benchmark where practical). Use one-pass counting (or equivalent), preserving exactly the existing diagnostic ordering/limit and partial-abort policy. Only the two new duplicate checks, shared private helper/import if needed, new test/control and mutation expectation adjustment if needed to retain detection are in scope. Preserve 46 existing expectations and M01–M10 detection; no outcome spec, native kernel, scope, or historical evidence changes. Re-run the registered controls and regression suites, benchmark both large and duplicate-containing inputs, pin the replacement candidate, and stop for live VPS acceptance. Do not alter `94bd064` or its developer evidence.

**Disposition: correctness controls reproduced; VPS independent acceptance held pending bounded O1-F01 scalability correction and new pin.** Full/live regression suites have not been independently rerun here. No main merge, O2, SDK-004D or deployment.
