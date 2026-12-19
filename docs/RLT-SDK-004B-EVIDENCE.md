# RLT-SDK-004B — Developer candidate and evidence

Recorded 2026-12-18 on branch `rlt-sdk-004b-integrity` under [the registration](RLT-SDK-004B-REGISTRATION.md) (`c3034f0`) and its [supplement](RLT-SDK-004B-CONTROLS.md) (`6977ece`, amendments 001 and 002).
Status: **DEVELOPER CANDIDATE — STOPPED FOR REVIEW BEFORE INDEPENDENT VPS ACCEPTANCE.** Developer runs only; nothing here is an independent verification. No merge, deployment, package publication, permanent installation or SDK-004C work.

## Pinned candidate

| | |
|---|---|
| Candidate commit | `7a8995458ecfb1ea82395f7957c80b82ac7b8659`, tree `6f8a9429b6e7b984c9205a8c7ef6e060e4e5b364` |
| Base | `4705bbb` (004A addendum 001); registration `c3034f0`; supplement `6977ece` |
| Release labels | `rlt-rv` 0.4.0+sdk004b (`rlt_rv.__version__` stays 0.4.0, the evidence version); `rlt-sdk` 0.1.0.dev4 (depends on `rlt-rv==0.4.0+sdk004b`); `rlt-studio` 0.1.0.dev2 (depends on `rlt-sdk==0.1.0.dev4`) |
| Accepted artifacts untouched | dev3 / dev1 lineage, its branches and records, `main`, `rlt-sdk-004-audit`, permanent installations |

Commits on the branch after the registration: `6977ece` supplement (before implementation) → `366813b` first candidate → `b0839ec` amendment 002, procedure controls, first-run evidence → `7a89954` procedure-control fixture fix (no change to code under test; the pinned candidate) → evidence commit (adds `mutants.sh`, run records and this document under the registered evidence paths only).

## The five corrections

| Gate | Change | Where |
|---|---|---|
| B1 | One strict reader (`rlt_rv.strictjson`): duplicate keys at any depth → `JSON_DUPLICATE_KEY`; NaN, ±Infinity and overflowing numbers → `JSON_NONFINITE`; finite non-integers stay legal. The error subclasses `json.JSONDecodeError`, so every existing malformed-JSON handler also handles it. Applied to every RLT-RV ingress reader: registries, submissions, adapters, cached results, reconciliation, compliance (finding `COMPLIANCE_DUPLICATE_KEY`, no claims), RV-004 assessments, RLT audit/explain output, outcome documents, backend provenance and reports, Lean exports, correspondence outcomes (amendment 001). Remaining non-strict sites are a registered inventory of exceptions (control B1-17). | `strictjson.py`, `util.py`, `adapters.py`, `compare/`, `outcome_report.py`, `engines/builtin.py`, `backends/*`, `correspondence/compare.py` |
| B2 | `rlt-rv reconcile --expect-requirements SHA256 [--expect-checks SHA256]`: each registry read once, checked, strictly parsed and validated, then served from that snapshot for the whole reconciliation; refusals (`ROSTER_PIN_MALFORMED`, `ROSTER_ABSENT`, `ROSTER_MISMATCH`, `ROSTER_INVALID`, exit 2) happen before validation, execution or cached reuse. A pinned reconciliation records `roster_binding` (BOUND or PARTIAL, expected and observed digests, scope); an unpinned one is byte-identical to the baseline's. | `reconcile.py`, `workspace.py`, `cli.py`, `report.py` |
| B3 | A command or Lean check ended by a signal is BLOCKED ("interrupted by SIGKILL (exit -9)"), with `{"process": {"exit", "signal"}}` in the run's evidence; the log keeps `--- exit -9`. Decision tables unchanged. | `engines/builtin.py` |
| B4 | Opt-in `--verdict-exit` on `reconcile` and `report`: VERIFIED 0, FAIL 1, INCOMPLETE 3, refusal 2. `report` recomputes the overall verdict from the reconciliation's rows and gates first and refuses (`RESULT_UNKNOWN`, `RESULT_INCONSISTENT`, `RESULT_MALFORMED`) before writing anything. Legacy exits unchanged. | `report.py`, `cli.py` |
| B5 | `RLT.check` takes a verdict only from exactly one report for the requested file, with exactly one verdict line, a recognised verdict, and agreement with the exit status (0 ACCEPT, 1 REJECT, 2 MALFORMED, 4 EXPLORATORY); otherwise `OUTPUT_ERROR` with a `detail`. Native report and stderr kept. `CheckResult` gains a trailing `detail` field. | `sdk/.../client.py`, `results.py` |

