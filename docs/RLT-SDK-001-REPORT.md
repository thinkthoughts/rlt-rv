# RLT-SDK-001 — Independent software distribution: implementation report

Date: 2026-12-13 (America/Denver). Status: **developer preview on development branches**.
No merge into `main`, no release tag, no package publication.

This report separates two kinds of evidence:

- **Historical acceptance** (`docs/INTEGRATED-ACCEPTANCE-001.md`): the operator's VPS transcript at
  RLT `5b89f97` and RLT-RV `c8e4c66`. It is restated here only as history; nothing below re-labels it.
- **New results** (this report): runs executed for RLT-SDK-001 in a fresh Linux x86_64 cloud
  workspace (Python 3.13.18, rustc 1.97.0, Linux 6.18, 2 CPU cores, no Lean) and on GitHub
  Actions. They are this implementer's transcripts, not independently authenticated logs.

## Commit identities

| Repository | Branch | Commit | Role |
|---|---|---|---|
| thinkthoughts/rlt | `rlt-agent-001` | `06763c72114953a9b1f2251b8e7d993aae9674a6` | registered baseline; **the RLT the SDK pins and installs** |
| thinkthoughts/rlt | `rlt-sdk-001` | `5c16760` (on 06763c7) | adds `scripts/ag-f02-negative-controls.sh`, `docs/RLT-SDK-001.md` only |
| thinkthoughts/rlt | — | `58f1d40b3e07fb0e2681e5208da319a1f388a7ce` | RV-003 formalization kernel pin (unchanged) |
| thinkthoughts/rlt | — | `5b89f97a32f0628e5a810e3e47eb049352535107` | RV-004 `rlt audit` pin (unchanged; not re-pinned) |
| thinkthoughts/rlt | `main` | `6514e29a59e2805b7feded176763318afe05b1d5` | kernel reference (F09); unchanged |
| thinkthoughts/rlt-rv | `rlt-rv-004` | `180ff306c75df97ff4b66952a43ad60731a295a9` | registered baseline |
| thinkthoughts/rlt-rv | `rlt-sdk-001` | this branch's head | SDK, installer, sandbox hardening, acceptance |

**Registered identities: no changes.** Kernel, axiom pins, conventions, definitions, `lib/`,
fingerprint/1, the 12 RV formal theorems and their kernel-check record, the Euler fixture, and the
RV-004 assessment digest `7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63`
are all reproduced byte for byte. rlt-rv stays 0.4.0; the new package is `rlt-sdk 0.1.0.dev1`.

## A. Release obligations

| Obligation | Result |
|---|---|
| AG-F02 failure propagation, negative controls | RLT `scripts/ag-f02-negative-controls.sh`: P0 PASS; N1 false assertion, N2 early exit 7, N3 broken `rlt`, N4 drifted definitions → each exit 1, "AG-F02 regression failed", no PASS line; H1 (historical `5b89f97` script + N1) exit 0 PASS, reproducing the swallowed failure. **PASS** |
| Full RLT acceptance at `06763c7` | `agent-001-acceptance.sh origin/main`: F09 kernel unchanged, fmt, clippy `-D warnings`, 433 cargo tests in 30 suites (0 failed), AG-F02 regression, `deps --verify-lib`, audit examples deterministic and digest-verified. **ACCEPTANCE PASS**. Lean is absent here, so the one Lean-dependent test skipped explicitly (`RLT_ALLOW_NO_LEAN=1`); the Lean replay is covered by CI (below) and by the historical VPS run |
| Six recursive replay tests with both pinned kernels | `RLT_RV_RLT_ROOT`=58f1d40, `RLT_RV_AUDIT_ROOT`=5b89f97, `python -m unittest tests.test_replay`: at the **registered baseline 180ff30**: 6/6 OK (670 s); at **rlt-sdk-001**: 6/6 OK (789 s), with `test_clean_tree_passes` now also requiring that the nested replay used the kernels (formal artifacts IDENTICAL, kernel tests run, RV-004 digest IDENTICAL) instead of the earlier substring check, which a kernel-skipped replay also satisfied |
| Full RV replay (`scripts/replay.sh`, kernels supplied) at rlt-sdk-001 | 128 tests, 0 failures, 7 skips (the 6 recursive tests, which skip inside a replay by design and were run above; the process-limit test, which cannot bind uid 0); 10 kernel tests; formal artifacts and kernel-check record IDENTICAL (12/12 ACCEPT); self-verification 13/13 VERIFIED_PASS; Euler workspace IDENTICAL and deterministic; RV-004 SUPPORTED, digest IDENTICAL to `7afbdb9f…`. **REPLAY PASS** |
| CI | Historical pins: rlt run 49186797914 and rlt-rv run 49186890439, success. Registered baselines: rlt `06763c7` run 49196376180 (fmt, clippy, Lean, `verify.sh`) success; rlt-rv `180ff30` run 49196384441 success. New branches: see "CI on the new branches" |

