# RLT-OXI-001 O2 — Independent acceptance and one-page result

VPS operator Dan Hawkley, run completed 2026-12-21 00:32 UTC (Dec 20 Denver). Reviewer ChatGPT. **O2 and Correction 001 accepted**, source candidate `1ce59ddcb6811c83fde614ace26968620033bde8`, tree `3f917cc6187f775d4b64c9f8627a726dc2deb2c3`. O1/O1-F01 source, spec and registered corpus unchanged. This is bounded same-export evidence, not universal kernel soundness or formal/physical correspondence.

## Pins and evidence

- [Registration 001](RLT-OXI-001-O2-REGISTRATION.md) `7fb2dbfb4ce95f982d5a5981879d74f1c71f649f`; [controls](RLT-OXI-001-O2-CONTROLS.md) `78994f16ce1ffbb26d8a5c61d90b39fd3791c509`; [Correction 001](RLT-OXI-001-O2-CORRECTION-001.md) `8d49b04cd889cf84038b41368fe22314fc6b9590`; developer evidence `542b77f7b175129d27d7b7efaef5c1bab53deb50`.
- Roster SHA-256 `25d16ba3d59b2e349752c4674465e344d7d5f2e7ed01b3e4a3a0984f1bb4359c`, spec v1.0.0 `dc77329df900cfbcdd7ae556afd5290df44db9af3913b699e7d40da5cc05ec0c`.
- 15 distinct frozen exports (17 paths, two aliases counted once); 263 record occurrences, 432 member declaration occurrences, 45 actual backend executions. OxiLean observation reused in both matrices. Export producers recorded as Lean 4.32.0-rc1 and 4.37.0-rc1, format 3.1.0.
- OxiLean 0.1.7 source `906967a92fe89636fbf6c03b4baba748c0d30345`, Lean4export `0b77e12952ad39077d80d8bd6b66d601f225c321`; Nanoda pinned `7aa17cf6d5aca6a298db935f5a317076db2d1e25`, patched tree `7fa75d0c7ee002e5c472e831088308d71f6d14aa`; Rust 1.97.0. Executable digests (OxiLean, pinned, patched): `47b474c3382e9366913acceb156f98a445f1d21a8a84948ebb689001b4757575`, `ddd38910c8291cd495b416665e4abfb320fe56761473ebe3c8309250be1ecd1c`, `73161a30ff6177f45d79160519a14c1e8e1b929f3c4c3c3aae760814d2b3823c`.
- Replay limits: serial 900 s, 4096 MiB address space per execution, Nanoda 512 MiB stack, one thread, nat/string extensions, permissive axiom policy. OxiLean no extra flags.

## Actual counts (263 records per engine)

| Engine / scope | PASS | FAIL | ERROR/execution_failure |
|---|---:|---:|---:|
| OxiLean local | 250 | 13 | 0 |
| OxiLean closure | 250 | 13 | 0 |
| Nanoda pinned local | 251 | 4 | 8 |
| Nanoda pinned closure | 243 | 10 | 10 |
| Nanoda patched candidate local | 256 | 7 | 0 |
| Nanoda patched candidate closure | 250 | 13 | 0 |

All other outcome counts zero in this registered corpus; distinct outcomes and raw diagnostics retained. PASS requires admitted named evidence; FAIL is proof rejection, not statement refutation; ERROR is no usable verdict, not proof rejection. UNSUPPORTED, TIMEOUT and NOT_RUN remain separate; INCONCLUSIVE is an RV aggregate status, not a declaration verdict.

| Matrix (not pooled) | agree_pass | agree_fail | dependency_propagation | execution_error | kernel_disagreement |
|---|---:|---:|---:|---:|---:|
| Primary: OxiLean / pinned | 243 | 4 | 6 | 10 | 0 |
| Sensitivity: OxiLean / patched candidate | 250 | 7 | 6 | 0 | 0 |

