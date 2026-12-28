# RLT-RV-CI-001 — Control supplement 001

Frozen before implementation on registration commit e65cb530f8169a9e41f6bb40803b436f1d95d76c / tree 03ab720f2db699d8e7cc6566d0ca21dfdcb7aa6e. No execution or acceptance implied.

## Historical lanes (CI02)

| ID | Candidate SHA | Tree | Unmodified procedure |
|---|---|---|---|
| H03 | f4669d152f37c38148eb3c63d69d9adda66cc3c5 | 6f6303fdc3b3db39bc5757985a7d412dbaaff942 | scripts/sdk003-acceptance.sh |
| H02 | 2fb24b8c2b3150ac612f8886c04bb2c77f4a9919 | ee3d845524f7c1284df44801c56aebe80a3d75ce | scripts/sdk002-acceptance.sh |
| HS1 | 241163b5f8a4fb061cb9563ab1cac1ae757a6087 | 0249baa238f50579e89fb7200118ad5f7a6f8b71 | scripts/studio001-acceptance.sh |
| H4B | d620b0badf15be5f614a8456dcaad881ba2bc4e8 | 5c03de1ab89e5ef4b817aacd3bbec3e5f7fc1f91 | scripts/sdk004b-acceptance.sh |
| H4C | 59a69fb58921a924491b4fefa4c448f4a4f4c8ed | 4d5fc6bd1f74619908379237ed48744566dda67e | scripts/sdk004c-acceptance.sh |

Each requires strict SHA/tree/clean checkout checks, separate output, explicit backend identities and no partial-run overrides; nested procedures run as originally registered. For SDK-003, SDK-002 and Studio, preserve their own native gates/exits. For 004B/C provide named genuine OxiLean and both Nanoda variants, provenance, pinned kernels (or clean builds), and browser or native INCOMPLETE. Record native stage/seal and independently verify SHA256SUMS. A missing prerequisite or missing evidence is not PASS. No current-candidate historical acceptance invocation.

## Exact controls

| ID | Expected observation |
|---|---|
| B00 | Original registration base SHA/tree; original replay and Studio workflow blobs a30df8e9741fcdbb9e10aceffbe1451b44f567d7 and aa08c195226667455a41a5c5534a3c3106b8eb03; original CI logs retained; rerun baseline installed fixture failure when prerequisites available. |
| B01 | Historical preservation refusal reproduced by original comparison on current tree; no gate rewrite. |
| F01–F08 | Eight existing malformed-report subcases (the registration's count seven was an undercount): empty, truncated, two reports, two verdicts, accept/exit 1, reject/exit 0, other file, unknown verdict. Each OUTPUT_ERROR, detail nonempty, not accepted. |
| F09–F12 | Signal PROCESS_ERROR; timeout TIMEOUT; consistent exploratory EXPLORATORY; valid synthetic ACCEPT and captured stderr. |
| F13–F15 | Genuine kernel thirty ACCEPT, thirty-altered REJECT, absent MALFORMED. |
| F16 | Synthetic fixture root visibly UNPINNED on handle, strict construction refused, no manifest or checkout fabricated. Non-strict only on isolated synthetic root; CheckResult is a protocol observation, not an identity-bearing acceptance record. |
| F17 | Real installed executable PINNED; strict substituted executable rejected against actual installation manifest, with no execution. Source-checkout run without manifest is not evidence this control ran. |
| F18 | CheckResult interface fields preserved. |
| R01–R02 | Original replay with kernel and audit pins, Python 3.10/3.13, exact RV004 digest. |
| R03–R04 | Installed SDK full suite on both Python versions, backend-absent checks and explicitly named genuine-present checks with no extraneous skips; report actual counts. |
| R05–R06 | Current Studio functional and browser suites, genuine installed SDK and named backends, no required skips. |
| R07 | Full current-candidate integration, pin/legacy/output preservation; current test orchestration separate from frozen historical lanes. |
| T01 | Documentation-only change under docs (excluding evidence and executable/fixture files) selects no expensive current jobs. |
| T02–T09 | Source, tests, fixture, spec/pin, package, workflow, mixed docs/source, ambiguous paths select current jobs. |
| T10–T12 | PR, new branch or missing base, explicit full request; conservative selection, report decisions; manual dispatch availability checked (default branch absent). |
| T13 | Real failing required job remains failed; skipped/cancelled not accepted. |
| E01–E04 | Record host/tool/source identity, stage logs/exits and skips; manifest complete, mutation and missing-file refused. |
| E05 | Historical source scripts and protected product files unchanged; evidence/commit diff inventory. |
| E06 | Candidate branch replay commands and independent VPS instructions; hosted evidence is not independent acceptance. |

Path policy: favor conservative all-change selection except plain Markdown documentation under docs outside docs/evidence, with all non-Markdown files, evidence, root files, scripts, workflow changes and unknown paths triggering current checks. Use exact diff against event base (not just GitHub's limited path-list), fail open to executing checks when base missing or diff unavailable; no costly build on proven docs-only change. A small classification job may run for docs-only changes. Manual full execution must not misrepresent default-branch restrictions. No required check may infer an acceptance PASS from no selected jobs.

Developer delivery may be staged; every unexecuted required control is recorded NOT_RUN or BLOCKED, not implicitly PASS. If full replay unavailable in execution environment, retain partial evidence and issue independent VPS/hosted commands rather than weaken tests. No changes to protected production files or historical acceptance scripts.
