# RLT-PRUFOLD-001B: Candidate 4 proposal and independent review

2026-12-31. Prepared by Claude at Dan Hawkley's request, on a separate branch cut from
`3da78c7e00108e001137277658a0ac837d300478`. Every earlier file is unchanged.

**Status: revised and sealed, not run.** See [SEAL.md](SEAL.md). SP1 has not been compiled here and no
proof has been generated or verified. B02 stays BLOCKED; B03 to B05 stay NOT_RUN.

| File | Contents |
|---|---|
| [REVIEW.md](REVIEW.md) | Methodology assessment and Candidate 3 review |
| [PREREQUISITES.md](PREREQUISITES.md) | Transitive build audit and pinned Ubuntu 22.04 manifest |
| [PROPOSAL.md](PROPOSAL.md) | What Candidate 4 changes, how to run it, open decisions |
| [PROOF-CONTROLS.md](PROOF-CONTROLS.md) | Review of B03 to B05 |
| [CONTROL-REGISTRATION-001.md](CONTROL-REGISTRATION-001.md) | The 13 registered proof controls |
| `acquire.sh`, `packages.txt`, `build.sh`, `apply_changes.py`, `check_inputs.py`, `rlt_verify.rs` | Candidate 4 itself |
| `test_check_inputs.py`, `runner_controls.sh` | Regression tests, and control-flow tests using stub compilers |
| `evidence/` | Acquisition receipts, signed Ubuntu index and test results |
| `check_findings.py` | Rechecks the three findings below from source text |
| `graphs/` | The three resolved dependency graphs behind the audit |

## What can be shown on January 4 without a build

Each of these can be rechecked by Prufold in under a minute, with Python and an SP1 checkout:

```sh
python3 check_findings.py /path/to/sp1
```

1. **The unexplained output in SP1's Fibonacci example is the answer for `n = 1000`.** The script
   runs `n = 700000`, whose outputs are (4208, 6278). Its closing comment records (5965, 3651). Those
   are exactly the outputs for 1000, which was already one of the 259 accepted arithmetic cases. The
   earlier dossier noted the mismatch without identifying its source.
2. **The example workspace refuses `--locked`.** `slop-merkle-tree` declares `rayon`, and
   `examples/Cargo.lock` omits that edge. One inserted line fixes it, with no version change.
3. **Altering a core proof's public values never reaches SP1's core verifier.** The SDK compares a hash
   first and returns there. That is sound behaviour in SP1. It means a test that alters public values
   shows the hash binding works, and says nothing about SP1's core verifier. The original B04 control
   has this gap; registered controls P05 and P06 close it.

All three hold at the pin and on `succinctlabs/sp1` main at `6f869bc09e37f7b8bce2fb3ad2677423660d2ba0`,
fetched 2026-12-31. Findings 1 and 2 are documentation and packaging issues, not security issues.

Finding 3 leads to the useful question for Prufold: *when your verifier rejects a tampered record,
which layer rejected it, and is there a test that reaches each layer?*

## Decisions needed

1. Whether to run the sealed `build.sh` on the VPS. That is the first SP1 compilation.
2. After a B02 PASS: proof-stage memory, `/dev/shm` and time limits, then B03 itself.
