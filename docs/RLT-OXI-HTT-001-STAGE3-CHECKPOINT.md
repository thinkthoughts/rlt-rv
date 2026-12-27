# RLT-OXI-HTT-001 — minimal opaque-hint discrepancy checkpoint

User-operated VPS transcript, evidence `/home/dan/rlt-oxi-htt-minimal.eP13wM`. Matched Lean 4.37.0-rc1 exporter and OxiLean 0.1.7; strict pinned header flag used per supplied command. Native HintFixture.lean compiled successfully. Two generated safe definitions use identical structure-constructor lambda bodies and matching Eq.refl proofs; names differ and the intended variable is regular versus opaque reducibility hint.

- regular: exit 0, 5 verified, 0 unsupported, 0 rejected.
- opaqueHint: exit 1, 4 verified, 0 unsupported, 1 rejected.
- Only rejected target rlt_opaqueHint_proof. TypeMismatch expected equality involving alias application versus constructor application; got reflexive equality between constructor applications. Context checking Eq.refl RLTBox (RLTBox.mk Nat.zero).
- Both were genuine matched native Lean exports. No forged header or modified checker. The minimal TypeMismatch is distinct from the large original diagnostic but consistent with its first textual difference at NatTrans.mk versus NatTrans.mk._to_dual_1, an opaque-hint definition.

This supports the opaque-hint unfolding hypothesis. Need independent archive inspection, actual exported record/hint comparison, and checker source trace before assigning the exact failure branch or proposing a fix. No acceptance of current checker, no evidence of false theorem acceptance, and no upstream issue posted. Confirm strict pinned header and executable digests in subsequent replay; this snippet did not independently rehash the executables or capture explicit native exit separately.