Source diff base..candidate (code, tests, metadata): 24 files, +333/−47 in the first candidate; the remaining commits add procedure, controls and evidence only.

## Consolidated developer run

`scripts/sdk004b-acceptance.sh` on a fresh clone of the candidate, with the three pinned RLT checkouts built here, the optional backends built here from their pins, and a Playwright test browser.

**Binding run on `7a89954`: overall PASS (exit 0), 24 of 24 registered stages passed**, none unavailable or missing. Derived by `check.py summarize` from the stage records (`runs/run-3-7a89954/summary.json`). Candidate controls 68/68 PASS; baseline controls 61/61 PASS with 7 not applicable.

| Stage | What it established |
|---|---|
| B0-IDENTITY | ancestry (base, registration, supplement, 004A, accepted candidates); registration unchanged; supplement only appended; every original control and expectation unchanged, additions only by recorded amendments; clean tree |
| B0-INVENTORIES | 004A inventory (pinned `2f5474d8…`, 18/18) and addendum inventory (59/59) |
| B0-KERNELS | RLT `06763c7`, `58f1d40`, `5b89f97`: pinned commits, clean trees; executable digests observed (no independent expectation supplied) |
| B0-BASELINE-* | baseline installed from `c3034f0` (rlt-rv 0.4.0+sdk003, rlt-sdk 0.1.0.dev3, rlt-studio 0.1.0.dev1; files equal the source); the 33 original probes reproduce the recorded 004A classes; all 61 applicable baseline controls reproduce the targeted defects as registered |
| B6-07, B6-04 | changed files equal the registered list; registered-unchanged trees, earlier documents and evidence, existing scripts, Studio source (except its version), outcome specification 1.0.0 and RV004 expectation untouched |
| B7-05, B7-06 | three wheels built twice byte-identically; fresh offline install (`--no-index`) from them, `pip check` clean, installed files equal the checkout; CLIs report the candidate labels |
| B1-B5 | all 68 candidate controls pass (registered tokens) |
| B6-01 | original probes: classes equal 004A except P-001, P-004, P-015, P-019 (→ HANDLED) and P-003 (→ PROBE_ERROR with the amendment-002 signature) |
| B6-02 | versioned probes: P-003/004B-1, P-006/004B-1, P-017/004B-1 as registered on both targets |
| B6-03 | `scripts/replay.sh` (unchanged) with the pinned kernels: formal artifacts and kernel check IDENTICAL, rlt-semantics VERIFIED, Euler 1747 workspace IDENTICAL and deterministic, RV004 assessment digest `7afbdb9f…` |
| B6-05 | arithmetic, evidence, lean and comparison workspaces made, frozen and packaged by the baseline: verified, recomputed byte-for-byte and inspected by the candidate |
| B6-06, B6-08 | legacy CLI records identical; interfaces a superset (only additions, all inside B1–B5) |
| B7-01…03, B7-07 | suites without backends: RLT-RV 278, SDK 120, Studio 52; no kernel skip; discovery proves absence |
| B7-08 | backends named-present: discovery proves identity; RLT-RV 278, SDK 120, Studio 58 with no backend or kernel skip |
| B7-04 | Studio browser suite, 11 tests, no skip |

**Earlier runs.** Run 2 on `b0839ec` (same code, before the procedure-control fixture fix) also passed 24/24 (`runs/run-2-b0839ec/`). **First run (`366813b`): FAIL**, kept under `docs/evidence/rlt-sdk-004b/runs/run-1-366813b/`. 23 of 24 stages passed; B6-01 failed on P-003, which led to amendment 002 (see the supplement). No code changed between the first candidate and the binding run.

