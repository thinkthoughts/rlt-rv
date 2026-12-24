# RLT-RV-006B3: acceptance record

Opened 2026-12-24, before any independent result. Candidate, unchanged: `ddc92bc129598c18226c4cfd149d57b24615c6d5`

**Four separate gates. Passing one never counts towards another.**

| Gate | Question | Decided by | Status |
|---|---|---|---|
| **1. Reproduction** | Does an independent run give the recorded results? | independent replay | PENDING |
| **2. Deviation adjudication** | Can the three recorded deviations stand? | Dan | **DECIDED 2026-12-24:** D10 accepted; A07 and K03 conditionally accepted, with conditions carried into 006C |
| **3. Reviewer challenge** | Does the contract hold on at least 50 cases its author never saw? | reviewer's report | PENDING |
| **4. Final acceptance** | Is the candidate accepted, with its limits? | Dan | PENDING |

## Gate 1: reproduction

| Item | Expected | Received |
|---|---|---|
| Stages S00 to S08 | nine lines, each `PASS` | |
| Verdict line | `RLT_RV_006B3_ACCEPTANCE=PASS`, exit 0 | |
| `results.json` | SHA-256 `0d2785a54d6d2d711a4459d9513cddb7c0e33f76423acf608f93e00696868b19` | |
| **Registered controls** | **116 of 119 as registered** | |
| Mutants | 27 of 27 | |
| Suites | RLT-RV 319 run, SDK 139 run, both OK; skips listed | |
| Machine, account, Python version, date | as reported | |

`PASS` means that the recorded results reproduce, the three misses included. It repeats the author's own cases, with any mistake in them.

## Gate 2: deviation adjudication

The [adjudication record](RLT-RV-006B3-DEVIATION-ADJUDICATION.md) holds the decisions and conditions. Two numbers are always reported apart:

| | |
|---|---|
| Original registered-control result | **116 of 119** |
| Deviations | 3: one accepted, two conditionally accepted |

**The decisions are judgements, and verify nothing.** No independent evidence has been received for this candidate.

## Gate 3: reviewer challenge

The [requirements](RLT-RV-006B3-REVIEWER-CHALLENGE.md) ask for fixtures and expectations sealed before execution, and before the author's findings are read.

| Item | Received |
|---|---|
| Digest list, with place and date of registration | |
| Valid sealed cases, per group G1 to G9 | |
| Findings: critical / major / minor | |
| Informed round | |
| Outcome: *no holding finding*, *holding finding* or *incomplete* | |

**One substantiated critical or major finding holds acceptance.**

## Gate 4: final acceptance

Considered after gates 1 to 3 are complete, and granted by none of them. The decision lists its guarantees and its known limitations separately, including:

- the [trust boundary](RLT-RV-006B3-TRUST-BOUNDARY.md): a hostile process of the same user can forge a report;
- the conditions of A07 and K03 that are carried into 006C;
- the state of 006B2, on which this candidate builds and which has its own record.

| Decision | Date | Conditions |
|---|---|---|
| PENDING | | |

## What stays as it is

- **Finding 002** stays open for 006B and 006B2, whatever is decided here.
- **006C** stays unimplemented until 006B3 is accepted and Dan gives the go-ahead.
- **RV-DEV-013** stays open.
- The candidates of 006B, 006B2 and 006B3 stay unchanged.
- **Development is frozen (Dan, 2026-12-24).** A further correction candidate, server work, a merge or a release waits until independent evidence warrants it.

This version replaces the shorter record on branch `rlt-rv-006b3`, which had three parts and is kept as written.
