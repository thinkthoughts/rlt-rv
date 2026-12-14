# Comparative assessment — RV004-SYNTHETIC-WHEEL30

wheel30: spokes() omits residue 29 on the baseline; the candidate corrects the range

**Overall: SUPPORTED** (exit 0)

- defect reproduced on the baseline and corrected on the candidate for 3 registered counterexample(s); regression, negative and execution controls behaved as registered

_Scope:_ Correction is demonstrated on the registered test inputs only. No result here establishes that the candidate is correct on every input; RLT certificates establish the stated mathematical relationships, not the correspondence between the program and them.

## Identity

- experiment registration sha256 `7af9ae4d19826e0e4238117ceefd3f4d12d9c8d42be484fb41313dabf99aa1e6`
- assessment sha256 `7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63` (excludes environment and timing)

| version | label | commit | tree | git archive sha256 |
|---|---|---|---|---|
| baseline | baseline: wheel30 spokes and residues | `8e2e5d8b77ae376cc71cb1bbb107e3fe235b8790` | `e9a78a97fca5ce5be81ead270749c0ea80dc0cb3` | `5431cfe45e838c48991e781fad9bd3d3d404e51cca331bf8128dfd4f6703a891` |
| candidate | candidate: include residue 29 in spokes() | `d40c370cdeb1103f4fc7beb51fa0dcc6b0965e34` | `aa4db8e119fff9df8606c8000ea736a27b294378` | `ed4fc6230267649399350a115e2d24aa4d4e5111812a2e0536d322e67956d0a8` |

| pinned input | sha256 |
|---|---|
| subject.bundle | `56519125f1fffa429773752236fd60eb419fc561b3366cf86732b3cb29c551c2` |
| harness:run_case.py | `75e52661ba429a98999345f62075996f69f068545c7192bc2fb261673cdc1316` |
| rlt_claim:REQ-SPOKES:claims/thirty.json | `1176d7bb25e65c50b0de7398d5912b74cd43d3c3647b2fd1dc9f5e9310c19235` |
| rlt_claim:REQ-SPOKES:claims/upper-bound.json | `8e2b8ada19574e598bbf0f2f4a683ddd8cb9c7c82a31bc082e5ac92ecc47838a` |
| rlt_claim:REQ-RESIDUE:claims/residue59.json | `209c9c7b0a127ff89fdee9710ec0f65816920acbaa1f8080c913ab7cdee813cb` |

## Requirements

### REQ-SPOKES

spokes() returns exactly the eight residues 0 < r < 30 coprime to 30 = 2 × 3 × 5, in increasing order, the largest being 29 = 30 − 1; is_spoke(n) agrees with it.

- defect on baseline: **REPRODUCED**
- correction on candidate: **DEMONSTRATED_ON_REGISTERED_CASES**
- regression cases: **PRESERVED**
- universal correctness: **NOT_ESTABLISHED**
- mathematical (RLT): **VERIFIED**
  - `claims/thirty.json`: VERIFIED; (1 + 1) × 3 × 5 = 30 ⟶ checked `((1 + 1) × 3) × 5 = 30` under PEANO-ARITH; ESTABLISHED; certificate discovered, replay REPRODUCED; result `eac9a3334bf3e057fc0d3762d5f70c4eed4036a9b802f0926ed1be8f739ae6fb`
  - `claims/upper-bound.json`: VERIFIED; ∀x. x + 30 = x + 29 + 1 ⟶ checked `∀x. x + 30 = (x + 29) + 1` under ROBINSON-Q; ESTABLISHED; certificate supplied-inline, replay REPRODUCED; result `cabc0330b6167dc2b9a2faf616f6d7b7191d49204939026034db6f8aeb1fb2f3`

### REQ-RESIDUE

residue(n) returns n modulo 30 for n ≥ 0 and raises ValueError for negative n.

- defect on baseline: **NOT_REGISTERED**
- correction on candidate: **NOT_APPLICABLE (no counterexample registered)**
- regression cases: **PRESERVED**
- universal correctness: **NOT_ESTABLISHED**
- mathematical (RLT): **VERIFIED**
  - `claims/residue59.json`: VERIFIED; 59 = 1 × 30 + 29 ⟶ checked `59 = (1 × 30) + 29` under PEANO-ARITH; ESTABLISHED; certificate discovered, replay REPRODUCED; result `f69f67e6a8c1472909b519d8d91380391a82cf3eab74a4e8bdc9ae966b93af0b`

## Cases (identical inputs on both versions)

| case | kind | req | baseline exp→obs | candidate exp→obs | observed (baseline / candidate) |
|---|---|---|---|---|---|
| CE-SPOKES | counterexample | REQ-SPOKES | FAIL→FAIL | PASS→PASS | {"returns": [1, 7, 11, 13, 17, 19, 23]} / {"returns": [1, 7, 11, 13, 17, 19, 23, 29]} |
| CE-IS-SPOKE-29 | counterexample | REQ-SPOKES | FAIL→FAIL | PASS→PASS | {"returns": false} / {"returns": true} |
| CE-IS-SPOKE-59 | counterexample | REQ-SPOKES | FAIL→FAIL | PASS→PASS | {"returns": false} / {"returns": true} |
| RG-IS-SPOKE-7 | regression | REQ-SPOKES | PASS→PASS | PASS→PASS | {"returns": true} / {"returns": true} |
| RG-NOT-SPOKE-25 | regression | REQ-SPOKES | PASS→PASS | PASS→PASS | {"returns": false} / {"returns": false} |
| RG-RESIDUE-59 | regression | REQ-RESIDUE | PASS→PASS | PASS→PASS | {"returns": 29} / {"returns": 29} |
| RG-RESIDUE-NEG | regression | REQ-RESIDUE | PASS→PASS | PASS→PASS | {"raises": "ValueError"} / {"raises": "ValueError"} |
| NC-WRONG-ORACLE | negative-control | REQ-SPOKES | FAIL→FAIL | FAIL→FAIL | {"returns": [1, 7, 11, 13, 17, 19, 23]} / {"returns": [1, 7, 11, 13, 17, 19, 23, 29]} |
| EC-TIMEOUT | execution-control | REQ-SPOKES | EXECUTION_ERROR→EXECUTION_ERROR (timeout) | EXECUTION_ERROR→EXECUTION_ERROR (timeout) | null / null |
| EC-CRASH | execution-control | REQ-SPOKES | EXECUTION_ERROR→EXECUTION_ERROR (harness exited with status 3) | EXECUTION_ERROR→EXECUTION_ERROR (harness exited with status 3) | null / null |

## Controls

- execution: **ERRORS_DETECTED**
- negative: **DISCRIMINATING**
- regression: **PRESERVED**

## Execution environment (excluded from the assessment digest)

- isolation: unshare namespaces user, network, pid, mount; network denied; hidden /home, /root, /tmp, /var/tmp, /run/user
- residual exposure: read-only view of system directories (/usr, /etc, /opt, …); no network; no home or temporary directories of the host
- limits: timeout 5 s, memory 512 MiB, output 65536 bytes
- python 3.13.18 (CPython), git version 2.43.0, rlt-rv 0.4.0
- platform Linux-6.18.44-fc-v1607-x86_64-with-glibc2.39
- RLT commit `89196c5bdef7b7aaee188239042ed01f3c0e58bc` (tracked files clean: True), binary sha256 `5b24ac4453cc53b7af7b3e00a9fc5afcdc3cbdb4fde2f5276e28a8f2f0ee1731`
- no AI model or network service is used by this assessment
