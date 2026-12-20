# RLT-OXI-001 O2 — same-export comparison summary (synthetic)

Status **COMPLETE**; validator VERIFIED (exit 0). Evidence manifest SHA-256 `2cd711cd5cfeb3376b69dfb578c84546afa5752b7d5c58f2ea08f25a86a98a27`. Registration `7fb2dbfb4ce95f982d5a5981879d74f1c71f649f`, controls `78994f16ce1ffbb26d8a5c61d90b39fd3791c509`, roster `25d16ba3d59b2e349752c4674465e344d7d5f2e7ed01b3e4a3a0984f1bb4359c`, specification 1.0.0 `dc77329df900cfbcdd7ae556afd5290df44db9af3913b699e7d40da5cc05ec0c`.

## Engines and applicability

| Engine | Basis | Executable SHA-256 | Applicability |
|---|---|---|---|
| oxilean | export_replay | `61e2f1900fb3c2be3307d8d7b2395da8db21d482f8d535f2e822f2a866560d8d` | all 15 exports; one observation per export in both matrices |
| nanoda | export_replay | `f12c29cb536c586cf670eddf09de044b798ee52bced86dc3a09da32fcd4e3225` | all 15 exports; primary matrix |
| nanoda-patched-candidate | export_replay | `df507bc9381f0a7884be8b0e661746690df82fb9038cb1085ebfb7d1c19b807d` | all 15 exports; sensitivity matrix only |

Serial; 2 s wall and 4096 MiB address space per execution; Nanoda stack 512 MiB, one thread, nat/string extensions, permissive axioms; OxiLean with no extra flags. Mapping: accepted adapter (O1 admission) under specification v1.0.0.

## Per-engine local and closure outcomes (263 records each)

| Engine | Local | Closure |
|---|---|---|
| nanoda | ERROR/execution_failure 8, PASS 251, TIMEOUT 4 | ERROR/execution_failure 10, PASS 249, TIMEOUT 4 |
| nanoda-patched-candidate | ERROR/execution_failure 1, FAIL 3, PASS 259 | ERROR/execution_failure 2, FAIL 3, PASS 258 |
| oxilean | ERROR/export_incompatibility 15, FAIL 4, PASS 244 | ERROR/export_incompatibility 15, FAIL 6, PASS 242 |

## Primary matrix: oxilean × nanoda

Row classes: agree_pass 231, execution_error 10, export_failure 15, kernel_disagreement 3, resource_limitation 4.

Kernel disagreements (3):
- `sdk/src/rlt_sdk/demos/data/lean/simple_add.challenge-wrong.ndjson` `Nat.add`: local nanoda PASS (native 'verified': ''); oxilean FAIL (native 'rejected': 'synthetic rejection'); closure nanoda PASS, oxilean FAIL
- `sdk/src/rlt_sdk/demos/data/lean/simple_add.challenge-wrong.ndjson` `instAddNat`: local nanoda PASS (native 'verified': ''); oxilean PASS (native 'verified': ''); closure nanoda PASS, oxilean FAIL
- `sdk/src/rlt_sdk/demos/data/lean/simple_add.challenge-wrong.ndjson` `simple_add`: local nanoda PASS (native 'verified': ''); oxilean PASS (native 'verified': ''); closure nanoda PASS, oxilean FAIL

## Sensitivity matrix: oxilean × nanoda-patched-candidate

Row classes: agree_fail 3, agree_pass 240, execution_error 2, export_failure 15, kernel_disagreement 3.

Kernel disagreements (3):
- `sdk/src/rlt_sdk/demos/data/lean/simple_add.challenge-wrong.ndjson` `Nat.add`: local nanoda-patched-candidate PASS (native 'verified': ''); oxilean FAIL (native 'rejected': 'synthetic rejection'); closure nanoda-patched-candidate PASS, oxilean FAIL
- `sdk/src/rlt_sdk/demos/data/lean/simple_add.challenge-wrong.ndjson` `instAddNat`: local nanoda-patched-candidate PASS (native 'verified': ''); oxilean PASS (native 'verified': ''); closure nanoda-patched-candidate PASS, oxilean FAIL
- `sdk/src/rlt_sdk/demos/data/lean/simple_add.challenge-wrong.ndjson` `simple_add`: local nanoda-patched-candidate PASS (native 'verified': ''); oxilean PASS (native 'verified': ''); closure nanoda-patched-candidate PASS, oxilean FAIL

## Pinned → patched Nanoda (paired, not pooled)

