# RLT-PRUFOLD-001B — B02 candidate 2 FETCH receipt

2026-12-30. Operator terminal transcript, VPS srv838187, workspace /home/dan/rlt-prufold-sp1-b02-c2.BkM7UN. Candidate seal e0e11c6ce45db552cca87d69e9d6a3edd89d6471.

| Check | Reported outcome |
|---|---|
| cargo +stable metadata --locked --format-version 1 | Exit 0 |
| Resolved packages | 811 (workspace metadata, not count of compiled or newly downloaded packages) |
| Metadata SHA-256 | 50bd5ad01a8873aeb3ec57d60f77200ebd28810bf459e65b3898859b6b86f96d |
| Wall time | 6.55 s (command only) |
| Maximum RSS | 267688 KiB (time report, not aggregate scope peak) |
| Reconciled Cargo.lock | OK |
| Original guest fibonacci/program/src/main.rs | OK |
| Wrapper fibonacci/script/src/bin/rlt_fib.rs | OK |
| Locked nested build script | OK |
| Terminal marker | PASS: B02-C2 locked metadata |

Adjudication: FETCH PASS on reported operator evidence. The metadata file and complete logs remain in the operator workspace; not independently transferred or rehashed here. Earlier unreconciled lock and offline-cache failures remain part of the record. Proceed to separately invoked BUILD mode of the sealed runner, which rechecks fetch receipt and exact lock, uses Cargo offline/locked, and retains predeclared resource/time guards. Cargo offline is not a general network sandbox. BUILD and PROOF remain NOT_RUN at this receipt. No evidence yet about successful compilation, proof validity or Prufold implementation.
