# Review of the registered proof controls (B03 to B05)

The registration asks for the right things: local CPU core proofs, no mock evidence, a separate
reader process, cross-request checks and explicit refusal layers. The implementation in
`sp1_local_fib.rs` falls short of it in several places. All points below are from reading source.

## Gaps

| ID | Severity | Gap |
|---|---|---|
| V1 | Critical | **The tampering control stops before SP1's core verifier.** The SDK hashes the public values and compares them with the digest claimed in the proof. A mismatch returns `InvalidPublicValues` before `node.verify` runs. The wrapper prints this as `layer=cryptographic`. A core verifier that accepted everything would still pass this control. |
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
proof binds the digest and the hash binds the bytes.

## What a core-path rejection establishes

SP1 reports every failure of `node.verify` on a core proof as `SP1VerificationError::Core`. That path
first runs plain comparisons on the shard statements: shard flags, timestamps, start address, halt
address, exit code, nonce, memory boundaries and digests. Only then does it verify shard proofs, which
has its own shape checks before the algebraic ones. So:

- Exit 14 establishes **rejection within SP1's core verifier path**, and nothing narrower.
- SP1's message gives more detail. `invalid public values: …` is a statement check.
  `invalid shard proof: …` means shard verification was reached, and names the reported failure.
- That message is recorded as an observation. It is never a pass criterion, because it depends on the
  order of SP1's checks.

`splice` takes valid proofs for n = 20 and 21, keeps the body of the first, and gives its final shard
the public claims of the second. The hash comparison then passes, so a rejection has to come from the
core path. This closes V1. It does not show which core check would catch a more careful forgery.

The wrong-program control (P07) is a good example. It may stop at a simple start-address comparison.
That still shows that the key matters, which is what the control is for.

## Registered controls

The 13 controls and their expected results are in
[CONTROL-REGISTRATION-001.md](CONTROL-REGISTRATION-001.md).

## Still open

- **V6:** add an execute-only check of n = 0, 1, 2, 3, 20, 21 and 1000 against the accepted arithmetic
  values. It needs no proofs, but it needs a mode that neither binary has.
- **V7:** report results as "accepted by SP1's own verifier at this pin". A second implementation is
  future work.
- **Source to ELF:** the guest ELF is tied to its source only by the recorded build. A matching ELF
  from an independent machine would strengthen this.
- **Resource values:** proof-stage memory limit, `/dev/shm` size and time budget are unregistered.