**Procedure controls** (`docs/evidence/rlt-sdk-004b/procedure-controls.sh`, run against `7a89954`): **24 of 24 pass**, each at its intended check — usage and non-empty output refusals (2); partial runs (3); roster gaining a control outside an amendment, a weakened registered expectation, a missing control result, a failing control (1); a suite exiting nonzero or running zero tests (1); an unregistered probe class change (1); altered registered-unchanged file, unregistered file, uncommitted change, altered 004A evidence (1); reused kernel at the wrong commit, mismatching independent executable digest (1), matching digest (3, partial); and the summarizer deriving PASS/FAIL/INCOMPLETE from records, refusing duplicate, unregistered and contradicting stage records.

**Mutation controls** (`docs/evidence/rlt-sdk-004b/mutants.sh`, on copies of `7a89954`): the baseline already serves as the mutant with all five corrections removed (61 controls detect it). Five single-point mutants each remove one correction; every one is **DETECTED**, by exactly its gate's controls, and the unmutated copy passes the same controls:

| Mutant | Gate | Controls that fail |
|---|---|---|
| duplicate keys allowed in the strict reader | B1 | B1-01, B1-03, B1-06 |
| roster digest comparison removed | B2 | B2-01, B2-04, B2-05, B2-07 |
| signal-terminated check treated as completed | B3 | B3-01, B3-02, B3-03 |
| recorded verdict trusted without recomputation | B4 | B4-07 |
| report verdict not compared with the exit status | B5 | B5-08, B5-09 |

## Executable identity

| Executable | Observed here | Comparison |
|---|---|---|
| RLT `06763c7` and `5b89f97` | `e66a75a1…` | equals the SDK-002 cross-machine *reviewer* host; differs from that run's *developer* host (`d9c68f13…`). Cross-machine binary identity of the kernel is therefore not established in general; the source pins and clean trees hold |
| RLT `58f1d40` | `da49aee1…` | no independent expectation recorded |
| OxiLean (`201c32c`, Cargo.lock `7a4e22b0…`, rustc 1.97.0) | `f6b54318…` | equals the pinned informational reference `OXILEAN_REFERENCE_EXECUTABLE_SHA256` and the SDK-003 record |
| Nanoda pinned / patched candidate | `49091e5c…` / `76eee3f4…` | equal the SDK-003 records |

These comparisons are reported, not used to establish identity: no independently supplied expected digest was given to the procedure (`RLT_004B_EXPECT_SHA256_*`), and the 004A host-build override was not used.

## Blast radius

| Change | Who sees it | Effect on existing data and callers |
|---|---|---|
| B1 strict readers | every RLT-RV command and the SDK/Studio paths through `rlt_rv.backends`, `rlt_rv.compare`, `rlt_rv.correspondence` | A file with a duplicated key or nonfinite number, previously read last-wins, is now refused (CLI exit 2) or, for a reviewer compliance file, yields `COMPLIANCE_DUPLICATE_KEY` and no claims. Every committed fixture (84 JSON/NDJSON files) parses unchanged (B1-16); Euler, formal, RV004 and format-1 outputs are byte-identical (B6-03, B6-05); backend suites pass live (B7-08). Backend reports with duplicated keys now become the existing ERROR/BLOCKED outcomes |
| B2 roster pins | opt-in only | Without the options: reconciliation, matrices and assessment byte-identical (B2-10, B6-06). With them: one added top-level key `roster_binding`, one added report line |
| B3 interrupted checks | RLT-RV reconcile with command or Lean checks | A signal-terminated check moves from FAIL to BLOCKED (overall FAIL → INCOMPLETE when it was the only failure). New runs carry `evidence.process`, so their record digests include it; cached records from earlier runs keep theirs. SDK workspaces and RV-004 use other execution paths and are unaffected |
| B4 verdict exits | opt-in only | Legacy exit statuses unchanged (B4-03, B4-05, B6-06) |
| B5 `RLT.check` | direct callers of the public SDK method; no CLI, Studio or workspace path calls it | A run that previously read ACCEPT/REJECT from the exit status alone may now be `OUTPUT_ERROR`; `accepted` is false for it; `CheckResult` gains `detail` (trailing, defaulted) |
| Release labels | installations, workspace records written by the candidate (`sdk` fields), audit claims built by `RLT.claim` (`submitted_by` names the SDK version) | Workspaces written by dev3 verify and recompute unchanged under dev4 (B6-05). A claim built by `RLT.claim` names `rlt-sdk 0.1.0.dev4`, so its audit `result_sha256` differs from a dev3-built claim of the same statement; workspace audits use a version-free submitter and are unaffected. Studio's only changes are its version and its dependency pin (one test assertion names that pin) |

