# RV-DEV-017: handoff to independent acceptance

2026-12-24. **The candidate is frozen and unchanged. It is not accepted.** This page adds a second developer replay and what a reviewer needs.

| Pin | Value |
|---|---|
| **Candidate** | `1b4ef3c50cbfa02b5714814b8f5ebe0acb38b18a` |
| Its tree | `9023bcb7049f1d7e83a46e1f1fad6aedc8caf48c` |
| Accepted base | `5b8a95e3541be478cee18e3a52305681daa41641` |
| Registration | `0f57dd4eae6c880246a530a71ba0fc468b31f713` |

Everything on this branch after the candidate is documentation and evidence.

## Run

As an ordinary user, on Linux, with git, Python 3.10 or later with `venv`, and network for GitHub and pip:

```sh
git clone https://github.com/thinkthoughts/rlt-rv && cd rlt-rv
git checkout 1b4ef3c50cbfa02b5714814b8f5ebe0acb38b18a
export RLT_SDK_OXILEAN_VERIFY=/path/to/oxilean-verify               # the accepted build; leave both unset to skip S05
export RLT_SDK_OXILEAN_PROVENANCE=/path/to/build-provenance.json
C017=1b4ef3c50cbfa02b5714814b8f5ebe0acb38b18a sh docs/evidence/rv-dev-017/acceptance.sh ~/rv-dev-017-out
```

The output folder must be new, and outside `/srv`. Lean is not needed.

## Expected

| Stage | Expected |
|---|---|
| S00 to S03: identity, boundary, registration, install | PASS |
| S04: controls and mutants | PASS: 32 of 32, 13 of 13, 15 of 15; `results.json` has SHA-256 `8b817f15872898575d0808fbc777ab560f1664dcc1aecb019b7a5d33430f5821` |
| S05: OxiLean | PASS **with the three recorded deviations**, SHA-256 `d1f599cb006abf9c7cc98c493d4588d2ed5c9a133c48d3047c519c91d9161fc1`; NOT_RUN without a build |
| S06: RLT-RV suite | PASS, 290 tests; 17 skipped here, without the optional backends |
| S07: SDK suite | PASS, 139 tests; 24 skipped here, likewise |
| Verdict, exit 0 | `RV_DEV_017_ACCEPTANCE=PASS`, or `PASS_WITHOUT_OXILEAN` |

**A full acceptance needs `PASS`.** NE04, NE08 and NE11 are refused by OxiLean before the rule applies; the reviewer decides whether that is acceptable.

## Resources

| | Measured here |
|---|---|
| Time | 15 min 25 s on 2 cores, without S05; nearly all of it is S06 |
| Memory | the machine had 8 GB; the peak was not measured |
| Disk | clone 56 MB, output 80 KB; a virtual environment is made and removed |

## Second developer replay

From a clean clone, as an ordinary user, on Python 3.13.18, without OxiLean: [all stages PASS, S05 NOT_RUN](evidence/rv-dev-017/replay-2/stages.tsv). `results.json` is byte-identical to the record. The clone came from a local mirror of this repository. The [first rehearsal](evidence/rv-dev-017/rehearsal/stages.tsv) included S05.

**Both replays are the developer's. Neither is independent verification.**

## The acceptance has two parts

By Dan's decision of 2026-12-24, an acceptance counts only when it states both. A plain "accepted" leaves RV-DEV-018 closed.

| Part | What it is about | Possible outcome |
|---|---|---|
| **A. Corrected scope** | every axiom **found in** the theorem's dependency closure is held to an identity over its statement and the definitions under it, by the digest route and the challenge route | accepted, accepted with conditions, or refused |
| **B. Outstanding defect** | the closure leaves out what a string or number literal rests on, so a counterfeit axiom or `sorryAx` behind a literal goes unseen | **OPEN** under RV-DEV-018, P0. This acceptance neither covers nor reduces it |

Shown for part B: a false `propext` behind a string literal still gets `VERIFIED_PASS`, with "axioms: none", from this candidate (LC06 of the [RV-DEV-018 baseline](https://github.com/thinkthoughts/rlt-rv/blob/5d87ecbc669086d4b705ad7a1f8a355b9ff1962f/docs/RV-DEV-018-PREPARATION.md)).

**Text for the record,** to be completed by the reviewer:

> RV-DEV-017, candidate `1b4ef3c50cbfa02b5714814b8f5ebe0acb38b18a`.
> A. Axiom identity, for axioms found in the dependency closure: [ACCEPTED / ACCEPTED WITH CONDITIONS / REFUSED], conditions: […].
> B. Literal dependencies: OPEN. A `VERIFIED_PASS` or "axioms: none" from this candidate leaves dependencies behind literals unassessed. Tracked as RV-DEV-018.
> OxiLean deviations NE04, NE08, NE11: [ruling]. Reviewer, relation to the author, date: […].

## What the reviewer adds

1. A counterfeit axiom of their own, by the digest route and by the challenge route.
2. A ruling on the three OxiLean deviations.
3. Parts A and B, as above.
4. Their identity, machine, Python version, OxiLean digest, all of the output folder, and the digest of its `SHA256SUMS`.

[SHA256SUMS](evidence/rv-dev-017/SHA256SUMS) covers the evidence folder.
