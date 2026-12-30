# RLT-PRUFOLD-001B — B02 build candidate 1

2026-12-30. Registration db4c5d1984100a189f02814eeb67f795dc79571a; acquisition receipt a42f9718ef0a85d4050ee51d0023d87bba491369. All candidate sources sealed at 00e9d7c0b2e1be9d78421c18df4423c40d76b292 before any SP1 build or proof. Candidate was source-reviewed and bash -n passed for exact fetched runner; Rust compilation is NOT_RUN and this is not a developer PASS. Environment supplied by operator; no assumed success.

| File | Git blob |
|---|---|
| sp1_local_fib.rs | 1e9cd10df2e6de22381a82b4d3d131e31a5a939a |
| sp1_locked_build.rs | 5327f793d74f84a9081964b17eb0e76e8a0303a3 |
| sp1_build_candidate.sh | e462f2378a537c1e3eafdf9731ab6ad93e659c36 |

Wrapper is standalone original fixture placed as a new bin under pinned examples/fibonacci/script. Existing build.rs replaced only in the disposable checkout with locked guest build adapter; upstream guest source and workspace lock must not change. No changes to SP1 fork or PR. Host Rust 1.100.0 and observed prefixes checked then executable hashes captured; guest compiler exact executable hash and sysroot realpath checked; actual SP1 source pin and examples lock verified. Cargo uses --locked for both host and guest. The wrapper explicit CPU path uses core only, expected tuples independently registered; no proof executed at B02. Export embedded ELF via early-return mode before prover initialization. The verifier/control modes are frozen for review, not authorized to run until build artifacts and B03/B04 run sheet sealed.

## Resource boundary

Initial sufficient disk >=55 GiB and available memory >=22 GiB; reserve 20 GiB checked every five seconds during build (polling guard, not a quota; may transiently cross threshold). Scope MemoryMax=20G, MemorySwapMax=0, CPUQuota=200%, CARGO_BUILD_JOBS=2. Build timeout 90 minutes with kill-after 30 seconds, no sudo. Pre-test user systemd scope; if unavailable, stop rather than silently removing limits. Account for concurrent VPS work; operator may defer. Public dependency fetching may be required; no proving service, GPU, install, or secrets intended. Capture build log including /usr/bin/time -v, exit status, source changes, binary and ELF hashes, toolchain hashes. No proof launch. Time limit or resource refusal BLOCKED, other build failure recorded without erasure. Do not change the frozen candidate to recover without a new pinned revision.

## Run

Clone rlt-rv on rlt-prufold-001a, checkout this registration's commit, execute research/RLT-PRUFOLD-001A/sp1_build_candidate.sh with bash. It creates a new home workspace, prints path, leaves logs/artifacts even on failure. Send actual output or build log tail back. No separate new toolchain installation expected and no changes to host default. Retain this exact checkout as evidence.

Status: B01 operator-reported acquisition/link PASS (compiler correctness not established); B02 sealed, NOT_RUN. B03/B04/B05 NOT_RUN. Candidate output is not yet independent acceptance.
