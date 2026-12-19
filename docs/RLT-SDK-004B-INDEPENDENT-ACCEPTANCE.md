# RLT-SDK-004B — Independent VPS acceptance (Correction 001)

Recorded 2026-12-19 from Dan Hawkley's supplied VPS terminal transcripts. This is an operator-reported execution record, not a separately authenticated raw log; the evidence archive has not been independently retrieved by the recording assistant.

Candidate: `d620b0badf15be5f614a8456dcaad881ba2bc4e8` (tree `5c03de1ab89e5ef4b817aacd3bbec3e5f7fc1f91`). Developer evidence head: `d3443435e16a553488eb737bcc01393d4b4b0541`. Registration: [004B](RLT-SDK-004B-REGISTRATION.md), [Correction 001](RLT-SDK-004B-CORRECTION-001.md).

## First independent run — FAIL, seal VERIFIED

- Operator: dan, srv838187; source and evidence under `/home/dan/rlt-sdk-004b-c1.XcRgDj`.
- Output `acceptance/`, console `acceptance.console`.
- 24/25 stages PASS. B7-08 BACKENDS-PRESENT FAIL: discovery refused the ambient OxiLean and Nanoda names on `/home/dan/.local/bin` in addition to the explicitly supplied fresh backend builds.
- Final exit 1, seal VERIFIED, 152 sealed files.
- Manifest SHA-256: `3584c03d1bb23a832ea996deed5c5cec2ee0256b37fb8fb2b79e823f6e962a02`.
- Failure is retained, not retrospectively reclassified; the acceptance procedure correctly detected an environment outside the registered named-present condition.

## Complete retry — PASS, seal VERIFIED

Same pinned candidate. Environment-only correction: run the existing `scripts/backend-free-path.sh` helper in a new directory `clean-path.XeETRh` and use the resulting PATH in the acceptance subshell, removing ambient backend names while keeping other tools reachable. Explicitly supply the same OxiLean and pinned/patched Nanoda executable paths. Reuse the first run's built kernels and browser using the procedure's supported `RLT_004B_KERNELS` and `RLT_004B_BROWSER_ENV` variables. New empty output directory `acceptance-retry.pq60CK`, console `acceptance-retry.pq60CK.console`. No source or acceptance-rule modification.

**Reported result: 25/25 stages PASS, 0 failed, 0 open, 0 missing. Final PASS, exit 0, seal VERIFIED, 148 sealed files.**

Manifest SHA-256: `ac89cedf9c0d36dc45f25f5620cbeb5716fb066420ad4de92dad21e9bcb24d5f`.

All five correction gates; baseline controls and original/versioned probes; historical fixtures, format-1 recomputation, legacy CLI, interfaces; wheel reproduction and offline installation; RLT-RV, SDK, Studio suites; absent and named-present backends; browser and identity evidence passed. The finalizer reported complete seal coverage including every stage record and equality of reported and recomputed summary.

Local backend build fingerprints observed in first run and reused in retry (not independent expected digests):
- OxiLean: `47b474c3382e9366913acceb156f98a445f1d21a8a84948ebb689001b4757575`.
- Nanoda pinned: `ddd38910c8291cd495b416665e4abfb320fe56761473ebe3c8309250be1ecd1c`.
- Nanoda patched: `73161a30ff6177f45d79160519a14c1e8e1b929f3c4c3c3aae760814d2b3823c`.

These differ from the developer-reported binaries; cross-host byte identity is not established. Source pins, registered native behavior and explicit executable selections passed. The run does not imply authentication, universal correctness or independent reproduction of the developer mutation controls.

Accepted for the next development baseline on the basis of the reported independent VPS PASS. Permanent dev3/dev1 installation, main, accepted history and prior sealed failure remain unchanged. No publication, merge or upgrade authorized. SDK-004C remains separate.