Not changed: formats `rlt-ws/*/1`, the verification-outcomes specification 1.0.0, decision tables and formal artifacts, RV-004 registry and runner, Studio UI, workflows, existing acceptance scripts, earlier evidence.

## Boundaries and limitations

- Developer runs in one cloud workspace (Linux x86_64, uid 0, Python 3.13 base and 3.10 development environments). No CI record: the commits carry `[skip ci]` because the existing workflows run earlier acceptance procedures whose preservation checks are, by design, specific to the accepted lineage; adding a workflow was outside the registration.
- The baseline is installed from the registration commit `c3034f0`, whose code equals the accepted dev3/dev1 lineage; the historical acceptance procedures themselves were not re-run.
- Running as uid 0, one sandbox test (RLIMIT_NPROC) skips itself; the replay-recursion guard skips six nested-replay tests inside the suites (they run inside `replay.sh`, B6-03).
- The supplement's prediction for P-003 was wrong and was amended after a run (amendment 002); the failing first run is preserved.
- Deferred, as registered: B6 (replay comparison fix), P-018, P-021–P-023, P-033, current-attempt semantics, SDK-004C.

## Independent VPS acceptance (instructions; not started)

On a clean host with git, Python ≥ 3.10, Rust 1.97.0, network access to GitHub, crates.io and PyPI:

```sh
git clone https://github.com/thinkthoughts/rlt-rv && cd rlt-rv
git checkout rlt-sdk-004b-integrity                          # the evidence commit; code as at 7a8995458ecf
git log --oneline -1 && git status --porcelain               # expect a clean tree
# optional, for B7-08: build the backends from their pins (as the CI workflow does) and export
#   RLT_SDK_OXILEAN_VERIFY, RLT_SDK_OXILEAN_PROVENANCE, RLT_SDK_NANODA_PINNED, RLT_SDK_NANODA_PATCHED
# optional, for independent executable identity: RLT_004B_EXPECT_SHA256_RLT / _RV / _AUDIT
sh scripts/sdk004b-acceptance.sh "$HOME/sdk004b-acceptance"    # 0 PASS, 1 FAIL, 2 refusal, 3 INCOMPLETE
```

Without the backends or a test browser the result is INCOMPLETE (3), never PASS. Compare `records/` and `summary.json` with `docs/evidence/rlt-sdk-004b/runs/run-3-7a89954/`; host-dependent fields (paths, timings, executable digests of host builds) are expected to differ and are reported, not judged.

## Evidence

| Path | Content |
|---|---|
| `docs/RLT-SDK-004B-CONTROLS.md`, `evidence/rlt-sdk-004b/controls-roster.json` | registered roster (84 controls, amendments 001–002) |
| `evidence/rlt-sdk-004b/controls.py`, `probes-004b.py`, `preserve.py`, `check.py` | controls, versioned probes, preservation helpers, record checks |
| `scripts/sdk004b-acceptance.sh` | consolidated procedure |
| `evidence/rlt-sdk-004b/procedure-controls.sh` | the procedure's own negative controls |
| `evidence/rlt-sdk-004b/runs/run-1-366813b/` | first run (FAIL on B6-01), preserved |
| `evidence/rlt-sdk-004b/runs/run-3-7a89954/` | binding run on the candidate: stages, summary, identities, records, control and probe results, manifest |
| `evidence/rlt-sdk-004b/runs/run-2-b0839ec/` | the second run (PASS), stages and summary |
| `evidence/rlt-sdk-004b/runs/procedure-controls-7a89954/` | procedure-control table and logs |
| `evidence/rlt-sdk-004b/mutants.sh`, `runs/mutants-7a89954/` | mutation controls and their results |
| `evidence/rlt-sdk-004b/SHA256SUMS` | inventory of this milestone's evidence |
