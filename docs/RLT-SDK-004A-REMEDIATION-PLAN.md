# RLT-SDK-004A — Proposed remediation batches (gate A06)

Status: **PROPOSAL FOR REVIEW**. Nothing here is authorized or implemented. SDK-004B, 004C, 004D and 004E remain planning labels; each needs its own bounded registration and Dan's selection. Backlog statuses on main stay as they are.

## Preservation boundaries (apply to every batch)

- Accepted SDK dev3, Studio dev1, their branches, historical acceptance scripts and records, and permanent installations stay untouched. A candidate carries a new version label.
- RV-004 synthetic assessment digest `7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63`, verification-outcomes specification 1.0.0 (`dc77329d…`), RLT kernel pins (`06763c7…`, `58f1d40…`, `5b89f97…`) and the OxiLean/Nanoda pins stay as they are.
- `scripts/replay.sh` keeps rebuilding the Euler 1747 fixture and the formal artifacts byte-for-byte; the kernel-checked decision tables stay unchanged in 004B.
- Workspace formats `rlt-ws/*/1` keep recomputing byte-for-byte for every existing workspace. A change that would alter a recomputed format-1 document needs a new format version and belongs outside 004B.
- Every new negative control runs in both argument/entry orders where order could matter, and every fix is shown to turn its audit probe from `DEFECT_REPRODUCED` to `HANDLED` with no other probe changing class.

## SDK-004B — smallest justified batch (confirmed integrity and verdict corrections)

Selection rule: confirmed by a reproducer in this audit, local to one reader or mapping, additive or confined to the defect's own behaviour, and leaving every format-1 document and every historical record byte-identical.

| Order | Item | Requirement | Reproducer | Change (proposed) | Candidate acceptance controls | Depends on |
|---|---|---|---|---|---|---|
| B1 | Strict JSON for RLT-RV readers | RV-DEV-001 (and RV-DEV-006 foundation) | P-001, P-003, P-004 | Route `util.load_json` callers that read registries, submissions, adapters and cached results through the existing `compare.registry.strict_loads` (or an equivalent with stable finding codes) | Duplicate keys refused in compliance.json, requirements.json, checks.json, adapter JSON and independent/results.json, each in both key orders; P-003's masked failing check can never reach VERIFIED; Euler fixture and `formal/` regenerate byte-identically | — |
| B2 | Independently pinned roster at reconcile | RV-DEV-002 | P-006 | Additive `rlt-rv reconcile --expect-requirements SHA256 [--expect-checks SHA256]`; recorded in `reconciliation.json` inputs; mismatch is a refusal (exit 2) | Roster replaced after an INCOMPLETE run is refused under the pin; missing, extra, duplicate and substituted roster entries each refused; without the option, output stays byte-identical | B1 |
| B3 | Interrupted checks are not failures | RV-DEV-010 | P-015 | In `CommandEngine` and `LeanEngine`, a negative return code becomes `BLOCKED` ("interrupted by signal N"); run-status vocabulary unchanged | SIGKILL, SIGTERM and SIGSEGV after a positive line give BLOCKED and overall INCOMPLETE; a real nonzero exit stays FAIL; decision tables and their kernel checks unchanged | — |
| B4 | Registered exit mapping for the rlt-rv CLI | RV-DEV-010 | P-017 | Opt-in `--verdict-exit` on `reconcile` and `report`: VERIFIED 0, FAIL 1, INCOMPLETE 3, refusal 2 (aligned with the SDK's 0/1/3); default unchanged so accepted scripts keep their behaviour | Three fixtures (VERIFIED, FAIL, INCOMPLETE) give 0/1/3 with the option and 0/0/0 without; end-to-end through `scripts/replay.sh` unchanged | — |
| B5 | `RLT.check` reads its report | RV-DEV-004 | P-019 | Require exactly one parsed `rlt check` report whose verdict agrees with the exit status (reuse `rlt_rv.rltkernel.parse_check_report` / `verdict_of`); otherwise `OUTPUT_ERROR` | Empty, truncated, duplicated and contradictory reports from a process exiting 0 each give OUTPUT_ERROR; genuine ACCEPT and REJECT certificates unchanged | — |

Not included in 004B, with reasons:

- **Current-attempt surfacing in workspaces (P-018, RV-DEV-010).** Adding a reason changes recomputed `rlt-ws/reconciliation/1` documents for any workspace that already holds a failed later attempt, turning a frozen workspace STALE on `verify`. It needs a format decision first: (a) `rlt-ws/reconciliation/2` with a `current_attempt` field beside the retained definite observation, or (b) a separate, additive status document. Proposed for 004C with the comparison-policy format work.
- **Typed comparison fixes (P-021, P-022, P-023, RV-DEV-006).** These are the first fixtures of the policy design in `RLT-SDK-004A-SEMANTIC-POLICY-PROPOSAL.md`; fixing `_reconcile_one` in place would change format-1 recomputation. A replay-only fix of `package._fields` (typed comparison, no sentinel) leaves recomputed documents untouched and could join 004B as B6 if Dan prefers to close the REPRODUCED-beside-different-digest inconsistency early.
- **Source anchor binding (P-033) and unresolved mappings (P-032), RV-DEV-011.** Binding the source artifact into obligation inputs changes which attempts run ("not attempted" on a missing source) and the evidence rows; a policy choice between gating and reporting is needed. Proposed for the coverage and correspondence workstream.
- **Cached-row label (P-011), RV-DEV-003.** Renaming a consolidated verdict touches the kernel-checked decision tables and `formal/rlt`; proposed with a formal re-check in a later stage. Overall VERIFIED is already blocked by gate G8.

## SDK-004C — semantic comparison (planning)

Versioned comparison policies and comparison records per the proposal; fixtures F01–F20; replay, reconciliation and impact integration; P-018 current-attempt format decision; P-021–P-023 closed by policy, with `legacy-1.0.0` preserving format-1 recomputation if chosen.

## Later workstreams (planning)

- **Coverage and correspondence** (RV-DEV-008, 011, 012): source-anchor binding and per-anchor mapping records; a versioned author-reading format with assumptions, disagreements and explicit provenance; required-artifact status in overall coverage statements; replay against an independently registered roster.
- **Environment and backends** (RV-DEV-005, 009): one dependency inventory with digests; CI actions pinned by commit; hashed build-backend lock; executable digests reported against registered per-platform references (OxiLean's reference digest is pinned today and never compared).
- **SDK-004D independent acceptance:** independent VPS replay of the selected batch, including the live OxiLean and Nanoda suites that this audit could only record as skipped.

## Requirements already covered and not assessed

- Covered for the registered target: **RV-DEV-007** (archive and manifest containment), with two observations feeding RV-DEV-003 (unlisted cited evidence at info severity; tar members bounded by total size rather than ratio).
- Not assessed: none. Partially assessed by static inspection only: RV-DEV-008 (no executable probe); RV-DEV-009 live backends (tests skipped here, historical evidence cited).
