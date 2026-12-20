# RLT-OXI-001 O2 — Correction 001 controls (registration 003)

2026-12-20, on `rlt-oxi-001-integration`, after [Correction 001](RLT-OXI-001-O2-CORRECTION-001.md) (`8d49b04cd889cf84038b41368fe22314fc6b9590`) and before any correction. The 45 O2 controls of [registration 002](RLT-OXI-001-O2-CONTROLS.md), the frozen corpus, the accepted O1 adapters, specification v1.0.0 and all earlier evidence stay as they are. Both reviewer reproductions were re-run verbatim on `1d8b0ce`: the pinned `suite_check.py` passes a producer exit 1 log and a duplicate-summary log (`PASS`, `CHECK_EXIT=0` twice), and `native.observe` returns `OBSERVED 0` for an empty supplement.

## 1. Harness

`docs/evidence/rlt-oxi-001-integration/o2/correction-001/procedure_controls.py --tree CHECKOUT --out RESULTS.jsonl [--rlt-root RLT@06763c7]` runs every control below against the O2 procedure and components of any checkout. It is how the baseline `1d8b0ce` and the replacement are both measured, with identical control code.

- **Procedure-level controls** run that checkout's own `vps-acceptance.sh` end to end in a scratch directory with stand-ins on PATH: `python3` (`stub.py`), `id` (a non-root uid) and, where a control says so, `tar`. The stand-in interpreter makes the venv, answers pip, and plays a scenario for every producer: incumbent suite logs and exit codes, O1/O2 control results, the O2 commands and the Nanoda regression. Every invocation is logged. It hands `suite_check.py` and any O2 procedure checker (`procedure.py`) to the real interpreter, since those are what the controls test. Git, the shell, `sha256sum`, `find` and `tar` are real unless replaced. A stand-in run is labelled synthetic and never serves as live evidence.
- **Component-level controls** import that checkout's `o2study` package (native companion, summary) with the accepted `rlt_rv` installed, using stand-in `lean`/`leanexport` executables and the real registered sources (RLT001 from the RLT root at `06763c7`).
- A control whose interface is absent in the tree under test (for example a checker the baseline lacks) records `FAIL` with the reason; an exception records `ERROR`. Both count as not passing.

The reference scenario has every producer succeed with registered results: RV log 285 run with only the registered skip `RLT_RV_EXTRA_PYTHONS not set`, SDK 139 and Studio 60 without skips, O1 46/46, mutants detected, M11 detected, F01 OK, O2 controls 45/45, O2 tests OK, Nanoda both variants `AS_REGISTERED`, preflight 0, comparison `COMPLETE` with a nested `SHA256SUMS`, validator report `VERIFIED` exit 0, native supplement `READY`, native observation `OBSERVED`. Pass 2 supplies the native supplement digest; pass 1 omits it.

## 2. Registered stage set of the corrected procedure

`S00-IDENTITY, S01-INSTALL, S01-INSTALLED-FILES, S01-KERNELS, S02-PREFLIGHT, S03-COMPARISON, S04-VALIDATE, S05-NATIVE-SUPPLEMENT, S06-NATIVE-OBSERVE, S06-NATIVE-VALIDATE, S07-O2-CONTROLS, S07-PROCEDURE-CONTROLS, S08-O2-TESTS, S09-O1-CONTROLS, S10-O1-M01-M10, S11-O1-M11, S12-F01-TESTS, S13-NANODA-CASES, S14-RLTRV-SUITE, S15-SDK-SUITE, S16-STUDIO-SUITE, S17-SUMMARY`. Status vocabulary: `PASS`, `FAIL`, `NOT_RUN` (prerequisite input absent by design, e.g. pass 1 native observation), `BLOCKED` (a prerequisite stage failed). Result: `PASS` only in pass 2 with every stage `PASS` and every semantic record verified; `INCOMPLETE` when the only non-PASS stages are registered `NOT_RUN` ones; otherwise `FAIL`. Inherited RLT roots (O1 acceptance): `rlt` 06763c72114953a9b1f2251b8e7d993aae9674a6 / cb55753f55e2eb73040e8b741b568f0334344d55300d331721d00be7b5c61a87, `rv` 58f1d40b3e07fb0e2681e5208da319a1f388a7ce / 1513390b2c03e9f06f1e70d9480da2a256e7cb6e2e5e362824445e6129c0ebc8, `audit` 5b89f97a32f0628e5a810e3e47eb049352535107 / cb55753f55e2eb73040e8b741b568f0334344d55300d331721d00be7b5c61a87 (`target/release/rlt`).

