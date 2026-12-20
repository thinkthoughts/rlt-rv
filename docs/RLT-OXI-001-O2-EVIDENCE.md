# RLT-OXI-001 O2 — Developer candidate and evidence for independent VPS acceptance

2026-12-20. Developer host only (Ubuntu 24.04.5 container, Python 3.13.18, root; OxiLean, both Nanoda builds and the RLT kernels absent). **Developer evidence, held for independent VPS acceptance.** The live comparison, the native-source observation and the live incumbent gates belong to the VPS run. O3, SDK-004D, main merges, native-kernel changes and deployment remain closed.

## Pins

| Item | Value |
|---|---|
| Registration 001 (corpus, engines, mapping, gates) | `7fb2dbfb4ce95f982d5a5981879d74f1c71f649f`; roster `4426ccb`, SHA-256 `25d16ba3…4bb4359c` |
| Registration 002 (harness contract, 45 control expectations), before any harness code | `78994f16ce1ffbb26d8a5c61d90b39fd3791c509` ([record](RLT-OXI-001-O2-CONTROLS.md)) |
| **Developer candidate** | **`1d8b0cec0f26837649d6dae03617533994f4f6ca`, tree `6f1425a339524c1635277b22e0d1ee2ccb72b95d`** |
| Accepted adapter (unchanged) | `593b31d`: engines.py `8dbbacec…0ac30f`, oxilean.py `f83ef5bc…55aa`, nanoda.py `d1b12968…fcc1`, lean_export.py `10c06370…6064`; specification v1.0.0 `dc77329d…0c05ec0c` |
| Developer evidence | [developer-1d8b0ce/](evidence/rlt-oxi-001-integration/o2/developer-1d8b0ce/), inventory in its `SHA256SUMS`; the complete fault-scenario and no-backend evidence directories as `synthetic-faults-and-live-no-backends.tar.gz.b64` (archive SHA-256 `379c3a74fd94f8f52c5f4dfc17a3483cbd7fc52119cd6f2278132c5e812c717f`); dry-run stage table `vps-dryrun-stages.tsv` |

Boundary: `git diff 593b31d HEAD -- src sdk studio spec backends formal examples tests scripts` is empty. Everything new is the registration-002 record, this record and `docs/evidence/rlt-oxi-001-integration/o2/` (`o2study/` package, `o2.py`, `controls.py`, `controls-roster.json`, `suite_check.py`, `tests/test_o2.py`, `vps-acceptance.sh`). The incumbent suites' discovery roots are untouched, so their counts are unchanged.

## What was built

- **Runner** (`o2.py run`): preflight first (roster bytes, digests, order, kinds, bundle members, counts and groups through the accepted reader; adapter digests; OxiLean via SDK `oxilean_status` and `oxilean.check_identity`; Nanoda via `nanoda.identify`; explicit variables only, never PATH). Then serial execution: one fresh Python worker per engine/export, fresh working directory, input SHA-256 before and after, 900 s / 4096 MiB / 512 MiB stack fixed in live mode. 45 observations, each with effective argv, Nanoda configuration bytes, stdout/stderr bytes, exit/timeout/signal state, per-execution resource usage, adapter digests, cells and every raw Nanoda member emission. Two matrices (JSON and TSV, 263 rows each) built with the accepted `closure_outcomes` and `classify`, the same OxiLean observation in both; the seven registered Nanoda cases judged by the accepted `nanoda._judge`; per-engine totals; separate class counts and disagreement lists; paired pinned→patched transitions; notes for exploratory rows; `SHA256SUMS`.
- **Capture seam**: the module attribute `engines.run_backend`, wrapped inside the worker by a recorder that calls the accepted `oxilean.run_backend` and hands its result through unchanged (test `Seam`).
- **Validator** (`o2.py validate`): recomputes everything from raw files; re-derives cells by replaying each captured process result through the accepted adapter; re-derives closures and row classes both with its own implementation of the v1.0.0 rules and with the accepted functions (any divergence is reported as a finding); recounts every summary field with its own code; checks the manifest, identities, parameters, argv and configuration, labels and status. Exit 0 / 1 / 3 as registered.
- **Native-source companion**: `native-supplement` (identities, version output, archive digest, source digests, commands; checks no source) and `native-observe` (requires the reviewer-verified supplement digest; module-scoped, basis `native_source`, separate from the matrices).
- **Summary** (`o2.py report`): the one-page summary, rendered only from evidence the validator verifies.

## Developer results

| Gate | Result |
|---|---|
| O2 controls (`controls.py`, 45 registered) | **45/45 PASS** ([o2-controls.jsonl](evidence/rlt-oxi-001-integration/o2/developer-1d8b0ce/o2-controls.jsonl)) |
| O2 tests (`tests/test_o2.py`, counted separately) | 10 run, OK |
| Clean synthetic run / validation | COMPLETE; 45 observations; 263 + 263 rows; 789 + 789 cells; validator exit 0 |
| Fault synthetic run (refusal, timeout, panic, rejection) / validation | COMPLETE; ERROR/export_incompatibility, TIMEOUT, ERROR/execution_failure and 3 kernel_disagreement rows kept and listed; validator exit 0; [rendered summary](evidence/rlt-oxi-001-integration/o2/developer-1d8b0ce/synthetic-faults-summary.md) |
| Live mode with no backend configured | preflight exit 3; run INCOMPLETE (every cell NOT_RUN/engine_unavailable); validator exit 3 |
| O1 controls | 46/46 |
| O1 M01–M10 | reference 29/29, all detected |
| O1 M11 | DETECTED (reference exit 0, mutant 2 failures) |
| F01 tests | 2/2 OK |
| RLT-RV suite, no backends/kernels | 285 run, OK, 18 skipped |
| SDK suite | 139 run, OK, 24 skipped |
| Studio suite (four modules) | 54 run, OK, 27 skipped |

