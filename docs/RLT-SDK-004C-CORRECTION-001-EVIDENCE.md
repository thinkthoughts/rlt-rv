# RLT-SDK-004C — Correction 001: developer evidence

Registration: [docs/RLT-SDK-004C-CORRECTION-001.md](RLT-SDK-004C-CORRECTION-001.md) (`b08ce9f`), committed before any code change. The operator accepted supplement decisions D1–D10.

**Pinned corrected candidate: `59a69fb58921a924491b4fefa4c448f4a4f4c8ed`** (tree `4d5fc6bd1f74619908379237ed48744566dda67e`). It supersedes `ad6d366` for independent acceptance. `ad6d366` and its evidence (`5e64ef7`) stay in history unchanged, and their inventory still verifies in the new tree (stage C0-INVENTORIES).

These are developer runs on one host; independent reproduction belongs to the VPS acceptance. Nothing is merged, published, installed outside throwaway environments or deployed. SDK-004D, Studio design and deployment are untouched.

## Commits after `5e64ef7`

| Commit | Content |
|---|---|
| `b08ce9f` | registration; roster with N01–N07 and M09 appended (`df6bd046…0639`); harness support for per-side integrity, canonical reporting and reason checks |
| `bf7f79d` | reproduction on the unchanged `ad6d366` code |
| `671e8ae` | correction (`semantic.py`), unit test, mutant M09, corrected checker, mutation runner and procedure controls, procedure wiring |
| `59a69fb` | checker: correction constants defined before the ancestry list uses them (see *Preserved failure*) — **the candidate** |

## Reproduction (`correction-001/reproduction-ad6d366/`)

The registered controls ran against the unchanged `ad6d366` code: 103 PASS, 3 FAIL (N01, N02, N03), 6 legacy observations recorded. Each failure: verdict NOT_COMPARABLE where INVALID is registered, canonical identity null, and no root TYPE_INVALID finding. N04–N07 passed, as did the earlier integrity fixtures F12, F13, F24 and X18: genuine integrity failures were already classified correctly. `direct.txt` shows the four cases called directly, including the reason that names no side.

## Correction (`ad6d366` → `59a69fb`, code)

`sdk/src/rlt_sdk/workspace/semantic.py`, 5 lines in, 3 out: `compare()` admits a side according to its recorded integrity rather than its document's value. V1 applies exactly when a side's integrity is FAILED and its reason names that side. Canonical identity is reported whenever both sides are admitted. An intact `null` (or any non-object) root reaches validation and is TYPE_INVALID at the root pointer, so the verdict is INVALID (V2). No other source file, schema, policy, format, version label or earlier expectation changed (stage C6-CHANGED-FILES enforces both the SDK-004C boundary and this correction's boundary since `ad6d366`). Test added: `test_null_roots_are_policy_invalid_not_integrity_failures` (SDK suite 139).

| Case | `ad6d366` | `59a69fb` |
|---|---|---|
| `null` / `{"a":1}` | NOT_COMPARABLE V1, canonical null | INVALID V2, integrity MATCH/MATCH, canonical false |
| `null` / `null` | NOT_COMPARABLE V1, canonical null | INVALID V2, raw and canonical true |
| `null` / ` null\n` | NOT_COMPARABLE V1, canonical null | INVALID V2, raw false, canonical true |
| `null` with mismatched recorded digest / `null` | NOT_COMPARABLE V1, reason names left | unchanged |

## Consolidated developer run — `correction-001/runs/run-4-59a69fb/` (binding)

Kernels, both optional backends and the test browser present: **28/28 stages PASS; final PASS, exit 0; seal VERIFIED** over 158 files (manifest `4bbd1112119747e8bb7bcdde8f2c4830990adb1065c376c224d4f3111362c7cc`). The committed copy re-verifies.

- C1-C4-CANDIDATE-CONTROLS: 106/106 PASS (N01–N07 included); 6 legacy observations equal to the baseline's. C0-BASELINE-CONTROLS: 106/106 UNSUPPORTED on `d620b0b`.
- C5-MUTANTS: M01–M09 all DETECTED (M09 restores the defect and makes N01–N03 fail).
- C4-B1-B5 68/68; original probes 33 with classes equal to the reference; versioned probes HANDLED; legacy workspaces recompute identically; RV004 replay PASS.
- Suites: RLT-RV 278, SDK 139, Studio 54 (60 with backends), browser 11.
- C0-INVENTORIES: 004A, addendum, 004B, 004B correction 001 and the SDK-004C (`ad6d366`) inventory (`3a004850…6973`, 438 files) verify.
- Wheels: rlt_rv `1c2cb22a…4598`, rlt_sdk `fef84b7a…2beb`, rlt_studio `c3cb650f…c5c5`. The labels are unchanged from `ad6d366` (`0.4.0+sdk004c`, `0.1.0.dev5`, `0.1.0.dev3`); the digests tell the builds apart. The rlt_rv wheel digest changes even though its sources are identical: the reproducible build stamps the candidate commit's time (SOURCE_DATE_EPOCH).
- Toolchain and backend identities as in the SDK-004C evidence: Python 3.13.18, rustc 1.97.0, kernels `06763c7`/`58f1d40`/`5b89f97` as host builds, oxilean-verify `f6b54318…`, Nanoda `49091e5c…`/`76eee3f4…`, Chrome for Testing 153.0.8010.12.

Procedure negative controls (`correction-001/runs/procedure-controls-3-59a69fb/`, using `correction-001/procedure-controls.sh`): **46/46**.

### Preserved failure

`correction-001/runs/run-3-671e8ae-failed/`: the first consolidated run on `671e8ae`. The corrected checker referenced its correction constants before defining them and stopped at import with a NameError, so every check exited with an error. The procedure failed closed: every stage FAIL, no summary or seal written, exit 1. Only the checker's definition order changed (`59a69fb`); the code under test, the roster and the procedure were left alone. The failed run's stage table, records and logs are kept as recorded.

## Independent VPS acceptance

```
git checkout 59a69fb58921a924491b4fefa4c448f4a4f4c8ed
sh scripts/sdk004c-acceptance.sh OUT
```

Options as before (`RLT_004C_KERNELS`, `RLT_004C_EXPECT_SHA256_*`, the named-present backend variables with a PATH free of ambient backend names, `RLT_004C_BROWSER_ENV`). Acceptance asks for exit 0 with `OUT/final.json` reporting `overall: PASS` and `seal: VERIFIED`. The procedure controls are `docs/evidence/rlt-sdk-004c/correction-001/procedure-controls.sh`. Work stops here.

Inventory: `docs/evidence/rlt-sdk-004c/correction-001/SHA256SUMS` covers both correction documents and every file under `correction-001/` except itself.