## 3. Controls

| ID | Level | Setup | Required |
|---|---|---|---|
| C1-REF2 | procedure | reference scenario, pass 2 | result PASS, exit 0, `O2_ACCEPTANCE=PASS` |
| C1-REF1 | procedure | reference scenario, pass 1 | result INCOMPLETE, exit 3; `PASS` never printed |
| P01-A | procedure | RV producer exit 1, valid log | S14 FAIL; result FAIL |
| P01-B | procedure | SDK producer exit 0, log truncated before its terminal line | S15 FAIL; result FAIL |
| P01-C | procedure | Studio producer exit 0, empty log | S16 FAIL; result FAIL |
| P01-D | procedure | RV log with two `Ran` summaries (`Ran 1` OK, then `Ran 285` OK) | S14 FAIL |
| P01-E | procedure | RV log with a `... FAIL` result and a `FAIL:` block, terminal `OK` | S14 FAIL |
| P01-F | procedure | RV log `OK (skipped=2)` with one skip line, the registered one (amendment 001) | S14 FAIL |
| P01-G | procedure | RV log with an unregistered skip reason | S14 FAIL |
| P01-H | procedure | reference scenario | S14/S15/S16 records carry `producer_exit` 0, `ran` 285/139/60, status PASS |
| P02-A | procedure | `RLT_O2_CANDIDATE` ≠ HEAD (S00 fails) | no `o2.py run` and no `native-observe` invocation; S03/S06 BLOCKED; result FAIL; stage table, logs and archive kept |
| P02-B | procedure | pip install exits 1 | no `o2.py run` / `native-observe`; result FAIL |
| P02-C | procedure | installed-files check exits 1 | no `o2.py run` / `native-observe`; result FAIL |
| P02-D | procedure | inherited RLT root identity mismatch | S01-KERNELS FAIL; no `o2.py run` / `native-observe`; result FAIL |
| P02-E | procedure | preflight exits 1 | no `o2.py run`; result FAIL |
| P02-K | component | kernel check on stand-in roots (wrong commit, wrong executable digest, missing root) | each refused, naming the root |
| P03-01 | component | supplement with no sources and no commands, correct digest | refused or not OBSERVED |
| P03-02 | component | one registered source missing | refused or not OBSERVED |
| P03-03 | component | duplicate source (RLT001 twice, IndexedProj absent) | refused or not OBSERVED |
| P03-04 | component | three sources, two commands | refused or not OBSERVED |
| P03-05 | component | a command with an extra argument | refused or not OBSERVED |
| P03-06 | component | a source with a non-registered digest | refused or not OBSERVED |
| P03-07 | component | `READY` supplement whose recorded `lean --version` lacks 4.37.0-rc1 | refused or not OBSERVED |
| P03-08 | component | leanexport changed after the supplement | refused |
| P03-09 | component | supplement without leanexport | not READY, or refused at observe |
| P03-10 | component | release archive supplied, then changed | refused |
| P03-11 | component | RLT root moved off `06763c7` after the supplement | refused |
| P03-12 | component | stand-in Lean appends to its source while checking | not OBSERVED; before ≠ after recorded |
| P03-13 | component | valid supplement, stand-in Lean | OBSERVED; exactly three module observations in registered order; before = after = registered; exit 0; raw stdout/stderr kept; an independent native validator bound to the supplement digest accepts the directory |
| P03-14 | component | P03-13 evidence with one raw log altered (manifest resealed) | native validator rejects |
| P03-15 | component | P03-13 evidence validated against another supplement digest | native validator rejects |
| P04-01 | component | P03-13 evidence | each command: 900 s wall, `memory_bound` null; `native.json` carries a resource qualification; replay limits stay 900 s / 4096 MiB / 512 MiB |
| P05-A | procedure | reference, pass 2 | outer `SHA256SUMS` lists `comparison/SHA256SUMS` and `native/SHA256SUMS`; every regular file listed and verified |
| P05-B | procedure | the comparison directory holds a symlink | result FAIL; `PASS` never printed |
| P05-C | procedure | `tar` exits 1 | `O2_ACCEPTANCE=PASS` never printed; non-zero exit; explicit archive failure |
| P05-D | procedure | validator exits 0 with a report verdict `INCONSISTENT` | result FAIL |
| P05-E | procedure | O2 controls exit 0 with a summary of 44/45 | result FAIL |
| P05-F | component | procedure checker given stage tables with an omitted, a duplicated, an unknown stage, and a row `expected 0 / observed 1 / PASS` | each FAIL |
| P06-A | component | summary of evidence with a 400-character disagreement diagnostic | the full diagnostic appears verbatim |
| P06-B | component | summary with a native directory whose raw log was altered | refused |
| P06-C | component | summary with valid native evidence and its approved digest | native section present and marked validated |
| P06-D | component | summary of fault evidence | primary and sensitivity class counts equal `summary.json` exactly, in separate sections |

