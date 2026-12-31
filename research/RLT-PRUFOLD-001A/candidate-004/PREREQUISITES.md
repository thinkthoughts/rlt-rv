# Build prerequisites at SP1 `7534b7c`

Method: resolved the three graphs the build compiles, listed every crate with a build script or
native link, and read the ones that call external tools. Reading does not prove the build succeeds.

| Graph | Packages | Lockfile | Compiled by |
|---|---:|---|---|
| Host (`rlt_fib`) | 437 | `examples/Cargo.lock`, reconciled | Rust 1.100.0 |
| Native runner | 266 | root `Cargo.lock` | Rust 1.100.0 |
| Guest (`fibonacci-program`, upper bound across all targets) | 98 | `examples/Cargo.lock`, reconciled | succinct 1.100.1-dev |

## Result

**`protoc` and its standard include files are the only missing external prerequisites I found.**
Everything else the graph needs is already present on the VPS or is pinned in the lockfiles.

| Requirement | Needed by | State |
|---|---|---|
| `protoc` accepting `--experimental_allow_proto3_optional` | `sp1-prover-types` | **Missing** |
| `google/protobuf/empty.proto` | both SP1 schemas import it | **Missing**, separate package on Ubuntu |
| C compiler, assembler, linker (`cc`, `ar`, `ld`) | Rust linking; `ring` 0.17.14; `blake3` | Present: the native runner linked |
| Host Rust, at least 1.91.1 | SP1 manifest | Present as 1.100.0, under a moving name |
| succinct toolchain 1.100.1 with guest and x86_64 standard libraries and `rust-lld` | guest build | Installed; contents not yet checked against the archive |
| `git`, `tar`, `python3`, GNU `time`, `systemd-run --user` | the runner scripts | Present |
| `gpgv`, `dpkg-deb`, Ubuntu archive keyring | package checks | Part of a standard Ubuntu 22.04 install |

`blake3` silently switches implementation when no C compiler is found, so the compiler version is
recorded rather than assumed.

**Not needed for this build**, although upstream's Docker image or CI installs some of them:

| Tool | Why not |
|---|---|
| Go, libclang | only for `native-gnark`, which is off; `bindgen` is absent from the graph |
| Docker | only for reproducible guest builds and Groth16/PLONK wrapping |
| OpenSSL, `pkg-config`, CMake | no crate in the graph uses them; TLS is `rustls` with `ring` |
| Perl, NASM | `ring` ships generated assembly in its published package |
| CUDA | feature off |
| RISC-V GCC | the guest graph compiles no C for that target |
| Circuit downloads (S3) | Groth16 and PLONK only, never core proofs |

## Nested Cargo invocations

| # | Caller | Command | Lock | Enforcement in Candidate 4 |
|---|---|---|---|---|
| 1 | runner script | `cargo build` | examples | `--locked --offline` |
| 2 | `sp1-core-executor-runner/build.rs` | `cargo metadata` | root | patched: `--locked --offline` |
| 3 | same | `cargo build` | root | patched: `--locked --offline` |
| 4, 5 | `sp1-build` | `cargo metadata`, twice | examples | offline by environment, then full-tree check |
| 6 | `sp1-build` | `cargo build --target riscv64im-succinct-zkvm-elf` | examples | `--locked`, offline by environment |

`sp1-build` also calls `rustc` through the `succinct` rustup name.

## Pinned manifest, Ubuntu 22.04 amd64

Packages come from Ubuntu's dated snapshot `20261231T200000Z`, so everyone gets the same bytes. The
chain is checked from Ubuntu's signature on `InRelease`, through the index digests, to each package.

| Package | Version | Bytes | SHA-256 |
|---|---|---:|---|
| `protobuf-compiler` | 3.12.4-1ubuntu7.22.04.6 | 29196 | `a124cc30fadf8e83f86fd7e1b9c776befd336d092bb81f95de1dc39d79b61ce7` |
| `libprotoc23` | 3.12.4-1ubuntu7.22.04.6 | 662358 | `470ba9e90c9aeb788abf819c71f15a69605c47e6f510d56fba723e790365b6f1` |
| `libprotobuf23` | 3.12.4-1ubuntu7.22.04.6 | 877428 | `b3680d038ac8272d3793d7c3eda651b19522127e7679c9c504f7ac548bbdf2ce` |
| `libprotobuf-dev` | 3.12.4-1ubuntu7.22.04.6 | 1346664 | `1ac0147f49bc089cd57c8aabb78617211d950b3ba0df28ecd0f65e0515a5884a` |

These are unpacked into the Candidate 4 folder: no `sudo`, no `apt`, no system change. The remaining
runtime dependencies (`libc6`, `libstdc++6`, `libgcc-s1`, `zlib1g`) are base system libraries.

| Toolchain | Pin |
|---|---|
| Host Rust | `1.100.0`, minimal profile, commit `0ef1bc386059596dada8fb65b50425aab2ea637a` |
| Release manifest | dated 2026-11-12, SHA-256 `3051e859570f64a8c5acb9d09e87425db52c7d97287c67e8f6d57d7d34ef9258` |
| `rustc` component (.tar.xz) | `f1d0b1dec81dab6f523cd098507763487b0d4bd7fd2c87582f154128719be03b` |
| `cargo` component | `7e29ce07d7c6e92d1826870575ba27d57fff6cb3e754aa57d99099cb88fab35d` |
| `rust-std` component | `4591b6486594ded52ecd6135db95bf9355bbd3ca7a380888b141528bbcf9a5d4` |
| Guest archive | `succinct-1.100.1-64bit`, `3177f1ad2f5d8fe2e6191a89f5d2a7e34086454a044e4bc0a522214381057dd6` |

I downloaded the guest archive from the publisher's release on 2026-12-31. Its size and digest match the
operator's record, and so does the digest of the `rustc` inside it. This confirms the same published
file, not how the compiler was built.

System compiler for reference, current in `jammy-updates`: `gcc-11` 11.4.0-1ubuntu1~22.04.5,
`binutils` 2.38-4ubuntu2.14, `libc6-dev` 2.35-0ubuntu3.20. Candidate 4 records the installed versions
and does not change them.

### Why `protoc` 3.12.4

It is Ubuntu 22.04's own version, signed and patched by the distribution. Its age is the main risk:
3.12 treats proto3 `optional` as experimental, and SP1 passes the flag that enables it. Upstream CI
uses 29.4. `build.sh fetch` compiles both real schemas before any long build, so an incompatibility
appears in seconds. Both schemas compiled with this exact package on Ubuntu 24.04. `protoc` affects host network types only, not the guest program.

## For the proof stage, not the build

- The native runner writes its helper to the temp folder and trusts an existing file of the same name.
  Use an empty private `TMPDIR` that allows execution.
- Its default memory limit is 24 GiB, above the 20 GiB scope limit. Register a `MEMORY_LIMIT` value.
- It uses `/dev/shm`. Record the size first.
