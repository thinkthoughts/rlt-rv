# RLT-SDK-004B — Bounded verdict and evidence integrity corrections

Registered after review of SDK-004A and Addendum 001. Status: REGISTERED / NOT RUN. The audit is accepted as the development planning basis following document and repository-diff review; the developer probe and addendum runs have not been independently reproduced by the receiving operator. No new independent acceptance or universal correctness is claimed.

## Immutable inputs

- Branch base: `4705bbb67bbe92341be993a9a07c7737b48a4874` (RLT-SDK-004A Addendum 001 and evidence).
- [004A audit](RLT-SDK-004A-AUDIT.md), [remediation plan](RLT-SDK-004A-REMEDIATION-PLAN.md), [addendum](RLT-SDK-004A-ADDENDUM-001.md), [semantic amendment](RLT-SDK-004A-SEMANTIC-POLICY-AMENDMENT-001.md).
- Accepted operational SDK candidate `2fb24b8c2b3150ac612f8886c04bb2c77f4a9919`; Studio candidate `241163b5f8a4fb061cb9563ab1cac1ae757a6087`; acceptance record `e3d413b0bd4d4abbc72105933d422541c6f5386c`.
- Planning backlog and roadmap at `b26006df9042d522865cfb66520b86c1ea921316`.

## Scope and registered controls

Implement only B1–B5 of the audit remediation plan. Work domain-neutrally from synthetic fixtures. Before implementation, pin the exact test/control roster and expected outcomes as a new registration supplement. Keep audit probes and old evidence untouched; if a probe needs a new CLI option or a different expected classification on the candidate, add a new versioned candidate-specific probe and explicit mapping to the original. Baseline failure and candidate correction must both remain reproducible.

| Gate | Requirement / audit probe | Required correction and acceptance controls |
|---|---|---|
| B1 Strict JSON | RV-DEV-001; P-001, P-003, P-004 | Reject duplicate keys at every nesting level in RLT-RV ingress (requirements, checks, compliance, adapters, cached results, other relevant JSON readers). Inventory readers and documented exceptions. Both orders of contradictory duplicates, including mandatory flags and check definitions, refused with stable diagnostics; no last-wins promotion. Reject nonfinite or malformed JSON; respect legitimate types and input contracts rather than blindly applying a narrower unrelated schema. Exercise valid historical fixtures. |
| B2 Roster binding | RV-DEV-002; P-006 | Add `reconcile --expect-requirements SHA256 [--expect-checks SHA256]` as proposed. Validate the exact independently supplied digest(s) before executing checks or using cached results; malformed pin, substituted roster, missing/extra/duplicate entries and changed checks under their pin fail closed (refusal exit 2). Pin the actual bytes interpreted, not a different read. Record expected/observed identities and scope when pinning; no-pin legacy behavior remains distinguishable and cannot be presented as independently roster-bound acceptance. Candidate acceptance of a check-bearing roster uses both external pins. No-pin historical output remains byte-identical. |
| B3 Interrupted check classification | RV-DEV-010; P-015 | Signal-terminated command and Lean check processes report BLOCKED, not an observed assertion failure, including SIGKILL, SIGTERM and SIGSEGV after valid-looking output. Normal completed negative checks remain FAIL, timeout/start failure remain BLOCKED; preserve raw process outcome and diagnostic. Test isolated interruption and mixed genuine failure/incomplete coverage against existing decision tables. |
| B4 Verdict exit mapping | RV-DEV-010; P-017 | Opt-in `--verdict-exit` for reconcile and report: VERIFIED 0, FAIL 1, INCOMPLETE 3, refusal 2; malformed/unknown result cannot exit 0 as verified. Test actual CLI, both commands, legacy and opt-in paths, strict-mode interaction, cached/report consistency and error cases. Legacy defaults stay unchanged for this preview; a future stable release may change defaults only by registration. |
| B5 RLT.check report binding | RV-DEV-004; P-019, P-020 | Require exactly one structurally valid recognized check report, with verdict consistent with subprocess exit and the check protocol. Empty, truncated, duplicate, malformed, wrong/contradictory report and termination/timeout cannot ACCEPT; keep native report/diagnostics and distinct error vs mathematical rejection. Genuine accepted and rejected certificates remain correctly classified. Use stand-in executable controls as well as the pinned real kernel. |

