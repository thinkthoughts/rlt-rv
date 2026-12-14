# Integrated independent acceptance — 2026-12-13

Historical evidence baseline (not the release-preparation branch tips):

- RLT: 5b89f97a32f0628e5a810e3e47eb049352535107
- RLT-RV: c8e4c66bd2e295dca5c53cc457328bd209b76505
- RV-003 formalization kernel: 58f1d40b3e07fb0e2681e5208da319a1f388a7ce

Operator-supplied VPS transcript: /home/dan/rlt-integration-001.log; workspace /home/dan/rlt-integration-001.1Qjf6D. This summary is derived from that transcript, not a newly executed test or independently authenticated log.

Python 3.10.12; Rust/Cargo 1.100.0; Linux 6.8.0-138-generic; Lean available. Namespace preflight succeeded. RLT acceptance and direct AG-F02 regression passed; kernel unchanged against 6514e29a59e2805b7feded176763318afe05b1d5; library entries verified; audit example digests verified. Correct definition pin CURRENT/0, omitted and wrong pins STALE/3, all kernel ACCEPT; legacy fingerprint unchanged.

RV replay: 123 tests discovered, 117 passed, 6 recursive replay tests skipped; 10 kernel tests executed; 12 formal theorems accepted; formal artifacts identical; self-verification 13/13 VERIFIED_PASS; Euler fixture and second rebuild identical. Comparative demonstration SUPPORTED, universal correctness not established.
Assessment SHA-256: 7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63.

Final transcript: RLT INTEGRATED REPLAY: PASS; both pinned source identities confirmed.

CI at historical pins: https://github.com/thinkthoughts/rlt/actions/runs/49186797914 and https://github.com/thinkthoughts/rlt-rv/actions/runs/49186890439 both success.

Limits: finite tests and conditional mathematical statements do not prove whole-program correctness; result digests do not authenticate origin or excluded metadata; namespace isolation is not unrestricted hostile-code containment. No release tag or merge authorized by this record.