Counts: local ERROR/execution_failure -> FAIL; closure ERROR/execution_failure -> FAIL 3, local ERROR/execution_failure -> PASS; closure ERROR/execution_failure -> PASS 5, local PASS -> ERROR/execution_failure; closure PASS -> ERROR/execution_failure 1, local PASS -> PASS; closure ERROR/execution_failure -> PASS 2, local PASS -> PASS; closure PASS -> ERROR/execution_failure 1, local TIMEOUT -> PASS; closure TIMEOUT -> PASS 4, unchanged 247.
- `sdk/src/rlt_sdk/demos/data/lean/simple_add.solution.ndjson` `instAddNat`: local PASS → ERROR/execution_failure, closure PASS → ERROR/execution_failure, class agree_pass → execution_error
- `sdk/src/rlt_sdk/demos/data/lean/simple_add.solution.ndjson` `simple_add`: local PASS → PASS, closure PASS → ERROR/execution_failure, class agree_pass → execution_error
- `sdk/src/rlt_sdk/demos/data/lean/upstream.KGuardCollision.ndjson` `KGuardCollision.A`: local TIMEOUT → PASS, closure TIMEOUT → PASS, class resource_limitation → agree_pass
- `sdk/src/rlt_sdk/demos/data/lean/upstream.KGuardCollision.ndjson` `Eq`: local TIMEOUT → PASS, closure TIMEOUT → PASS, class resource_limitation → agree_pass
- `sdk/src/rlt_sdk/demos/data/lean/upstream.KGuardCollision.ndjson` `Nat`: local TIMEOUT → PASS, closure TIMEOUT → PASS, class resource_limitation → agree_pass
- `sdk/src/rlt_sdk/demos/data/lean/upstream.KGuardCollision.ndjson` `KGuardCollision.bad`: local TIMEOUT → PASS, closure TIMEOUT → PASS, class resource_limitation → agree_pass
- `sdk/src/rlt_sdk/demos/data/lean/upstream.ProjRecIndexed.ndjson` `ProjRecIndexed.Tagged.val`: local ERROR/execution_failure → PASS, closure ERROR/execution_failure → PASS, class execution_error → agree_pass
- `sdk/src/rlt_sdk/demos/data/lean/upstream.ProjRecIndexed.ndjson` `ProjRecIndexed.Tagged.tag`: local ERROR/execution_failure → PASS, closure ERROR/execution_failure → PASS, class execution_error → agree_pass
- `sdk/src/rlt_sdk/demos/data/lean/upstream.ProjRecIndexed.ndjson` `ProjRecIndexed.proj_mk`: local PASS → PASS, closure ERROR/execution_failure → PASS, class execution_error → agree_pass
- `src/rlt_rv/data/nanoda/IndexedProj-N1-two-constructors.ndjson` `Idx.get`: local ERROR/execution_failure → FAIL, closure ERROR/execution_failure → FAIL, class execution_error → agree_fail
- `src/rlt_rv/data/nanoda/IndexedProj-N2-field-out-of-range.ndjson` `Idx.get`: local ERROR/execution_failure → FAIL, closure ERROR/execution_failure → FAIL, class execution_error → agree_fail
- `src/rlt_rv/data/nanoda/IndexedProj-N3-not-an-inductive.ndjson` `Idx.get`: local ERROR/execution_failure → FAIL, closure ERROR/execution_failure → FAIL, class execution_error → agree_fail
- `src/rlt_rv/data/nanoda/IndexedProj.ndjson` `Idx.get`: local ERROR/execution_failure → PASS, closure ERROR/execution_failure → PASS, class execution_error → agree_pass
- `src/rlt_rv/data/nanoda/IndexedProjParam.ndjson` `Tagged.val`: local ERROR/execution_failure → PASS, closure ERROR/execution_failure → PASS, class execution_error → agree_pass
- `src/rlt_rv/data/nanoda/IndexedProjParam.ndjson` `Tagged.tag`: local ERROR/execution_failure → PASS, closure ERROR/execution_failure → PASS, class execution_error → agree_pass
- `src/rlt_rv/data/nanoda/IndexedProjParam.ndjson` `Tagged.proj_mk`: local PASS → PASS, closure ERROR/execution_failure → PASS, class execution_error → agree_pass

## Registered Nanoda cases

| Case | OxiLean | Pinned | Patched |
|---|---|---|---|
| ProjRecIndexed.ndjson | AS_REGISTERED | AS_REGISTERED | AS_REGISTERED |
| IndexedProj.ndjson | AS_REGISTERED | AS_REGISTERED | AS_REGISTERED |
| IndexedProjParam.ndjson | AS_REGISTERED | AS_REGISTERED | AS_REGISTERED |
| IndexedProj-control.ndjson | AS_REGISTERED | AS_REGISTERED | AS_REGISTERED |
| IndexedProj-N1-two-constructors.ndjson | AS_REGISTERED | AS_REGISTERED | AS_REGISTERED |
| IndexedProj-N2-field-out-of-range.ndjson | AS_REGISTERED | AS_REGISTERED | AS_REGISTERED |
| IndexedProj-N3-not-an-inductive.ndjson | AS_REGISTERED | AS_REGISTERED | AS_REGISTERED |

