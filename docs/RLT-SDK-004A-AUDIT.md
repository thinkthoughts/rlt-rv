# RLT-SDK-004A — Requirements audit of the accepted SDK and Studio

Audit run 2026-12-18 under [the registration](RLT-SDK-004A-REGISTRATION.md) at `d699da748088a0f058a14ae51e098e3468f5d955`, on branch `rlt-sdk-004-audit`.
Status: **AUDIT COMPLETE — STOPPED FOR REVIEW.** Developer-side run; independent review and acceptance are later milestones.

## Executive summary

All twelve RV-DEV requirements were audited against the accepted lineage (Studio record `e3d413b`, Studio candidate `241163b`, SDK-002 correction `2fb24b8`). Thirty-three synthetic, domain-neutral probes ran against the unmodified code, beside fresh baseline runs of the three test suites with the pinned RLT kernels built here.

| Classification | Requirements |
|---|---|
| COVERED | RV-DEV-007 |
| PARTIAL | RV-DEV-003, 004, 005, 008, 009, 012 |
| CONFIRMED_GAP | RV-DEV-001, 002, 006, 010, 011 |
| NOT_ASSESSED | none |

Probe outcomes: 15 HANDLED (the code already meets the expectation), 12 DEFECT_REPRODUCED, 6 BOUNDARY, 0 skipped, 0 probe errors (Python 3.10, kernels present). A second run on Python 3.13 without kernels gave identical classes for every probe it could run and recorded the five kernel-dependent probes as SKIPPED.

The most consequential confirmed defects:

1. **A duplicated key in an RLT-RV checks registry drops a failing check and yields overall VERIFIED** (P-003). RLT-RV's JSON readers keep the last of duplicated keys; the SDK's reader already refuses them.
2. **A replaced roster turns an INCOMPLETE reconciliation into VERIFIED** with only a changed digest on record; nothing pins the roster independently (P-006).
3. **A check killed by a signal is an established FAIL** and can decide overall FAIL (P-015); **the rlt-rv CLI exits 0 for VERIFIED, FAIL and INCOMPLETE alike** (P-017).
4. **An SDK workspace stays SATISFIED, exit 0, with no reason, after its latest attempt ends in ERROR or TIMEOUT** (P-018); the failure is visible only in the attempts list.
5. **Replay compares stable fields by Python equality**: `true` equals `1` and a missing field equals the text `"(absent)"`, so a row can read REPRODUCED beside two different stable digests (P-021, P-022); reconciliation's type check stops at the top level (P-023).
6. **`RLT.check` accepts on exit status alone**, including an empty report (P-019); **a statement's source artifact is unbound**: with the registered source MISSING the obligation is SATISFIED and its evidence cites the anchor (P-033).

Proposed SDK-004B (smallest justified batch, five items, all additive or confined to the defect): strict JSON readers in RLT-RV; an independently pinned roster at reconcile; signal-terminated checks as BLOCKED; an opt-in registered exit mapping for the rlt-rv CLI; `RLT.check` reading its report. Details, controls and preservation boundaries: [RLT-SDK-004A-REMEDIATION-PLAN.md](RLT-SDK-004A-REMEDIATION-PLAN.md). The RV-DEV-006 design: [RLT-SDK-004A-SEMANTIC-POLICY-PROPOSAL.md](RLT-SDK-004A-SEMANTIC-POLICY-PROPOSAL.md).

## Audit gates

Audit-procedure results, reported separately from the coverage classifications. Self-assessed by the auditing run; Dan's review decides acceptance.

