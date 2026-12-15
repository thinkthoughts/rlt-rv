# RLT-SDK-003 — independent VPS acceptance

December 15, 2026. Operator-supplied terminal transcript summary; raw logs remain on VPS, not authenticated by this document.

Candidate f4669d152f37c38148eb3c63d69d9adda66cc3c5, tree 6f6303fdc3b3db39bc5757985a7d412dbaaff942. Ubuntu 22.04.5 LTS, Linux 6.8.0-138-generic x86_64, uid 1001, Python 3.10.12, Git 2.34.1, Rust/Cargo 1.97.0. OxiLean binary SHA256 ae23a89ff768fe66e0546eca2ed65a491bc31dce0ec9816f42b150556e9a3443.

## Result

G1–G7 PASS. 26 stages PASS, zero FAIL, zero NOT_RUN. Exit 0. All listed SHA256SUMS entries verified. Two wheel builds identical on this host.

| Suite | Ran | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| Pins | 4 | 4 | 0 | 0 |
| Correspondence | 48 | 48 | 0 | 0 |
| Outcomes and scope | 21 | 21 | 0 | 0 |
| Nanoda identity | 10 | 10 | 0 | 0 |
| RV absent | 262 | 257 | 0 | 5 |
| RV present | 262 | 261 | 0 | 1 |
| SDK absent | 34 | 29 | 0 | 5 |
| SDK present | 34 | 34 | 0 | 0 |

Eleven skip occurrences: nine intentionally absent optional-backend tests and two additional-interpreter tests (RLT_RV_EXTRA_PYTHONS unset). Both SDK acceptance modes passed 15 checks. Offline install generated certificates, demonstrated and uninstalled without network; unrelated file retained. Pinned and patched Nanoda variants explicitly built and tested, each refused under the other's identity. Pinned execution ERROR reproduced; patched candidate accepted positives and rejected registered invalid controls. No upstream acceptance claim.

Three historical kernel pins unchanged. RV004 recomputed assessment SHA256 7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63. Trusted fixture execution refused without explicit consent. Historical kernel replay passed.

## Evidence locations

Source ~/rlt-sdk-003-source.JSBVcL (6.3M); output ~/rlt-sdk-003-acceptance.Oedt2K (181M); transcript ~/rlt-sdk-003-acceptance.log. 13G available at completion. Output includes steps.tsv, skips.tsv, summary.json, identities.txt, SHA256SUMS, logs, both Nanoda records, RV004 assessments and distribution wheels.

## Scope and next step

The acceptance script does not independently rerun the complete historical OXI matrices; those remain developer results under SDK-003. Separate OxiLean adapter reader remains lenient as documented. Correspondence is structural, not a general proof of source fidelity or definitional equality. The accepted package labels are RV 0.4.0+sdk003 and SDK 0.1.0.dev2; historical evidence version remains 0.4.0.

Permanent installation has not been upgraded by this replay. No default-branch merge or release publication is implied. Next: controlled installation with rollback, then SDK-002 research workspace implementation.
