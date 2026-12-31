# Review of the registered proof controls (B03 to B05)

The registration asks for the right things: local CPU core proofs, no mock evidence, a separate
reader process, cross-request checks and explicit refusal layers. The implementation in
`sp1_local_fib.rs` falls short of it in several places. All points below are from reading source.

## Gaps

| ID | Severity | Gap |
|---|---|---|
| V1 | Critical | **The tampering control never reaches the STARK verifier.** The SDK hashes the public values and compares them with the digest claimed in the proof. A mismatch returns `InvalidPublicValues` before `node.verify` runs. The wrapper prints this as `layer=cryptographic`. A STARK verifier that accepted everything would still pass this control. |
| V2 | High | **No wrong-program control.** Nothing checks that a proof fails under another program's verification key. |
| V3 | High | **The reader trusts its own ELF.** The same binary makes and checks proofs, with the ELF embedded. B04 asks for a key derived from the pinned ELF. |
| V4 | High | **Some truncated and padded proof files are accepted.** The SDK's loader ignores trailing bytes. If its main format fails, it tries an older one without the final TEE field. A core proof ends with one zero byte for that empty field, so a file missing exactly its last byte loads and would verify. B04 requires truncated and malformed data to be refused. Read from source and checked with a small model of the encoding, not with a real proof. |
| V5 | Medium | **Refusal codes collide.** Exit 4 means both "wrong identity" and "cryptographic refusal", so a control can pass for the wrong reason. |
| V6 | Medium | **Compiled behaviour is tested at two inputs.** n = 20 and 21 miss the zero-iteration case. |
| V7 | Medium | **No independent verifier.** Prover and both readers use the same SP1 verifier code. A rerun elsewhere is not a second implementation. |
| V8 | Medium | **Prover settings are read from the environment.** `SHARD_SIZE`, `MEMORY_LIMIT`, `TRACE_CHUNK_SLOTS` and `SP1_WORKER_*` should be cleared or registered. `WITHOUT_VK_VERIFICATION` has no effect here, because the feature it needs is off. |
| V9 | Low | **Versions need two fields.** The crates are 6.10.0; the circuit version is v6.1.0. |
| V10 | Low | **Proof files may differ between runs.** Compare statements and verdicts, not proof digests, unless repeatability is shown. |

V1 and V4 are about what the tests demonstrate, not weaknesses in SP1. The statement proved is unchanged in V4. Checking the hash first is correct: the
STARK binds the digest and the hash binds the bytes.

## How `splice` closes V1

Take valid proofs for n = 20 and n = 21. Keep the body of the first. Replace its final shard's public
values, and the attached public bytes, with those of the second. The hash comparison now passes
because the claims agree with each other, so only the STARK verifier can refuse.

## Proposed amendment, to register before B03

`E20` and `E21` are proofs for n = 20 and 21. `ELF` is the registered guest and `SHA` its digest from
the B02 evidence.

| ID | Command to `rlt_verify` | Expected | Exit |
|---|---|---|---:|
| P01 | `verify ELF SHA 20 E20` | accept, request match | 0 |
| P02 | `verify ELF SHA 21 E21` | accept, request match | 0 |
| P03 | `verify ELF SHA 20 E21` | `CRYPTO_ACCEPT`, then request refusal | 15 |
| P04 | `alter-digest-layer ELF SHA 20 E20` | public-digest refusal | 13 |
| P05 | `splice ELF SHA 20 E20 21 E21` | STARK refusal | 14 |
| P06 | `splice ELF SHA 21 E21 20 E20` | STARK refusal | 14 |
| P07 | `verify OTHER OTHER_SHA 20 E20` | STARK refusal, different key printed | 14 |
| P08 | `verify ELF WRONG_SHA 20 E20` | ELF identity refusal | 16 |
| P09 | E20 cut to half length | parse refusal | 10 |
| P10 | E20 with its last byte removed | encoding refusal (loads through the older format) | 11 |
| P11 | E20 with one zero byte appended | encoding refusal | 11 |
| P12 | E20 with its last two bytes removed | parse refusal | 10 |
| P13 | empty file | parse refusal | 10 |

Rules: a different nonzero code is FAIL, not PASS. Exit 99 is an unexpected acceptance and stops the
experiment. Exit 101 is a crash and counts as INCOMPLETE. Record the printed verification key each
time. P01, P02, P07 and P08 need separate processes from the prover.

`OTHER` is the 64-bit Fibonacci ELF already committed in SP1 at
`sp1-gpu/crates/prover_components/programs/fibonacci/riscv64im-succinct-zkvm-elf`, SHA-256
`b37b2e0ab54497b1b0e24001a4e7d556479563dcfcc2802f77278141a3c109b4`. Run `identity` on it first: if
setup fails or its key equals the registered one, P07 is BLOCKED and needs another program.

## Still open after this amendment

- **V6:** add an execute-only check of n = 0, 1, 2, 3, 20, 21 and 1000 against the accepted arithmetic
  values. It needs no proofs, but it needs a mode that neither binary has.
- **V7:** report results as "accepted by SP1's own verifier at this pin". A second implementation is
  future work.
- **Source to ELF:** the guest ELF is tied to its source only by the recorded build. A matching ELF
  from an independent machine would strengthen this.
- **Resource values:** proof-stage memory limit, `/dev/shm` size and time budget are unregistered.
