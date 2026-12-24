# RLT-RV-006B3: acceptance record

Opened 2026-12-24, before any independent result. Candidate: `ddc92bc129598c18226c4cfd149d57b24615c6d5`

| Part | Question | Answered by | Status |
|---|---|---|---|
| **1. Reproduction** | Did an independent run give the recorded results, deviations included? | independent replay | PENDING |
| **2. Reviewer challenge** | Did the contract hold against cases its author never saw? | Reviewer's report | PENDING, no specification yet |
| **3. Final acceptance** | Is the candidate accepted, with its deviations and known limitations? | Dan | PENDING |

**No part stands in for another.** One substantiated critical or major finding holds acceptance, with the classes of the [registration](RLT-RV-006B3-REGISTRATION.md#acceptance-criteria).

Part 1 expects nine `PASS` lines, exit 0, and `results.json` with SHA-256 `0d2785a54d6d2d711a4459d9513cddb7c0e33f76423acf608f93e00696868b19`: 116 of 119 controls as registered, 3 recorded deviations, 27 of 27 mutants.

For part 3, Dan decides on the [three deviations](RLT-RV-006B3-EVIDENCE.md#three-deviations): A07, D10 and K03.

- 006B3 builds on 006B2, whose acceptance is decided in its own record. A new 006B2 candidate would require a new 006B3 candidate.
- **Finding 002 stays open for 006B and 006B2** whatever is decided here.
- 006C stays unimplemented until 006B3 is accepted and Dan gives the go-ahead. RV-DEV-013 stays open.