### Result digests and provenance (review)

- `rlt-audit/1` `result_sha256` covers the canonical response without `result_sha256` and
  `environment`. It binds the claim, statement, axiom/definition pins, verdicts, evidence and
  obligations, and the RLT interface/package versions and registry digests (`rlt` block). It does
  **not** bind the RLT commit or executable hash (they sit in `environment`), and it does not
  authenticate who produced the file: anyone who edits a response can recompute the digest.
- `rlt audit --verify-result` and `RLT.verify_result` check internal consistency only. They do not
  replay a proof. To re-establish a result, re-run `rlt audit` on the claim.
- RLT-RV-004 `assessment_sha256` excludes `environment` and `timing`; it covers each RLT audit's
  `result_sha256`, so the chain reaches audit content but not executable identity.
- The SDK compensates locally, not cryptographically: before running anything it checks the RLT
  commit, clean tracked files and the executable hash recorded at installation (strict by
  default; `strict=False` runs are labelled `UNPINNED`), recomputes every response digest in
  Python, and refuses responses whose `exit` disagrees with the process status
  (`DIGEST_MISMATCH`). Authenticated provenance (signatures) is out of scope for this preview.

### Isolation review and hardening (`src/rlt_rv/compare/sandbox.py`)

Findings at `180ff30`, reproduced in this workspace before the change:

| Finding | Evidence | Change |
|---|---|---|
| Inherited mounts stayed writable wherever the host user could write; as root, everywhere (`/usr/local`, `/var/lib`, `/srv`) | a sandboxed script created files on the host in each | every inherited mount is remounted read-only before anything else, fail closed (a remount that fails, or an ambiguous mount path, aborts the run with exit 125). Mount points the user cannot even look up are skipped: the subject, with the same credentials, cannot reach them either (found by the unprivileged install test) |
| Host process list visible (`/proc` of the host PID namespace: 79 processes) | `os.listdir('/proc')` | fresh procfs of the run's PID namespace (empty tmpfs where procfs cannot be mounted) |
| Host `/dev/shm` shared and writable | file written from the sandbox appeared on the host | private 16 MiB tmpfs |
| Output "capped" only after reading everything into memory | `communicate()` | pipes drained by reader threads that keep at most the cap; 32 MiB flood → 4096 bytes kept, run completes |
| No process-count limit | — | `RLIMIT_NPROC` = the user's current processes + 256 (does not bind uid 0) |
| Process cleanup | — | unchanged design confirmed: PID-namespace init exit kills the tree; on timeout the process group is killed; a forked child sleeping past a timeout did not survive |

New tests: `tests/test_compare.py::TestSandboxHardening` (read-only inherited mounts, invisible
host processes, private `/dev/shm`, bounded capture, process limit). All pass as an unprivileged
user; as root the process-limit test skips. The RV-004 assessment digest is unchanged by the
hardening.

**Boundary that remains: trusted local fixtures only.** System directories and `/sys` stay
readable; the host kernel is the attack surface (no seccomp, no cgroup memory limit,
`RLIMIT_AS` is per process); hidden directories are writable private tmpfs; `RLIMIT_NPROC` does not
bind root. `--allow-exec` / `allow_exec=True` is still required, and without working isolation
nothing runs (INVALID); there is no unisolated fallback.

## B. Python SDK (`sdk/`, package `rlt-sdk`, module `rlt_sdk`)

Placement: a separate package directory inside rlt-rv. It reuses rlt-rv's Python (canonical
digest, comparative engine, sandbox), adds no new repository, and keeps its own version. The
RLT kernel is not duplicated: every verdict comes from the pinned `rlt` executable.

