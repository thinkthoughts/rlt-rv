# RLT-PRUFOLD-001B: control registration 001

Registered 2026-12-31, before any SP1 build or proof in this study. Dan Hawkley accepted the 13
controls in principle that day and asked for revised expectations. This registration refines gates B03
and B04 of `SP1-GENUINE-PROOF-REGISTRATION.md`, which stays unchanged. It authorizes no proof execution.

## Inputs

| Name | Meaning |
|---|---|
| `ELF`, `SHA` | Guest from a B02 PASS, and its digest from that evidence |
| `E20`, `E21` | Core proofs made by `rlt_fib` for n = 20 and 21 |
| `OTHER`, `OTHER_SHA` | `sp1-gpu/crates/prover_components/programs/fibonacci/riscv64im-succinct-zkvm-elf` at the SP1 pin, `b37b2e0ab54497b1b0e24001a4e7d556479563dcfcc2802f77278141a3c109b4` |
| `WRONG_SHA` | 64 zeros |

Expected public values: `140000006d1a0000d30b0000` for n = 20 and `15000000d30b000051070000` for n = 21.

## Controls

Each runs in its own process, separate from the prover, using `rlt_verify` from the same B02 evidence.

| ID | Arguments | Expected result | Exit |
|---|---|---|---:|
| P01 | `verify ELF SHA 20 E20` | `CRYPTO_ACCEPT`, `REQUEST_MATCH` | 0 |
| P02 | `verify ELF SHA 21 E21` | `CRYPTO_ACCEPT`, `REQUEST_MATCH` | 0 |
| P03 | `verify ELF SHA 20 E21` | `CRYPTO_ACCEPT`, then `layer=request` | 15 |
| P04 | `alter-digest-layer ELF SHA 20 E20` | `layer=public-digest` | 13 |
| P05 | `splice ELF SHA 20 E20 21 E21` | `layer=core-path` | 14 |
| P06 | `splice ELF SHA 21 E21 20 E20` | `layer=core-path` | 14 |
| P07 | `verify OTHER OTHER_SHA 20 E20` | `layer=core-path`; key differs from P01 | 14 |
| P08 | `verify ELF WRONG_SHA 20 E20` | `layer=elf-identity` | 16 |
| P09 | `verify`, E20 cut to half its length | `layer=parse` | 10 |
| P10 | `verify`, E20 without its last byte | `layer=encoding` | 11 |
| P11 | `verify`, E20 plus one zero byte | `layer=encoding` | 11 |
| P12 | `verify`, E20 without its last two bytes | `layer=parse` | 10 |
| P13 | `verify`, empty file | `layer=parse` | 10 |

## Reading the results

1. A control passes only with the exact exit code and layer shown. Any other refusal is FAIL.
2. `CRYPTO_ACCEPT` means accepted by SP1's own verifier at this pin. It is not a second implementation.
3. `layer=core-path` means rejection within SP1's core verifier path. **It does not identify an
   algebraic verification step.** Record SP1's message in full as an observation; it cannot turn a
   PASS into a FAIL or support a stronger claim.
4. `layer=public-digest` means the attached bytes do not hash to the digest claimed in the proof. The
   core verifier path was not called.
5. Exit 99 is an unexpected acceptance: FAIL, and stop the experiment. Exit 101 is a crash and exit 17
   an unclassified verifier error: both INCOMPLETE.
6. P01 must pass before P03 to P13 count; P02 must also pass before P03, P05 and P06 count.
7. Run `identity OTHER OTHER_SHA` before P07. If it crashes, or its key equals P01's, P07 is BLOCKED
   and needs a newly registered program.
8. If `E21` is not produced, P02, P03, P05 and P06 are NOT_RUN. The set then has no tampering control
   that reaches the core path, and B04 cannot pass.

## Changes from the proposed version

| Control | Change | Reason |
|---|---|---|
| P05, P06, P07 | "STARK refusal" became rejection within the core verifier path | SP1 checks statement consistency first; the error type covers both |
| P08 | wrong digest fixed as 64 zeros | was unspecified |
| Rules 3, 6, 8 | added | limits of the evidence, and dependencies between controls |

Still needed before B03: memory limit, `/dev/shm` size and proof time budget.
