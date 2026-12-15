# RLT-SDK-002 — operational research workspace

Status: registered design, not implemented or accepted. Independent RLT software development. Baseline SDK 0.1.0.dev1 and RV 0.4.0 at a87d30e9c5ceb7bf4955def99468bbfeca50ec01; kernel 06763c72114953a9b1f2251b8e7d993aae9674a6. See RLT-SDK-PERMANENT-INSTALL-001.md. No change to historical kernel pins, installed software or RLT-OXI-002 registration.

## Objective

Supply new research inputs to reusable verification procedures. Keep convention, written expression, proved relationship and physical record distinct. AI may propose claims and procedures, but does not issue mathematical verdicts. An independent reviewer must be able to identify the exact inputs, methods, limits, and outputs without access to an AI conversation.

## Proposed workspace layout

- specification/: registered questions, exact statements, conventions, axioms, assumptions, acceptance criteria, expected controls and resource budgets.
- inputs/: immutable source snapshots or retrievable pinned artifacts with manifests.
- proofs/: certificates and proof-to-claim mappings.
- checks/: versioned execution procedures, environment requirements and checker identities.
- evidence/: raw stdout/stderr, exit codes, exports, observations, timings and byte digests.
- results/: typed native results, normalized outcomes and unresolved obligations.
- reports/: derived human-readable assessments, limitations and replay instructions.

A workspace manifest shall identify schema version, experiment ID, parent registration (if amended), source and tool pins, artifact roles and paths, SHA-256 values, and registered obligations. Manifest self-digest is external, not recursive. Paths must be relative, confined to the workspace, and reject traversal, symlink escape and duplicate identities. Raw artifacts must be retained or explicitly listed as missing; digest alone cannot substitute for unavailable content. Large artifacts may use immutable external storage with retrievable locator and digest; absence is reported, never silently reconstructed as original evidence.

Lifecycle: register -> acquire -> execute -> reconcile -> freeze -> report -> independent replay. Registration precedes execution; amendments receive new identifiers and preserve earlier records. Never overwrite frozen evidence. Separate expected from observed outcomes and separate reviewer execution from developer execution. Record unsuccessful and unattempted checks too.

## Six operational workflows

| ID | Input | Current capability | Required output / boundary |
|---|---|---|---|
| RLT-OP-001 | Written mathematical claim, convention, axiom set, assumptions, bounds | rlt-sdk prove / audit | Exact checked goal, result, certificate when available, open obligations; search exhaustion is not refutation |
| RLT-OP-002 | Registered claim and supplied certificate | rlt-sdk verify; verify-result for digest only | Replay verdict and separate artifact identity result; reject mismatched statement and altered certificate |
| RLT-OP-003 | Pinned Lean export, target names, registered statement/closure, axiom policy, checker pins | rlt-sdk lean status / verify / digest / compare | Native verdicts plus declaration and closure outcomes; distinguish source check from export replay, preserve unsupported/errors/timeouts, never infer consensus from missing checks |
| RLT-OP-004 | Baseline/candidate bundles, registered counterexamples, regression and negative controls | rlt-sdk compare experiment.json --out DIR --allow-exec | Reproducible comparative assessment limited to registered cases; trusted fixtures only |
| RLT-OP-005 | Raw evidence, manifests, correspondence obligations | Existing digest and audit primitives; general workspace packaging proposed | Immutable inventory, explicit missing artifacts, separate mathematical/computational/physical assessments; digest is not authorship, truth or replay |
| RLT-OP-006 | Frozen workspace and reviewer scope | Existing RLT-RV package capabilities; unified workspace export proposed | Independent replay package with pins, raw inputs, commands, expected outcomes and limitations; separate reviewer record, no inherited pass claims |

Use spec/verification-outcomes.json for declaration-level normalized outcomes; retain domain-specific RLT and RV statuses unchanged. Do not collapse NOT_VERIFIED, FAIL, NOT_ESTABLISHED, ERROR or NOT_RUN into one verdict. No aggregate success if a required obligation is unresolved. Expected negative controls can satisfy a test obligation without turning a rejected proof into PASS.

## Initial acceptance gates (future implementation)

1. W01: validate a minimal workspace and refuse missing/duplicate identifiers, path escapes and malformed manifests.
2. W02: prove 30 = 2 × 3 × 5 using installed pinned SDK; preserve exact request, certificate and result; replay separately. Reject altered proof and wrong written goal.
3. W03: preserve both native and normalized results for registered optional Lean backend controls, including dependency changes and sorryAx. Unavailable backend remains explicit.
4. W04: reproduce RV004 synthetic assessment digest 7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63 without changing historical pins. No execution without explicit consent; trusted local fixtures only.
5. W05: detect changed/missing artifact, distinguish digest verification from actual proof replay, preserve raw failure output; do not mark physical correspondence established by kernel.
6. W06: freeze and export package; independently replay from a different directory, compare defined stable semantic fields, document host-dependent fields and all discrepancies. Do not require byte identity for environment-dependent output unless registered.
7. W07: offline operation after setup; no AI account needed. Fail closed on untrusted manifest or unavailable prerequisite; do not automatically fetch or execute subjects.
8. W08: retain existing SDK acceptance and RV regression gates, optional backend absence behavior, historical evidence and all three kernel pins.

## Implementation order

First define versioned workspace manifest and validators, then adapters to existing workflows, then freeze/export and replay. Start with synthetic and arithmetic fixtures; do not import external research corpus until validation passes. UI work is a later consumer of the same manifest and typed results (RLT Studio). No new command names are promised yet. No default-branch merge, package publication, installed upgrade or changes to OXI-002 in this registration. Separate implementation branch and independent VPS acceptance required.
