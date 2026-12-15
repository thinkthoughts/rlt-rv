# RLT-SDK permanent installation 001

Operator-provided terminal transcript, summarized 2026-12-14. Raw log remains on VPS at ~/rlt-sdk-permanent-install.log; not independently authenticated or included here.

## Installed identities

- SDK 0.1.0.dev1; RLT-RV 0.4.0 at a87d30e9c5ceb7bf4955def99468bbfeca50ec01, tracked source clean.
- RLT 06763c72114953a9b1f2251b8e7d993aae9674a6, tracked source clean.
- RLT executable SHA256 5f9be0b94b3aedb001b63303f01b68b01a590033491e7471b1b89496070bb776.
- Rust 1.97.0; Linux x86_64; Python 3.10.12.
- OxiLean 0.1.7, source 906967a92fe89636fbf6c03b4baba748c0d30345; executable SHA256 ae23a89ff768fe66e0546eca2ed65a491bc31dce0ec9816f42b150556e9a3443. Source artifact hash checked before copying; installed backend identity check passed.
- Nanoda per-declaration research harness copied from independent replay; availability and demonstration results checked. Installed Nanoda binary digest not recorded in transcript.

## Operational results

- Non-root permanent installation at ~/.local/share/rlt-sdk; optional backends at ~/.local/share/rlt-backends; command links in ~/.local/bin.
- Three generated certificate manifests matched. Theorem library verification exit 0.
- Doctor after backend installation: 14 OK, zero failing, zero warning.
- Mathematical claim 30 = 2 × 3 × 5 VERIFIED under NAT-DEC, PEANO-ARITH, unconditional; digest cf0250c633adbb91b0e16c22382f002af174c07d4028ec0a9af0f8ceaf26987e. Python API assertion passed.
- SDK demonstrations: 35 MATCH, 0 MISMATCH, 0 SKIPPED.
- RV004 assessment digest 7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63 reproduced.
- Lean backend demonstrations: all registered expectations met, including statement mismatch, redefined dependency, invalid proof and admitted proof controls. Nanoda execution errors and dependency propagation retained; native Lean NOT_RUN in those comparisons.
- Installed storage 219M SDK, 2.7M optional backends; approximately 19G available.

## Boundaries

This is successful permanent per-user installation, not package-index publication, universal correctness, hostile-code containment or full Lean-inclusive corpus reproduction. Optional backends are separately managed from the SDK uninstall manifest. Shell PATH persistence was not tested in a new login. Historical pins and unresolved OXI-002 obligations remain unchanged.
