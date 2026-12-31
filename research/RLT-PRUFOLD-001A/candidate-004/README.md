# RLT-PRUFOLD-001B: Candidate 4 proposal and independent review

2026-12-31. Prepared by Claude at Dan Hawkley's request, on a separate branch cut from
`3da78c7e00108e001137277658a0ac837d300478`. Every earlier file is unchanged.

**Status: PROPOSAL.** Candidate 4 is neither sealed nor run. SP1 has not been compiled here and no
proof has been generated or verified. B02 stays BLOCKED; B03 to B05 stay NOT_RUN.

| File | Contents |
|---|---|
| [REVIEW.md](REVIEW.md) | Methodology assessment and Candidate 3 review |
| [PREREQUISITES.md](PREREQUISITES.md) | Transitive build audit and pinned Ubuntu 22.04 manifest |
| [PROPOSAL.md](PROPOSAL.md) | What Candidate 4 changes, how to run it, open decisions |
| [PROOF-CONTROLS.md](PROOF-CONTROLS.md) | Review of B03 to B05 and proposed control amendment |
| `acquire.sh`, `build.sh`, `apply_changes.py`, `check_inputs.py`, `rlt_verify.rs` | Candidate 4 itself |
| `runner_controls.sh` | Control-flow tests of `build.sh` using stub compilers |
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
3. **Altering a core proof's public values never reaches the proof system.** The SDK compares a hash
   first and returns there. That is sound behaviour in SP1. It means a test that alters public values
   shows the hash binding works, and says nothing about the STARK verifier. The registered B04
   control has this gap; PROOF-CONTROLS.md proposes a control that closes it.

All three hold at the pin and on `succinctlabs/sp1` main at `6f869bc09e37f7b8bce2fb3ad2677423660d2ba0`,
fetched 2026-12-31. Findings 1 and 2 are documentation and packaging issues, not security issues.

Finding 3 leads to the useful question for Prufold: *when your verifier rejects a tampered record,
which layer rejected it, and is there a test that reaches each layer?*

## Decisions needed

1. Whether to authorize acquisition (`acquire.sh`: four Ubuntu packages, 2.9 MB, and Rust 1.100.0).
2. Whether to accept the control amendment in PROOF-CONTROLS.md. It must be registered before B03.
3. Whether to seal Candidate 4 as is, or change it first.
