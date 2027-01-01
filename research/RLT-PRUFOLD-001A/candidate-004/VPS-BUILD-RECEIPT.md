# Candidate 4 — VPS build receipt

Candidate df50a75b42e84ae3f746069393822340f6295f66, seal fdcec194b0a2ad58b2e8ac8723ecdfc2354dbd21, fetch receipt c21a9f44c677735dceab3b89066fae00ea0d4369. Operator terminal transcript, srv838187. Fixed workspace /var/tmp/rlt-prufold-001b-c4. Build log reports guest built 2027-01-01 00:20:51 and host release build 13m20s. 

Reported build.status PASS; environment and toolchain identities, before-build-fib, build-fib exit 0, unchanged source tree, embedded ELF equals compiled ELF, before-build-verify, build-verify exit 0, after-build input identity all passed. Proof gates B03-B05 NOT_RUN.

| Artifact relative to fixed workspace | SHA-256 |
|---|---|
| target/release/rlt_fib | 7560f100ee85008ff90b1442c900636a285c67dfd500fc3dbf16885ebe9a2224 |
| fibonacci-program.elf | f6cba944e23d0dcce69cf82c4443e3853c627912252cdba1db6709086a86b3ea |
| target/release/rlt_verify | 679ee2449cbe0eb8938c3ca9ea31b468afff149987e604e154636fd5474b513f |
| evidence/build.sha256 | a41fdb5a0e3a755770bd77d0d8108659a89ebe6fce029834da5de2df9264939e |

Operator reports evidence manifest verification succeeded. Adjudication B02 PASS on operator-reported build and integrity evidence, not independently transferred raw data or a second build. No proof was run. No claim of cryptographic soundness, reproducible binary across machines, or verification of Prufold's implementation. Preserve raw evidence and binaries; inspect resource settings and register proof-stage runner before proof execution. The registered 13 control expectations remain unchanged.
