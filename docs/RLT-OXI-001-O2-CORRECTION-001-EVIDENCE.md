# RLT-OXI-001 O2 — Correction 001: replacement candidate and regression evidence

2026-12-20. Developer host only (Ubuntu 24.04.5 container, Python 3.13.18; OxiLean, both Nanoda builds and the RLT kernels absent). **Replacement candidate held for independent VPS acceptance.** No VPS operator execution, O3, SDK-004D, native-kernel change or main merge. No live O2 kernel verdict is asserted.

## Pins

| Item | Value |
|---|---|
| Correction 001 (reviewer findings) | `8d49b04cd889cf84038b41368fe22314fc6b9590` |
| Registration 003: 42 controls, before reproduction or correction | `19156c4` ([record](RLT-OXI-001-O2-CORRECTION-001-CONTROLS.md)) |
| Harness and reproduction on unchanged `1d8b0ce` (amendment 001) | `b84e214` |
| Amendment 002 (four native control setups), before any corrected code ran | `c65dafc` |
| Superseded corrections (kept with their results) | `22f3be25203f9a26b8773397bcf651704f33c558` (40/42), `b5bc9f6e0c54816620daff49032bea7cc40f557f` (42/42; the dry run found two more defects) |
| **Replacement candidate** | **`1ce59ddcb6811c83fde614ace26968620033bde8`** |
| Evidence | [correction-001/candidate-1ce59dd/](evidence/rlt-oxi-001-integration/o2/correction-001/candidate-1ce59dd/), inventory in its `SHA256SUMS`; superseded `b5bc9f6` results and its dry run in [candidate-b5bc9f6/](evidence/rlt-oxi-001-integration/o2/correction-001/candidate-b5bc9f6/); baseline in [baseline-1d8b0ce/](evidence/rlt-oxi-001-integration/o2/correction-001/baseline-1d8b0ce/) |

## Exact changed files, `1d8b0ce` → `1ce59dd`

Code and procedure, all under `docs/evidence/rlt-oxi-001-integration/o2/`:

| File | Change |
|---|---|
| `suite_check.py` | rewritten: `--producer-exit` required and bound into the record; exactly one `Ran` summary; exactly one status line, directly after it (`OK` / `OK (skipped=k)`); no failing results or FAIL:/ERROR: blocks; k equals the skip results; registered skip reasons only; missing or empty log fails |
| `procedure.py` (new) | `stages` / `finish`: every registered stage exactly once, in order, with a consistent row; status vocabulary PASS/FAIL/NOT_RUN/BLOCKED; semantic verification of the record behind every PASS stage; evidence structure (no symlinks or non-regular files); PASS only in pass 2. `seal`: every regular file, nested `SHA256SUMS` included, refuses symlinks, verifies the outer and every nested manifest |
| `vps-acceptance.sh` | stage gating (live comparison and native observation only after S00, installation, installed files, inherited RLT roots and preflight PASS; BLOCKED otherwise); new S01-KERNELS, S06-NATIVE-VALIDATE, S07-PROCEDURE-CONTROLS; suite producer exits passed to the checker; S13 through `o2.py nanoda-cases`; result from `procedure.py finish`, then `seal`, then `tar` with its exit and listing checked; `O2_ACCEPTANCE=PASS` printed only after all three; seal or archive failure explicit, exit 1 |
| `o2.py` | new `kernels`, `nanoda-cases`, `native-validate`; `report --native` requires `--native-supplement-sha256` and a verified native validation |
| `o2study/native.py` | supplement requires Lean, leanexport and the RLT root; `supplement_problems` contract (format, READY, version 4.37.0-rc1 at `0b77e129…`, leanexport, optional archive = documented digest, RLT root `06763c7`, exact registered roster and `lean SOURCE` commands, 900 s, `memory_bound` null), identities re-established before any source runs; a changed source is NOT_RUN individually (O2-N03); OBSERVED only for the three modules in order with before = after = registered, exit 0, no timeout; raw logs kept; `validate_native` independent check; resource qualification recorded |
| `o2study/report.py` | disagreement diagnostics verbatim; native section only with a VERIFIED native validation, marked with the approved digest |
| `o2study/registration.py` | appended constants: inherited RLT roots (O1 acceptance), procedure stages and statuses, suite expectations, control counts, native resource qualification |
| `o2study/kernels.py` (new) | inherited RLT root check (commit and `target/release/rlt` digest for `rlt`, `rv`, `audit`) |
| `controls.py` | amendment 002 only: a stand-in `leanexport` in the four native control setups |
| `tests/test_o2_correction001.py` (new) | 13 tests, including the real O1 records and the three accepted O1 VPS suite logs |
| `correction-001/` (new) | `procedure_controls.py`, `stub.py`, baseline and candidate results |

