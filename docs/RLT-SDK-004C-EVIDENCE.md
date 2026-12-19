# RLT-SDK-004C — Developer evidence (gates C0–C7)

Branch `rlt-sdk-004c-semantic`. Registration `c19f3759` (operator), supplement 001 `534858ed` (gate C0, before any code), amendments 001 `a8bf9704` (fixture X08 written in the registered grammar) and 002 `3ae2396f` (new schemas in `workspace/schemas-2/`), both recorded before any acceptance run.

**Pinned developer candidate: `ad6d366b25d74293cf55b9fc061d330bf246313f`** (tree `d798b2b4126f1b87cda5ca030b4fba9c3e5df6e7`). Distributions rlt-rv `0.4.0+sdk004c`, rlt-sdk `0.1.0.dev5` (`rlt-rv==0.4.0+sdk004c`), rlt-studio `0.1.0.dev3` (`rlt-sdk==0.1.0.dev5`).

These are developer runs on one host. They establish nothing about independent reproduction, which belongs to the VPS acceptance below. Nothing is merged, installed outside throwaway environments, published or deployed; research collaborations take no part in any build, test or runtime path.

## Commits

| Commit | Content |
|---|---|
| `534858e` | C0: supplement (formats, policy grammar, canonicalization, verdict and exit mappings, interface, change boundary), 106-control roster, seven built-in policies (exact bytes) |
| `a8bf970`, `3ae2396` | supplement amendments 001 and 002 |
| `be7c527` | implementation, controls harness, versioned probes, mutants, consolidated procedure, versions |
| `9f27f9e` | procedure negative controls ported to the C0–C7 stage roster |
| `ad6d366` | procedure control C-02 corrected (see *Preserved failure*) — **the candidate** |

## Blast radius (`c19f375` → `ad6d366`, outside `docs/`)

32 files, +4821 −51: `sdk/src/rlt_sdk/workspace/semantic.py` (new, 625 lines), `core.py` (+273), `package.py` (+210), `model.py`, `render.py`, `cli.py`, `__init__.py`; nine new schemas in `workspace/schemas-2/`; seven built-in policies in `workspace/policies/`; version labels in `pyproject.toml`, `sdk/pyproject.toml`, `sdk/src/rlt_sdk/_pins.py`, `studio/pyproject.toml`, `studio/src/rlt_studio/__init__.py` and one assertion in `studio/tests/test_server.py`; new tests `sdk/tests/test_sdk004c.py` (18) and `studio/tests/test_sdk004c.py` (2); `scripts/sdk004c-acceptance.sh`. Byte-identical: `src/rlt_rv/` in full (all five SDK-004B corrections included), `formal/`, `spec/`, `examples/`, `backends/`, every format-1 schema, `ops.py`, `_io.py`, every other SDK and Studio source file and Studio static file, every earlier document, evidence file and acceptance script. Stages C6-CHANGED-FILES and C4-UNCHANGED check this against the registered boundary.

## Old and new behaviour

| Situation | Format 1 (kept, historical) | Registration/2 (new) |
|---|---|---|
| Later ERROR/TIMEOUT/interruption after a success (P-018) | SATISFIED, exit 0 | UNRESOLVED (CURRENT_ATTEMPT_UNSUCCESSFUL), exit 3; current attempt and retained observation both shown |
| Replay: developer `true`, reviewer `1` (P-021) | REPRODUCED | INVALID under a typed policy; DIFFERS (TYPE_MISMATCH) under an untyped one |
| Replay: missing against the text `(absent)` (P-022) | REPRODUCED | DIFFERS (MISSING_LEFT) |
| Nested expectation `false` for an observed `0` (P-023) | SATISFIED | refused at registration (INVALID_EXPECTATION); `0` is SATISFIED |
| Comparison identity | none recorded | policy id, version, SHA-256 and canonicalization in every record |
| Identical but non-conforming documents | equal | INVALID or INCOMPLETE (V2/V3 before any value comparison) |
| Old evidence under a new policy | — | `reevaluate`: a new record outside the workspace; recorded verdicts untouched |

Format-1 workspaces, packages, reconciliations and reports made by the baseline verify and recompute byte for byte on the candidate (C4-LEGACY-WORKSPACES); the four limitations are recorded in `model.LEGACY_LIMITATIONS` and in every re-evaluation of a format-1 workspace.

## Consolidated developer run — `runs/run-2-ad6d366/` (binding)

Kernels, both optional backends and the test browser present. **28/28 stages PASS; final PASS, exit 0; seal VERIFIED** over 158 files (manifest `fea8a9a167a3b7fc245476617cbf60729aabe5379cb35cc62f499ac9a2717c7e`). The committed copy re-verifies with `check.py finalize`.