Expected on `1d8b0ce`: C1-REF2, C1-REF1 and P06-D pass; the rest reproduce the registered defects or the absence of the required checks. The replacement must pass all of them, plus the 45 registration-002 controls, the O2 tests, O1 46/46, M01–M11, F01 and the incumbent suites.

## 4. Correction boundary

May change: `docs/evidence/rlt-oxi-001-integration/o2/{vps-acceptance.sh, suite_check.py, o2.py}`, the setup lines of the four native controls in `controls.py` (amendment 002), `o2study/{native,report,registration}.py`, new `o2study/procedure.py`, new O2 tests, `correction-001/` and documentation/evidence. Unchanged: the 45 control IDs and expectations (`controls-roster.json`) of registration 002, `corpus.json`, `o2study/{corpus,capture,identity,runner,study,validate,synthetic,util}.py`, `src/`, `sdk/`, `studio/`, `spec/`, `backends/`, `tests/`, `scripts/` and every earlier evidence file. Replay limits stay as registered; the native companion keeps the 900 s wall deadline without an address-space bound (registration 001 applies that bound to replay engines), recorded as a resource qualification.

## Amendment 001 (before the baseline evidence was committed)

The first baseline run showed P01-F passing on `1d8b0ce` for an unrelated reason: its stand-in skip reason was unregistered for the SDK, so the pinned checker refused the reason and the skip-count inconsistency went untested. P01-F now uses the RV log, whose single skip line carries the registered reason, under a terminal `OK (skipped=2)`; only the count check can detect it. No other control changed. The first baseline results file is kept beside the final one.

## Amendment 002 (before any corrected code was run)

P03 requires the leanexport identity in every native supplement. The registration-002 native controls O2-N01, O2-N02, O2-N03 and O2-N05 build their supplement with a stand-in Lean and no leanexport, so under the corrected contract their supplement would be NOT_READY and the four controls would fail on their setup, not on their subject. The only change: `controls.py` `_N` writes a stand-in `leanexport` beside the stand-in Lean and passes it to `supplement`. IDs, roster (`controls-roster.json`) and every required outcome stay as registered. The unamended `controls.py` (at `1d8b0ce`) is also run against the replacement and its result kept, so the effect of this amendment is visible.

O2-N03 registers that a source whose digest changed after the supplement is refused individually (NOT_RUN), the others still run, and the gate stays open. The corrected `observe` keeps that behaviour: whole-supplement problems refuse before any source is checked; a changed source is recorded NOT_RUN and the result is never OBSERVED.