| Gate | Result | Evidence |
|---|---|---|
| A01 Pinned ancestry, planning records and accepted code preserved | PASS | `e3d413b`, `241163b`, `2fb24b8` are ancestors of the registration commit; base→registration diff is the registration file alone; BACKLOG/ROADMAP blobs `e18e128…`/`75e43d8…` at `b26006d` match; RLT built at `06763c7` with clean tracked files. This branch adds only new paths (`docs/RLT-SDK-004A-*.md`, `docs/evidence/rlt-sdk-004a/`). |
| A02 Exact twelve-ID roster | PASS | `matrix.json` holds RV-DEV-001…012 once each, with acceptance targets copied verbatim from the pinned backlog (asserted by the generator). |
| A03 Pinned mapping, reproducible probe records, honest limitations | PASS | `matrix.json` (code paths with line numbers at the baseline, tests, probes); `probes/probes.py`; `results/*.json`; `reproduce.sh`; limitations below. |
| A04 Verdict/exit and integrity boundary analysis; concrete reproducers | PASS | Sections "Verdict and exit boundaries" and "Integrity boundaries"; each confirmed defect has a probe ID runnable alone (`--only P-0NN`). |
| A05 Versioned semantic policy proposal with synthetic fixtures | PASS | Proposal document, fixtures F01–F20, open choices. |
| A06 Remediation plan, summary, machine-readable matrix, digest inventory; no unauthorized implementation | PASS | Plan document; this summary; `matrix.json`; `SHA256SUMS`. No accepted file changed; no merge, release, install or deployment. |

**Audit procedure: PASS (self-assessed, pending review).** A complete audit says nothing about the absence of further defects.

## Environment and baseline runs

Full identities: [`environment.json`](evidence/rlt-sdk-004a/environment.json). Linux x86_64 cloud workspace, uid 0, 2 CPUs; Python 3.10.20 (primary) and 3.13.18; rustc/cargo 1.97.0; the three RLT pins built here with `cargo build --release --locked`.

| Suite (fresh run, this audit) | Without kernels | With kernels | Remaining skips (reason) |
|---|---|---|---|
| RLT-RV `tests/` | 262 run, OK, 24 skipped | 262 run, OK, 12 skipped | OxiLean/Nanoda absent (4), nested replay recursion guard (6), RLIMIT_NPROC under uid 0 (1), extra Pythons (1) |
| SDK `sdk/tests/` | 116 run, OK, 21 skipped | 116 run, OK, 9 skipped | OxiLean/Nanoda absent (9) |
| Studio `test_server`, `test_workflows`, `test_backends` | 52 run, OK, 27 skipped | 52 run, OK, 2 skipped | OxiLean/Nanoda absent (2) |
| Studio `test_browser` (11 tests) | not run | not run | needs Playwright and a headless browser (network download) |

Skipped tests are not passes. The historical transcripts (36/36 SDK-002, 27/27 Studio) are prior evidence and were not re-executed as acceptance procedures. Logs: `evidence/rlt-sdk-004a/baseline/`.

Kernel build identity: `06763c7` and `5b89f97` both built to `e66a75a1…` here, equal to the SDK-002 cross-machine *reviewer* host and different from that run's *developer* host (`d9c68f13…`). Executable identity varies by host while the source pins hold (RV-DEV-005).

## Requirements matrix

Acceptance targets are verbatim from the pinned backlog. Full code/test mapping and rationale: [`matrix.json`](evidence/rlt-sdk-004a/matrix.json). Probe records: [`results/probe-results.json`](evidence/rlt-sdk-004a/results/probe-results.json).