| Stage | Observed |
|---|---|
| C0-IDENTITY | ancestry through `d620b0b`, `d3443435`, `d9a82303`, `c19f375`, supplement and amendments; branch base carries the accepted software unchanged; roster `2a547435…9b1e` changed only at X08; clean tree |
| C0-INVENTORIES | 004A (pinned), addendum, 004B (184 files) and 004B Correction 001 (217 files) evidence unchanged |
| C0-KERNELS | rlt `06763c7`, rv `58f1d40`, audit `5b89f97`; host-build digests `e66a75a1…`, `da49aee1…`, `e66a75a1…` |
| C0-BASELINE-INSTALL | d620b0b: `0.4.0+sdk004b`, `0.1.0.dev4`, `0.1.0.dev2` |
| C0-BASELINE-PROBES / C2-ORIGINAL-PROBES | 33 probes on each target, classes equal to the accepted candidate's run-4 record; P-003 PROBE_ERROR with the registered signature on both (exit 1 accepted under 004B amendment 002) |
| C0-BASELINE-CONTROLS | 99 new-contract controls UNSUPPORTED, 6 legacy observations recorded |
| C1-C4-CANDIDATE-CONTROLS | 99/99 PASS; the 6 legacy observations equal the baseline's |
| C0-REGISTERED-POLICIES | shipped policies byte-identical to the registered ones; installed pins equal |
| C3-VERSIONED-PROBES | P-018/021/022/023 /004C-1: baseline UNSUPPORTED_OPTION, candidate HANDLED |
| C4-REPLAY | `scripts/replay.sh` REPLAY PASS with RV004 digest `7afbdb9f…3b06b63` |
| C4-LEGACY-WORKSPACES / LEGACY-CLI / INTERFACES | four baseline-made format-1 workspaces recompute identically; legacy CLI records identical; interfaces a superset |
| C4-B1-B5 | the unchanged 004B harness, candidate expectations: 68/68 PASS |
| C5-MUTANTS | M01–M08 all DETECTED; unmutated reference passes every targeted control |
| C6-WHEELS / OFFLINE-INSTALL / CLI | two byte-identical builds; fresh `--no-index` install, `pip check` clean, installed files equal the checkout; `rlt-sdk workspace reevaluate` present |
| C6 suites | RLT-RV 278, SDK 138, Studio 54 (backends absent); with backends 278/138/60 and no backend or kernel skip; browser 11 |
| C7-IDENTITIES | complete (below) |

Wheels: rlt_rv `2c0d1f2a…3089`, rlt_sdk `161ddb05…94ed`, rlt_studio `3dabdfe8…0800`. Toolchain: Python 3.13.18, pip 26.2.1, git 2.43.0, rustc and cargo 1.97.0. Backends (observed, equal to the SDK-003 records): oxilean-verify `f6b54318…`, Nanoda pinned `49091e5c…`, patched `76eee3f4…`; Chrome for Testing 153.0.8010.12. Kernel and backend digests are host builds; cross-machine byte identity stays open without independently supplied expectations.

Earlier run `runs/run-1-be7c527/` (implementation commit, before the procedure controls were added): 28/28 PASS, seal VERIFIED (manifest `18612dd1…67b2`). Kept as recorded.

## Procedure negative controls — `runs/procedure-controls-2-ad6d366/`

**46/46** observe their expected exit status: C-01–C-14 (producer exits, including the mutation runner, the B1–B5 harness and the P-003 exception and its variants), R-01–R-11 (usage, non-empty output, partial run, dirty tree, edited roster expectation, edited registered policy, altered unchanged file, file outside the boundary, altered SDK-004B correction file, wrong kernel commit, wrong expected digest), S-01–S-13 (summarizer), I-01–I-02 (identities), E-01–E-06 (seal).

### Preserved failure

`runs/procedure-controls-1-9f27f9e-failed/`: 45/46. C-02, ported unchanged from Correction 001, injected exit 1 into the baseline's original probe harness. On this baseline (the accepted 004B candidate) exit 1 with P-003's registered record is the legitimate outcome, so the stage correctly gave PASS and the run INCOMPLETE (3) instead of the control's expected 1. The control was corrected to inject exit 2 (`ad6d366`); the procedure itself did not change. The failed run is kept as recorded.

## Independent VPS acceptance

```
git clone https://github.com/thinkthoughts/rlt-rv && cd rlt-rv
git checkout ad6d366b25d74293cf55b9fc061d330bf246313f
sh scripts/sdk004c-acceptance.sh OUT
```

Optional: `RLT_004C_KERNELS` (built kernels to reuse), `RLT_004C_EXPECT_SHA256_RLT/_RV/_AUDIT` (independently supplied executable digests), `RLT_SDK_OXILEAN_VERIFY`, `RLT_SDK_OXILEAN_PROVENANCE`, `RLT_SDK_NANODA_PINNED`, `RLT_SDK_NANODA_PATCHED` (named-present backends; run with a PATH free of ambient backend names, e.g. from `scripts/backend-free-path.sh`), `RLT_004C_BROWSER_ENV`. Acceptance asks for exit 0 with `OUT/final.json` reporting `overall: PASS` and `seal: VERIFIED`. The procedure controls can be repeated with `docs/evidence/rlt-sdk-004c/procedure-controls.sh` using that run's outputs. Work stops here for independent acceptance.

Inventory: `docs/evidence/rlt-sdk-004c/SHA256SUMS` covers this document, the supplement and every file under `docs/evidence/rlt-sdk-004c/` except itself.
