# RLT-OXI-001 O3 — Developer evidence

2026-12-22. **Developer evidence, held for independent VPS acceptance.** Registration `0926e4f8c13dad0fc5257cbf58953a148a84d626`, amendment `57eea45`, candidate `6ade33b8d33a1db161bf11f9bbe7f362f69d01d7`. Implements the [O3 registration](RLT-OXI-001-O3-REGISTRATION.md).

## Result

**DEVIATION: 47 of 50 registered checks passed.** U01, V05 and Q03 deviate and stay recorded that way.

| Group | Registered | As registered | Deviates |
|---|---|---|---|
| Controls (31, plus D02 and U03 from amendment 001) | 33 | 32 | U01 |
| Execution correspondence E01–E07 | 7 | 7 | |
| Aggregate V05 | 1 | 0 | V05 |
| Harness H01, H02 | 2 | 2 | |
| Sensitivity mutants Q01–Q07 | 7 | 6 | Q03 |

All nine categories of the O3 gate are covered. Tampered reports, missing verdicts, timeouts, crashes, bad proofs, wrong statements, disallowed axioms and closure propagation all came out as registered.

## Deviations

- **U01:** at a declaration fuel of 1, OxiLean gives 47 `rejected` verdicts on an export whose proofs it verifies at the default fuel. See F1.
- **V05:** follows from U01. Those 47 false rejections appear as `kernel_disagreement` rows.
- **Q03:** D01 leaves this mutant undetected, because both engines reject `O3.mid` themselves. D02, registered afterwards, isolates the rule and detects the same mutant (Q07).

## Findings

**F1. OxiLean can report a rejection where only a resource limit was reached.** When `Eq` runs out of fuel, it is recorded as `unsupported`. Quotient initialization then finds `Eq` undeclared and records `Quot` as `rejected`, and every user of `Quot` inherits the rejection.

| Fuel, `Exec` export (326 records) | Verified | Unsupported | Rejected |
|---|---|---|---|
| 1 to 16 | 0 | 279 | 47 |
| 256 | 16 | 263 | 47 |
| 1024 | 62 | 264 | 0 |
| 2^24 (default) | 326 | 0 | 0 |

- Minimal case: [QuotMin.ndjson](evidence/rlt-oxi-001-integration/o3/developer/finding-F1), seven records. At fuel 512, one is unsupported and six rejected; at the default, all seven verify.
- Source: `crates/oxilean-kernel/src/env/quot.rs:589`, reached from `crates/oxilean-export/src/replay.rs:811`.
- Reach: seen only at fuel far below the default. O1 and O2 used the default, and P01, P02 and the execution controls verify fully there.
- The accepted adapter passes the native verdict through unchanged. A correction, in OxiLean or as an adapter rule, needs its own registration.

**F2. A self-consistent forged report is admitted (T04, T05), as registered.** Executable identity and the second engine expose it.

**F3. Nanoda lines are unbound to their input (T06), as registered.** They carry declaration names and no export digest, so genuine lines from another export with the same names are admitted. OxiLean reports carry the digest and are refused (T03).

**F4. A crash after a complete report is treated differently (C03, C04), as registered.** OxiLean's report is refused. Nanoda's per-declaration verdicts are kept, with run status `aborted`.

## Velvet C16

| Control | Kernels | Execution | Execution correspondence |
|---|---|---|---|
| E01, core Lean form | PASS in OxiLean and Nanoda, `agree_pass` | returned `some 0`, excluded by the theorem | CONTRADICTED |
| E02, the Velvet theorem and sealed run | PASS in both, `agree_pass` | `(some 0)` | CONTRADICTED |
| E03, result depends on the loop | PASS in both, `agree_pass` | TIMEOUT at 20 s | NOT_ESTABLISHED |
| E04, terminating twin | PASS in both, `agree_pass` | `some 5` | CONSISTENT |
| E05, E04's run without termination evidence | PASS in both, `agree_pass` | `some 5` | NOT_ESTABLISHED |

The contradiction sits in a separate execution record. The kernel verdicts, row classes and disagreement counts are the same with or without it, and specification v1.0.0 refuses these words as declaration outcomes (E06, E07).

## Gates on the same tree

| Stage | Result |
|---|---|
| S00 identity, S01 install, S02 kernels | PASS |
| S03 O3 study, verdicts equal to the developer record | PASS |
| S04 O1 controls | PASS, 46/46 |
| S05, S06 O1 mutants M01–M11 | PASS |
| S07 O2 controls | PASS, 45/45 |
| S08 O2 tests | PASS |
| S09 RLT-RV suite | PASS, 285 run, 1 skipped |

An earlier run failed S09 because its virtual environment was under `/srv`, which the suite's sandbox tests mount over. The script now refuses that location.

These ran from a fresh clone as an ordinary user. `src`, `sdk`, `studio`, `spec`, `backends`, `formal`, `examples`, `tests` and `scripts` are byte-identical to the accepted O2 candidate `1ce59dd`, and O0 to O2 evidence is unchanged. The SDK and Studio suites were left out, since their code is identical to the accepted candidate.

## Limits

- Developer builds of the three engines pass the accepted identity checks (pinned source, lockfile, toolchain). Their executable digests differ from those accepted on the VPS and are in `developer/run.json`.
- Fault controls alter a real engine's output. They test the adapter and the outcome rules, and say nothing about how often an engine fails that way.
- The first complete run is kept in `developer/first-run`. Q06 deviated there through a list-order comparison in the harness, corrected under amendment 001.
- Fixtures were exported by Lean 4.35.0. E02 reuses the sealed Velvet 001A run.

## Independent acceptance

```sh
git clone -b rlt-oxi-001-o3 https://github.com/thinkthoughts/rlt-rv o3 && cd o3
git checkout 6ade33b8d33a1db161bf11f9bbe7f362f69d01d7
export RLT_SDK_OXILEAN_VERIFY=… RLT_SDK_OXILEAN_PROVENANCE=… RLT_SDK_NANODA_PINNED=… RLT_SDK_NANODA_PATCHED=…   # accepted under O1
O3_CANDIDATE=6ade33b8d33a1db161bf11f9bbe7f362f69d01d7 O3_LEAN=<Lean 4.35.0 bin directory> \
  sh docs/evidence/rlt-oxi-001-integration/o3/acceptance.sh ~/o3-acceptance
```

`O3_ACCEPTANCE=PASS` means the evidence is reproduced, including the three deviations. The reviewer then rules on whether O3 closes with U01, V05 and Q03 recorded, and whether F1 gets a separate registration. O4, SDK-004D and a main merge remain unauthorized.