## Notes for review (24 exploratory rows outside agree_pass)

- `sdk/src/rlt_sdk/demos/data/lean/simple_add.challenge-wrong.ndjson` `Nat.add`: primary kernel_disagreement, sensitivity kernel_disagreement
- `sdk/src/rlt_sdk/demos/data/lean/simple_add.challenge-wrong.ndjson` `instAddNat`: primary kernel_disagreement, sensitivity kernel_disagreement
- `sdk/src/rlt_sdk/demos/data/lean/simple_add.challenge-wrong.ndjson` `simple_add`: primary kernel_disagreement, sensitivity kernel_disagreement
- `sdk/src/rlt_sdk/demos/data/lean/simple_add.solution.ndjson` `instAddNat`: primary agree_pass, sensitivity execution_error
- `sdk/src/rlt_sdk/demos/data/lean/simple_add.solution.ndjson` `simple_add`: primary agree_pass, sensitivity execution_error
- `sdk/src/rlt_sdk/demos/data/lean/upstream.KGuardCollision.ndjson` `KGuardCollision.A`: primary resource_limitation, sensitivity agree_pass
- `sdk/src/rlt_sdk/demos/data/lean/upstream.KGuardCollision.ndjson` `Eq`: primary resource_limitation, sensitivity agree_pass
- `sdk/src/rlt_sdk/demos/data/lean/upstream.KGuardCollision.ndjson` `Nat`: primary resource_limitation, sensitivity agree_pass
- `sdk/src/rlt_sdk/demos/data/lean/upstream.KGuardCollision.ndjson` `KGuardCollision.bad`: primary resource_limitation, sensitivity agree_pass
- `sdk/src/rlt_sdk/demos/data/lean/upstream.RecRuleJunk.ndjson` `B`: primary export_failure, sensitivity export_failure
- `sdk/src/rlt_sdk/demos/data/lean/upstream.RecRuleJunk.ndjson` `P`: primary export_failure, sensitivity export_failure
- `sdk/src/rlt_sdk/demos/data/lean/upstream.RecRuleJunk.ndjson` `T`: primary export_failure, sensitivity export_failure
- `sdk/src/rlt_sdk/demos/data/lean/upstream.RecRuleJunk.ndjson` `Eq`: primary export_failure, sensitivity export_failure
- `sdk/src/rlt_sdk/demos/data/lean/upstream.RecRuleJunk.ndjson` `False`: primary export_failure, sensitivity export_failure
- `sdk/src/rlt_sdk/demos/data/lean/upstream.RecRuleJunk.ndjson` `True`: primary export_failure, sensitivity export_failure
- `sdk/src/rlt_sdk/demos/data/lean/upstream.RecRuleJunk.ndjson` `get`: primary export_failure, sensitivity export_failure
- `sdk/src/rlt_sdk/demos/data/lean/upstream.RecRuleJunk.ndjson` `val`: primary export_failure, sensitivity export_failure
- `sdk/src/rlt_sdk/demos/data/lean/upstream.RecRuleJunk.ndjson` `fst`: primary export_failure, sensitivity export_failure
- `sdk/src/rlt_sdk/demos/data/lean/upstream.RecRuleJunk.ndjson` `get_eq`: primary export_failure, sensitivity export_failure
- `sdk/src/rlt_sdk/demos/data/lean/upstream.RecRuleJunk.ndjson` `val_eq`: primary export_failure, sensitivity export_failure
- `sdk/src/rlt_sdk/demos/data/lean/upstream.RecRuleJunk.ndjson` `honest_val_is_t`: primary export_failure, sensitivity export_failure
- `sdk/src/rlt_sdk/demos/data/lean/upstream.RecRuleJunk.ndjson` `bad_val_is_f`: primary export_failure, sensitivity export_failure
- `sdk/src/rlt_sdk/demos/data/lean/upstream.RecRuleJunk.ndjson` `bad_f_eq_t`: primary export_failure, sensitivity export_failure
- `sdk/src/rlt_sdk/demos/data/lean/upstream.RecRuleJunk.ndjson` `boom`: primary export_failure, sensitivity export_failure

## Qualifications

Both matrices replay the same export bytes: agreement says nothing about export fidelity or the intended statement. Kernel proof rejection is a rejection of the proof as supplied, never a refutation of the theorem. Permitting axioms for kernel checking establishes no axiom policy; the byte-identical simple_add admitted/challenge exports count once. The patched Nanoda is an RLT-NANODA-001 research candidate, a sensitivity comparison only, never a third independent kernel. ERROR, TIMEOUT, UNSUPPORTED and NOT_RUN cells are neither PASS nor FAIL. Bounded corpus of 15 exports / 263 records; no Mathlib-scale or sampling claim.
