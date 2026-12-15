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
git checkout --detach f4669d152f37c38148eb3c63d69d9adda66cc3c5  # independently accepted SDK-003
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

The preview source candidate includes the RV-005 sandbox correction. See [independent acceptance](../docs/RLT-RV-005-INDEPENDENT-ACCEPTANCE.md) and [limitations](../docs/RLT-RV-005.md). The pinned source is not a claim of support on other platforms. OxiLean is optional; the registered RLT-OXI-002 matrix has now independently reproduced. Native Lean source verification remains distinct from export replay.

## Operational status and next development

The permanent VPS installation passed 14 diagnostics, 35 demonstration checks and the optional backend demonstrations. See [installation evidence](../docs/RLT-SDK-PERMANENT-INSTALL-001.md).

[RLT-OXI-002 independent acceptance](https://github.com/thinkthoughts/oxilean/blob/2f69ee8d665f44183e128ab78b00c1fc9ee50bdd/rlt-oxi-002/INDEPENDENT-ACCEPTANCE.md): 17 PASS, one optional source rebuild NOT_RUN; 10/10 official-release exports match, 11/11 historical digests reconstructed by changing only the version header, 12,024 historical outcome rows reproduced without differing cells, and 67,292 Init records verified on the reconstructed upstream selection (zero unsupported/rejected).

The [correspondence candidate](https://github.com/thinkthoughts/rlt-rv/tree/8af8d0f61dc127907b08998882cd81424cafaa5b) was independently exercised and is integrated in the RLT-SDK-003 release candidate, this source tree (SDK 0.1.0.dev2; see [RLT-SDK-003](../docs/RLT-SDK-003.md)). SDK-003 is now independently accepted (7/7 gates, 26/26 stages) and installed as dev2 on the research VPS. See [independent acceptance](../docs/RLT-SDK-003-INDEPENDENT-ACCEPTANCE.md) and [permanent installation](../docs/RLT-SDK-003-PERMANENT-INSTALL.md). Dev1 is preserved for rollback. The older default Nanoda executable lacks its provenance sidecar; explicitly tested pinned and patched-candidate variants remain distinct. Original developer exports remain unavailable, the upstream asserting gate and 59,710 mutation comparisons were not reproduced, and the executable digest discrepancy remains unresolved.

[RLT-SDK-002 workspace registration](../docs/RLT-SDK-002-REGISTRATION.md) defines six reusable workflows and eight future acceptance gates. The [implementation baseline amendment](../docs/RLT-SDK-002-IMPLEMENTATION-BASELINE.md) places the workspace work on accepted SDK-003 ancestry; this source tree (SDK 0.1.0.dev3) holds its [implementation candidate](../docs/RLT-SDK-002.md), which awaits independent acceptance. RLT Studio is a planned consumer, not a released application.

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
rlt-sdk correspond A.ndjson B.ndjson --profile strict|kernel [--target NAME --out RESULT.json]
rlt-sdk verify-correspondence RESULT.json
rlt-sdk demo [1-8|all] [--allow-exec]
rlt-sdk --json ...                   # rlt-sdk/result/1
```

Exit status: the RLT or RLT-RV exit of the result; 5 no trustworthy response; 6
RLT missing or not the pinned identity; 64 usage. `correspond`: 0 CORRESPONDS, 1 DIFFERS,
2 REFUSED, 3 NOT_ESTABLISHED.

## Structural correspondence (RLT-SDK-003)

```python
from rlt_sdk import correspond
r = correspond("a.ndjson", "b.ndjson", profile="kernel")   # the profile is always explicit
r.status, r.different, r.error_code, r.boundaries
```

Compares two lean4export files level by level. The result describes exported terms only; definitional
equality, proof replay, source fidelity and physical evidence are listed as open in every result. Needs
no RLT executable, Lean or optional backend.

## Research workspaces (RLT-SDK-002, development candidate)

```sh
rlt-sdk workspace example arithmetic x                       # also: lean, comparison, evidence
rlt-sdk workspace register x/registration.json ws            # nothing runs, nothing is fetched
rlt-sdk workspace acquire ws --from x/materials              # registered bytes only
rlt-sdk workspace execute ws --allow-exec                    # explicit consent
rlt-sdk workspace reconcile ws && rlt-sdk workspace freeze ws  # keep the printed digest elsewhere
rlt-sdk workspace report ws && rlt-sdk workspace export ws ws.zip
rlt-sdk workspace replay ws.zip --out review --expect-manifest DIGEST --allow-exec
```

The same steps are in Python as `rlt_sdk.workspace`. Formats, statuses, limits and trust boundaries:
[docs/RLT-SDK-002.md](../docs/RLT-SDK-002.md).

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

`rlt-sdk lean compare` reports which engines replayed the export and keeps a native source check apart
from them. `rlt-sdk lean nanoda-regression --variant pinned|patched-candidate` runs the RLT-NANODA-001
fixture on one explicitly named build; see [backends/nanoda](../backends/nanoda/README.md).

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
