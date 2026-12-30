# RLT-PRUFOLD-001B — lock reconciliation probe 001

2026-12-30. Operator terminal transcript following amendment 604806e141029aeec58ba1441a30536d50e14115. Fresh unmodified SP1 checkout 7534b7c89e2747b42a2b989abc9c2a7518118ab8; original lock Git blob fda31999ef0fbde28303d3a57cda2e63ba181df3 verified by command guard. Workspace /home/dan/rlt-sp1-lock-review.TpeGQu.

| Artifact or outcome | Reported |
|---|---|
| Original lock SHA-256 | acfac936abe1ae9db763ebf7fb5c0eff344a41d83e7073d616edeadae33866d8 |
| Proposed lock SHA-256 | 78d8363d9fe8748e3bbfe53d9b0c3f772b834d23adcb46fb0f178b06194e115d |
| Git diff statistic | 1 insertion, 0 removals, examples/Cargo.lock |
| Proposed diff | /home/dan/rlt-sp1-lock-review.TpeGQu/lock.diff (content not supplied yet) |
| Cargo metadata --offline | Exit 101, addchain v0.2.0 not cached |
| Warnings | Unused sha2 and curve25519-dalek patches (as in attempt 002) |

The lockfile was changed before metadata returned an error, despite unmodified upstream checkout. This isolates the observed lock proposal from the research wrapper, but the exact semantic change is not yet established. No successful dependency resolution, compilation or proof. Proposed file is a candidate, not accepted or authorized for build. Next inspect exact single insertion and confirm complete diff and both Git blob IDs. If only dependency-edge addition with no changed package versions/sources/checksums, record that fact, seal a patch and expected entire resulting lock hash; still distinguish revised lock from original and register controlled public locked fetch if needed. If change is substantive, adjudicate before acceptance. No automatic cargo update or unlocked build.
