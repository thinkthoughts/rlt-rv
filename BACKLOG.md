# RLT-RV development backlog

Established 2026-12-18. This is the canonical intake and prioritization queue for independent RLT-RV engineering. Entries are candidate requirements, not assertions that the current SDK lacks a capability. Audit existing implementation and tests before assigning work. Priorities are provisional until a dedicated development planning session.

| ID | Candidate requirement | Priority | Status | Acceptance target |
|---|---|---|---|---|
| RV-DEV-001 | Duplicate claim and verdict rejection across adapters | High | Intake | Duplicate IDs cannot mask failure; order-independent negative fixtures |
| RV-DEV-002 | Independently registered acceptance rosters | High | Intake | Missing, extra and self-declared requirements cannot yield full acceptance |
| RV-DEV-003 | Evidence and digest correspondence | High | Intake | Every PASS references contained, digest-verified evidence; missing or altered artifacts rejected |
| RV-DEV-004 | Subprocess failure propagation | High | Intake | Valid-looking output with nonzero exit, timeout or partial execution cannot pass |
| RV-DEV-005 | Reproducible dependency locking | Medium | Intake | Versioned dependency identities, hashed locks where feasible, documented environment differences |
| RV-DEV-006 | Versioned semantic evidence comparison | High | Intake | Separate integrity, byte identity and semantic equivalence; independently registered versioned policies, strict typed comparators and negative fixtures; unknown differences fail closed; preserve prior policy verdicts and execution observations |
| RV-DEV-007 | Manifest and filesystem containment | High | Intake | Reject duplicate entries, traversal, symlink escapes and mismatched hashes |
| RV-DEV-008 | Machine-readable author reconciliation | Medium | Intake | Explicit scoped author readings, assumptions, disagreements and provenance without upgrading proof verdicts |
| RV-DEV-009 | Independent kernel backend interoperability | High | Intake | Pinned backend identity, reproducible runs and per-backend verdicts including unsupported and timeout |
| RV-DEV-010 | Consistent FAIL/INCONCLUSIVE propagation | High | Intake | Registered exit/verdict mapping and end-to-end regression coverage for missing prerequisites and failures |
| RV-DEV-011 | Source-to-formal-statement correspondence | High | Intake | Pinned source anchors, statement identities, correspondence scope and explicit unresolved mappings |
| RV-DEV-012 | Explicit verification scope and coverage | High | Intake | Separate claimed and independently verified requirements; incomplete coverage cannot yield full verification |
| RV-DEV-013 | Contract and compiled-execution correspondence | High | Intake | Proof verdict and execution observation stay separate; contract mode (partial, total, unstated) recorded; execution supports a partial or unstated contract only with separate termination evidence; an execution contradicting an accepted theorem gives a correspondence FAIL with both artifacts kept; compiler-trusting axioms listed apart. Source: [Velvet 001A C16](https://github.com/thinkthoughts/velvet/blob/rlt-velvet-001a/research/rlt-velvet-001a/REPORT.md), 2026-12-22 |

## Maintenance protocol

- Capture reusable requirements as they arise; deduplicate against existing IDs. Assign stable IDs to new items.
- Record date, scope, status, acceptance criteria, and public evidence references where authorized. Keep confidential research identities, source material, evidence and links in their authorized private workspaces. Public intake contains generalized engineering requirements only.
- Status lifecycle: Intake → Assessed → Ready → In progress → Implemented → Independently verified → Released; use Blocked or Already covered with evidence as appropriate.
- Before implementation, audit current code and tests, identify dependencies and propose priorities. Dan selects the next development batch.
- Close or mark already covered only with pinned implementation/test evidence; distinguish reported tests from independently reproduced results.
- Weekly review: reconcile new findings and repository changes, flag stale or duplicate entries, propose next priorities and acceptance criteria. Update this file during authorized maintenance; if access is unavailable, report proposed changes instead.
- Research applications remain separate from SDK development. No implementation is authorized merely by registering a backlog item.
