# RLT-OXI-001 O2 — Harness, evidence and control expectations (registration 002)

2026-12-20, on `rlt-oxi-001-integration`. Registered after [registration 001](RLT-OXI-001-O2-REGISTRATION.md) (`7fb2dbfb4ce95f982d5a5981879d74f1c71f649f`) and the frozen [corpus roster](evidence/rlt-oxi-001-integration/o2/corpus.json) (`25d16ba3…4bb4359c`), and before any O2 harness code. Registration 001 governs; this record adds the harness contract and the control expectations it requires (§4 item 2). The accepted adapters (`src/rlt_rv/backends/`), the specification v1.0.0, fixtures, existing tests, SDK, Studio, native kernels and historical evidence stay byte-identical.

## 1. Harness layout and boundary

Everything new lives in `docs/evidence/rlt-oxi-001-integration/o2/`, outside the installed packages and outside the incumbent suites' discovery roots, so the incumbent counts stay 285/139/54 (60 with backends) and the O2 tests are counted separately:

| Path | Role |
|---|---|
| `o2study/` | O2 study package: registered constants, roster validation, backend identity preflight, capture seam and worker, runner, independent evidence validator, native-source companion, synthetic engines |
| `o2.py` | command line: `preflight`, `run`, `validate`, `native-supplement`, `native-observe` |
| `controls.py`, `controls-roster.json` | the controls below, runnable against any evidence or source tree |
| `tests/test_o2.py` | O2 unit tests (`python3 -m unittest discover -s docs/evidence/rlt-oxi-001-integration/o2/tests`) |
| `vps-acceptance.sh` | VPS gate procedure |

The harness calls the accepted adapter for execution, admission and mapping: `engines.run_oxilean`, `engines.run_nanoda`, `engines.closure_outcomes`, `engines.classify`, `nanoda.identify`, `nanoda._judge` with `nanoda.CASES`, `oxilean.check_identity` and the SDK's `lean_backends.oxilean_status`. The **capture seam** is the module attribute `rlt_rv.backends.engines.run_backend`: inside one worker process the harness wraps it with a recorder that calls the accepted `oxilean.run_backend` unchanged and keeps the effective argv, the Nanoda configuration file's bytes, stdout and stderr bytes, exit status, timeout flag, wall time and resource usage. The adapter's return value is passed through untouched.

## 2. Execution contract