**Exact kernel-disagreement lists:** primary `[]`; sensitivity `[]`. No disagreement is hidden by treating ERROR as PASS or FAIL. Ten paired pinned-to-patched closure outcomes change: seven ERROR → PASS (five local errors become PASS and two already locally PASS); three ERROR → FAIL (the three deliberate indexed-projection negatives). Remaining 253 rows unchanged. All seven registered Nanoda cases match prior expectations in every engine. Names and native diagnostics are in the original matrix and summary files inside the archive; no raw diagnostic is rewritten. The patched candidate is a sensitivity comparison, not a third independent kernel or an upstream-approved fix.

Official Lean 4.37.0-rc1, commit `0b77e12952ad39077d80d8bd6b66d601f225c321`, separately checked RLT001, IndexedProj and IndexedProjParam source modules: three exit 0, before=after=registered source hashes, no timeout; reviewer-approved supplement `216b2cbb1308cf8c6d210c640c6c62553866a38b80a9ed04eb77256ce032fe76`. Native-source observations are module scoped, not same-export replay; they have the 900 s deadline and no replay address-space cap.

## Independent gate

22/22 stages PASS; 45/45 O2 plus 42/42 correction controls; 23 O2 tests; O1 controls 46/46, M01–M11 detected, F01 tests 2/2. RV 285 (one optional extra-interpreter skip), SDK 139 and Studio 60, all non-skipped tests pass. Outer archive received and verified, 318 unique regular-file entries; nested comparison 264 and native 8 exact files verified. Recomputed live comparison from raw evidence using pinned O2 validator and accepted O1 source: VERIFIED, COMPLETE, 0 problems. Recomputed native validation: VERIFIED, OBSERVED, 3. Recomputed procedure finish on a copy: PASS. Reviewer did not rerun the live kernels. Pass 1 [receipt](RLT-OXI-001-O2-PASS1-REVIEW.md) is separately preserved; only its supplement was independently received.

Original archive SHA-256 `a75ce7b309d89381c7913ad54a99a35312150386ff428861f06b8e0a3665a454`; outer manifest SHA-256 `92497dd4a1daca0bb0b3bf48358d33c75f2c7ce51dcbb803ded1712fc5f194ff`. Comparison manifest `3fb29606e6b73876a56509f483cf97e52c54fb42eb230de2efec2aa83a52fae3`. Exact original archive is preserved byte-for-byte through five Base64 parts, [evidence directory](evidence/rlt-oxi-001-integration/o2/vps-pass2-20261221003207), archive publication commit `14e7b16abe64cfeb2121fd08103517cb94e261a3`; each part read back and compared to original encoding. Reconstruct in a Linux checkout of the evidence branch:

```sh
P=docs/evidence/rlt-oxi-001-integration/o2/vps-pass2-20261221003207
A=/tmp/rlt-oxi-001-o2-vps-pass2-20261221003207.tar.gz
cat "$P"/archive.part-*.b64 | base64 -d > "$A"
echo "a75ce7b309d89381c7913ad54a99a35312150386ff428861f06b8e0a3665a454  $A" | sha256sum -c -
D=$(mktemp -d)
tar -xzf "$A" -C "$D"
(cd "$D" && sha256sum -c SHA256SUMS --quiet)
cat "$D/O2-SUMMARY.md"
# From the pinned candidate checkout, with its installed RV/SDK:
E=docs/evidence/rlt-oxi-001-integration/o2
python3 -I "$E/o2.py" validate "$D/comparison"
python3 -I "$E/o2.py" native-validate "$D/native" --supplement-sha256 216b2cbb1308cf8c6d210c640c6c62553866a38b80a9ed04eb77256ce032fe76
python3 -I "$E/procedure.py" stages "$D/stages.tsv" --pass 2
```

For fresh execution, use the two-pass procedure in the [developer evidence](RLT-OXI-001-O2-CORRECTION-001-EVIDENCE.md), exact O1 backend build identities and approved native release, and a fresh supplement review before pass 2.

**Disposition:** O2 closed. No O3 implementation, main merge, SDK-004D, native kernel edits or deployment. Corpus is bounded and includes intentional invalid proofs and permissive axioms; no claim of axiom-free proof, universal agreement, same source/export fidelity or mathematical truth follows from these counts.