| ID | Acceptance target (verbatim) | Verdict | Probes (class) | Basis and actionable gap |
|---|---|---|---|---|
| RV-DEV-001 | Duplicate IDs cannot mask failure; order-independent negative fixtures | **CONFIRMED_GAP** | P-001 D, P-002 H, P-003 D, P-004 D, P-005 H | Duplicate claims are order-independent and block VERIFIED; the SDK refuses duplicate keys. RLT-RV's `util.load_json` keeps the last duplicated key: a masked failing check reaches VERIFIED (P-003). Gap: strict JSON for every RLT-RV reader. |
| RV-DEV-002 | Missing, extra and self-declared requirements cannot yield full acceptance | **CONFIRMED_GAP** | P-006 D, P-007 H, P-008 B | Excess and substituted claim IDs block via G5. The roster is replaceable after the fact and nothing compares it with an independently registered one (P-006); a replay adopts the developer's required flags (P-008). Gap: expected-roster pin; roster-bound replay. |
| RV-DEV-003 | Every PASS references contained, digest-verified evidence; missing or altered artifacts rejected | PARTIAL | P-009 H, P-010 B, P-011 B, P-012 H | Tampering, altered caches and forged saved results are detected or labelled; the SDK checks an external manifest digest. RLT-RV's post-import pin lives inside the editable workspace (P-010); a rehashed cached PASS row reads VERIFIED_PASS while G8 blocks the overall (P-011). |
| RV-DEV-004 | Valid-looking output with nonzero exit, timeout or partial execution cannot pass | PARTIAL | P-013 H, P-014 H, P-016 H, P-019 D, P-020 H | Engine and audit paths refuse nonzero exits, timeouts, kills, garbage and truncation. Confirmed defect confined to the public `RLT.check`: exit 0 with no report is ACCEPT (P-019). |
| RV-DEV-005 | Versioned dependency identities, hashed locks where feasible, documented environment differences | PARTIAL | P-029 H | Source, toolchain and lockfile pins are explicit; host differences are recorded. Build backend, CI actions, runner image and test browser lack hashed locks; executable digests are recorded, never compared with a reference; no single inventory. |
| RV-DEV-006 | Separate integrity, byte identity and semantic equivalence; independently registered versioned policies, strict typed comparators and negative fixtures; unknown differences fail closed; preserve prior policy verdicts and execution observations | **CONFIRMED_GAP** | P-021 D, P-022 D, P-023 D, P-024 H | Strict parse precedes comparison; top-level types are exact. No policy identity exists; replay equates `true`/`1` and uses an in-band sentinel; nested types are loose. Design: proposal document. |
| RV-DEV-007 | Reject duplicate entries, traversal, symlink escapes and mismatched hashes | COVERED | P-025 H, P-026 B, P-027 H | Every hostile archive and package refused, nothing left behind; checksum conflicts are errors. Observations: cited evidence outside every checksum list is info-only; tar members bounded by total size rather than ratio. |
| RV-DEV-008 | Explicit scoped author readings, assumptions, disagreements and provenance without upgrading proof verdicts | PARTIAL | static only | Non-upgrade holds by construction (decision tables, `proof_status: NONE`, `inherited_verdicts: NONE`). Readings are free text with an unsigned operator string; no schema for scope, assumptions, disagreements or provenance. |
| RV-DEV-009 | Pinned backend identity, reproducible runs and per-backend verdicts including unsupported and timeout | PARTIAL | P-028 B | Per-engine cells with UNSUPPORTED/TIMEOUT/NOT_RUN, PATH isolation and provenance agreement are implemented and tested historically. Identity rests on self-attested provenance; the pinned reference digest is unused. Live backends not re-executed here. |
| RV-DEV-010 | Registered exit/verdict mapping and end-to-end regression coverage for missing prerequisites and failures | **CONFIRMED_GAP** | P-015 D, P-017 D, P-018 D | SDK, workspace and replay exits are registered. rlt-rv CLI exits 0 for every verdict; a signal kill is FAIL; a failed latest attempt leaves SATISFIED/exit 0 with no reason. |
| RV-DEV-011 | Pinned source anchors, statement identities, correspondence scope and explicit unresolved mappings | **CONFIRMED_GAP** | P-032 B, P-033 D | Statement identity is bound; source fidelity is labelled NOT_ESTABLISHED; correspondence scope is bounded. Locators are never resolved and no unresolved-mapping record exists; the source artifact is unbound (MISSING source, SATISFIED obligation). |
| RV-DEV-012 | Separate claimed and independently verified requirements; incomplete coverage cannot yield full verification | PARTIAL | P-030 H, P-031 H, P-008 B, P-033 D | Claimed vs established separation and scope-limited replays hold. Coverage follows a replaceable or developer-declared roster, and a MISSING required artifact leaves the overall satisfied. |

Probe classes: H HANDLED, D DEFECT_REPRODUCED, B BOUNDARY.

## Confirmed defects and reproducers

Each reproducer runs alone: `python -I docs/evidence/rlt-sdk-004a/probes/probes.py --out OUT.json --only P-0NN [--rlt-root BUILT_RLT_AT_06763c7]`.