1. **Preflight** (no corpus execution before it passes): re-read `corpus.json`, require SHA-256 `25d16ba3d59b2e349752c4674465e344d7d5f2e7ed01b3e4a3a0984f1bb4359c`; for each of the 15 exports and 2 aliases require a relative path inside the checkout without `..` or symlink components, exact bytes (SHA-256 and size), format `3.1.0`, the recorded Lean version, and the accepted reader's records, kinds, record order and member names equal to the roster; reject duplicate paths, duplicate digests, duplicate records within an export, omissions (exactly 15 exports, 263 records, 432 member occurrences, group totals 118/41/23/81) and extra exports. Backends come only from explicit paths (`RLT_SDK_OXILEAN_VERIFY`, `RLT_SDK_OXILEAN_PROVENANCE`, `RLT_SDK_NANODA_PINNED`, `RLT_SDK_NANODA_PATCHED`; never PATH). Each must match registration 001 §2: OxiLean executable `47b474c3…4757575`, provenance `2fad284e…74d6`, SDK `oxilean_status` available and `oxilean.check_identity` SATISFIED for 0.1.7 / source `906967a9…0345` / lean4export `0b77e129…c321` / Rust 1.97.0; pinned Nanoda `ddd38910…ecd1c` identified as `pinned` (tree `cf94c449…3b08`); patched `73161a30…3823c` identified as `patched-candidate` (tree `7fa75d0c…14aa`). Any mismatch aborts with status INVALID and zero executions. An unset backend variable makes that engine unavailable (not a substitute).
2. **Execution**: serial; for each export in roster order: one OxiLean, one pinned Nanoda, one patched Nanoda observation, each in a fresh Python worker process (so resource usage is per execution), with a fresh empty working directory. Registered parameters, fixed in live mode: wall 900 s, address space 4096 MiB, Nanoda stack 512 MiB, one thread, nat/string extensions, permissive axiom configuration exactly as the accepted `run_nanoda` writes it, OxiLean argv exactly as the accepted `run_oxilean` builds it with no extra arguments. Input SHA-256 recorded immediately before and after each execution.
3. **Observation record** (`observations/<NN>-<engine>/`): `observation.json` (engine, evidence basis `export_replay`, export path and SHA-256 before/after, executable path and SHA-256, identity facts, effective argv, configuration bytes digest, exit/timeout/abort state, wall time, resource usage, stdout/stderr SHA-256 and sizes, the adapter's run status and detail, every record cell, raw per-member Nanoda verdict lines parsed from stdout), `stdout.bin`, `stderr.bin`, `config.json` (Nanoda). A Python exception inside the harness or adapter is kept (`harness_exception` with traceback) and yields no cells for that observation.
4. **Matrices** (`matrix-primary.json/.tsv`: OxiLean × `nanoda`; `matrix-sensitivity.json/.tsv`: OxiLean × `nanoda-patched-candidate`): one row per (export SHA-256, record) in roster order, 263 rows each, with kind, roster members, per-engine local cell (outcome, subkind, native verdict, diagnostic), per-engine closure (accepted `closure_outcomes`), row class (accepted `classify`), and the observation IDs used. Both matrices cite the same OxiLean observation per export. An unavailable engine contributes NOT_RUN/engine_unavailable cells and closures (registered subkind); rows remain.
5. **Summary** (`summary.json`): per-engine local and closure outcome/subkind totals for OxiLean (counted once), pinned and patched Nanoda; primary and sensitivity class counts and kernel-disagreement lists (each matrix separately; no pooled totals); pinned→patched paired transitions per row (local and closure); the seven registered Nanoda cases judged with the accepted `nanoda._judge` for each engine against its registered expectation (ProjRecIndexed once, by its one SHA-256); notes listing every row outside `agree_pass` for exploratory exports; and the study status.
6. **Study status**: `COMPLETE` (preflight passed, 45 observations captured with intact inputs and raw streams, both matrices complete, every registered case `AS_REGISTERED`); `UNEXPECTED` (all of that, but a registered case differs); `INCOMPLETE` (an engine unavailable, an observation missing or a harness exception); `INVALID` (preflight refusal, input changed during an execution, or an observation inconsistent with its identity). Harness success means `COMPLETE` evidence; kernel disagreements, ERROR, TIMEOUT and UNSUPPORTED rows are findings, compatible with `COMPLETE`.
7. **Manifest**: `SHA256SUMS` over every file of the evidence directory except itself.

The native-source companion is separate (`native/`): `native-supplement` writes a pre-execution identity supplement (Lean and leanexport executable SHA-256, `--version` output, optional release archive SHA-256 compared with `2e1bbb83…382d`, the three registered source digests, exact commands) and executes nothing on sources; `native-observe` requires the supplement plus its reviewer-verified SHA-256, re-checks every identity, then runs `lean <source>` per source, module-scoped, basis `native_source`, kept out of both matrices and never joined to export records. Without Lean the companion is NOT_RUN and its gate stays open.

## 3. Validator

`o2.py validate OUT` is an independent checker of the evidence directory. It recomputes, from the raw files alone and the registered constants: manifest (every file listed, every entry present, digests); roster digest and contents; observation identities against registration 001 §2 (synthetic evidence is accepted only when labelled synthetic and validated in synthetic mode); stdout/stderr digests; input digests before = after = roster; cells re-derived by replaying the captured process result through the accepted adapter; closures and row classes re-derived by an independent implementation of specification v1.0.0's closure and row-class rules and by the accepted functions, both required to equal the recorded rows; matrix shape (engines, 263 unique rows each, roster order and members, no unknown outcomes or subkinds, basis `export_replay` for every matrix engine, no `lean` engine); one shared OxiLean observation per export; every summary count, list, transition and registered-case judgement; and the study status. Exit 0: verified and `COMPLETE`; 1: an inconsistency (listed); 2: usage; 3: verified but `UNEXPECTED`, `INCOMPLETE` or `INVALID` (named).

## 4. Controls

`controls.py` runs each control in a temporary directory and records PASS only when the registered expectation holds. Synthetic engines are small stdlib Python programs driven by a plan (keyed by input SHA-256) that emit the accepted report contracts; synthetic evidence is labelled `synthetic` and carries synthetic identities, so it never passes live validation. The clean synthetic plan reproduces the registered behaviour of the seven Nanoda cases for each engine (pinned: the registered internal panic; patched and OxiLean: the registered rejections) and PASS elsewhere.

| ID | Setup | Required |
|---|---|---|
| O2-P01 | clean synthetic run | `COMPLETE`; 45 observations, raw streams kept; 263 + 263 rows; 789 local and 789 closure cells; validator exit 0; registered cases `AS_REGISTERED` |
| O2-P02 | synthetic timeout / refusal / error / rejection | OxiLean exit 2 on one export → ERROR/export_incompatibility for all its records; pinned Nanoda past a 2 s synthetic deadline on another → TIMEOUT; patched Nanoda internal panic on one record → ERROR/execution_failure; OxiLean rejection of one record where Nanoda verifies → `kernel_disagreement` listed in the primary disagreement list; status `COMPLETE`, validator exit 0 |
| O2-P03 | `RLT_SDK_NANODA_PATCHED` unset | patched cells NOT_RUN/engine_unavailable; sensitivity rows kept (263); status `INCOMPLETE`; validator exit 3 |
| O2-P04 | same captured process results through `engines.compare_engines` | primary rows equal `compare_engines(export, {oxilean, nanoda})` rows; sensitivity rows equal those with `nanoda-patched-candidate` |
| O2-P05 | registered case deviates (pinned verifies `Idx.get` in `IndexedProj`) | status `UNEXPECTED`; the case and record named; validator exit 3 |
| O2-F01 | one byte appended to a corpus export (copied tree) | preflight `INVALID`, names the path and SHA-256; zero executions |
| O2-F02 | `corpus.json` altered | refused on roster digest; zero executions |
| O2-F03 | roster bundle member renamed (digest expectation overridden for the control) | refused, names record and member |
| O2-F04 | duplicate export path; duplicate export digest; duplicate record | each refused |
| O2-F05 | absolute path; `..` path; symlinked path | each refused as unsafe |
| O2-F06 | one export removed from the roster (overridden digest) | refused: 14 exports, omission |
| O2-F07 | OxiLean executable digest differs from registration | preflight `INVALID`; zero executions |
| O2-F08 | backend variable unset, an `oxilean-verify` on PATH | the PATH executable is never executed; engine unavailable |
| O2-F09 | live mode with a timeout override or a synthetic plan | refused |
| O2-R01 | synthetic engine appends to its input (copied tree) | observation input digest after ≠ before; status `INVALID`; validator exit 3 |
| O2-V01 | observation input digest (before) altered | validator 1: input digest |
| O2-V02 | evidence roster copy altered | validator 1: roster digest |
| O2-V03 | a row's members differ from the roster | validator 1: members |
| O2-V04 | duplicate row in the primary matrix | validator 1: duplicate row |
| O2-V05 | row removed from the sensitivity matrix | validator 1: missing row |
| O2-V06 | cell outcome `MAYBE` | validator 1: unknown outcome |
| O2-V07 | observation executable SHA-256 altered | validator 1: engine identity |
| O2-V08 | `stdout.bin` removed (and from the manifest) | validator 1: missing raw report |
| O2-V09 | `stdout.bin` altered, recorded digest kept | validator 1: raw report digest |
| O2-V10 | `stdout.bin` altered and its recorded digest updated | validator 1: re-derived cells differ |
| O2-V11 | summary class count moved between classes | validator 1: summary counts |
| O2-V12 | per-engine outcome total altered | validator 1: engine totals |
| O2-V13 | OxiLean evidence basis `native_source` in a matrix | validator 1: evidence basis |
| O2-V14 | sensitivity matrix engine renamed `nanoda` | validator 1: pooled/misnamed engine |
| O2-V15 | sensitivity row cites another OxiLean observation | validator 1: shared OxiLean observation |
| O2-V16 | summary carries pooled pinned+patched totals | validator 1: pooled results |
| O2-V17 | a row's closure outcome altered | validator 1: closure |
| O2-V18 | a row's class altered | validator 1: row class |
| O2-V19 | disagreement removed from the list | validator 1: disagreement list |
| O2-V20 | a transition removed | validator 1: transitions |
| O2-V21 | O2-P03 evidence with status edited to `COMPLETE` | validator 1: status |
| O2-V22 | registered-case judgement edited to `AS_REGISTERED` (O2-P05 evidence) | validator 1: registered case |
| O2-V23 | synthetic evidence relabelled live | validator 1: identity / synthetic label |
| O2-V24 | a `lean` engine added to a matrix | validator 1: native source in replay matrix |
| O2-V25 | file present but unlisted; listed but absent; listed digest wrong | validator 1: manifest (each) |
| O2-N01 | `native-observe` with a supplement whose SHA-256 differs from the supplied one | refused before any source check |
| O2-N02 | Lean executable digest differs from the supplement | refused before any source check |
| O2-N03 | a source digest differs from registration | that source refused (NOT_RUN), gate open |
| O2-N04 | no Lean executable | supplement records NOT_RUN; gate open |
| O2-N05 | stand-in Lean, verified supplement | three module-scoped records, basis `native_source`, absent from both matrices |

The tampering controls (V) start from fresh P01/P02/P03/P05 evidence and re-seal the manifest after each change except V25, so that the semantic check, not the seal, must detect them. A detection names the registered fragment shown in the Required column.

## 5. Incumbent gates (developer and VPS)

O1 controls 46/46 (`o1/controls.py`), M01–M10 (`o1/mutants.py`), M11 (`o1/f01/reverse-mutant.py`), the two F01 tests, the seven registered Nanoda cases (`nanoda.run_regression` pinned and patched, with OxiLean reference) live on the VPS, and the suites: RV 285, SDK 139, Studio 54 without backends (60 with them). Every skip is listed with its reason. Developer results are labelled developer-only.

## 6. Stop rule

A defect found in an accepted adapter or in the specification's application is reproduced with a minimal case and reported, with a proposed narrower registration, before any correction. The developer candidate is pinned and delivered for independent VPS acceptance; no O3, SDK-004D, main merge or deployment.