The suites ran on clean worktrees of the registration commit `7fb2dbf` and of `170889e`; per-test names and results are identical between the two (sorted result lines hash equal for each suite). From `170889e` to the candidate only `o2.py` changed (preflight exit code, summary refusal), outside every suite's discovery root; the O1 and O2 stages were rerun on the candidate itself. Skips (all optional-environment): RV — RLT root unset 10, audit root 2, OxiLean 2, pinned Nanoda 1, patched Nanoda 1, extra Pythons 1, RLIMIT_NPROC under uid 0 1; SDK — no pinned RLT 15, OxiLean 6, both backends 1, pinned 1, patched 1; Studio — no pinned RLT kernel 25, both Nanoda builds 1, OxiLean 1. Studio shows 27 skips here against 28 in the O1 developer record: here Studio runs installed, so `test_no_dependency_beyond_the_sdk` runs and passes.

**VPS procedure dry run** (non-root user, fresh clone of the candidate, stand-in backend files, kernels absent): S00 identity, S01 installation and installed-file digests, S05 native supplement, S07 O2 controls 45/45, S08 O2 tests, S09–S12 O1/F01 gates all PASS; S02–S04 and S13 refuse the stand-in backends as registered (preflight INVALID, zero executions, validator exit 3, Nanoda regression REFUSED), and the suites report the missing kernels. The dry run caught one procedure defect before the pin: an inherited `RLT_RV_IN_REPLAY=1` export skipped the six replay-propagation tests; the procedure now leaves it unset (`1c539d9`).

## Findings and qualifications for the reviewer

1. **Accepted adapters**: no defect found; nothing in `src/`, `sdk/`, `studio/`, `spec/` or the tests changed. The validator's specification-rule implementation agreed with the accepted closure and row-class functions on every synthetic row and on 400 randomized two-engine cell assignments.
2. **Native companion resource bound**: official Lean 4.37.0-rc1 exits 1 with `failed to create thread: Resource temporarily unavailable` under the replay engines' 4096 MiB address-space bound (all three sources, developer host). Registration 001 sets that bound for the replay engines; the native companion therefore runs with the 900 s wall deadline and process-group kill only, recorded as `memory_bound: null` in each command. Open for review.
3. **Developer-host native observation** (illustration only, unregistered executable): the official archive downloaded here matched the documented `2e1bbb83…382d`; `lean` reported 4.37.0-rc1 at `0b77e129…c321`; all three sources checked with exit 0 ([native-developer-host/](evidence/rlt-oxi-001-integration/o2/developer-1d8b0ce/native-developer-host/)). The VPS supplement is the registered pre-execution identity record; the reviewer verifies it before pass 2.
4. The official Lean release also ships `nanoda_bin` and `lean4lean`. Neither is a registered engine; the harness takes engines from the four registered variables only.
5. Synthetic engines reproduce the report contracts and the seven registered Nanoda behaviours for harness testing only; their identities are labelled synthetic and live validation rejects them (O2-V23).

## For the VPS acceptance

From a fresh clone of the candidate, non-root, with the O1-accepted artifacts:

```sh
git clone https://github.com/thinkthoughts/rlt-rv && cd rlt-rv && git checkout 1d8b0cec0f26837649d6dae03617533994f4f6ca
export RLT_O2_CANDIDATE=1d8b0cec0f26837649d6dae03617533994f4f6ca PYTHON=python3.10
export RLT_SDK_OXILEAN_VERIFY=… RLT_SDK_OXILEAN_PROVENANCE=… RLT_SDK_NANODA_PINNED=… RLT_SDK_NANODA_PATCHED=…
export RLT_O2_KERNELS=…/acceptance/kernel          # rlt/ rv/ audit/ built at 06763c7 / 58f1d40 / 5b89f97
export RLT_O2_LEAN=…/lean-4.37.0-rc1-linux/bin/lean RLT_O2_LEANEXPORT=…/bin/leanexport RLT_O2_LEAN_ARCHIVE=…/lean-4.37.0-rc1-linux.tar.zst
# pass 1: everything except the native observation (result INCOMPLETE by design); send native-supplement/supplement.json for review
sh docs/evidence/rlt-oxi-001-integration/o2/vps-acceptance.sh ~/o2-pass1
# pass 2, after the reviewer verifies the supplement digest:
export RLT_O2_NATIVE_SUPPLEMENT=~/o2-pass1/native-supplement/supplement.json RLT_O2_NATIVE_SUPPLEMENT_SHA256=<verified digest>
sh docs/evidence/rlt-oxi-001-integration/o2/vps-acceptance.sh ~/o2-pass2      # expect O2_ACCEPTANCE=PASS
```

Gate expectations: S02 preflight 0; S03 comparison COMPLETE (an UNEXPECTED registered case or INCOMPLETE run is a FAIL and stays a finding); S04 validator 0; S06 three module observations; S07 45/45; S09 46/46; S10–S12 detected/OK; S13 both variants AS_REGISTERED; S14 RV 285 with only `RLT_RV_EXTRA_PYTHONS not set` skipped; S15 SDK 139 no skips; S16 Studio 60 no skips; S17 summary rendered. The archive holds the complete comparison evidence (observations with raw streams, matrices JSON/TSV, summary, registered cases, manifest), the native supplement and observations, logs, stage records and `O2-SUMMARY.md`. Independent intake recomputes with `o2.py validate` on a checkout of the candidate. Kernel disagreements, if any, are findings to quote as recorded; they leave the harness gate intact.
