# RLT-SDK-002 — implementation baseline amendment

December 15, 2026. The original RLT-SDK-002-REGISTRATION.md remains immutable. Its six workflows OP001–OP006 and eight gates W01–W08 remain required. This amendment updates the implementation ancestry, not the original research record.

## Baseline
- Accepted SDK-003 code f4669d152f37c38148eb3c63d69d9adda66cc3c5.
- Independent acceptance 67d12bd90b437d4f88d1dc9d1217390bc51b6423.
- Operational installation record 70fcb485bc64b77f5a31c1cf051d3382c34c4e2c.
- SDK 0.1.0.dev2; distribution RV 0.4.0+sdk003; evidence runtime version 0.4.0.
- Preserve dev1 rollback, dev2 installation, all three historical kernel pins, verification outcome spec 1.0.0 and RV004 digest.

## Implementation requirements
Create a separate rlt-sdk-002-workspace branch descended from this amendment. Define versioned schemas, explicit lifecycle transitions and immutable freeze records. Reuse installed SDK/RV interfaces, including structural correspondence. Do not invent checker verdicts. Require execution consent separately from registration and artifact import; do not auto-fetch external artifacts or execute package-provided commands. Use synthetic arithmetic, Lean fixtures and RV004 only in initial acceptance.

Adversarial tests must cover duplicate JSON keys and IDs, traversal, symlink escapes, archive extraction limits, malformed manifests, changed/missing artifacts, frozen record mutation, stale results, wrong written goals, invalid certificates, missing optional backend and execution without consent. Prefer fail-closed parsing, bounded reads and atomic output publication. Treat imported scripts as untrusted. Explicitly document remaining trust boundaries and resource limits.

Distinguish registered expectation, native outcome, normalized outcome, test obligation, artifact identity, proof replay, structural correspondence and physical observation. Record measured comparison blast radius with unchanged controls when evaluating a correction. Separate developer and reviewer records; replay must execute registered trusted operations in an independent location, not copy the prior verdict. Preserve raw failures and host-dependent fields; compare only registered stable semantics. Frozen evidence is never overwritten.

Complete W01–W08 plus the SDK-003 preservation suite. Deliver CLI/Python APIs, schemas, tests, examples, documentation, candidate commit, CI and one consolidated independent VPS replay procedure. SDK-002 is the workspace layer; no GUI, no external outreach project, no permanent upgrade, no default branch merge or package release. Do not change the separately registered Nanoda candidate or default backend. Record any newly discovered defect, limitation or amendment explicitly before claiming acceptance.
