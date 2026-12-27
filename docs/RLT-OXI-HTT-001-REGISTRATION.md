# RLT-OXI-HTT-001 — Mathlib coproduct proof discrepancy

Status: PROPOSED / NOT RUN. Intake 2026-12-26–27 UTC. Separate from RLT-OXI-003 and existing RV acceptance gates. No priority-register change or new backend acceptance is implied. Do not alter frozen candidates, existing verdicts or upstream issues. Approve the prospective gates before execution.

## Observed intake (pre-registration, not acceptance)

RLT-HTT-001A reviewed Book PR #1986 at head `280e3573f495e30c0a20d8ab776b432878d447ef`, base `6a9de5772cae0e0707afff758f9b370d7a184f06` ([registration](https://github.com/thinkthoughts/higher-topos-theory/blob/c604c81c0257278c69351c1b7802dd055647994b/research/rlt-htt-001a/REGISTRATION.md)). Native targeted/full builds passed. A cross-version OxiLean run verified 69,114 of 69,198 exported declarations; 84 rejected, 0 unsupported, exit 1. Target verdicts: 23 verified, 5 rejected, each reported dependency chain ending in the same Mathlib declaration.

The sole direct rejection is `CategoryTheory.Limits.coprod.functor._proof_8`, TypeMismatch. Isolated Mathlib-only export: 554 verified, 1 rejected, 0 unsupported, exit 1. The full and isolated reports contain identical direct diagnostic SHA-256 `9cb88af25396d80896c26739024b1bda55863a295cbaf2030fa2cdb62690a0cc` (UTF-8 detail string). Unchanged Mathlib source was compiled separately by native Lean, exit 0; overlay export after a search-path repair has identical bytes to the original isolated export. The initial unsuccessful overlay attempt produced an empty file and is retained separately; it is not verification evidence. These are user-operated VPS execution records, subsequently inspected from uploaded archives. This is a reproducible reported disagreement, not an established native/exporter/checker defect, nor an invalidity finding about HTT.

## Pins and evidence

- Mathlib `fc4f59e577feb1a4956671bc04ac18aaaf8cd842`, source `Mathlib/CategoryTheory/Limits/Shapes/BinaryProducts/BinaryProducts.lean`.
- Native Lean v4.36.0, commit `611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9`; exporter 3.1.0, executable SHA-256 `8298d4412a1f8986b5dbfd1d9925211778d8d320fc47b72040c8fdfdd5b603d5`.
- OxiLean 0.1.7, source checkout reported `201c32c46c40b1ba6addfac17a3ed7800316254c`, executable SHA-256 `47b474c3382e9366913acceb156f98a445f1d21a8a84948ebb689001b4757575`; checker pin Lean v4.37.0-rc1 / exporter commit `0b77e12952ad39077d80d8bd6b66d601f225c321`, reader format 3.1.0. Strict pinned-header enforcement intentionally omitted in the observed cross-version run.
- Isolated root NDJSON (2,003,385 bytes): `c7637e7f0c5716d54196ebfa5504b57482df7446ce79c8dea96c06382e169db6`; fresh root same. HTT export (881,336,240 bytes): `9b6df98886865236732931949dc7f35c150bf2300397a3606a65e36636719fc3`.
- Native archive `RLT-HTT-001A-native-evidence.tar.gz`: `6a2e80b0f9bc64925d1cbf77d2248622782047470e4a9b870a0c7add33619341`.
- Full independent archive `RLT-HTT-001A-independent-evidence.tar.gz`: `04932657acf1c17f692dbb6d62acf328b03b8ea06d0e7b2a39c1279262f7aa64`.
- Focused archive `RLT-HTT-001A-mathlib-reproducer.tar.gz`: `045f7a150ec7bf2a9b47818f307b3ad5a552f0494cb085d8d6d57a7ae9221c0e`.

All three outer digests and both inner manifests checked against uploaded bytes. Artifacts are retained by the researcher; they are not committed to this repository. The full and root checker reports enumerate only `propext`, `Classical.choice`, `Quot.sound` as axioms (names, not attested identities).

## Proposed prospective gates

1. **Identity and independent reproduction.** Obtain the sealed root export and verify the archive and input hashes. Establish checker executable, source, toolchain and build provenance independently; retain literal commands, stdout, stderr, exit and full JSON. Reproduce the exact direct TypeMismatch with genuine backend and unchanged export, or record a deviation. A successful replay of rejection is REPRODUCED, not proof PASS.
2. **Native and exporter discrimination.** Independently rebuild exact pinned source with its locked dependencies; export the same named declaration using the freshly rebuilt object. Verify module resolution and full export identity. Compare native kernel checking to exported expression semantics; distinguish compiler/exporter/reader/kernel hypotheses without assigning fault from an exit alone.
3. **Version controls.** Verify the strict pinned-header control rejects the cross-version file as input incompatibility, not proof rejection. Run an authentic matched-toolchain fixture on pinned Lean 4.37.0-rc1, with exact version-appropriate dependencies; any alternate Mathlib revision is a separate experiment, not a substitute for 4.36.0 replay. If available, test an independently built genuine checker with documented support for 4.36.0 and/or a second independent backend; retain unsupported/blocked statuses. Do not change source or exporter labels to bypass the gate.
4. **Single-root minimization.** Extract a smaller replayable fixture preserving the same failure, not just a similarly named error. Identify first divergent conversion/type judgement, relevant definitions and reduction; trace proof/type and reproduce native behavior. Preserve original full export. Test counterexamples and genuine valid/invalid fixtures, including wrong axiom identity where supported.
5. **Adjudication and reporting.** Classify as checker defect, exporter defect, native discrepancy, version incompatibility or unresolved only as supported by comparisons; distinguish 1 direct rejection from 83 propagated rejections. If a fix is warranted, register a new candidate and rerun exact original root and full HTT export plus negative controls; do not convert other gates or old evidence retroactively. Publish immutable logs and a bounded impact statement, then stop for user approval before upstream contact.

This registration is prospective. It neither certifies the five affected HTT declarations nor supplies RLT-RV axiom identity or mathematical source correspondence.
