# RLT SDK — developer preview (RLT-SDK-001)

A Python interface to the RLT proof checker and bounded prover and to RLT-RV
comparative software verification. It runs on your machine, offline, with no AI
model. Every mathematical verdict comes from the pinned RLT executable; the SDK
builds versioned requests, runs RLT with time limits, recomputes response
digests and returns structured results.

Supported platform: **Linux x86_64, Python 3.10+**. Other platforms are untested.
Comparative verification also needs `git` and unprivileged user namespaces.

## Install (per user, no root)

Prerequisites: Python ≥ 3.10 with `venv`, `git`, Rust via [rustup](https://rustup.rs)
(RLT's `rust-toolchain.toml` selects 1.97.0), `sha256sum`.

```sh
git clone https://github.com/thinkthoughts/rlt-rv && cd rlt-rv
git checkout --detach a87d30e9c5ceb7bf4955def99468bbfeca50ec01  # independently accepted code + corrected CI
sh sdk/scripts/install.sh            # ~/.local/share/rlt-sdk and ~/.local/bin/rlt-sdk
rlt-sdk doctor
```

The installer fetches RLT at the pinned commit, builds it with `cargo build
--release --locked`, materializes and hash-checks the generated certificates the
theorem library cites, installs `rlt-rv` and `rlt-sdk` in a virtual environment,
writes `install.json` (every identity and every file placed outside the prefix)
and runs `rlt-sdk doctor`.

Offline installation: `--rlt-source PATH` (a clone holding the pinned commit),
`--cargo-offline` (crates already cached) and `--wheels DIR` (wheels from
`sdk/scripts/build-dist.sh`). After installation nothing needs the network.

Uninstall: `sh ~/.local/share/rlt-sdk/uninstall.sh` (removes the prefix and only
the links that point into it).

Development checkout instead of installing: build RLT at the pin and set
`RLT_SDK_RLT_ROOT=/path/to/rlt`; `pip install . ./sdk` from the rlt-rv checkout.

The preview source candidate includes the RV-005 sandbox correction. See [independent acceptance](../docs/RLT-RV-005-INDEPENDENT-ACCEPTANCE.md) and [limitations](../docs/RLT-RV-005.md). The pinned source is not a claim of support on other platforms. OxiLean is optional; the full Lean-inclusive research matrix remains unresolved.

## Python

```python
from rlt_sdk import RLT

rlt = RLT()                          # pinned RLT; default context NAT-DEC, PEANO-ARITH, unconditional
r = rlt.prove("30 = 2 × 3 × 5")      # bounded discovery; any proof found is replayed by the kernel
print(r)                             # status, context, checked goal, evidence, open obligations, digest
r.status, r.verified, r.obligations, r.evidence

rlt.prove("∀x. 1 + x = x + 1", convention="NAT-LOGIC", axiom_set="ROBINSON-Q",
          assumptions=[("comm", "∀x. ∀y. x + y = y + x")])   # ESTABLISHED_UNDER_ASSUMPTIONS
rlt.verify("30 = 2 × 3 × 5", "proof.rlt")                     # check a supplied certificate
rlt.audit("claim.json")                                        # any rlt-claim/1 request
rlt.verify_result("audit.json")                                # digest only: not a proof replay
rlt.compare("experiment.json", "out/", allow_exec=True)        # RLT-RV-004, isolated execution
```

The mathematical context is never hidden: the convention, axiom set, mode and
assumptions are written into each `rlt-claim/1` request and reported in each
result. `RLT(convention=..., axiom_set=...)` changes the defaults.

| Result status | Source | Meaning |
|---|---|---|
| `VERIFIED` | RLT | kernel-checked for exactly this statement, under the stated axioms (and assumptions) |
| `NOT_VERIFIED` | RLT | certificate rejected, or no proof found within the bounds (nothing follows about truth) |
| `STATEMENT_MISMATCH` | RLT | a kernel-valid proof of a different statement |
| `INVALID_REQUEST`, `EXECUTION_ERROR`, `IDENTITY_MISMATCH` | RLT | see `rlt audit` |
| `TIMEOUT`, `PROCESS_ERROR`, `OUTPUT_ERROR`, `DIGEST_MISMATCH` | SDK | no trustworthy response was produced |
| `SUPPORTED`, `NOT_SUPPORTED`, `INCONCLUSIVE`, `INVALID` | RLT-RV-004 | comparative assessment |

Evidence stays separate: `r.mathematical` (kernel), `r.computational` (artifact
bytes identified only), `r.physical` (recorded as stated, never established).

## Command line

```sh
rlt-sdk doctor [--verify-lib]
rlt-sdk prove "30 = 2 × 3 × 5" [--convention C --axiom-set A --assume NAME=TEXT --depth N]
rlt-sdk verify "30 = 2 × 3 × 5" proof.rlt
rlt-sdk audit claim.json [--out audit.json]
rlt-sdk verify-result audit.json
rlt-sdk compare experiment.json --out DIR --allow-exec
rlt-sdk demo [1-8|all] [--allow-exec]
rlt-sdk --json ...                   # rlt-sdk/result/1
```

Exit status: the RLT or RLT-RV exit of the result; 5 no trustworthy response; 6
RLT missing or not the pinned identity; 64 usage.

## Demonstrations

`rlt-sdk demo all --allow-exec` runs eight local demonstrations, each comparing
observed with expected outcomes: a proof (D1), a rejected certificate (D2), a
statement mismatch (D3), search exhaustion that claims nothing about truth (D4),
a reproduced defect (D5), a correction on registered cases (D6), regression and
negative controls (D7), and separate mathematical, computational and physical
evidence (D8).

## Optional: independent Lean-export verification (RLT-OXI-001)

`rlt-sdk lean status | verify | digest | compare | demo` check Lean proofs exported with
lean4export through OxiLean's `oxilean-verify`, held to account by RLT-RV (identity, exact
export, statement correspondence, dependency closure, axiom policy, resource limits). It is
optional: nothing else needs it, and without it `rlt-sdk lean status` says so. See
[docs/RLT-OXI-001.md](../docs/RLT-OXI-001.md).

## Security boundaries (developer preview)

- Use comparative execution with **trusted local fixtures only**. The sandbox
  (user, network, PID and mount namespaces; every inherited mount read-only; no
  network; host home and temporary directories hidden except required interpreter paths; capabilities dropped before subject execution; resource limits) reduces
  exposure but is not hardened containment for hostile code: system directories
  stay readable, the kernel attack surface is the host's, and RLIMIT_NPROC does
  not bind when running as root.
- Digests establish content identity, not authorship. `verify_result` does not
  replay a proof; fields outside the digest (environment) are not covered.
- RLT results are relative to the stated axiom set, convention and assumptions.

Reproducible packaging and the consolidated acceptance procedure:
`sdk/scripts/build-dist.sh`, `sdk/scripts/acceptance.sh`, and
`docs/RLT-SDK-001-REPORT.md`.
