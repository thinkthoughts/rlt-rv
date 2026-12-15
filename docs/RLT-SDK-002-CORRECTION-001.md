# RLT-SDK-002 — Correction 001: backend absence

Corrects the acceptance environment of candidate `9ce83d3cb332e26855137a9ba2d04355cd195451`. Its independent VPS acceptance **failed**: 27 PASS, 1 FAIL, 0 NOT_RUN. That result stands, as recorded in [RLT-SDK-002-VPS-FAILURE-001](RLT-SDK-002-VPS-FAILURE-001.md) and [RLT-SDK-002-INDEPENDENT-FAILURE-001](RLT-SDK-002-INDEPENDENT-FAILURE-001.md). Developer results for the new candidate are in [RLT-SDK-002-CORRECTION-001-EVIDENCE.md](RLT-SDK-002-CORRECTION-001-EVIDENCE.md).

## Cause

The SDK finds an optional backend by its environment variable, then by PATH. This is accepted, documented behaviour. The acceptance procedure unset the variables and called the result absence. With both backends in `~/.local/bin`, all six optional obligations ran and were met, where the registered expectation is that none can be.

The developer runs missed it because neither of their hosts had a backend on PATH. `lean-absence-is-explicit` was the only stage that looked at the outcome. `lean-workspace-backend-absent` and `lean-replay` passed under a label that was false.

## Reproduced

Candidate `9ce83d3`, same machine and user, two runs that differ only in `~/.local/bin`:

| PATH | Result | Optional obligations not satisfied |
|---|---|---|
| neither backend | 28 PASS | all six |
| both backends, as links, variables unset | 27 PASS, 1 FAIL (`lean-absence-is-explicit`) | none: all six executed |

These runs used a stand-in for the nested SDK-003 stage. Record: [`reproduction`](evidence/rlt-sdk-002-correction-001/reproduction) holds the failing run.

## Correction

| Element | What it does |
|---|---|
| `scripts/backend-free-path.sh` | prints a PATH without the two backend names. A directory that holds one is replaced by links to everything else in it, so other tools stay reachable. Installed files are only read |
| `scripts/backend_discovery.py discover` | records what the SDK's own discovery finds in a phase, and fails when that is not what the phase claims |
| `scripts/backend_discovery.py evidence` | reads what a workspace executed: for absence, that nothing ran; for presence, that each obligation ran on the named executables, by SHA-256 |
| `scripts/sdk002-acceptance.sh` | runs everything, nested SDK-003 included, on the backend-free PATH; names the backends again for the present phase |
| `sdk/tests/test_backend_isolation.py` | regression controls: PATH-only discovery, one backend only, duplicates and links, a variable left set, another executable than the named one |
| CI | both backends are placed on PATH, so every run meets the condition that failed |

Order in the procedure:

1. Record what the host's PATH offers (`backend-discovery-host.json`).
2. Build the backend-free PATH, then establish absence before the nested SDK-003 procedure. If it cannot be established, the procedure stops with FAIL.
3. Establish it again for both installations, before any workspace runs.
4. Run the absent phase with the registered expectations unchanged, then check its evidence in the developer's and the reviewer's runs.
5. Name OxiLean and the pinned Nanoda build, establish that exactly those are discovered, run the present phase, and check the executables in its evidence.
6. With the real backends, reproduce the failure on PATH alone and show that isolation removes it.

One backend alone deserves a note: the summary still lists six unmet obligations, because one engine is no comparison and a failed run is no success. It looks like absence. The evidence check tells them apart.

## Nested SDK-003

It has the same exposure, with a smaller effect. See [RLT-SDK-003-PROCEDURE-AMENDMENT-001.md](RLT-SDK-003-PROCEDURE-AMENDMENT-001.md).

## Blast radius

**Changed:** `scripts/sdk002-acceptance.sh`, one CI job, documentation. **Added:** the two scripts and one test file.

**Unchanged, and checked by the procedure against `7e6be9f` or the accepted commits:** all SDK and RLT-RV source, schemas, examples and their expectations, `test_workspace.py`, the SDK-003 procedure and records, three kernel pins, backend pins, outcome specification 1.0.0, RV004 digest, the evidence of candidate `9ce83d3` and both failure records. The SDK version stays 0.1.0.dev3.

| Earlier stage | Under the failed condition | Now |
|---|---|---|
| `lean-workspace-backend-absent`, `lean-replay` | passed under a false label | same commands and expectations, in genuine absence |
| `lean-absence-is-explicit` | failed | same assertion |
| nested `sdk-backends-absent` | doctor listed both backends | neither is found |
| nested `sdk-backends-present` | an unnamed Nanoda took part in one demonstration | only named backends take part |
| the other stages | unaffected | unchanged |

## Boundaries

- Isolation covers discovery by the two names the SDK looks up. It does not search the disk, and a stage could still be given a path explicitly.
- A tool that locates its own files from the directory it was called through may behave differently when reached through a link. The interpreter is resolved before PATH changes.
- The permanent installation is not modified. Its PATH entries are read to list names.