Documentation: `RLT-OXI-001-O2-CORRECTION-001-CONTROLS.md`, this record. Unchanged: `corpus.json`, `controls-roster.json` (45 IDs and expectations), `o2study/{corpus,capture,identity,runner,study,validate,synthetic,util}.py`, `src/`, `sdk/`, `studio/`, `spec/`, `backends/`, `tests/`, `scripts/` and every earlier evidence file (`git diff 593b31d 1ce59dd -- src sdk studio spec backends formal examples tests scripts` is empty). Replay limits stay 900 s / 4096 MiB / 512 MiB.

## Results

| Check | `1d8b0ce` (baseline) | `1ce59dd` (replacement) |
|---|---|---|
| Correction 001 controls (registration 003, 42) | **7/42** — passing: C1-REF2, C1-REF1, P01-B, P01-C, P01-G, P03-06, P06-D | **42/42** |
| Reviewer reproduction 1 (pinned checker) | PASS twice (false) | FAIL twice (producer exit 1; two summaries) |
| Reviewer reproduction 2 (`observe`, empty supplement) | `OBSERVED 0` | refused (P03-01) |
| O2 controls, registration 002 (45, amended setup) | 45/45 | 45/45 |
| O2 controls with the unamended `controls.py` | — | 41/45: O2-N01/N02/N03/N05 fail on setup (`supplement NOT_READY: no leanexport executable given`), as amendment 002 states |
| O2 tests | 10 | 23 (10 + 13), OK |
| O1 controls / M01–M10 / M11 / F01 | 46/46 / detected / detected / 2 OK | same |
| RV / SDK / Studio suites (no backends or kernels) | 285 / 139 / 54 OK | 285 / 139 / 54 OK at `b5bc9f6`; sorted per-test result lines identical to the registration commit `7fb2dbf` in all three. From `b5bc9f6` to `1ce59dd` only O2 harness files and evidence changed (`git diff b5bc9f6 1ce59dd -- src sdk studio tests spec backends scripts` is empty), outside every suite's discovery root |

The baseline was measured twice: with the harness at `b84e214` and again with the final harness (the stand-in `stub.py` gained the kernel-root and procedure-control records the corrected procedure reads; the baseline never requests them). Both runs give the same 7/42, control by control.

**Defects found in my own corrections before this pin, all fixed and kept on record:**
- `22f3be2` (40/42): P02-E — after a failed preflight the native observation still ran; P05-B — with a symlink in the evidence the run printed `O2_ACCEPTANCE=FAIL` while `result.txt` inside the evidence still read PASS. Fixed in `b5bc9f6`: the native observation also waits for preflight; `finish` refuses symlinked or non-regular evidence; a seal failure overwrites the recorded result.
- `b5bc9f6` (42/42 as root), non-root dry run: (a) `procedure.py finish` read the M01–M10 record as `reference_passed`, the key of `mutants.py`'s printed line; the record keeps it at `reference.passed`, so a genuine pass would have become FAIL on the VPS. My stand-in had copied the printed form. Fixed in `1ce59dd`: the check follows the real record (reference passed, M01–M10 each DETECTED), the stand-in emits the real shape, and a new test feeds `procedure.records` the accepted O1 records. (b) P03-11 raised ERROR as the non-root user because this host's git configuration forces commit signing; the harness now commits with `commit.gpgsign=false`, independent of the operator's git configuration.

