# Candidate 4

**Goal:** a build that anyone with Ubuntu 22.04 can repeat, with evidence that is complete whether it
passes or fails.

## Changes from Candidate 3

| Change | Addresses |
|---|---|
| Standalone: gets its own source and dependencies, uses no earlier workspace | C1 |
| Pins one Git tree, `2bb4e7b7a039466e624b9e78a19544bc15781f16`, covering all source after changes | C2, C11 |
| Compares every guest toolchain file with the publisher's archive; fingerprints both toolchains | C3 |
| Fixed build path, `/var/tmp/rlt-prufold-001b-c4` | C4 |
| Clean environment with a listed set of variables, private `HOME` and `CARGO_HOME` | C5 |
| Uses the dated `1.100.0` toolchain; automatic toolchain installs off | C7 |
| Checks every cached crate and Git object against its lock, and builds from those only | C8 |
| Hashes the native runner even when the build fails | C9 |
| `protoc` from signed, dated Ubuntu packages, tested on the real schemas first | the C3 blocker |
| Rechecks every input immediately before each compilation and after the last | review finding R2 |
| Seals all evidence with digests on success, failure or refusal; deletes nothing | M2 |
| Adds `rlt_verify`, a separate proof reader | CONTROL-REGISTRATION-001 |

Unchanged: SP1 pin, guest source, lock reconciliation, native-runner patch, `rlt_fib`, the guest build
adapter, and all resource limits.

## The recheck

Before each `cargo build`, and after the second, `build.sh` confirms from the pinned originals that:

1. its own scripts are the ones used at fetch;
2. the extracted `protoc` files are exactly those in the four packages, with nothing added, and its
   wrapper script is as generated;
3. both lockfiles have their pinned package counts, every cached crate has its locked digest, and every
   Git object hashes correctly;
4. unpacked sources are absent before the first build, and equal their crates and commits afterwards;
5. both toolchains and the full source tree are unchanged.

The packages, their index files and Ubuntu's signature stay in the evidence folder. Its own seal is
checked before `build` starts.

This detects changes made before each check. A process running as the same user during a compilation
could still change a file and restore it. That limit is accepted here, not solved.

## Checked, and not checked

| Checked in a sandbox, 2026-12-31 | Result |
|---|---|
| `acquire.sh`, complete | PASS |
| Real `fetch` stage and first recheck, compile commands disabled | PASS |
| Unpacked-source check on files re-unpacked by Cargo 1.100.0 | PASS, both locks |
| 20 control-flow scenarios with stub compilers | 20 of 20 |
| Parser regression tests | 5 of 5 |

**None of this shows that SP1 builds.** Not checked: compilation of anything, including
`rlt_verify.rs`; anything on Ubuntu 22.04 or the VPS; real `systemd` limits; and whether the guest ELF
repeats. The fixed path is expected to help with the last one, and only two builds can show it.

## Running it

Compilation needs separate authorization. From a checkout of the commit in SEAL.md:

```sh
bash acquire.sh ~/rlt-c4-inputs --authorized
bash build.sh fetch ~/rlt-c4-inputs ~/rlt-sp1-toolchain.04ROBw/succinct-toolchain.tar.gz
# review evidence/fetch.*, then, once compilation is authorized:
bash build.sh build
```

Someone without the succinct toolchain adds `--guest` to the first command and passes
`~/rlt-c4-inputs/succinct-toolchain.tar.gz` to the second.

Commit `/var/tmp/rlt-prufold-001b-c4/evidence` after each stage, whatever the outcome. A new attempt
needs that folder moved away first. `/var/tmp` must allow program execution and have 55 GiB free.

## Outcomes

- Both programs build, all rechecks pass, ELF matches: B02 PASS.
- `rlt_fib` builds and `rlt_verify` does not: B02 FAIL for this candidate. The `rlt_fib` artifacts stay
  usable as evidence, and the reader is corrected under a new candidate.
- Any other stop is recorded as is. No in-place repair, no retry with changed inputs.

A guest ELF digest from one build is an observation. Call it reproducible only after a second build,
preferably on another machine, gives the same digest.
