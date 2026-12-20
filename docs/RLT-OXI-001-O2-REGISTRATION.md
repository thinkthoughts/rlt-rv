# RLT-OXI-001 O2 — Registered same-export comparison (registration 001)

2026-12-20. Registered before any O2 implementation or live comparison. O1/O1-F01 [independently accepted](RLT-OXI-001-O1-ACCEPTANCE.md) at source candidate `593b31d80ad12a246043ac2abe80a32040ee0778`, tree `f1caba4cb1d55a52ba8be5ecd2e59f9649043902`. Closeout commit `2a5274f14230946d71da2e9a8903a5619c66da9e`. This implements the O2 gate in the [integration registration](RLT-OXI-001-INTEGRATION-REGISTRATION.md); not the proposed broader O3 adversarial study.

## 1. Freeze the comparison corpus

The [machine-readable corpus and roster](evidence/rlt-oxi-001-integration/o2/corpus.json) were generated from the accepted source's tracked NDJSON paths using its export reader, without executing any checker. Roster commit `4426ccbc54c3877b68a74e21bfd4c1f66849e07d`, SHA-256 `25d16ba3d59b2e349752c4674465e344d7d5f2e7ed01b3e4a3a0984f1bb4359c`. Freeze exact bytes, size, export format, recorded producing Lean version, record order, kind and all member declaration names. Re-read and validate all of these before execution. Reject omissions, substitutions, duplicate paths/digests/records, unsafe paths or roster changes; no regenerated/reordered exports are substitute inputs.

| Group | Unique export files | Record occurrences |
|---|---:|---:|
| SDK simple_add variants | 5 | 118 |
| SDK upstream fixtures | 3 | 41 |
| Nanoda indexed-projection fixtures excluding byte alias | 6 | 23 |
| RLT001 formal statements and closure | 1 | 81 |
| Total | 15 | 263 |

17 tracked paths collapse to 15 distinct SHA-256 identities: admitted/challenge, and the two copies of ProjRecIndexed are exact aliases. Each byte identity counts once; the roster has 432 member-declaration occurrences across files (not unique theorems). All exports are format 3.1.0, made using either Lean 4.32.0-rc1 or 4.37.0-rc1 as stated in each file. Both engines receive exactly the same bytes for each row. All 15 files were readable by the accepted RLT reader. This is a bounded initial O2 corpus, not Mathlib scale or an arbitrary sample of all Lean results. Keep historical fixtures, including admitted/invalid mutations, precisely as defined; do not quietly remove disagreements. Any larger corpus is a separately preregistered extension, before its results are produced. O3 will register new adversarial controls.

The comparison unit is (export SHA-256, record name). A bundled inductive record can have multiple member declarations; the roster and raw per-member Nanoda emissions must be retained; never count member names as independent common rows. Counts 263 per engine, 789 engine/record local cells in total and 789 closure cells. Two matrices each contain 263 rows, not 526 independent mathematical claims.

## 2. Executable identities and applicability

Use the exact VPS artifacts accepted under O1 (no backend upgrades).

| Engine | Pin | VPS executable SHA-256 | Applicability |
|---|---|---|---|
| OxiLean | 0.1.7, source 906967a92fe89636fbf6c03b4baba748c0d30345, Lean4export 0b77e12952ad39077d80d8bd6b66d601f225c321, Rust 1.97.0 | 47b474c3382e9366913acceb156f98a445f1d21a8a84948ebb689001b4757575 | All 15 unchanged exports |
| Nanoda pinned | 7aa17cf6d5aca6a298db935f5a317076db2d1e25, tree cf94c44954e71bc4085c49337491d23f49513b08, Rust 1.97.0 | ddd38910c8291cd495b416665e4abfb320fe56761473ebe3c8309250be1ecd1c | All 15 unchanged exports, primary comparison |
| Nanoda patched candidate | Same upstream commit, patched tree 7fa75d0c7ee002e5c472e831088308d71f6d14aa | 73161a30ff6177f45d79160519a14c1e8e1b929f3c4c3c3aae760814d2b3823c | All 15 unchanged exports, sensitivity comparison only |