**Suite checker on real logs.** The three accepted O1 VPS suite logs (from the preserved O1 archive) pass with the registered counts (a test in `test_o2_correction001`). Real logs can carry test output after unittest's summary (the O1 RV log ends with a `correspondence: REFUSED …` line), so the status line is required directly after the single `Ran` summary, not at the end of the file. The developer suite logs here fail the strict VPS checker by design: their skips are the optional-environment ones of a host without backends or kernels (RV 18, SDK 24, Studio 27, the same lists as in the earlier developer record); on the VPS only `RLT_RV_EXTRA_PYTHONS not set` is admitted, and Studio must run 60 tests.

**Non-root dry run** (uid 1000, fresh clone of `1ce59dd`, pass 2, stand-in backends and kernels, official Lean): see [vps-dryrun-stages.tsv](evidence/rlt-oxi-001-integration/o2/correction-001/candidate-1ce59dd/vps-dryrun-stages.tsv) and its log. S00, S01-INSTALL and S01-INSTALLED-FILES PASS; S01-KERNELS FAIL on the stand-in roots, naming each; S02–S06 BLOCKED, so no comparison and no native observation ran; S07-O2-CONTROLS 45/45, S07-PROCEDURE-CONTROLS 42/42 (non-root, nested), S08 23 tests, S09–S12 PASS; S13 refuses the stand-in Nanoda (no build record); S14–S16 FAIL with their bound producer exits (stand-in backends, missing kernels; Studio ran 54, registered 60); S17 BLOCKED. `procedure.py finish` lists every non-PASS stage and returns FAIL; the seal verifies 33 files with no symlinks; the archive is created and listed; `O2_ACCEPTANCE=FAIL`, exit 1. Pass 1 (`C1-REF1`) ends INCOMPLETE, exit 3, and only pass 2 can print PASS (`C1-REF2`).

## Qualifications for the reviewer

1. **Amendment 002** changes the setup of four registration-002 controls (a stand-in leanexport) so the new leanexport requirement does not fail them on setup; their IDs and required outcomes are unchanged, and the unamended run is kept.
2. **P04 resource qualification**: native checks keep the 900 s wall deadline and process-group kill without an address-space bound; this is recorded in every supplement, in `native.json` and in the summary. Replay limits are unchanged.
3. **Release archive**: optional; when supplied its digest must equal the documented `2e1bbb83…382d`, and the supplement asks the reviewer to compare the extracted `bin/lean` and `bin/leanexport` digests before pass 2.
4. The procedure-level controls drive each tree's own `vps-acceptance.sh` with a stand-in interpreter; they test the procedure's gating, checking and sealing, never any kernel. Their evidence is labelled synthetic.

## For the VPS acceptance

As in the [O2 evidence record](RLT-OXI-001-O2-EVIDENCE.md#for-the-vps-acceptance), with `RLT_O2_CANDIDATE=1ce59ddcb6811c83fde614ace26968620033bde8`, and now also `RLT_O2_LEANEXPORT` (required for the native supplement). Pass 1 ends `O2_ACCEPTANCE=INCOMPLETE` (exit 3) by design; pass 2, after the reviewer approves the supplement digest, is the gate (`O2_ACCEPTANCE=PASS`, exit 0, 22 registered stages PASS, records verified, evidence sealed with nested manifests, archive verified). New stage expectations: S01-KERNELS PASS (the three O1 roots), S06-NATIVE-VALIDATE VERIFIED, S07-PROCEDURE-CONTROLS 42/42, S08 23 tests.