| Probe | Requirement | Reproduction (synthetic) | Observed | Expected |
|---|---|---|---|---|
| P-001 | 001 | compliance.json claim `{"status":"FAIL","status":"PASS"}` | claim recorded PASS, no finding | refused as ambiguous |
| P-003 | 001 | checks.json naming `R-1` twice: failing check, then passing check | import exit 0; one check kept; R-1 VERIFIED_PASS; overall **VERIFIED** | registry refused |
| P-004 | 001 | requirements.json `"mandatory":true,"mandatory":false` | import exit 0; R-1 registered optional | refused |
| P-006 | 002 | R-1 checked, R-2 unchecked → INCOMPLETE; `import requirements --replace` with R-1 only | overall **VERIFIED**; only `requirements_sha256` changes; no expected-roster option | substituted roster refused or reported |
| P-015 | 010 | command prints `RESULT PASS`, then SIGKILLs itself; reviewer claims FAIL | run FAIL (`exit -9`); VERIFIED_FAIL; overall **FAIL**; CLI exit 0 | interrupted → BLOCKED, overall INCOMPLETE |
| P-017 | 010 | three workspaces reaching VERIFIED, FAIL, INCOMPLETE | `reconcile`, `reconcile --strict`, `report` all exit 0 | registered distinct exits |
| P-018 | 010 | OP-005 workspace: run-0001 COMPLETED; run-0002 ERROR, run-0003 TIMEOUT (fault injection) | SATISFIED from run-0001, reasons `[]`, overall exit 0 | current failed attempt surfaced; old verdict kept |
| P-019 | 004 | `RLT(root_at_pin, "/path/to/script exiting 0 silently").check(file)` | ACCEPT, report 0 bytes; identity "pinned" | OUTPUT_ERROR |
| P-021 | 006 | `_fields({"flag":true,"count":0}, {"flag":1,"count":false})` | no differences; stable digests differ | TYPE_MISMATCH |
| P-022 | 006 | `_fields({}, {"note":"(absent)"})` | no differences | MISSING vs value |
| P-023 | 006 | OP-005 expect `checksums.unparsed_lines: false`; observed `0` | SATISFIED | CONTRADICTED |
| P-033 | 011 | OP-001 with `source` anchor; source artifact never acquired | source MISSING; obligation SATISFIED; overall exit 0; evidence cites the anchor without status | source identity bound and reported |

## Verdict and exit boundaries (A04)

- **Subprocess → engine run.** `CommandEngine`/`LeanEngine`: timeout and start failure → BLOCKED; exit ≠ expected → FAIL, including negative codes from signals (P-015). `RltEngine`: exactly one parsed report and exit agreement required. SDK `_process.run`: process-group kill, `failed_to_run` covers signals.
- **Adapter → result.** SDK `audit`: digest and `exit` agreement, else DIGEST_MISMATCH; garbage/truncated → OUTPUT_ERROR; signal → PROCESS_ERROR (P-020). SDK `check`: exit status only (P-019). OxiLean adapter: report/exit agreement tested.
- **Reconciliation.** RLT-RV: first-match tables (kernel-checked) give FAIL vs INCOMPLETE through G2 vs G3–G8; a contradiction plus incomplete coverage stays INCOMPLETE. SDK workspace: latest definite attempt with all attempts kept; disagreeing definite attempts → UNRESOLVED; a later non-definite attempt leaves the verdict as is (P-018).
- **Package replay.** DIFFERS 1, INCOMPLETE 3, REPRODUCED → reviewer's overall exit; contradiction forces 1; a reproduced negative stays negative (tested).
- **CLI.** rlt-sdk: 0/1/3/5/64 registered and tested. rlt-rv: `reconcile`/`report` 0 regardless of verdict; `validate` 1 on errors; refusal 2 (P-017).
- **Studio consumer.** Shows the recorded overall status and the latest run's per-obligation executions table; for P-018 the ERROR appears in the run table while the obligation row reads SATISFIED.
- **Historical vs current.** Recorded success (an earlier COMPLETED attempt, a cached record) is kept apart from current execution by provenance labels in RLT-RV (`executed`/`cached`/`stale`, G8) and by the attempts list in the SDK; only RLT-RV turns the distinction into a gate.

## Integrity boundaries (A04)

Integrity, authenticity and replay are distinct throughout the code's own texts ("equal digests mean equal bytes; they show neither authorship nor truth, and replay no proof"). The audit found:

- **Holds:** import manifests and tree digests re-hashed on validate (P-009); SDK evidence chain, execution records, native documents and freeze manifest recomputed on read, with an optional external manifest digest; saved results labelled `CONSISTENT` + `proof_replay: NOT_RUN` (P-012); cached records labelled `authenticated: false` and kept from VERIFIED by G8 (P-011).
- **Internal-only pins:** a consistent rewrite of an RLT-RV import record passes validation (P-010); a checksum shows bytes only, never the operator. Checksums in this audit's `SHA256SUMS` likewise identify files and authenticate nobody.
- **Executables:** RLT is identified by source commit and clean tree; an explicitly given executable is accepted with its digest recorded (P-019/P-020 identity note). OxiLean is identified by a provenance file that the build itself writes (P-028).

## RV-DEV-006 audit hypotheses (registration step 4)

| Hypothesis | Result |
|---|---|
| Replay compares stable fields | Confirmed: `package._fields` over `{native, **stable}`; host fields reported, never judged. |
| Reconciliation uses the latest definite attempt while keeping attempts | Confirmed: `definite[-1]`; all attempts listed; disagreeing definite attempts → UNRESOLVED (tested). |
| Missing-value and type-equality ambiguity | Confirmed: P-021 (bool/int), P-022 (sentinel), P-023 (nested). Top level exact (P-024); null vs missing distinct. |
| Unsuccessful subsequent executions | Confirmed as a reporting gap: P-018. Observation retention holds; current-run acceptance is undistinguished. |
| Previous verdicts preserved | Reconciliations are added beside earlier ones (`results/reconciliation-NNNN.json`), never replaced; any comparison change must keep format-1 recomputation (plan, preservation boundaries). |

## Limitations

- This is a developer-side run by the auditing session; it is no independent verification of the SDK, and its own probes are not independently verified either.
- Optional OxiLean and Nanoda backends were absent: their tests are recorded as skipped, and RV-DEV-009's live behaviour rests on historical evidence. Studio browser tests (11) did not run.
- RV-DEV-008 was assessed by static inspection only. Wheel reproducibility (RV-DEV-005) was not re-executed.
- P-018 uses in-process fault injection (`ops._inventory` replaced for one run) to produce ERROR and TIMEOUT attempts; P-019/P-020 use substitute executables with the genuine pinned checkout as root. Both are audit instruments and change nothing on disk outside temporary directories.
- The probe harness was iterated during the audit: two construction errors in the harness itself (an invalid artifact role and a wrong constructor keyword) were corrected, and P-011, P-015 and P-017 were sharpened (classification of the row label; FAIL claims to reach overall FAIL). The recorded results come from the final harness, run in full three times: Python 3.10 with kernels, 3.13 without kernels, and `reproduce.sh` from a fresh 3.13 environment with kernels (`results/reproduce-check.log`: outcomes identical to the recorded run).
- Running as uid 0 makes one sandbox test (RLIMIT_NPROC) skip itself.

## Deliverables (new paths on this branch)

| Path | Content |
|---|---|
| `docs/RLT-SDK-004A-AUDIT.md` | this summary, gates, matrix, reproducers, boundaries, limitations |
| `docs/RLT-SDK-004A-SEMANTIC-POLICY-PROPOSAL.md` | RV-DEV-006 design and fixtures F01–F20 (A05) |
| `docs/RLT-SDK-004A-REMEDIATION-PLAN.md` | ordered SDK-004B batch, deferrals, preservation boundaries (A06) |
| `docs/evidence/rlt-sdk-004a/matrix.json` | machine-readable requirements matrix |
| `docs/evidence/rlt-sdk-004a/environment.json` | environment, pins, executable digests |
| `docs/evidence/rlt-sdk-004a/probes/probes.py` | probe harness (synthetic fixtures, temporary directories only) |
| `docs/evidence/rlt-sdk-004a/results/` | probe results (3.10 + kernels; 3.13 without kernels), console logs, and the `reproduce.sh` check |
| `docs/evidence/rlt-sdk-004a/baseline/` | test-suite logs of this audit |
| `docs/evidence/rlt-sdk-004a/reproduce.sh` | one-command reproduction from a clean checkout |
| `docs/evidence/rlt-sdk-004a/SHA256SUMS` | digest inventory of everything above |

Nothing else changed: no source, test, schema, workflow, historical record, backlog entry or main-branch file. Stopped for Dan's review.
