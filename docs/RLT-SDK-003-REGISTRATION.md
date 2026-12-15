# RLT-SDK-003 — correspondence integration and release consolidation

Registered December 14, 2026. Design only; no implementation or installed upgrade. SDK-002 workspace specification remains intact; consolidate the software before implementing it.

## Inputs
- Accepted installed baseline a87d30e9c5ceb7bf4955def99468bbfeca50ec01.
- Correspondence candidate 8af8d0f61dc127907b08998882cd81424cafaa5b.
- OXI-002 independent acceptance: https://github.com/thinkthoughts/oxilean/blob/2f69ee8d665f44183e128ab78b00c1fc9ee50bdd/rlt-oxi-002/INDEPENDENT-ACCEPTANCE.md
- Nanoda independent acceptance: https://github.com/thinkthoughts/oxilean/blob/52f275cbf2c05634c4ad37b04c281a1ceff53681/rlt-nanoda-001/INDEPENDENT-ACCEPTANCE.md

## Registered obligations
1. Integrate correspondence on a new development branch descended from accepted code; reconcile preview documentation without losing historical evidence. Expose an explicit Python/CLI interface with machine-readable versioned results and stable error semantics.
2. Keep structural correspondence distinct from definitional equality, proof replay, source fidelity and physical evidence. Strict and kernel profiles remain explicit; malformed and ambiguous inputs fail closed.
3. Preserve the outcome specification v1.0.0 and three historical RLT pins (RV003 58f1d40, RV004 5b89f97, SDK 06763c7); preserve the RV004 comparative digest. Native Lean source outcomes must not masquerade as export replay.
4. Add the indexed projection regression as an optional pinned backend fixture; distinguish unpatched Nanoda execution error from patched candidate behavior. Never silently install or select the patched backend. Upstream approval is not a release dependency.
5. Run full existing regressions, correspondence controls and offline installed SDK acceptance, with optional backends present and absent; verify installation/uninstall, identity checks, trusted fixture consent and sandbox boundaries. Record skips and failures separately.
6. Produce a reproducible release candidate, exact source and dependency pins, documentation, CI and one consolidated independent VPS acceptance procedure. Do not claim package publication or general platform support.

## Gates
G1 exact ancestry and pin preservation; G2 correspondence positive/negative controls and schema; G3 native/normalized outcomes and shared-export scope; G4 unchanged historical RV004 result; G5 Nanoda fixture expected behavior by explicit backend identity; G6 regression and clean non-root install/offline replay/uninstall; G7 independent acceptance procedure and complete evidence. No default-branch merges, release publication, permanent installation changes or SDK-002/Studio implementation without subsequent authorization.

## Scope
Hash-verified reconstruction establishes sufficiency of the metadata change, not original artifact custody. Checkers sharing serialized inputs share an export-path trust boundary. Native checking, structural comparison and mutation controls address distinct aspects, not complete exporter correctness.