OxiLean provenance SHA-256 `2fad284e4e2e36cdd783f9eefc81559b47ae578ddb7a301cdefc871e1e4e74d6`; validate SDK provenance and the two Nanoda build records with existing identity functions, record hashes and tool/version output. Abort preflight on mismatch before executing any corpus; no unpinned substitute discovered via PATH. Missing required backends make the live run incomplete, never PASS. Developer may test with clearly labelled synthetic fixtures, not use them as live evidence.

Serial execution on VPS, 900 s wall time and 4096 MiB address-space bound per engine/export, Nanoda 512 MiB thread stack, one thread, nat/string extensions enabled, permissive axiom policy as in accepted adapter; no extra OxiLean flags or implicit scope filters. Preserve effective argv and configuration, actual resource metrics and abort/timeout/exit state. Record input digest before and after each execution; run outputs in a fresh directory; preserve full stdout and stderr bytes plus native report digest even for exceptions/refusals. Capture one OxiLean, one pinned Nanoda and one patched Nanoda result per export; reuse the same OxiLean observation in both matrices. Do not compare pinned and patched as if independent kernels or double count shared OxiLean observations.

The primary matrix is OxiLean versus pinned Nanoda. The sensitivity matrix is OxiLean versus patched-candidate Nanoda, never presented as an upstream-approved patch or a third independent kernel. Both matrices must retain all rows including NOT_RUN/ERROR/etc. Report primary and sensitivity counts separately, and explicit paired pinned-to-patched transitions, without pooling them.

## 3. Standardized verdicts and evidence bases

Use immutable [specification v1.0.0](../spec/verification-outcomes.json), SHA-256 `dc77329df900cfbcdd7ae556afd5290df44db9af3913b699e7d40da5cc05ec0c`, and O1 admission rules. Do not rewrite mapping definitions to improve agreement.

| Native evidence or state | Common local verdict |
|---|---|
| Admitted named OxiLean verified / every required Nanoda record member verified | PASS |
| Admitted OxiLean rejected / completed Nanoda member explicitly rejected | FAIL, proof as supplied only |
| OxiLean unsupported | UNSUPPORTED/feature, dependency, or resource_limit per existing mapping |
| Explicit whole-run deadline | TIMEOUT for unresolved cells per accepted adapter; preserve admitted Nanoda prefix |
| Well-formed export refused (exit 2) | ERROR/export_incompatibility |
| Internal panic/crash/unadmitted report | ERROR/execution_failure, except registered deterministic resource cases |
| Finished without named evidence | ERROR/missing_evidence |
| Not attempted, unavailable, or after abort | NOT_RUN with the applicable registered subkind |

For exact diagnostic rules, bundle/partial-prefix precedence and closure precedence use the accepted implementation, not the simplified table in isolation. Retain native status and diagnostic, subkind, local cell and closure cell for every row. Capture raw per-member verdicts even when the common cell summarizes a bundle. Never infer a declaration PASS from a process exit or from another kernel. Only the first applicable spec row class applies; separately enumerate export/replay contradictions (closure PASS versus FAIL) and coverage, resource, export, execution, incomplete and agreement classes. Validate row counts, class tallies, per-engine verdict/subkind totals, and exact disagreement lists against emitted rows with an independent checker of the evidence. Do not treat kernel proof rejection as theorem refutation. Permitting axioms for kernel checking establishes neither axiom policy nor correspondence. In particular the simple_add admitted and challenge files may be byte-identical; agreement on them cannot imply axiom-free proof or the intended statement.

INCONCLUSIVE (RV aggregate status), SDK UNRESOLVED and INVALID remain distinct from declaration outcomes. An incomplete/unsupported/timeout/error cell is neither PASS nor FAIL. Study harness success means trustworthy registered evidence, not universal agreement. Unexpected verdicts, native diagnoses or classification defects remain as findings; register a separate narrower correction before modifying the accepted adapter. No new outcome spec version in this stage.

