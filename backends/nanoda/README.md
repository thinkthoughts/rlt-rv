# Optional Nanoda comparison engine: two identified builds

A research comparison engine for `rlt-sdk lean compare` and the RLT-NANODA-001 regression fixture. RLT, RLT-RV and the SDK work without it, and the SDK installer never builds it.

| Variant | Source | Tree |
|---|---|---|
| `pinned` | ammkrn/nanoda_lib `7aa17cf6d5aca6a298db935f5a317076db2d1e25` | `cf94c44954e71bc4085c49337491d23f49513b08` |
| `patched-candidate` | the same commit with `patch/0001-…patch` (SHA-256 `33ab0aa5…9249f21`) | `7fa75d0c7ee002e5c472e831088308d71f6d14aa` |

```sh
sh backends/nanoda/build.sh pinned ~/nanoda-pinned
sh backends/nanoda/build.sh patched-candidate ~/nanoda-patched
rlt-sdk lean nanoda-regression --variant pinned            --nanoda ~/nanoda-pinned/rlt-oxi-nanoda-perdecl
rlt-sdk lean nanoda-regression --variant patched-candidate --nanoda ~/nanoda-patched/rlt-oxi-nanoda-perdecl
```

The variant is required in both commands. The build checks the source tree against the table, uses the locked crates with Rust 1.97.0, and writes `nanoda-provenance.json` beside the executable. Keep the two files together: without the record the build is unidentified.

- `harness/` is the per-declaration harness of RLT-OXI-001, unchanged.
- `patch/` is the candidate correction of RLT-NANODA-001. It is a research candidate that upstream has not reviewed.
- `SHA256SUMS` covers both. Studies and independent acceptance: thinkthoughts/oxilean `52f275cbf2c05634c4ad37b04c281a1ceff53681`, `rlt-nanoda-001/`.

nanoda_lib, the harness and the patch are under the Apache License 2.0.