```python
from rlt_sdk import RLT
rlt = RLT()                                   # context: NAT-DEC, PEANO-ARITH, unconditional (explicit, reported)
rlt.prove("30 = 2 × 3 × 5")                   # VERIFIED; discovery PROVED; replay REPRODUCED
rlt.prove("∀x. 1 + x = x + 1", convention="NAT-LOGIC", axiom_set="ROBINSON-Q",
          assumptions=[("comm", "∀x. ∀y. x + y = y + x")])   # ESTABLISHED_UNDER_ASSUMPTIONS
rlt.verify(statement, "proof.rlt"); rlt.audit("claim.json"); rlt.verify_result("audit.json")
rlt.compare("experiment.json", "out/", allow_exec=True)
```

Supported: explicit conventions, axiom sets (pins read from the identified checkout) and
assumptions; bounded discovery within the prover's ceilings; independent certificate checking
(inlined with its SHA-256); versioned `rlt-claim/1`, `rlt-audit/1`, `rlt-rv/experiment/v1` and
`rlt-sdk/result/1`; comparative verification; structured results with open obligations and
separate mathematical/computational/physical evidence; executable and dependency identities;
per-process timeouts that kill the process group; typed process failures (`TIMEOUT`,
`PROCESS_ERROR`, `OUTPUT_ERROR`, `DIGEST_MISMATCH`). CLI `rlt-sdk` mirrors the API.

## C. Installation and diagnostics

`sdk/scripts/install.sh` (per user, no root): preflight with specific missing-dependency messages;
RLT fetched at the pin and verified; `cargo build --release --locked`; generated certificates
materialized with PyYAML and checked against their manifests (needed by `rlt deps --verify-lib`; a fresh
checkout otherwise fails it, a finding recorded in rlt `docs/RLT-SDK-001.md`); virtual
environment with rlt-rv and rlt-sdk; `install.json` with all identities; links in
`~/.local/bin`; `rlt-sdk doctor`. `uninstall.sh` removes the prefix and only links into it.
Offline: `--rlt-source PATH --cargo-offline --wheels DIR`.

| Installation test (new) | Result |
|---|---|
| Clean unprivileged user `rltuser` (fresh home, rustup-installed toolchain), RLT fetched from GitHub at `06763c7` | installed; doctor 11/11 OK, including the isolation sandbox |
| Same user, entire installation inside `unshare -rn` (no network): `--rlt-source`, `--cargo-offline`, `--wheels` | installed; doctor 11/11 OK; uninstall left nothing |
| RLT executable built by both installations | identical SHA-256 `7c1c1a259a6d226cfa4692349721f338dfaf71a7bbbf8989f5710f1898ce9994` (same host and toolchain; not a cross-host reproducibility claim) |
| `sdk/scripts/build-dist.sh` twice | byte-identical wheels: rlt_rv-0.4.0 `d6c0c11b…`, rlt_sdk-0.1.0.dev1 `c147b155…` (`SOURCE_DATE_EPOCH` = rlt-rv commit time; values depend on the commit built) |

Platforms: **Linux x86_64, Python ≥ 3.10** tested (3.13 here; 3.10 and 3.13 in CI). macOS and
Windows are untested and unsupported; comparative execution requires Linux user namespaces.

## D. Demonstrations (`rlt-sdk demo all --allow-exec`, no AI model)

| | Demonstration | Observed |
|---|---|---|
| D1 | proof of 30 = 2 × 3 × 5 | VERIFIED; discovery PROVED; independent replay REPRODUCED; digest verified in Python and by `rlt`; the same certificate supplied for checking: VERIFIED |
| D2 | rejected certificate (one step changed to 6 + 0 = 7) | NOT_VERIFIED; kernel REJECT |
| D3 | statement mismatch (valid proof of 2 × 3 × 5 offered for 3 × 2 × 5) | STATEMENT_MISMATCH |
| D4 | search exhaustion | x + y = y + x in ROBINSON-Q (true in ℕ, not provable without induction) and 30 = 2 × 3 × 7 (false) both NOT_FOUND_WITHIN_BOUNDS, mathematical NOT_ESTABLISHED, no refutation claimed |
| D5 | reproduced defect | wheel30 `spokes()` omits 29 on the baseline: REPRODUCED |
| D6 | correction on registered cases | DEMONSTRATED_ON_REGISTERED_CASES; universal correctness NOT_ESTABLISHED; SUPPORTED; digest equals the RV-004 reference |
| D7 | regression and negative controls | PRESERVED, DISCRIMINATING, ERRORS_DETECTED; without `--allow-exec` INVALID (nothing ran); tampered bundle INVALID; without RLT audits INCONCLUSIVE |
| D8 | separate evidence | mathematical ESTABLISHED, computational IDENTITY_VERIFIED (bytes only), physical UNESTABLISHED; conditional statement ESTABLISHED_UNDER_ASSUMPTIONS with the assumption left open |

