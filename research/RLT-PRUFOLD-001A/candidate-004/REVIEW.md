# Methodology assessment and Candidate 3 review

Labels: **reproduced** means I ran it; **read** means established from pinned source; **recorded**
means taken from the project's records and not checked by me.

## Assessment

The method is sound enough to continue. Registration precedes execution, failures are kept, claim
boundaries are explicit, and arithmetic is never promoted to proof evidence. Two weaknesses matter
before any PASS from this line of work is shown to others: Candidate 3 cannot be run by anyone else,
and its records are transcripts with the raw logs left on one machine.

| Check | Result |
|---|---|
| Arithmetic fixture, two runs, third machine | **Reproduced**, byte-identical, `2e0d6b1c…` |
| Values for n = 20, 21, 1000, 700000 by a third method (matrix power) | **Reproduced** |
| Original examples lock refused under `--locked` | **Reproduced** |
| One-line reconciliation gives `78d8363d…` | **Reproduced** |
| 811 examples packages, 876 root packages, locks unchanged | **Reproduced** |
| Candidate 3 source patch gives blob `e482799d…` | **Reproduced** |
| Evidence files unchanged after first commit | **Reproduced**: one edit in the branch, `00e9d7c`, before any build |
| `protoc` is the cause of the Candidate 3 stop | **Read**: consistent with `prost-build` 0.14.4 |
| Guest archive digest and `rustc` digest | **Reproduced** from the publisher's release, 2026-12-31 |
| VPS transcripts, native runner success | **Recorded** only |

My resolution runs used Cargo 1.101.0, not the pinned 1.100.0.

### Methodology findings

- **M1. "Independent" is used for a rerun.** The VPS acceptance reran the author's fixture, run by the
  project's operator. My rerun has the same limit. Call these reproductions. The third-method check is
  the only different computation, and it covers four inputs.
- **M2. Raw evidence is not in the repository.** Build logs, metadata and checksum outputs exist only
  in VPS workspaces. The Candidate 3 record says its post-build checksum output was not supplied.
- **M3. Seal order is self-asserted.** Git order shows sealing before execution, but dates and order
  come from one author's commits. A push or signed tag before each run would let others confirm it.
- **M4. Prerequisites were found one failure at a time.** Three build candidates each exposed one
  blocker. PREREQUISITES.md replaces that with a complete reading of the build graph.
- **M5. One open observation is now resolved.** See finding 1 in README.md.

I did not recheck the Prufold web pages, the Panther material or the Lean theorem count.

## Candidate 3

Its fail-closed structure is good: exact blob checks, uniqueness assertions on every edit, resource
limits tested before use, and lock checks that run even when the build fails.

| ID | Severity | Finding |
|---|---|---|
| C1 | High | **Only the original VPS can run it.** It requires two earlier workspaces and a compiler at `~/rlt-sp1-toolchain.04ROBw`, a random temporary name. |
| C2 | High | **The pinned metadata digests cannot be matched elsewhere.** `cargo metadata` output contains absolute paths. I resolved identical source in two directories and got different digests for both workspaces; replacing the paths made them equal. |
| C3 | High | **The compiler check covers the launcher only.** `bin/rustc` is 7 KB; the compiler is the 306 MB `lib/librustc_driver-*.so`. The guest check therefore does not detect a changed compiler library or target standard library. |
| C4 | High | **The guest ELF may depend on the random workspace path.** Rust can embed source paths, and SP1's crates sit outside the examples workspace. A different ELF can mean a different verification key. Untested, but it bears on whether anyone else can derive the same key. |
| C5 | Medium | **The environment is inherited.** `SP1_ZKVM_MAX_MEMORY` and `SP1_ZKVM_INPUT_REGION_SIZE` change constants compiled into the guest. `CC`, `CFLAGS`, `PROTOC`, `RUSTC_WRAPPER`, `CARGO_PROFILE_*` and `~/.cargo/config.toml` are also neither cleared nor recorded. |
| C6 | Medium | **The binary combines two lockfiles, undisclosed.** The native runner resolves from the root lock and the host from the examples lock. Of 252 shared package names, 59 differ in version, including `sha2`, `blake3` and `serde_json`. This is upstream's design; the record should state it. |
| C7 | Medium | **`stable` has moved.** Rust 1.101.0 is now stable, so a new user following Candidate 3 is refused. SP1's `rust-toolchain.toml` also names `stable`: running `cargo` there without `+toolchain` updated my sandbox from its preinstalled version to 1.101.0. The same command on the VPS could replace the accepted compiler. |
| C8 | Medium | **Cached dependency sources are trusted.** Cargo checks digests on download. An offline build reuses unpacked sources from the shared `~/.cargo` without checking them again. |
| C9 | Low | **"Built new runner binary" has no digest.** The success rests on a log line. The file should still be in the retained workspace and can be hashed without running anything. |
| C10 | Low | **Two nested `cargo metadata` calls in `sp1-build` have no `--locked`.** They inherit offline mode, and the later lock check would catch a change. The seal does not mention them. |
| C11 | Low | **Post-build checks cover six files**, not the full source tree. |
| C12 | Low | **Host binaries will not be byte-identical.** `sp1-prover-types` embeds the build time. The Candidate 3 record already says so. |

None of these suggests that Candidate 3's reported result is wrong. C1 to C4 limit what it can prove
to someone else.

### Requested from the retained workspace (read-only)

```sh
cd ~/rlt-prufold-sp1-b02-c3.7eEfz7/source/examples
sha256sum ../../build.log ../../target/sp1-native-bins/release/sp1-core-executor-runner-binary
sha256sum -c ../../root-source.sha256 ../../source-before.sha256 ../../wrapper.sha256
```

Commit the output and `build.log` as an additive record.

## Candidate 4 review findings, 2026-12-31

| ID | Raised by | Finding | Resolution |
|---|---|---|---|
| R1 | Dan Hawkley | The lock parser let `[[patch.unused]]` entries overwrite the last package. In the examples lock, `zmij` was read as `sha2` and **never checked**. The earlier proposal's clean result for that lock was therefore wrong by one crate. | Only `[[package]]` tables are read. Malformed entries are refused, package counts are pinned, and the result is compared with a TOML parser where available. Regression tests R1 to R5. |
| R2 | Dan Hawkley | `protoc` files and dependency digests were checked at fetch, not before compiling. | Rechecked before each compilation and after the last. Packages and their signature chain are kept in the evidence. |
| R3 | Dan Hawkley | "STARK refusal" claimed more than a `Core` error shows. | Renamed and defined in CONTROL-REGISTRATION-001.md. |
| R4 | Claude | The first version of the R2 recheck would have ignored every failure except the last, because Bash disables fail-fast on the left of `||`. | Restructured. The runner tests now place a fault at each step of the list. |
| R5 | Claude | Git dependencies were checked for presence only. | All objects are rehashed, and unpacked files are compared with the locked commits. |
| R6 | Claude, from the extended tests | A failed recheck wrote into a file already covered by the evidence seal; the second recheck ran before the ELF export instead of right before compiling; preflight refusals gave no reason. | All three fixed before sealing. |
