# RLT-OXI-003: independent acceptance

For someone other than the developer, on an ordinary Linux account. It needs no server of ours. **Three parts, reported separately. None stands in for another.**

## 1 · Reproduction

Build the kernels yourself from the pinned sources (Rust 1.97.0):

```sh
git clone -b rlt-oxi-001 https://github.com/thinkthoughts/oxilean && (cd oxilean && RUSTUP_TOOLCHAIN=1.97.0 bash rlt-oxi-001/baseline.sh "$HOME/k/oxilean" --skip-tests)
git clone https://github.com/thinkthoughts/rlt-rv && cd rlt-rv
git checkout CANDIDATE            # from the developer report, received outside this repository
sh backends/nanoda/build.sh pinned "$HOME/k/nanoda" && sh backends/nanoda/build.sh patched-candidate "$HOME/k/nanoda-patched"
export RLT_SDK_OXILEAN_VERIFY=$HOME/k/oxilean/oxilean-verify RLT_SDK_OXILEAN_PROVENANCE=$HOME/k/oxilean/build-provenance.json
export RLT_SDK_NANODA_PINNED=$HOME/k/nanoda/rlt-oxi-nanoda-perdecl RLT_SDK_NANODA_PATCHED=$HOME/k/nanoda-patched/rlt-oxi-nanoda-perdecl
OXI3_CANDIDATE=CANDIDATE sh docs/evidence/rlt-oxi-003/acceptance.sh "$HOME/oxi3-out"
```

Run it once for each candidate: part A on `rlt-oxi-003`, part B on `rlt-oxi-003-c1`. Expected: `OXI3_REPLAY=PASS`, with L08 as the one recorded deviation. Without kernels the result is `INCOMPLETE`.

Keep the output directory; `SHA256SUMS` covers it. Executable digests may differ between machines. The build records hold what must agree.

## 2 · Reviewer challenge

Read the [registration](RLT-OXI-003-REGISTRATION.md) and the [guide](RLT-OXI-003-GUIDE.md) only. Write your own cases, with expected results sealed by digest **before** the first run. At least 20, covering:

1. a program or report of your making that ought to be refused, for each engine;
2. evidence that you alter and reseal;
3. a target that one kernel cannot check;
4. several targets with different outcomes;
5. an axiom or statement that differs from what was reported;
6. genuine cases that ought to be accepted, one per group.

For part B, also try to record a comparison that an SDK workspace takes for the wrong export.

**One case where a missing, failed or partial verification ends as `ACCEPTED`, or as exit status 0, holds acceptance.**

## 3 · Rulings for Dan

- L08, the recorded registration error.
- Whether `INCOMPLETE` for every `full` request is the wanted behaviour until RV-DEV-017 and 018 are accepted.
- Whether the SDK should go on using Nanoda builds without a build record (G3).
- Whether part B is accepted, since it changes three accepted SDK files.

Acceptance of this stage accepts neither O3, F1, O4 nor SDK-004D.
