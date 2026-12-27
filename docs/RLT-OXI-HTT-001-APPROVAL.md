# RLT-OXI-HTT-001 — approval and execution boundary

Date: 2026-12-26 (client date). Status: APPROVED / execution pending.

The researcher approved proceeding with the separate investigation after the HTT stop record and OxiLean feedback drafts. The prospective gates and evidence requirements in [RLT-OXI-HTT-001-REGISTRATION.md](RLT-OXI-HTT-001-REGISTRATION.md) are unchanged (registration commit `a65559b767a5949a0351cf28e235eeee6b131092`). This approval does not authorize external posting, priority-register changes, edits to frozen candidates, or a claim of checker acceptance.

First execution increment: verify the sealed isolated Mathlib reproducer and binary/source identities, reproduce the rejection on the unchanged input, test strict header handling on that input, and test a genuine compiler/exporter-matched Lean 4.37.0-rc1 elementary fixture using strict header enforcement. These are bounded tests, not a substitute for the registered fresh native Mathlib rebuild, applicable matched-version Mathlib comparison, minimization, or adjudication. Execution order is chosen to discriminate input compatibility before allocating expensive compilation resources. The user-operated VPS replay is not separately independent build provenance for OxiLean; the later gate remains open.

Stop after sealing the first increment. Do not install alternate toolchains or rewrite exporter headers. No rerun of the full HTT build is authorized in this increment.
