# RLT-RV engineering roadmap

Established 2026-12-18. Independent, domain-neutral reciprocal verification software. See [BACKLOG.md](BACKLOG.md) for the live requirement queue. These are proposed workstreams, not release commitments or claims of missing functionality.

| Workstream | Candidate backlog items | Exit gate |
|---|---|---|
| Baseline and failure semantics | 001, 002, 003, 004, 007, 010 | Audit current implementation, close confirmed gaps with adversarial regressions and independent replay |
| Evidence comparison | 006, 005 | Versioned comparison policy, strict integrity checks, typed equivalence and reproducible environments |
| Coverage and correspondence | 008, 011, 012 | Explicit source and assumption scope, author readings, independently registered checks and coverage verdicts |
| Backend interoperability | 009 | Pinned backend adapters, independent checker results, explicit unsupported/timeout handling |
| SDK release | All selected items | Clean install, tests, independent replay, sealed evidence and versioned release notes |

Prioritize at dedicated RLT development sessions by correctness risk, cross-project reuse, dependency order, evidence readiness and implementation effort. Keep research-specific code and confidential records in their own authorized repositories. Generalize only the reusable contracts. The weekly review maintains visibility; it does not automatically start implementation.
