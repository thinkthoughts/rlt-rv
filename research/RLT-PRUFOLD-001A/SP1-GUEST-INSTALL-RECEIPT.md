# RLT-PRUFOLD-001B — guest compiler installation receipt

2026-12-30. Operator-provided VPS transcript from Dan Hawkley, not authenticated remote monitoring. Ref d6f8e207035d1e46928f39f4f7df6d4171afecad and 0bcde637c63e66945ba8cd6ba221732080d6d67b. User executed the isolated installation step, indicating authorization.

| Field | Operator-reported observation |
|---|---|
| Archive hash | Registered SHA-256 verified OK |
| Extracted entries | 195 inspected |
| Isolated sysroot directory | /home/dan/rlt-sp1-toolchain.04ROBw/compiler |
| Rustup alias | succinct |
| rustc | 1.100.1-dev |
| Commit hash/date | unknown (reported by compiler) |
| Host | x86_64-unknown-linux-gnu |
| LLVM | 23.1.5 |
| Compiler executable SHA-256 | 80f78d3ecb030d476a823d0db39d07b8cce8ff3148ea87b4f101c4d4febcaa2c |
| Required target | riscv64im-succinct-zkvm-elf present |

Transcript prints host default unchanged, but supplied command text does not show the actual before/after comparison at the end. Treat default unchanged as operator-reported, not an independently witnessed check; recheck explicit host version/default before any build. No original compiler commit identity inferred from unknown fields. Release archive integrity and compiler identity/target support are not compiler correctness. B01 guest acquisition/link/identity checks operator-reported PASS; B02 building and proof gates NOT_RUN.
