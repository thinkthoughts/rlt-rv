# RLT-RV-CI-001 — CI separation, preservation and executable-identity regression

Date: 2026-12-27. Status: REGISTERED / NOT_RUN. This registration authorizes planning; the next developer candidate is separate from historical acceptance and requires review before independent acceptance, promotion or deployment.

## Immutable inputs and observed failures

- Development base: `87bf1c5870de9cd3342de43b2494fa4511baeb71` (tree `1ff4ccba67c4ddcd4eabe613d36d957daa746a99`), on `rlt-oxi-003-registrations`. The triggering commit adds only `docs/RLT-OXI-HTT-001-UPSTREAM-ISSUE.md` (14 lines).
- [Replay run 52158001343](https://github.com/thinkthoughts/rlt-rv/actions/runs/52158001343); Python 3.10 and 3.13 core replay PASS. SDK 3.13 FAIL, SDK 3.10 cancelled (not PASS); SDK-002 FAIL (34 PASS, 2 FAIL, 0 NOT_RUN; W08). SDK 3.13 ran 139 tests, 9 errors, 3 skips. Synthetic executable tests in `sdk/tests/test_sdk004b.py` receive `IdentityError` because an alternate executable does not match the installation manifest's binary digest.
- [Studio run 52158001395](https://github.com/thinkthoughts/rlt-rv/actions/runs/52158001395); both matrix jobs and consolidated job FAIL. Inspected 3.13 matrix reports 24 PASS, 1 FAIL, 1 intentionally NOT_RUN; consolidated 25 PASS, 2 FAIL, 0 NOT_RUN (S07). Nested SDK-003 G1 and G6 FAIL. Logs document preservation failure and functional gates separately.
- Read-only comparison of complete Git trees confirms current source differs from the SDK-003, SDK-002 and Studio historical baselines (including SDK client and RLT-RV adapters). Studio's historical additive-scope gate also rejects later research documentation. These are valid historical gate failures on an inappropriate revision, not evidence of a new proof failure or authorization to relax gates.
- Both workflow files use `on: [push, pull_request]`. At observation, the most recent 20 listed workflow runs were failures across ten registration-branch commits, two workflows per commit. Do not claim all failures share identical causes without checking their records.
- Default branch `main` is `8f463cfb180599a73777a16921a3428f5dd250fd` and its Git tree has no .github/workflows. It is a separate roadmap/backlog history; do not overwrite, force-push, merge or redefine main here.

Existing accepted evidence must remain intact:

| Historical procedure | Frozen accepted candidate | Record |
|---|---|---|
| SDK-003 | f4669d152f37c38148eb3c63d69d9adda66cc3c5 | [VPS record](RLT-SDK-003-INDEPENDENT-ACCEPTANCE.md) |
| SDK-002 Correction 001 | 2fb24b8c2b3150ac612f8886c04bb2c77f4a9919 | [VPS record](RLT-SDK-002-CORRECTION-001-INDEPENDENT-ACCEPTANCE.md) |
| Studio-001 | 241163b5f8a4fb061cb9563ab1cac1ae757a6087 | [VPS record](RLT-STUDIO-001-INDEPENDENT-ACCEPTANCE.md) |
| SDK-004B Correction 001 | d620b0badf15be5f614a8456dcaad881ba2bc4e8 | [VPS record](RLT-SDK-004B-INDEPENDENT-ACCEPTANCE.md) |
| SDK-004C Correction 001 | 59a69fb58921a924491b4fefa4c448f4a4f4c8ed | [VPS and archive verification](RLT-SDK-004C-INDEPENDENT-ACCEPTANCE.md) |

[SDK-004B registration](RLT-SDK-004B-REGISTRATION.md) already requires historical procedures to run on their original pinned checkouts and separate candidate-specific procedures. CI-001 operationalizes that distinction. Historical evidence is not re-adjudicated by this registration.

## Scope and required gates

Before implementation, freeze the exact control roster, expected dispositions, source/path trigger inventory, historical pin and tree map, and evidence layout in a versioned supplement. For each gate report PASS, FAIL, NOT_RUN or BLOCKED with observed exit and evidence; no missing control may be treated as PASS.

| Gate | Required evidence |
|---|---|
| CI00 — Baseline | Verify exact base commit/tree, clean checkout and original workflow blobs; reproduce the installed-manifest synthetic identity failure using a pinned real checkout and explicit stand-in; record real-kernel and report-protocol behavior. Reproduce historical gate refusal on current candidate without rewriting history. |
| CI01 — Fixture integrity | Fix only synthetic report-test harness usage. Stand-ins must be explicitly non-pinned or isolated in a test-specific, truthfully labeled setup; no installation-manifest forgery, production bypass, weakened default strictness or suppressed errors. Test that strict rejects a substituted executable and that default genuine installed executable remains PINNED. If explicit non-strict is used, prove UNPINNED identity remains visible and cannot satisfy pinned acceptance. Require all seven malformed/contradictory report subcases, interrupted process, timeout, exploratory/valid reports and genuine ACCEPT/REJECT controls; retain the exact full test roster and skips. |
| CI02 — Historical preservation | Use distinct detached checkouts at the five frozen candidate SHAs above with verified tree, clean status, toolchain/source pins, explicit backend presence/absence and separate outputs. Use unmodified historical scripts from those revisions, including nested procedures and their own preservation gates. No rebaselining, flag to skip required historical checks, checkout of branch tip under a historical label or revision substitution. Record every per-revision result; failure/incomplete remains visible. |
| CI03 — Current regression | Separate candidate-specific checks from historical acceptance; at minimum replay on Python 3.10/3.13, full relevant SDK and RV test suites, installed SDK with verified identity, absent/named-present genuine backends and Studio functional/browser controls where applicable. Preserve RV004 digest `7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63`, registered legacy behavior, evidence distinctions and controls. Map each legacy gate to historical or current lane and identify intentional coverage differences. No false green for unexecuted mandatory work. |
| CI04 — Trigger separation | Event/path truth table: docs-only registration/record commits must not automatically build expensive checker matrices; product code, test, fixture, spec, pin, packaging, acceptance-script and workflow changes must select relevant current jobs. Treat ambiguous/mixed paths conservatively. Preserve explicitly requested full historical/current execution and mandatory status semantics; validate GitHub Actions availability on the actual target branch (manual dispatch may depend on default-branch workflow installation). No broad disabling of Actions, blanket continue-on-error, hidden required checks or default-branch overwrite. Test docs-only, source-only, mixed change, policy/pin, workflow, PR, new branch and explicit full-run cases, including failure propagation. Use bounded concurrency only if cancellation is recorded as not accepted. |
| CI05 — Environment/evidence | Pin or record runner OS, Python, Rust, source, actions and backend identities; do not assert cross-host binary equivalence from source equality. Record baseline/candidate commit/tree, directly observed stage outcomes, logs, test counts/skips, path decisions and evidence manifests; verify the manifest and negative controls for missing/altered evidence. Keep CI and developer observations distinct from independent VPS acceptance. |
| CI06 — Integration and handoff | Provide reproducible developer and independent VPS commands; actual hosted workflow evidence on a safe candidate branch for relevant cases where possible; record any unavailable live execution distinctly. Compare CI run selection and elapsed times against baseline without treating reduced coverage as an improvement. Record blast radius, preserve all original evidence; no permanent install, package publication, upstream PR, deployment or main promotion. |

Overall status: PASS only if all mandatory controls and gates execute successfully, FAIL for observed failed required controls, INCOMPLETE for missing or unexecuted required controls; documented refusal/usage exit 2. Retain original failures. An explicit docs-only CI skip on the registration commit is not a test, not a PASS, and authorized only to avoid re-triggering the already identified expensive jobs before the candidate exists.

## Developer boundary

Branch `rlt-rv-ci-001` only, based on the pinned registration branch revision. No edits to accepted branches, `main`, research results, accepted scripts/records, proof semantics, backend identities, independent acceptance status, or permanent installations. A developer candidate may modify current test harness and orchestration only; production changes require a separately justified registration amendment. Publication of the candidate with evidence for review does not imply independent acceptance.

Next: approve this registration and freeze the detailed CI00–CI06 control supplement; then produce a candidate on this branch, run developer checks and provide the independent VPS replay command. Main promotion is a separate decision, not part of CI-001.
