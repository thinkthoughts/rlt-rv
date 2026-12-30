# RLT-PRUFOLD-001B — B02-C2 build attempt 001 and root metadata amendment

2026-12-30. Operator terminal transcript, VPS srv838187, workspace /home/dan/rlt-prufold-sp1-b02-c2.qwSMSD. Candidate seal e0e11c6ce45db552cca87d69e9d6a3edd89d6471, successful outer metadata receipt 0eb2246148cc9ccba77cd4e278522916c852b579.

## Observed build outcome

The offline/locked outer Cargo build compiled dependencies, then sp1-core-executor-runner 6.10.0 custom build script exited 101 at build.rs line 60:50. Nested cargo metadata failed because p256 required by libzkevm could not be checked out in offline mode. Outer build exit 101; elapsed 3:14.90; maximum RSS as reported by GNU time 645264 KiB (not aggregate process-tree peak). Retained failed workspace. No successful host binary, ELF export or proof claimed. BUILD BLOCKED; PROOF NOT_RUN.

## Developer source review

SP1 pin 7534b7c89e2747b42a2b989abc9c2a7518118ab8. Root Cargo.toml blob b8f93a2cc9f79007d56020ac15f1e10780a25760 lists libzkevm and core runner in root workspace. Root Cargo.lock blob dff7c2119a76f34bb0bcf1ef0a41e682da15b3a3 contains p256 0.13.2 with Git source https://github.com/sp1-patches/elliptic-curves?tag=patch-p256-13.2-sp1-6.10.0#f074fbff1b10b270f3c5ae255443d589c97b3175. Root slop-merkle-tree already lists rayon. This is distinct from the reconciled examples lock. Root native-runner build.rs blob 762a0b1b2d2133dac65e2eadd37554f7ed6aae27 uses MetadataCommand::new().exec() without --locked and subsequently starts cargo build --manifest-path without --locked. Inherited offline mode was effective in the observed failure. Candidate 2 did not explicitly lock those upstream nested invocations: disclose this limitation; do not infer all nested locks enforced. No override binary or alternate backend.

## Prospective amendment — root workspace metadata only

Operator may run one bounded public dependency-resolution probe from fresh pinned source, using root Cargo.lock as-is (assert exact Git blob before/after), cargo +stable metadata --locked --format-version 1 from repository root. Scope 20 GiB RAM, no additional swap, CPUQuota 200%, timeout 30 minutes, 55 GiB minimum free disk, 20 GiB reserve guard, 22 GiB available RAM at start. Record exit code, logs and metadata digest; check root lock unchanged and metadata workspace root. No build, proof, lock rewrite, cargo update or native binary override. If metadata rejects the root lock or other missing inputs, preserve and adjudicate. Public pinned dependency acquisitions only; no general network sandbox claimed.

Before another build, review root metadata receipt and seal explicit native runner nested metadata/build locking, or a demonstrably equivalent mechanism, including verifying root and examples lock hashes after build. The prior runner and receipts remain immutable. A build retry is not authorized by this metadata-only amendment.
