# Draft feedback for OxiLean maintainers — RLT-HTT-001A

DRAFT / NOT POSTED. The proposed [RLT-OXI-HTT-001 registration](RLT-OXI-HTT-001-REGISTRATION.md) remains unapproved and not run. The two observations below are separate. No upstream issue, priority-register change, new checker acceptance, or change to the HTT candidate is implied. Destination if approved: [cool-japan/oxilean](https://github.com/cool-japan/oxilean). A limited issue search for the declaration name, compare/axiom, and 4.36.0 returned no matches; this is not an exhaustive duplication check.

## Draft 1 — Triage request: Lean 4.36.0 Mathlib coproduct proof rejected in cross-version replay

During a separate native/replay review of HTT PR #1986 at `280e3573f495e30c0a20d8ab776b432878d447ef`, the native Lean 4.36.0 build and audit passed. OxiLean 0.1.7 reported 69,114 verified, 84 rejected, 0 unsupported. All 84 rejections trace to one direct TypeMismatch in `CategoryTheory.Limits.coprod.functor._proof_8`; 83 are propagated dependency rejections.

An isolated export of that Mathlib declaration from commit `fc4f59e577feb1a4956671bc04ac18aaaf8cd842` gives 554 verified, 1 rejected, 0 unsupported (exit 1). The direct diagnostic matches the full report. Compiling the unchanged Mathlib source separately with native Lean succeeds; exporting from the fresh native object produces byte-identical isolated NDJSON.

- Native: Lean 4.36.0 / `611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9`; exporter 3.1.0.
- Checker: OxiLean 0.1.7 / reported source `201c32c46c40b1ba6addfac17a3ed7800316254c`; binary SHA-256 `47b474c3382e9366913acceb156f98a445f1d21a8a84948ebb689001b4757575`.
- Checker pins Lean 4.37.0-rc1. Strict pinned-header mode was deliberately not used. This is a cross-version probe, **not** evidence of a defect under the supported matched toolchain.
- Isolated NDJSON: 2,003,385 bytes, SHA-256 `c7637e7f0c5716d54196ebfa5504b57482df7446ce79c8dea96c06382e169db6`; sealed reproducer archive SHA-256 `045f7a150ec7bf2a9b47818f307b3ad5a552f0494cb085d8d6d57a7ae9221c0e`. Both are retained and can be provided after approval; not attached to this draft.

Question: Is this expected cross-version incompatibility, or would you welcome the isolated reproducer to help distinguish exporter/reader/kernel conversion behavior? Our next proposed experiment is a genuine matched-toolchain control. The HTT proofs are not implicated by this discrepancy alone.

## Draft 2 — Comparator policy clarification: canonical identity of permitted axioms

The pinned [VERIFY.md](https://github.com/cool-japan/oxilean/blob/201c32c46c40b1ba6addfac17a3ed7800316254c/docs/VERIFY.md#comparing-with-a-challenge---compare) describes the dependency-closure policy and the default permitted axioms.

In a disposable Lean 4.36.0 fixture with the same checker, a valid theorem of True is established (exit 0); a well-formed invalid proof is rejected (exit 1); a theorem using an unauthorized axiom of True is not established (exit 3). When the unauthorized axiom record bears a permitted standard name but has a noncanonical type, the comparator returns ESTABLISHED (exit 0), with an otherwise identical challenge statement. The challenge has no canonical declaration for that name. The target True is mathematically true; this does not demonstrate acceptance of a false theorem or an error in checking ordinary proof terms.

This isolates a policy difference: permitted-name checking versus canonical identity checking for axioms absent from the challenge. The separate RLT-RV structural helper distinguishes the fixture from the canonical axiom reference, but the entire RLT-RV pipeline was not accepted or run in this investigation.

Question: Is the current interpretation of permitted axioms intentionally name-only unless the challenge includes their declarations, or should the default require canonical type and identity even when the challenge does not mention them? Would a canonical-reference option or a documented requirement on challenge exports be appropriate?

The complete fixture archive is retained with digest `aab4185c9c067fbba54e4411f58d9c80be13f1437143ba23c40e13ca7302cd64`. No fixture has been posted upstream. See [A06 checkpoint](https://github.com/thinkthoughts/higher-topos-theory/blob/ad8b5bfbae2c4e9ea6da24e3fb2a4854e0cc44de/research/rlt-htt-001a/A06-CONTROLS.md). Given the version difference, neither observation is represented as a confirmed current-release bug. If maintainers consider the policy security-sensitive, offer the fixture through their preferred private disclosure route rather than opening a public report with it.

## Decision requested

Keep both feedback items in draft until the researcher chooses between maintainer inquiry now or prior matched-toolchain investigation. Do not confuse the source-applicability question, native build, comparator policy, and cross-version rejection. No result here changes RV-DEV-017 or RV-DEV-018 status.
