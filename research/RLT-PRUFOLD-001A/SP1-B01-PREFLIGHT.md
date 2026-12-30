# RLT-PRUFOLD-001B — B01 preflight and toolchain acquisition gate

2026-12-30. Operator-provided terminal transcript from Dan Hawkley on srv838187, not authenticated remote monitoring. Registration db4c5d1984100a189f02814eeb67f795dc79571a. No installation, build, prover, network proof or verifier execution performed.

| Field | Reported value |
|---|---|
| Architecture | x86_64 |
| CPUs | 8 |
| RAM | 31 GiB total, 29 GiB available |
| Swap | 8 GiB total, 0 B used |
| Home filesystem | 388 G total, 123 G available |
| rustup | /home/dan/.cargo/bin/rustup |
| installed host toolchains | stable-x86_64-unknown-linux-gnu (active default); 1.97.0-x86_64-unknown-linux-gnu |
| active rustc | 1.100.0 (0ef1bc386 2026-11-09) |
| active cargo | 1.100.0 (3acc79c0c 2026-11-05) |
| guest succinct toolchain | NOT INSTALLED (reported rustup error) |
| cargo-prove | Not found on PATH |
| cache sizes | .cargo 286 M; .rustup 3.0 G; no .sp1 reported |

Capacity allows planning a bounded pilot, not proven adequate for SP1. Initial build jobs 2; minimum disk reserve 20 GiB; propose 20 GiB memory ceiling and 90-minute build / 30-minute per small proof wall budgets, subject to enforceable limits checked and sealed before B02. Do not run if capacity falls below needed reserve or limits unavailable. Avoid modifying global host toolchains or defaults. Host minimum in pinned Cargo.toml 1.91.1; observed active Rust satisfies numeric lower bound but actual compatibility has not been tested; candidate must identify exact compiler fingerprints and components.

## Acquisition decision

The pinned SP1 source [crates/cli/src/lib.rs](https://github.com/thinkthoughts/sp1/blob/7534b7c89e2747b42a2b989abc9c2a7518118ab8/crates/cli/src/lib.rs) selects toolchain tag `succinct-1.100.1-64bit` and asset name `rust-toolchain-x86_64-unknown-linux-gnu.tar.gz` from succinctlabs/rust. [Local build driver](https://github.com/thinkthoughts/sp1/blob/7534b7c89e2747b42a2b989abc9c2a7518118ab8/crates/build/src/command/local.rs) invokes rustc through the succinct alias. Thus choose that exact toolchain, not latest, or stop on unavailability. The SDK version string 6.10.0 does not itself identify the guest compiler.

Direct asset metadata via official GitHub API for the tag must be inspected for asset ID, size, published digest, URL and release status. Public release access not established: web open of that release tag failed during intake. Do not substitute other tags automatically or silently use credentials. If metadata lacks published digest, require explicit provenance decision before running archive executables; a locally computed checksum alone is not trusted release authentication. Prefer staged extraction to an isolated dedicated user directory with archive-layout review and exact hash check; no curl-to-shell or updater, no sudo, no modifications to unrelated installations. The pinned official installer has cleanup/relink behaviors; avoid use of it for this isolated fixture. Direct guest toolchain link may be sufficient: cargo-prove CLI is not needed for the build.rs local compiler path if build succeeds; do not install extra software unless a sealed candidate needs it.

B01 environment intake COMPLETE (reported), acquisition BLOCKED until exact asset metadata and user installation approval. B02 onward NOT_RUN. No proof result promoted.
