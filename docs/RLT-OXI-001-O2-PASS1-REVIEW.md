# RLT-OXI-001 O2 — Pass 1 native identity review

Operator: Dan Hawkley. Reviewer: ChatGPT. Operator run 2026-12-20 UTC. Candidate `1ce59ddcb6811c83fde614ace26968620033bde8`, reported tree `3f917cc6187f775d4b64c9f8627a726dc2deb2c3`. Source candidate and evidence remain unchanged.

**Approved for pass 2 only:** the exact uploaded `rlt-oxi-001-o2-pass1-supplement.json` has independently computed SHA-256:

`216b2cbb1308cf8c6d210c640c6c62553866a38b80a9ed04eb77256ce032fe76`

This matches the VPS transcript. The uploaded supplement says READY, problems [], registration 001 and correction 001 match. The exact three registered source IDs, paths, source digests and order match the candidate registration; the observed digests equal the registered digests. All three commands use the recorded Lean executable, the corresponding absolute source path, a fresh empty working directory, 900 s deadline and null address-space bound. Native_source module observations are separate from export replay.

| Identity | SHA-256 |
|---|---|
| Official 4.37.0-rc1 Linux release archive | 2e1bbb832870bb81b7131cb70b13aec2cc7ed9f22e2bdbb236b86076ae20382d |
| Extracted bin/lean | d42bdbe506509e88ecadfef183c0df6f55ddb4dd0c7a9933cb224000c0688490 |
| Extracted bin/leanexport | 4f5226680a15811444273975284fcb78cf7f8e6af7afa6312ab41a5b945b8542 |
| Lean version stdout | 91cb3661433be8a70db28be8ac1889777bc65ed26eafa0e835f229b4e0e4baae |

The operator verified the archive digest and the two freshly extracted binaries before pass 1; their digests and version match the previously recorded independently extracted developer-host official release identities. The uploader's JSON was inspected directly and matched those values. The reviewer did not independently download the entire release again. Lean reports commit 0b77e12952ad39077d80d8bd6b66d601f225c321, exit zero. RLT root commit 06763c72114953a9b1f2251b8e7d993aae9674a6.

The pass 1 operator transcript shows 20/22 stages PASS; two native stages NOT_RUN as designed. Comparison validator VERIFIED, COMPLETE, zero problems; 45/45 O2 controls, 42/42 procedure controls, 46/46 O1 controls, all 11 mutants detected, 285/139/60 regression tests with one optional extra-interpreter skip. Outer seal reported 306 files verified. Result INCOMPLETE, exit 3. The operator-reported pass 1 archive digest is `c7bf600fc53b0169aec2336de8e056458820338b7feec86c48f5d83d88c2b61f` (not yet independently received). Work directory `/home/dan/rlt-oxi-001-o2.cYimAa`. Preserve pass 1 and use its original supplement at the same paths for pass 2, checking all identities again; no source changes or additional downloads needed.

This approval authorizes the pinned pass 2 native-source run, not O2 closeout. Full pass 2 evidence must be received, verified and reconciled before acceptance. O3, SDK-004D, main and native kernels remain untouched.