B6 and P-018, P-021–023, P-033 are explicitly deferred. Do not change format-1 workspace recomputation, replay comparison or current-attempt semantics in this batch.

## Preservation and versioning

- New candidate release label(s) distinct from accepted dev3/dev1 artifacts; account for exact distribution dependency pins. No release publication or permanent install.
- Preserve all historical commits, audit evidence, acceptance procedures, registry/decision tables, formal artifacts, kernel and backend pins, verification-outcomes 1.0.0 and RV004 assessment digest `7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63`. Historical format-1 workspaces continue to recompute byte-for-byte. All changes outside the five gates (including any metadata dependency adjustments) require explicit justification and recorded diff.
- Run historical acceptance only on its own original pinned checkout; do not edit old scripts or weaken their preservation checks to approve a new candidate. A candidate-specific consolidated procedure must exercise the relevant equivalent controls, distinguish historical preservation from new candidate acceptance, and register every intentional difference. Compare historical outputs and artifact digests where applicable; preserve the historical negative-control observations.
- Do not change `main`, `rlt-sdk-004-audit`, accepted branches, permanent installations, research repositories, Studio UI or sister.now. No research-specific dependencies.

## Consolidated developer candidate gates

| Gate | Acceptance target |
|---|---|
| B0 | Clean pinned baseline, exact registered roster and expectations, audit and addendum intact; reproduce original targeted defects at the baseline with verified identities. |
| B1–B5 | All registered positive, negative and adversarial controls above; each fail-closed path demonstrated by actual exit/status and evidence. Test both input orders when relevant. |
| B6-PRESERVE | Accepted interfaces and historical formats, outcome specification, formal/fixture output, digest and documented legacy command behaviors preserved, except for the five explicitly registered defects. Test an explicit baseline/candidate impact inventory, including all original 33 probe classes; explain any additional class changes before proceeding. B6-PRESERVE is a preservation gate, not authorization for the deferred replay fix. |
| B7-INTEGRATION | Candidate unit/integration suites, clean offline installation from pinned wheels, dependency compatibility including Studio, actual CLI execution, absent and named-present checker configurations with identity/absence proven, applicable browser controls; report all skips and unavailable stages, no false PASS. |
| B8-EVIDENCE | Candidate commit and tree, reproducible commands, exact runtime/toolchain/build/dependency identities, separate native and normalized outcomes, stage roster and exit mapping, mutation controls, full blast radius, evidence manifest, developer and CI records where available; independent VPS instructions. |

Procedure status: PASS 0 only when all mandatory registered gates and controls ran and passed; FAIL 1 for a failed gate, refusal/usage 2, INCOMPLETE 3 for missing prerequisite or unexecuted mandatory gate. Explicitly test the procedure's own failure, partial-run and roster-mismatch paths as in Addendum 001. Derive overall status from verified records, not printed labels. Distinguish independently supplied expected executable digests from observed host-build identities; different executables built from the same source pin are not byte-identical. Do not use the 004A host-build override to establish executable identity. If cross-machine binary identity is not established, record that boundary and the build provenance.

Publish a pinned developer candidate and evidence for review, then stop. Do not claim independent verification of developer/CI runs, initiate VPS execution, merge, deploy, publish packages or proceed to SDK-004C without authorization.

## Deferred design direction for SDK-004C (not authorized here)

Preserve legacy format 1 as historical behavior rather than endorsing its gaps. New computations use a new registered format and independent digest-bound policy registry; unknown fields fail closed unless explicitly covered or ignored for a recorded reason. Separate raw byte identity, canonical identity, and policy equivalence; neither identity may bypass validation/coverage, including comparator constraints such as set uniqueness. Distinct INVALID and INCOMPLETE observations remain distinct; retain raw observations, historical verdicts and prior attempts. Defer multiset comparison and kernel-checked policy tables until separately registered. Source correspondence remains separate from proof acceptance. No changes under this registration.
