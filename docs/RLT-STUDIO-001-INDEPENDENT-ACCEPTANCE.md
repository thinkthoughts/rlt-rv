# RLT-STUDIO-001 — independent VPS acceptance

Operator terminal transcript received December 16, 2026. This record summarizes the supplied transcript; it is not a separately authenticated raw log.

Candidate: 241163b5f8a4fb061cb9563ab1cac1ae757a6087
Tree: 0249baa238f50579e89fb7200118ad5f7a6f8b71
Registration: d432ab1b250b84db3f0033a0c0691091ea18a1a0

## Result

PASS: S01–S08 all PASS; 27 stages PASS, 0 FAIL, 0 NOT_RUN; zero Studio test skips. 69 tests across server, workflow, backend, request, consent, reading and browser suites. Chromium 153.0.8010.12. Nested SDK-002: 36 PASS, 0 FAIL, 0 NOT_RUN; G1–G7 PASS. SDK-002 SHA256SUMS verified during procedure.

All accepted files preserved. Temporary installation removed; no Studio process remained. Permanent installation inventory of 16,405 files and links unchanged by names, sizes, times and targets (not a content-hash comparison).

## Environment and evidence

Ubuntu 22.04.5 LTS, Linux 6.8.0-138-generic x86_64, uid 1001, Python 3.10.12, Git 2.34.1, Rust/Cargo 1.97.0. Storage preflight 11468 MiB free, 6144 MiB required; final 10842 MiB free, evidence directory 643 MiB.

Source: ~/rlt-studio-001-source.v1B6dr
Evidence: ~/rlt-studio-001-acceptance.Xq6ExZ
Terminal log: ~/rlt-studio-001-acceptance.log

## Remaining steps and limitations

Verify outer Studio SHA256SUMS and nested SDK-003 SHA256SUMS before permanent installation. Studio has not yet been permanently installed or publicly deployed. Chromium-only browser coverage and screen-reader use remain limitations. Retain accepted dev3 and rollback installations; use private loopback access through SSH initially. Ambient Nanoda without provenance must not be silently promoted. No new Claude implementation assignment required for this acceptance.