The seven existing Nanoda regression cases retain their prior expectations, including exact diagnostic patterns, as defined in the frozen `src/rlt_rv/backends/nanoda.py:CASES`. The seven include the ProjRecIndexed alias; use its one SHA-256 identity. Require the registered behavior for each engine without editing that older registration. The remaining exports are exploratory comparative measurements: no new kernel agreement or disagreement count is prespecified; old evidence is retained, and any unfamiliar result must be recorded and reviewed.

### Official Lean kernel: separate source observation, not third export replay

For the three source-backed cases below, register source identity and observe native source checking with official Lean 4.37.0-rc1, never count its module exit as a third same-export verdict.

| Source | SHA-256 |
|---|---|
| RLT root at 06763c72114953a9b1f2251b8e7d993aae9674a6, lean/RLT001.lean | fe9c38866d93187c269bcfde6ec1481155d474f35d8afe93a89e789436a18d0a |
| src/rlt_rv/data/nanoda/IndexedProj.lean | 83fac00f17c046929dfcfc76e9f44b824ca0da11d1d60f745729fed11d51a55e |
| src/rlt_rv/data/nanoda/IndexedProjParam.lean | f8a0a87732139aeccc9ea1b606c1949a560ad606180edafc67bc8bcf5fd600e8 |

The RLT001 fixture documents official release archive SHA-256 `2e1bbb832870bb81b7131cb70b13aec2cc7ed9f22e2bdbb236b86076ae20382d`. Capture Lean and leanexport executable hashes, version, release provenance, source digests and exact commands in a pre-execution identity supplement. Reviewer must verify the supplement before the first native observation; do not claim these executable hashes already registered. Native source observations are module-scoped, separate from the replay matrices; no source attribution for the other twelve mutated/fixture exports and no claim that a native source check proves export fidelity. If unavailable, record NOT_RUN and keep the native-source companion gate open. No source regeneration is necessary for the primary frozen bytes. If export regeneration is studied later, record it separately and compare as correspondence, not as verification.

## 4. Deliverables and acceptance

1. Implement a new O2 runner, evidence validator and tests, with names scoped to O2; no production adapter edits, no changes to the spec, fixtures, existing tests, SDK, Studio, native kernels or historical evidence. Use the accepted adapter to execute, admit and map reports; retain raw report streams through an explicit capture seam without altering existing behavior. Validate the registered roster and exact input identities; validate native-member records and independent matrix/closure/count consistency. If production corrections prove necessary stop with a minimal reproducer and proposed new registration.
2. Register the specific harness/control expectations before implementing the harness. At minimum detect: changed export digest, mismatched roster or bundle member, duplicate/missing row, unknown outcome, wrong engine identity, missing raw report, altered report bytes, forged summary/counts, mislabeled evidence basis, pooled patched/pinned results, wrong closure/class and false successful summary for a partial/missing backend run. Include a clean synthetic evidence case and timeout/refusal/error case; do not demand every kernel row be PASS for an otherwise complete evidence run.
3. Developer replay: reproduce O1 controls 46/46 and M01–M11; F01 tests, unchanged registered fixture expectations and regression suites (285 RV /139 SDK /54 Studio without backends, 60 Studio with them; additional O2 tests counted separately). Document all skips and the reasons. Developer-only results are not live acceptance.
4. VPS gate: fresh checkout of pinned developer candidate plus registration, preflight exact backend and corpus identities; complete registered comparison, native source companion and all incumbent live regression gates; retain complete raw records, matrix JSON/TSV, per-engine counts, distinct class counts, exact disagreement list (even empty), notes about unknowns, evidence manifest, and commands. Verify all manifest entries, no omissions, and recompute summary from records. Archive and independently review before O2 closure; absence, unexpected registered case or evidence inconsistency cannot silently become PASS.
5. Publish a one-page summary with pins, toolchains, applicability, mapping, per-engine local and closure counts, disagreements quoted as recorded with native diagnostics and qualifications. No O3 expansion, SDK-004D, native changes, main merge or deployment until independent review.

Stop after a pinned developer candidate and evidence are delivered for independent operator acceptance. This registration contains only corpus/policy selection, not new comparative results.
