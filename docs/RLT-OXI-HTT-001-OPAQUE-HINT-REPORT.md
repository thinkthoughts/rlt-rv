# RLT-OXI-HTT-001 — opaque reducibility hint false rejection

Status: reproduced on user-operated VPS; artifacts independently inspected. Draft upstream report, not posted. No patch or new checker acceptance.

## Reproduction

OxiLean 0.1.7, reported source commit `201c32c46c40b1ba6addfac17a3ed7800316254c`, previously pinned binary SHA-256 `47b474c3382e9366913acceb156f98a445f1d21a8a84948ebb689001b4757575`. Lean v4.37.0-rc1 commit `0b77e12952ad39077d80d8bd6b66d601f225c321`; bundled exporter and format 3.1.0. Strict header enforcement, no Mathlib required for minimal case.

[Native fixture, original genuine exports](https://github.com/thinkthoughts/rlt-rv/tree/479af2cab853e39130c7567e64a44e2f80f92fd5/docs/rlt-oxi-htt-001). The native source uses Lean.addDecl to submit safe definition and theorem declarations to the kernel. No sorry or custom axiom. Both cases have the same constructor-alias lambda and Eq.refl witness; the relevant distinction is the definition's reducibility hint. The declarations have separate names.

To regenerate with the exact installed Lean toolchain, run in a fresh directory containing HintFixture.lean:

```sh
export ELAN_TOOLCHAIN=leanprover/lean4:v4.37.0-rc1
P="$(lean --print-prefix)"
export LEAN_SYSROOT="$P"
export PATH="$P/bin:$PATH"
lean -o HintFixture.olean HintFixture.lean
LEAN_PATH="$PWD" "$P/bin/leanexport" HintFixture -- rlt_regular_proof > regular.ndjson
LEAN_PATH="$PWD" "$P/bin/leanexport" HintFixture -- rlt_opaqueHint_proof > opaqueHint.ndjson
oxilean-verify --require-pinned-header --json-full --json regular.json regular.ndjson
oxilean-verify --require-pinned-header --json-full --json opaqueHint.json opaqueHint.ndjson
```

Expected: both genuine kernel-checked exports verify. Actual at tested checker: regular exit 0 (5 verified); opaque hint exit 1 (4 verified, one rejected); neither unsupported. Only rlt_opaqueHint_proof rejected, TypeMismatch while checking Eq.refl RLTBox (RLTBox.mk Nat.zero). The expected equality contains an application of the alias; the inferred equality contains the corresponding constructor application.

## Artifact inspection

Archive SHA-256 `8867af15cf2b86a222a5073f650ce4bf520cb3c6fe43bbaab0578ef7c3dc4dd2` matches the registered VPS seal. All eight manifest entries and exact inventory verified. Actual source SHA-256 `480d119be8616b6517f56198ce21372bd631d201e4c1177eb528047a1cb2402f`. Export digests:
- regular: `3b75bdf14bf955b5c1be200070a561e68f576909dac94269c6eb5b5d6326494d`
- opaqueHint: `e0259b0e080b473250844fea94d1ba95ddabe1b58c5be314bab5e30ee88e3006`

Both are genuine pinned-header exports, their hashes match the JSON report inputs, and both have 136 records. Exactly three parsed records differ: line 121 alias name; line 124 safe definition hints (regular 1 vs opaque); line 125 theorem name. All type/value expression records, declaration indices, and remaining records are identical. The published source and both NDJSON files were fetched back and their SHA-256 hashes matched the archive members. No header or proof alteration.

This inspection did not rerun either kernel. The minimal VPS snippet used the existing pinned executable path but did not freshly hash it or record an independent build; this limits binary provenance to the preceding checkpoint and reported invocation.

## Likely implementation cause (static trace)

Lean's pinned [Declaration.lean](https://github.com/leanprover/lean4/blob/0b77e12952ad39077d80d8bd6b66d601f225c321/src/Lean/Declaration.lean#L35-L49) describes reducibility hints as influencing reduction order, not preventing kernel unfolding. An actual opaque declaration is different from a definition carrying an opaque hint.

At the tested OxiLean source:
- [def_eq/types.rs:1410–1420](https://github.com/cool-japan/oxilean/blob/201c32c46c40b1ba6addfac17a3ed7800316254c/crates/oxilean-kernel/src/def_eq/types.rs#L1410-L1420): get_hint returns a hint only if hint.should_unfold().
- [reduce/types.rs:1959–1979](https://github.com/cool-japan/oxilean/blob/201c32c46c40b1ba6addfac17a3ed7800316254c/crates/oxilean-kernel/src/reduce/types.rs#L1959-L1979): the predicate excludes Opaque.
- [def_eq/types.rs:1158–1185](https://github.com/cool-japan/oxilean/blob/201c32c46c40b1ba6addfac17a3ed7800316254c/crates/oxilean-kernel/src/def_eq/types.rs#L1158-L1185): lazy delta reduction can stop when neither head has an admitted hint.
- [reduce/types.rs:1175–1181](https://github.com/cool-japan/oxilean/blob/201c32c46c40b1ba6addfac17a3ed7800316254c/crates/oxilean-kernel/src/reduce/types.rs#L1175-L1181): Default transparency also uses should_unfold().
- [declaration/types.rs:689–706](https://github.com/cool-japan/oxilean/blob/201c32c46c40b1ba6addfac17a3ed7800316254c/crates/oxilean-kernel/src/declaration/types.rs#L689-L706): definitions return their stored hints; actual opaque declarations and theorems also yield Opaque, and value() can return their bodies.

The static paths and controlled result strongly support conflation of a definition's opaque hint with non-unfoldable declarations. This is not a dynamic execution trace or tested patch. A correction must distinguish declaration kind from heuristic unfolding order; indiscriminately permitting all Opaque hints or all stored values to unfold is inappropriate.

## Impact and requested next action

Original isolated Mathlib repro on Lean 4.36.0: 554 verified/1 rejected, and genuinely matched 4.37.0-rc1 release: 545 verified/1 rejected. Both fail CategoryTheory.Limits.coprod.functor._proof_8 with identical diagnostic digest `9cb88af25396d80896c26739024b1bda55863a295cbaf2030fa2cdb62690a0cc`. The Mathlib diagnostic's first textual divergence involves NatTrans.mk versus a generated opaque-hint definition. The full HTT run had one direct and 83 propagated rejections. The smaller fixture reproduces the same class of reduction discrepancy, not byte-identical original diagnostic; retest original unmodified exports after a repair before adjudicating causation there.

Request maintainer review of the distinction between a reducibility hint and declaration opacity. Suggested regression gates: regular and opaque-hint definition cases both pass; genuine opaque declarations remain non-unfoldable in kernel conversion; invalid proof controls still reject; matched Mathlib and full original HTT input rerun under registered header policy. This is a false rejection finding, not demonstration of accepting an invalid proof. Limited issue search for opaque, reducibility and _to_dual_1 yielded no matching issue; not exhaustive. No current-branch retest or patch has been run. The separate comparator axiom-identity policy observation is out of scope and must not be folded into this issue.

Prepared for user approval before external posting. Neither RLT-RV nor OxiLean acceptance is granted by this report.
