# RLT-SDK-004A — Registered baseline and requirements audit

Registered 2026-12-18. Status: **REGISTERED / NOT RUN**.

## Objective and authority

Audit the accepted SDK against all twelve registered RV-DEV requirements before selecting or implementing corrections. RLT is independently deployable, domain-neutral verification infrastructure. Research applications can motivate requirements; none is a mandatory development, build, test or runtime dependency.

This registration authorizes the audit only. It does not authorize changes to accepted software, a release, a merge, installation, or interface redesign. Later SDK-004 stages require their own bounded registrations and operator selection.

## Immutable inputs

| Input | Identity |
|---|---|
| Audit branch base (accepted Studio record) | `e3d413b0bd4d4abbc72105933d422541c6f5386c` |
| Studio accepted candidate | `241163b5f8a4fb061cb9563ab1cac1ae757a6087` |
| SDK-002 correction 001 accepted candidate | `2fb24b8c2b3150ac612f8886c04bb2c77f4a9919` |
| SDK kernel pin | `06763c72114953a9b1f2251b8e7d993aae9674a6` |
| Planning document commit on main | `b26006df9042d522865cfb66520b86c1ea921316` |

- [Registered backlog at planning commit](https://github.com/thinkthoughts/rlt-rv/blob/b26006df9042d522865cfb66520b86c1ea921316/BACKLOG.md), blob `e18e128e963101d49186604bda6068f53a2a4c88`.
- [Roadmap at planning commit](https://github.com/thinkthoughts/rlt-rv/blob/b26006df9042d522865cfb66520b86c1ea921316/ROADMAP.md), blob `75e43d8c61a7be8c66416fd5b6a1774e270d393d`.
- [SDK-002 correction acceptance](RLT-SDK-002-CORRECTION-001-INDEPENDENT-ACCEPTANCE.md); [Studio acceptance](RLT-STUDIO-001-INDEPENDENT-ACCEPTANCE.md).

The planning documents are pinned by reference instead of duplicated into a divergent queue. The accepted implementation lineage, not main, is the software baseline. Verify these identities and ancestry before interpreting results. The historical operator transcripts report 36/36 SDK-002 and 27/27 Studio stages passing; they are prior evidence, not a fresh execution. Preserve the RV004 assessment digest, verification-outcomes specification 1.0.0 and existing kernel/backend pins.

## Registered audit roster

All twelve rows are required. Read the original acceptance targets verbatim from the pinned backlog. The probes below refine audit coverage, not pre-judge failures.

| ID | Audit focus and candidate negative controls |
|---|---|
| RV-DEV-001 | Duplicate claim, requirement, result and verdict IDs across adapters and import paths; reverse order of contradictory duplicates; reject ambiguous identities. |
| RV-DEV-002 | Independently registered required roster vs submitted claims; missing, excess, duplicate or substituted requirements; subject self-declaration cannot define full acceptance. |
| RV-DEV-003 | Bind each successful observation to the correct evidence, artifact identity, statement, run and tool; missing/altered/foreign evidence, forged saved statuses and rehashed records. Distinguish integrity from authenticity and replay. |
| RV-DEV-004 | Valid-looking positive output with nonzero exit; malformed or partial output; timeout, interrupted process, missing prerequisite; test the actual CLI and adapter exit path. |
| RV-DEV-005 | Pin and inventory dependencies, executable/build identities, offline installation and environment differences; distinguish reproducible builds from merely matching version labels. |
| RV-DEV-006 | Inventory existing stable-field comparison and structural correspondence; propose independently registered versioned typed semantic policies; compare missing vs null, bool vs int, unknown fields, duplicate keys, policy changes and changed substantive observations. |
| RV-DEV-007 | Duplicate manifest/archive entries, traversal, symlinks, collisions, unrecorded files, mismatched digests and extraction limits. |
| RV-DEV-008 | Inventory author readings, signed/unsigned provenance, assumptions, disagreements and scope; author approval must not upgrade checker verdicts. |
| RV-DEV-009 | Optional checker identity, pinned builds, per-engine native and normalized outcomes, absent/unsupported/timeout cases, shared export boundary and ambient PATH isolation. |
| RV-DEV-010 | Registered status/exit mapping throughout subprocess, adapter, reconciliation, package replay, CLI and Studio consumer; FAIL vs INCONCLUSIVE/REFUSED, contradiction plus incomplete coverage, reproduced negative, interrupted subsequent attempt. Distinguish historical recorded success from current attempted execution. |
| RV-DEV-011 | Source anchor, formal statement identity, certificate/export binding and explicit unresolved scope; structural correspondence must not imply source fidelity or proof replay. |
| RV-DEV-012 | Claimed vs independently required/verified coverage, empty/narrow scopes, optional/missing obligations and disagreements; report denominators and prevent incomplete coverage being represented as full verification. |

## Procedure

1. Start from a clean checkout; verify pins and document the environment. Confirm accepted files unchanged against the base. Read accepted specifications, source and tests across RLT-RV, SDK and Studio consumption paths. Do not change source, tests, schemas, workflows or historical records.
2. Map every roster row to exact pinned source paths/symbols, tests and historical acceptance evidence. Separate existing implementation, existing tests, executed tests, uncovered boundaries and limitations. Inspect the earlier RV005 sandbox/replay correction rather than assuming its historical failure is outstanding.
3. Run feasible focused baseline tests and targeted adversarial probes against the exact accepted code, using separate temporary files/fixtures. Record commands, environments, exit codes, stdout/stderr and observed vs expected outcomes. A probe may establish that a candidate concern is already handled. Do not alter registered expectations to make it pass. No mandatory research repositories, artifacts, private identities or external services. Use synthetic fixtures.
4. Check the interpretation of comparison/reconciliation policies explicitly: existing replay compares stable fields, and reconciliation uses the latest definite attempt while keeping attempts. Probe potential missing-value/type equality ambiguity and treatment of unsuccessful subsequent executions. These are audit hypotheses, not registered defects. Distinguish observation retention from current-run acceptance; preserve previous verdicts even if a new policy is proposed.
5. Produce a versioned domain-neutral semantic comparison proposal, not implementation: integrity before comparison, byte identity distinct from semantic equivalence, strict typed comparators, explicit field coverage, independent policy identity and digest, fail-closed unknown differences, per-field disagreement records, raw observations unchanged. RPWB is motivation only; use synthetic examples instead of importing research-specific logic or data. Record open choices.
6. Publish the audit artifacts as new paths only on this branch. Produce a requirements-to-evidence matrix with all 12 IDs, the exact original criterion, pinned code/test locations, commands and observed results, coverage verdict, rationale and actionable gaps. Include reproducible commands, tool identities, machine-readable results, a SHA256SUMS inventory, and a short executive summary. Keep large local raw logs separately with digests if necessary. Never imply that checksums authenticate the operator or make a run independent.
7. Propose a minimal ordered remediation batch, with concrete reproduction, candidate acceptance controls, dependencies and preservation boundaries. Identify requirements already covered and those not assessed; do not silently close backlog items or update main. Stop for Dan's review.

## Audit verdicts and gates

Per requirement: `COVERED`, `PARTIAL`, `CONFIRMED_GAP`, or `NOT_ASSESSED`. Document the scope and evidence basis for each. These are audit classifications, not checker verdicts. A failed adversarial test is a finding to preserve, not something to edit away. A skipped or unavailable test is explicitly marked; it is not a PASS.

| Gate | Acceptance criterion |
|---|---|
| A01 | Pinned ancestry, planning records and accepted code preserved |
| A02 | Exact twelve-ID roster; no missing, duplicate or substituted entries |
| A03 | Pinned code/test/evidence mapping and reproducible probe records; honest limitations |
| A04 | Verdict/exit and evidence integrity boundary analysis; concrete reproducers for confirmed defects |
| A05 | Domain-neutral versioned semantic policy proposal and synthetic positive/negative fixture design |
| A06 | Ordered remediation plan, audit summary, machine-readable matrix, evidence digest inventory; no unauthorized implementation |

Report PASS/FAIL/INCOMPLETE for the audit procedure separately from the coverage classifications. Audit completeness does not imply the SDK has no defects. A gate without its required evidence cannot pass. A complete audit may find confirmed gaps; implementation and independent acceptance are subsequent milestones. Do not claim independent verification of your own developer runs.

## Deferred and preserved

SDK-004B (confirmed integrity/verdict corrections), SDK-004C (semantic comparison), SDK-004D (independent acceptance), SDK-004E (release readiness) are planning labels, not implementation authorizations. Keep accepted dev3, Studio dev1, historical acceptance scripts and records, branches and permanent installations untouched. No new public sites, DID/OAuth, workspace UI or styling work, research collaboration work, package publication or operational upgrade. Existing Studio may be studied as a consumer of SDK verdicts; its interface is outside this scope.
