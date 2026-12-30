# RLT-PRUFOLD-001B — B02 candidate 2 seal and public dependency resolution registration

2026-12-30. Supersedes the build candidate for future attempts only; earlier failures, original lock and arithmetic evidence remain unchanged.

## Observed and independently checked reconciliation

Operator workspace: /home/dan/rlt-sp1-lock-review.TpeGQu. Offline probe exited 101 because addchain 0.2.0 was not cached. Before exit it proposed exactly one insertion in examples/Cargo.lock. The operator supplied the full diff and both original/proposed Git blob and SHA-256 identifiers.

At SP1 pin 7534b7c89e2747b42a2b989abc9c2a7518118ab8, examples/Cargo.lock lines 6423 onward identify slop-merkle-tree 6.10.0. slop/crates/merkle-tree/Cargo.toml (blob da4388f037e30a252aec826bd2ad0320d4125b0d) already declares rayon = { workspace = true }. The original examples lock already contains rayon 1.11.0, registry source https://github.com/rust-lang/crates.io-index, checksum 368f01d005bf8fd9b1206fb6fa653e6c4a81ceb1466406b81792d87c5677a58f. The correction adds the edge from slop-merkle-tree to this existing package (between p3-merkle-tree and serde). No package version, source, checksum or other dependency edge changes.

| Artifact | Git blob | SHA-256 |
|---|---|---|
| Upstream original | fda31999ef0fbde28303d3a57cda2e63ba181df3 | acfac936abe1ae9db763ebf7fb5c0eff344a41d83e7073d616edeadae33866d8 |
| Reconciled lock | a1bbfa4cc3fd985468d3d5d45de92fc56f31f69c | 78d8363d9fe8748e3bbfe53d9b0c3f772b834d23adcb46fb0f178b06194e115d |

Developer independently fetched the pinned lock, restored its final newline (the line-oriented API omitted it), reconstructed the unique insertion, and reproduced both SHA-256 values locally. This checks the transformation, not successful Cargo resolution or cryptographic soundness. The unused-patch warnings remain disclosed and are not adjudicated as defects.

## Sealed runner and staged gates

Runner sp1_build_candidate2.sh at 0571bba248cc4b52c60895c4c2cc4f2b581e2cc9, blob df271d4d30734fbdb0b0292ba769fffbed138ce9. The candidate preserves the original guest and prior host wrapper/locked nested-build source. Bash syntax checked locally only; neither new stage has run. Exact original lock and revised lock hashes are checked before compilation; original retained, full diff exported, source and wrapper hashes rechecked after phase.

1. FETCH: explicitly operator-invoked public Cargo metadata --locked --format-version 1, to resolve and acquire pinned public dependencies, with 30-minute timeout, 20 GiB memory, no additional swap, 200% CPU, 55 GiB starting disk, 20 GiB disk reserve guard and 22 GiB available RAM minimum. No compilation, proof, or prover service. Pass requires exit 0, unchanged lock and wrapper, valid resolved metadata for the pinned checkout, and metadata SHA-256 receipt. Any further lock mutation or missing dependency is a blocker, not license to update. Public Git clone is also used to obtain the pin. No secret-bearing service request intended.
2. BUILD: separately invoked only after FETCH receipt review; checks receipt and exact reconciled lock, clones fresh pinned checkout, regenerates identical reconciliation, builds with Cargo --locked --offline (including CARGO_NET_OFFLINE for nested Cargo), existing 90-minute timeout and resource guards. Offline is Cargo-specific, not a network sandbox for arbitrary build scripts. Requires successful host binary plus guest ELF export. No proof. If additional offline dependency or build-system requirements arise, stop and record separately. No cargo update.
3. PROOF: NOT_RUN; separate authorization and registered controls required. No claim of verification of Prufold's implementation.

The operator may choose to start the fetch gate by running the sealed runner with the fetch argument. Do not start build until fetch output is reviewed. No measurements or claims of successful SP1 proof in this seal.
