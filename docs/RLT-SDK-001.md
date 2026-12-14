# RLT-SDK-001 — Developer preview release plan

Goal: a new user can install the paired software and run a local claim audit and comparative experiment without an AI model.

## Release gates

- Preserve historical acceptance pins and evidence; inspect exact release diffs and run CI on final candidate commits.
- Fix AG-F02 failure propagation; add a negative test that fails the acceptance stage.
- Execute the six recursive replay tests directly with both pinned kernels available.
- Review typed audit identity and result verification; make clear that digest verification does not replay a proof or authenticate origin.
- Keep RV-004 pinned to its tested audit commit unless deliberately re-pinned and replayed. Do not claim acceptance of a new pin based on historical output.
- Review namespace isolation, inherited mounts, host file exposure, resource limits and process cleanup. Until hardened, support trusted local fixtures only.
- Resolve documentation and compatibility issues; preserve fingerprint/1 legacy identity. Any new identity format requires explicit migration.
- Review final changes, then merge via reviewed PRs and tag the exact accepted commits. No package publication before release approval.

## SDK scope

Use existing Rust CLI and Python RV package; avoid a second mathematical implementation. Design a small Python client for versioned rlt-claim/1, rlt-audit/1 and comparative experiment APIs, preserving typed outcomes, subprocess exits, timeouts and evidence. Provide local executable discovery, explicit version/pin checks, clean installation/uninstallation, documented offline workflow, sample claim and synthetic comparison, and a diagnostic command. No automatic execution of untrusted inputs.

First supported target: Linux x86_64 (Python >=3.10; pinned Rust toolchain for source builds; namespace support for comparison). Other platforms are candidates, not supported claims. Provide installation from pinned sources and a reproducible build/package recipe; evaluate prebuilt artifacts and their provenance before distribution.

Acceptance: clean-user installation, no AI or network needed during local verification, successful and rejected mathematical claims, statement mismatch, bounded search exhaustion, comparative defect/correction and negative controls, deterministic results, explicit missing-tool diagnostics. Preserve separate mathematical, computational and physical evidence. GUI and hardware adapters follow SDK acceptance.

Proposed versions: RLT AGENT-001 developer preview and RLT-RV 0.4.0 developer preview; SDK 0.1.0. These are planning labels, not published releases.