35/35 checks MATCH (root workspace); 35/35 as the unprivileged user inside the acceptance.

## F. Consolidated acceptance: `sh sdk/scripts/acceptance.sh`

One procedure: identities → install from pinned sources into a temporary prefix → doctor
(offline) → SDK tests against the installation (16: 12 unit, 4 integration; 0 skipped allowed)
→ D1–D4, D8 (offline) → D5–D7 (isolated, offline; demo data identical to
`examples/rv004-synthetic`) → determinism → negative controls (modified RLT refused with exit 6;
`--allow-unpinned` labelled UNPINNED; missing executable diagnosed with a build instruction;
forged audit status rejected; comparison without authorization INVALID) → uninstall leaves nothing.

New result as `rltuser`: **SDK ACCEPTANCE: PASS (13 checks)**, 16 SDK tests, 23/23 mathematical
and 12/12 comparative demonstration checks MATCH, result digest stable across runs.

Full release replay (all four, in order):

```sh
# RLT (checkout of rlt-sdk-001 or 06763c7; Lean optional with RLT_ALLOW_NO_LEAN=1)
sh scripts/agent-001-acceptance.sh origin/main
sh scripts/ag-f02-negative-controls.sh                     # rlt-sdk-001 only
# RLT-RV (rlt-sdk-001), with built checkouts of rlt 58f1d40 and 5b89f97
RLT_RV_RLT_ROOT=… RLT_RV_AUDIT_ROOT=… sh scripts/replay.sh
RLT_RV_RLT_ROOT=… RLT_RV_AUDIT_ROOT=… PYTHONPATH=src python3 -m unittest tests.test_replay -v
sh sdk/scripts/acceptance.sh                               # as an ordinary user
```

### CI on the new branches

| Run | Commit | Jobs | Result |
|---|---|---|---|
| rlt-rv 49207393858 | `d2f736c` | replay 3.10/3.13 success; **sdk-acceptance 3.13 failure** | a clean runner lacks PyYAML, which RLT's certificate generators import; the installer stopped |
| rlt-rv 49208458734 | `e5f46ae` | replay 3.10, 3.13; sdk-acceptance 3.10, 3.13 | **all success** (SDK ACCEPTANCE PASS, 16 SDK tests, 35/35 demonstration checks, isolation sandbox OK) |
| rlt 49207241228 | `5c16760` | fmt, clippy, Lean, `verify.sh`, GDT comparison | in progress at the time of writing (the same pipeline passed on `06763c7`, run 49196376180) |

The fix: the installer takes PyYAML from the chosen Python, else installs it into the SDK's
virtual environment (from `--wheels` when offline), else skips the generated library
certificates with a note; verified locally with a Python that lacks PyYAML. On the runner the
RLT executable hash was `d9c68f13…`, different from this workspace's `7c1c1a25…`: executable
identity is per build host, which is why the installer records it rather than pinning it.

## Remaining limitations

- Developer preview: no PyPI package, no prebuilt binaries (RLT is built from pinned sources);
  installation needs Rust, git and Python with venv.
- Lean replay is not part of the SDK; it stays in RLT's `scripts/verify.sh` and CI.
- Comparative execution: trusted fixtures only (above). Linux only.
- Digests are content identity, not authentication; `environment` (RLT commit and executable
  hash) is outside both result digests.
- Claim references (definitions, artifacts) are paths inside the RLT checkout, as `rlt-claim/1`
  specifies; certificates are inlined by the SDK and may be anywhere.
- RLT statements use plain characters other than `"` and `\`, one claim per request.
- The RV-004 audit pin stays `5b89f97`; the SDK's use of `06763c7` reproduces the RV-004
  reference digest but is an SDK result, not a re-pin of RV-004.
