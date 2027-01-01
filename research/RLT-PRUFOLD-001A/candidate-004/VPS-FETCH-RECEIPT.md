# Candidate 4 — operator VPS acquisition and fetch receipt

Candidate df50a75b42e84ae3f746069393822340f6295f66, seal fdcec194b0a2ad58b2e8ac8723ecdfc2354dbd21. Operator transcript, srv838187. Runner workspace /home/dan/rlt-sp1-c4-runner.CmtCzX; fixed build workspace /var/tmp/rlt-prufold-001b-c4.

- All 11 sealed candidate file digests matched before launch.
- Dated host Rust 1.100.0 commit 0ef1bc386059596dada8fb65b50425aab2ea637a.
- Guest sysroot: 180 archive files, 180 installed files, 0 failures.
- Ubuntu signed jammy-updates package index: signature GOOD, four packages, 0 failures; 139 extracted package files, 0 failures. protoc 3.12.4; both actual schemas compiled.
- Patched source tree 2bb4e7b7a039466e624b9e78a19544bc15781f16.
- Locked fetch examples and root exit 0. Examples lock: 811 packages, 648 registry, 45 Git, 118 path, absent=0 failed=0. Root lock: 894 packages, 805 registry, 9 Git, 80 path, absent=0 failed=0. Lock counts differ from earlier resolved metadata counts; these are not compiled package counts.
- Source tree unchanged; PASS: C4 fetch (exit 0).
- Operator-reported SHA-256 of evidence/fetch.sha256: e81cc1a955df4bf8d569487e3412ba75ef81447216859fb979523efbef2a94f5.

Adjudication: acquisition/fetch PASS on operator transcript. Full raw evidence remains on VPS; its manifest must be checked against the reported digest and all listed files verified before invoking the separate build gate. Compilation and proof NOT_RUN at this receipt. No claim of independent cryptographic verification. Candidate and seal unchanged. Build remains separately operator-invoked, with no proof authorization.
