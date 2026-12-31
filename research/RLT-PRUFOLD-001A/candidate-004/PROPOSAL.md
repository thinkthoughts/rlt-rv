# Candidate 4 proposal

**Goal:** a build that anyone with Ubuntu 22.04 and the two pinned toolchains can repeat, with
evidence that is complete whether it passes or fails.

## Changes from Candidate 3

| Change | Addresses |
|---|---|
| Standalone: downloads its own source and dependencies, uses no earlier workspace | C1 |
| Pins one Git tree, `de2339ecab99fe75e8625b8657b49920969c7b04`, covering all source after changes; checked before and after the build | C2, C11 |
| Compares every guest toolchain file with the pinned archive; fingerprints both toolchains and rechecks before building | C3 |
| Fixed build path, `/var/tmp/rlt-prufold-001b-c4` | C4 |
| Clean environment with a listed set of variables, private `HOME` and `CARGO_HOME` | C5 |
| Uses the dated `1.100.0` toolchain; automatic toolchain installs off | C7 |
| Checks every cached crate against its lock digest and rebuilds from those files only | C8 |
| Hashes the native runner even when the build fails | C9 |
| Pinned `protoc`, tested on the real schemas first | the C3 blocker |
| Seals all evidence with digests on success, failure or refusal; deletes nothing | M2 |
| Adds `rlt_verify`, a separate proof reader, built after `rlt_fib` with its own status | PROOF-CONTROLS |

Unchanged: SP1 pin, guest source, lock reconciliation, native-runner patch, `rlt_fib`, the guest build
adapter, and all resource limits.

## Checked, and not checked

`runner_controls.sh` runs `build.sh` with stub compilers against a real SP1 checkout and real crate
files. Seven scenarios gave the expected result, each with evidence that verified:

| Scenario | Result |
|---|---|
| Honest inputs | PASS |
| Changed compiler library behind an unchanged launcher | REFUSED |
| Changed crate file | REFUSED |
| Missing Git dependency | REFUSED |
| Compiler error | FAIL |
| Build alters a lockfile | FAIL |
| Embedded guest ELF differs from the compiled one | FAIL |

It also confirms that variables such as `SP1_ZKVM_MAX_MEMORY` do not reach Cargo and that neither
stage overwrites earlier evidence. The first run of these tests exposed a weak check: `fetch` passed
with every Git dependency missing. That is fixed and is now the fourth scenario.

**These tests do not show that SP1 builds.** Not checked: compilation of anything, including
`rlt_verify.rs`; `protoc` itself; `acquire.sh`; real `systemd` limits; and whether the guest ELF
repeats. The fixed path is expected to help with the last one, and only two builds can show it.

## Running it, after authorization

```sh
bash acquire.sh ~/rlt-c4-inputs --authorized
bash build.sh fetch ~/rlt-c4-inputs ~/rlt-sp1-toolchain.04ROBw/succinct-toolchain.tar.gz
# review evidence/fetch.*, then:
bash build.sh build
```

Commit `/var/tmp/rlt-prufold-001b-c4/evidence` after each stage, whatever the outcome. The scripts do
not remove the folder; a new attempt needs it moved away first. Confirm that `/var/tmp` allows program
execution and is on the disk with the free space; `build.sh` checks the space.

## Outcomes

- `rlt_fib` and `rlt_verify` build, tree unchanged, ELF matches: B02 PASS.
- `rlt_fib` builds and `rlt_verify` does not: B02 FAIL for this candidate. The `rlt_fib` artifacts and
  their digests remain usable evidence, and the reader is corrected under a new candidate.
- Any other stop: recorded as is. No in-place repair, no retry with changed inputs.

A guest ELF digest from one build is an observation. Call it reproducible only after a second build,
preferably on another machine, gives the same digest.

## Before sealing

1. Register the control amendment, so that expected results precede execution.
2. Review `rlt_verify.rs`; it is new and uncompiled.
3. Push the seal commit before the operator starts.
