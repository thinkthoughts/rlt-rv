# RLT-PRUFOLD-001B — root workspace FETCH receipt

2026-12-30. Operator transcript, VPS srv838187. Registered amendment 023dd367865b9854ee5bdcdfeb6245289fd24683. Fresh checkout at 7534b7c89e2747b42a2b989abc9c2a7518118ab8; workspace /home/dan/rlt-sp1-root-fetch.zGMdeO.

- Root Cargo.lock guard (original Git blob dff7c2119a76f34bb0bcf1ef0a41e682da15b3a3) and post-resolution checksum: PASS, reported Cargo.lock: OK.
- cargo +stable metadata --locked --format-version 1: exit 0.
- Resolved root workspace packages: 876 (not count of compiled or newly downloaded packages).
- Metadata SHA-256: 08b6b699e2740be3c42f7190a9a508ad927eb14b1d3cea2d88abd91bd21a58cf.
- Reported marker: PASS: root workspace locked metadata; runner exit 0.

Adjudication: root FETCH PASS on operator-reported evidence; raw metadata and fetch log remain on VPS. Outer examples FETCH previously passed (811 packages). Counts overlap and must not be added. No further lock reconciliation indicated by this transcript. Neither compilation nor proof is established by metadata. Before retrying build, seal explicit native-runner nested locking and recheck both workspace locks. Previous build failure remains recorded.
