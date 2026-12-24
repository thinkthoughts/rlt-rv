# RLT-RV-006B: execution-correspondence record (registration 001)

Registered 2026-12-23. **REGISTERED, NOT IMPLEMENTED. Implementation needs Dan's approval.** Addresses RV-DEV-013, including its extension F. Follows the [006A audit](RLT-RV-006A-AUDIT.md).

## What it does

It reads one record that pairs an accepted theorem with recorded runs of the same program, and answers one question: do the runs agree with the theorem, contradict it, or leave that open? It also lists every proof's axioms by class. It runs nothing itself.

| Result | Exit | Meaning |
|---|---|---|
| `CONSISTENT` | 0 | the runs agree with an accepted theorem, for the listed cases only |
| `CONTRADICTED` | 1 | a run returned a value that an accepted theorem excludes; this is the backlog's "correspondence FAIL" |
| `NOT_ESTABLISHED` | 3 | anything else |
| refused | 2 | malformed, altered or incomplete record |

The words come from O3. Specification v1.0.0 already refuses them as proof outcomes, so a contradiction can never be read as a rejected proof.

## Rules

The first matching rule decides a case.

| Rule | When | Result |
|---|---|---|
| X1 | the theorem and the run concern different programs | NOT_ESTABLISHED |
| X2 | some engine that ran gives the theorem a closure outcome other than PASS, or none ran | NOT_ESTABLISHED |
| X3 | the run ended without a value: timeout, crash, not run | NOT_ESTABLISHED |
| X4 | the theorem excludes the returned value | CONTRADICTED |
| X5 | the theorem only excludes some other value | NOT_ESTABLISHED |
| X6 | the contract is partial or unstated, and separate termination evidence is absent | NOT_ESTABLISHED |
| X7 | otherwise | CONSISTENT |

Over several cases, one contradiction decides; otherwise one open case leaves the record open.

## What the record must hold

- **Proof:** a comparison document from the accepted `compare_engines`, by digest. The closure outcome is read from it. A native Lean check may be given as `declaration-outcomes/1` with basis `native_source`.
- **Contract:** `partial`, `total` or `unstated`. A total contract names the declaration that carries termination. Other termination evidence is its own file, separate from the run's log.
- **Each run:** program source digest, log digest, status, and the exact log line that holds the value.
- **Reading:** the value the theorem states or excludes, as the operator reads it.
- **Axioms**, read from the export: `standard` (`propext`, `Classical.choice`, `Quot.sound`), `compiler` (a `_native.<tactic>.ax…` name, or the older `Lean.ofReduceBool`, `Lean.ofReduceNat`, `Lean.trustCompiler`), `admitted` (`sorryAx`), `other`. An `axioms` command gives the same list for a proof without a run.

## Acceptance controls

[controls.json](evidence/rlt-rv-006b/controls.json) holds the literal expected results.

| Group | Count | Covers |
|---|---|---|
| C01–C18 | 18 | all seven rules, the four backlog fixtures, mixed cases |
| R01–R14 | 14 | refused records |
| A01–A10 | 10 | axiom classes |
| S01–S07 | 7 | separation from proof verdicts, no execution, repeatability |
| M01–M10 | 10 | deliberately wrong versions, each caught by named controls |

[check_registration.py](evidence/rlt-rv-006b/check_registration.py) already confirms that the rules decide all 216 input combinations, that each C control follows from the rules, and that the eight rule mutants change exactly the controls named for them. M09 and M10 need code.

## Boundary

- **New files only:** `src/rlt_rv/execution/`, `src/rlt_rv/data/execution-*.schema.json`, `spec/execution-*.schema.json`, `tests/test_execution_correspondence.py`, `tests/data/execution/`, and documents under `docs/`.
- **Byte-identical to `5b8a95e`:** every existing file, including `pyproject.toml`, specification v1.0.0, the SDK and Studio. No existing module imports the new one. Use is through `python -m rlt_rv.execution`.
- **Size:** standard library only, at most 400 lines of source, tests under 30 seconds, no server, no Lean, no kernel at test time.
- **Fixtures:** O3 and Velvet files copied by digest. Comparison documents for `Exec`, `VelvetC16` and `ChainBadProof` are produced once with the accepted `compare_engines` and pinned engines in the cloud workspace, then frozen.
- **Left for later:** SDK workspace obligations, Studio, RV-DEV-014, RV-DEV-015, the silent key drop, and any change to Lean or the engines.

## Gates

1. All 49 controls match their registered result. A deviation stays recorded, and its expectation stays as registered.
2. All 10 mutants are caught by the controls named for them.
3. The accepted RLT-RV and SDK suites give the same counts as in 006A: 285 and 139 run, plus the new tests.
4. A comparison with `5b8a95e` shows additions only, inside the allowed paths.
5. **Stop** at a pinned developer candidate for independent acceptance. Merging, installing and SDK use are separate decisions.

O3 and Velvet 001A await independent acceptance. The candidate can be built before that. Until then, its report must call C01–C05 and C15 "developer evidence", and a change in either source reopens those controls.

## Limits to state in every result

- A person reads the theorem and says which value it states. A wrong reading gives a wrong result; checking readings belongs to RV-DEV-011.
- Run status and logs are as recorded. Digests show unchanged bytes, and leave open who ran the program.
- A value printed before a crash is kept in the record and decides nothing, even when the theorem excludes it.
- `CONSISTENT` covers the listed cases and proves nothing about others.
- Axiom classes follow names. A `compiler` axiom may be sound; the class says what is trusted.

## Decisions for Dan

1. Approve implementation of this registration.
2. Keep `CONTRADICTED` as the recorded word for the backlog's "correspondence FAIL" (recommended).
3. Accept the IDs 006A and 006B.
