# RLT-RV-005 — Independent acceptance

Date: 2026-12-14 (operator-provided VPS transcript, reviewed in ChatGPT). This is a summary of the transcript, not a signed or independently authenticated log.

## Accepted source and environment

- RLT-RV: `ad867bc62f633a0ba8d419622093bab32484a012`, clean before and after.
- Ubuntu 22.04.5 LTS, Linux 6.8.0-138-generic, util-linux 2.37.2, Python 3.10.12, ordinary user uid 1001.
- 12 SquashFS mounts, all read-only.
- Existing independently built OxiLean executable SHA-256: `ae23a89ff768fe66e0546eca2ed65a491bc31dce0ec9816f42b150556e9a3443`.
- Operator log: ~/rlt-rv-005.log; workspace ~/rlt-rv-005.47PIRC. Raw transcript not included in this commit.

## Results

| Obligation | Observed |
|---|---|
| System Python sandbox tests | OK (1 skipped) |
| Home and temporary directory venv tests | OK (3 skipped each), including original failing replay test |
| Full replay | PASS; 195 tests discovered, 188 passed, 7 skipped |
| Formal artifacts and kernel-check record | IDENTICAL |
| Euler workspace and repeat rebuild | IDENTICAL |
| RV-004 comparative demonstration | SUPPORTED; reference digest identical |
| SDK installation and doctor | PASS, non-root |
| SDK tests | 25 passed, 0 skipped |
| Mathematical and comparative demonstrations | 23/23 and 12/12 matched |
| SDK negative controls and uninstall | PASS |
| SDK acceptance | PASS (13 checks) |
| RV-005 acceptance | PASS |

RV-004 assessment SHA-256: `7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63`.

All three historical RLT pins remain unchanged: formal `58f1d40b3e07fb0e2681e5208da319a1f388a7ce`, audit `5b89f97a32f0628e5a810e3e47eb049352535107`, SDK `06763c72114953a9b1f2251b8e7d993aae9674a6`.

## Scope and open obligations

This reproduces the RV-005 correction on the actual host where RV-004 isolation failed. The transcript does not enumerate the reasons for every skipped test; do not infer they ran. The sandbox remains for trusted local fixtures, not arbitrary hostile code.

Earlier RLT-OXI-001 independent replay at harness `201c32c46c40b1ba6addfac17a3ed7800316254c` and RLT-RV `d21905cbce43cba95ba9380fc659d448f199d8f5` passed 18 required stages, 4,071 focused Rust tests (13 ignored), all four TCB gates, 23 upstream fixture controls, 22 registered controls, 14 damaged-report controls and the 48-entry comparative matrix subset. The full RV regression failure in that run is addressed by this separate RV-005 acceptance. The full Lean-inclusive matrix was not independently replayed; cross-host executable identity differs; Init count discrepancy and upstream full mutation benchmark remain open.

CI run 49423500924 at the accepted commit: both replay jobs passed; SDK Python 3.10 failed because three optional OxiLean tests skipped (backend absent), and Python 3.13 SDK job was cancelled. CI correction is a separate obligation. No release or default-branch merge is implied.
