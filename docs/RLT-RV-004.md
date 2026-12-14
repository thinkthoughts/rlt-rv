# RLT-RV-004 — Comparative software verification

Status: implemented on branch `rlt-rv-004` (from `rlt-rv-003` `2bc49e7`); independent review pending; `main` unchanged.

## Commands

```sh
rlt-rv compare validate EXPERIMENT.json                    # registry + every pinned input; executes nothing
rlt-rv compare run EXPERIMENT.json --out DIR --allow-exec [--rlt-root RLT] [--skip-rlt]
rlt-rv compare replay EXPERIMENT.json --against DIR --allow-exec [--rlt-root RLT]
rlt-rv compare verify DIR                                  # recompute assessment_sha256
sh scripts/replay.sh                                       # consolidated replay, RV-001 … RV-004
```

Exit codes: 0 `SUPPORTED`, 1 `NOT_SUPPORTED`, 2 `INVALID`, 3 `INCONCLUSIVE` (replay: 0 identical, 1 different).

## Experiment registry `rlt-rv/experiment/v1`

Registered before anything runs and read strictly (duplicate and unknown keys, floats, unsafe paths refused):

- `subject`: git bundle {path, sha256}; `baseline` and `candidate` {commit (40-hex), tree (optional, 40-hex), label}.
- `harness`: pinned files and an argv template (`{python}`, `{harness}`, `{subject}`, `{case}`).
- `execution`: timeout, memory, output cap; `network` must be `denied`.
- `requirements`: statement and optional RLT `rlt-claim/1` files {path, sha256}.
- `cases`: id, kind, requirement, input (identical for both versions), oracle, expected outcome per version. The kind fixes the expectation: `counterexample` FAIL→PASS, `regression` PASS→PASS, `negative-control` FAIL→FAIL (a deliberately wrong oracle), `execution-control` EXECUTION_ERROR on both. At least one counterexample, regression and negative control is required.

## Execution

`--allow-exec` is the explicit authorization; without it nothing runs (`INVALID`). Each case runs once per version from a fresh copy of the exported tree, inside the `unshare` sandbox: fresh user, network, PID and mount namespaces; network denied; `/home`, `/root`, `/tmp`, `/var/tmp`, `/run/user` replaced by empty tmpfs; the run directory read-only; a private 64 MiB `/tmp`; scrubbed environment; CPU, memory, file-size, file-count limits; wall-clock timeout that kills the namespace; capped output. The sandbox is probed before use, and isolated execution is the only mode: where namespaces are unavailable the run is `INVALID`. System directories stay readable; the provenance records this as residual exposure. On Ubuntu 24.04 enable namespaces with `sysctl kernel.apparmor_restrict_unprivileged_userns=0` (the CI workflow does).

Git work uses a bare clone of the bundle with hooks disabled and only the file protocol; each commit and tree must resolve exactly; `git archive` output is extracted with regular files and directories only.

## Assessment

| Level | Values |
|---|---|
| observation | `PASS` (harness completed, output = oracle) · `FAIL` (completed, output ≠ oracle) · `EXECUTION_ERROR` (timeout, crash, non-zero exit, malformed or oversized output) |
| defect (per requirement) | `REPRODUCED` when every counterexample FAILs on the baseline · `NOT_REPRODUCED` · `INCONCLUSIVE_EXECUTION_ERROR` |
| correction | `DEMONSTRATED_ON_REGISTERED_CASES` when the defect is reproduced, counterexamples PASS on the candidate and regression cases PASS on both · `NOT_DEMONSTRATED` · `INCONCLUSIVE_EXECUTION_ERROR` |
| universal correctness | `NOT_ESTABLISHED`, always: RLT certificates establish the stated relationships; correspondence with the program on every input is a separate question |
| mathematical | RLT `rlt audit` per registered claim, result digest recomputed in Python: `VERIFIED` · `NOT_VERIFIED` · `NOT_RUN` |
| controls | regression `PRESERVED`, negative `DISCRIMINATING`, execution `ERRORS_DETECTED` |
| overall | `SUPPORTED` only when every observation matches its registration, controls behave and every RLT claim is `VERIFIED`; contradictions or a failed claim → `NOT_SUPPORTED`; unexpected execution errors or unaudited claims → `INCONCLUSIVE` |

A subject exception reported by the harness (`{"raises": "ValueError"}`) is an observation; a harness that cannot report is an execution error. Outputs: `assessment.json` (with `assessment_sha256` over everything except `environment` and `timing`), `assessment.md`, `rlt-audits/*.json`.

## Demonstration

`examples/rv004-synthetic/`: the `wheel30` library (two deterministic commits, `make_subject.py`). The baseline's `spokes()` drops residue 29; the candidate fixes the range. Ten cases (three counterexamples, four regressions, one negative control, two execution controls) and three RLT claims: `(1 + 1) × 3 × 5 = 30` and `59 = 1 × 30 + 29` (discovery, PEANO-ARITH), `∀x. x + 30 = x + 29 + 1` (inline certificate, ROBINSON-Q). Reference output: `expected/`. Result: `SUPPORTED`; universal correctness `NOT_ESTABLISHED`.

## Tests

`tests/test_compare.py` (18): registry refusals, pinned-input tampering and symlinks, authorization and isolation refusal (nothing executes), sandbox properties (PID 1, no network, hidden home, read-only work, scrubbed environment, timeout, output cap), demonstration with and without RLT, determinism against the committed reference, swapped versions, crash in a counterexample, unknown commit, tree mismatch, passing negative control, false RLT claim, tampered assessment, canonical-JSON compatibility with RLT.
