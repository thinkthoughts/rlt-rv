# RLT-OXI-001 O0 — Independent VPS diagnostic and disposition

2026-12-20; source: Dan Hawkley's supplied VPS terminal transcript, not a separately authenticated raw log. Workdir `/home/dan/rlt-oxi-001-o0.66WTfB`. No source changes reported. Fresh detached worktrees, no RLT roots supplied, backend-free PATH.

Host: srv838187, Ubuntu kernel 6.8.0-138-generic, x86_64, Python 3.10.12. /mnt exists; basic user/network namespace probe exit 0.

| Test | Historical `dc997548d93013376939a6ce8a2f42f8f5f94557` | Accepted `59a69fb58921a924491b4fefa4c448f4a4f4c8ed` |
|---|---|---|
| Tree | 3ad2f5a87436811cd01cd0765d0ff475ccbb111f | 4d5fc6bd1f74619908379237ed48744566dda67e |
| Direct no-RLT comparison | INVALID, exit 2 | INCONCLUSIVE, exit 3 |
| Native diagnostic | IsolationUnavailable: cannot make /snap/core20/2922 read-only (rc 125) | RLT claim not audited for REQ-SPOKES, REQ-RESIDUE |
| test_clean_tree_passes | FAIL (exit 1), expected INCONCLUSIVE (3), got 2 | PASS (exit 0), 130.405 s |

Historical nested suite: 128 tests, OK with 31 skipped; Euler workspace/rebuild IDENTICAL. These results do not establish all skipped tests ran. The current result is the registered expected no-RLT behavior: no kernel audit claim established, replay success.

The exact historical mount diagnostic is documented in commit [9eaa518](https://github.com/thinkthoughts/rlt-rv/commit/9eaa518756def1dd3645a1f116699666dfd592b3), which is an ancestor of the accepted candidate and introduced mount(2)-level remounting preserving kernel-locked flags and capability drops. That commit describes the old util-linux remount attempt on an already-read-only Snap mount. The current VPS result corroborates the correction (not a new intermediate-commit bisection). Prior [RV-005 independent acceptance](RLT-RV-005-INDEPENDENT-ACCEPTANCE.md) also records the original failing replay test passing after that correction.

The separate developer-host /mnt-absent refusals remain recorded under O0 and are an environment limitation. Do not change INVALID to INCONCLUSIVE, weaken isolation, or infer a proof verdict from either refusal.

**O0 CLOSED (operator-reported VPS result).** Historical failure faithfully reproduced; accepted source meets both expected exit conditions. No additional sandbox fix is required for this issue. Raw VPS logs remain on the operator host; no assertion of archive verification here. Proceed to O1.

Reproduction command: see [integration registration](RLT-OXI-001-INTEGRATION-REGISTRATION.md) O0. The worktree logs are historical-comparison.log, historical-replay.log, accepted-comparison.log, accepted-replay.log, environment.txt, and the two comparison assessment directories.
