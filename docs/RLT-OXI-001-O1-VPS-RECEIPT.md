# RLT-OXI-001 O1 / O1-F01 — Independent VPS acceptance receipt

2026-12-20. Operator: Dan Hawkley. Host: srv838187, non-root. Source: operator-supplied terminal transcript. The VPS script reported `O1_ACCEPTANCE=PASS`. This is a receipt of the operator run, not an independent inspection of the archive; closeout remains pending archive intake and inspection of the single RV skip and suite records. No O2 code changes are authorized by this receipt.

## Identities

- Accepted baseline: `59a69fb58921a924491b4fefa4c448f4a4f4c8ed`
- Replacement candidate: `593b31d80ad12a246043ac2abe80a32040ee0778`
- Candidate tree: `f1caba4cb1d55a52ba8be5ecd2e59f9649043902`
- Developer evidence checkout: `6e913ac37b863227c0717ec0bbfba6ab25a05181`
- Candidate and freshly installed engines.py SHA-256: `8dbbacecc0c2ad506f2babf995b016858bcdf8e61903d35a1a2d2a6b8a0ac30f`
- Both developer evidence inventories verified on VPS.

| RLT root | Commit | Executable SHA-256 |
|---|---|---|
| SDK | 06763c72114953a9b1f2251b8e7d993aae9674a6 | cb55753f55e2eb73040e8b741b568f0334344d55300d331721d00be7b5c61a87 |
| RV | 58f1d40b3e07fb0e2681e5208da319a1f388a7ce | 1513390b2c03e9f06f1e70d9480da2a256e7cb6e2e5e362824445e6129c0ebc8 |
| Audit | 5b89f97a32f0628e5a810e3e47eb049352535107 | cb55753f55e2eb73040e8b741b568f0334344d55300d331721d00be7b5c61a87 |

| Backend artifact | SHA-256 |
|---|---|
| OxiLean executable | 47b474c3382e9366913acceb156f98a445f1d21a8a84948ebb689001b4757575 |
| OxiLean provenance | 2fad284e4e2e36cdd783f9eefc81559b47ae578ddb7a301cdefc871e1e4e74d6 |
| Nanoda pinned | ddd38910c8291cd495b416665e4abfb320fe56761473ebe3c8309250be1ecd1c |
| Nanoda patched | 73161a30ff6177f45d79160519a14c1e8e1b929f3c4c3c3aae760814d2b3823c |

All of the above identities match the previous SDK-004C acceptance identities.

## Observed stage exits

| Stage | Expected | Observed |
|---|---:|---:|
| baseline-controls | 1 | 1 |
| candidate-controls | 0 | 0 |
| mutants-M01-M10 | 0 | 0 |
| F01-duplicates | 0 | 0 |
| mutant-M11 | 0 | 0 |
| installation | 0 | 0 |
| pip-check | 0 | 0 |
| backend-discovery | 0 | 0 |
| rltrv | 0 | 0 |
| sdk | 0 | 0 |
| studio | 0 | 0 |
| rltrv-check | 0 | 0 |
| sdk-check | 0 | 0 |
| studio-check | 0 | 0 |

Baseline 17/46, registered failure summary reproduced exactly; candidate 46/46. The mutation scripts and F01 tests returned 0. RV suite: 285 run in 1164.746 s, OK (1 skip); SDK checker required 139 with no skips; Studio 60 run in 64.737 s, OK, no skips. The suite checkers forbid the registered missing-kernel/backend skip reasons; the actual RV skip reason is to be examined on archive intake. Total 484 tests run, 483 non-skipped. The transcript includes negative-control diagnostic output; the checker exits are the gate, not grep for incidental text.

## Archive receipt

- VPS work directory: `/home/dan/rlt-oxi-001-o1-acceptance.SdyP3O`
- Archive: `rlt-oxi-001-o1-vps-20261220.tar.gz`
- Reported archive SHA-256: `e3324ce2c3225e3c5576deea775ed32f70845647818ca6d8e24c2a7525c6ad9e`
- Reported size: 20K.
- The operator script verified its generated SHA256SUMS before packaging.

**VPS result: PASS. Archive intake: pending.** Preserve the original archive, verify the outer digest and internal inventory, examine the stage records and exact skip reason, and then publish the closeout. This document makes no change to the accepted candidate or developer evidence, specification, native kernels, or main.
