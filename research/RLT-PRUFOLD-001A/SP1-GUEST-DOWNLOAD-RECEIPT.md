# RLT-PRUFOLD-001B — guest compiler download receipt

2026-12-30. Acquisition registration d6f8e207035d1e46928f39f4f7df6d4171afecad. Operator Dan Hawkley supplied VPS terminal transcript. No authenticated remote monitoring or independent archive examination by RLT-FRO tools.

| Item | Reported |
|---|---|
| Workspace | /home/dan/rlt-sp1-toolchain.04ROBw |
| Archive | succinct-toolchain.tar.gz |
| Expected exact bytes | 400826032 (size guard passed) |
| SHA-256 | 3177f1ad2f5d8fe2e6191a89f5d2a7e34086454a044e4bc0a522214381057dd6 (sha256sum -c reported OK) |
| Listing | /home/dan/rlt-sp1-toolchain.04ROBw/archive-list.txt |
| Listing lines | 195 |
| Observed prefix | ./lib/rustlib/riscv64im-succinct-zkvm-elf/lib/ |
| Outcome | PASS — operator-reported exact size and digest, archive listing generated |

Root layout appears consistent with the direct-link approach, but only the first 30 lines of the listing were supplied, and full path/link containment has not yet been checked. Before extraction, use a fail-closed archive data filter and full member audit, no special files, absolute or escaping paths, preserve isolation. Recheck size and SHA-256 before extraction. Require fresh extraction directory and absence of existing succinct alias; no sudo or mutable updater, no default toolchain change. Operator may authorize installation by executing the explicitly labeled install step. Record actual compiler fingerprint, active host before and after, and target support; do not treat checksum or compiler launch as compiler correctness.

B01 binary retrieval PASS (operator-reported); installation and target identity check pending operator choice. B02 onward NOT_RUN.
