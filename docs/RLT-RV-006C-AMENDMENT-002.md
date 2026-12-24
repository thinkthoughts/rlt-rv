# RLT-RV-006C: amendment 002, dependency on 006B2

2026-12-23. **006C stays registered and unimplemented.** Dan decided that a corrected standalone checker comes first. The registration, amendment 001, finding 001 and the 006B acceptance record stay as written; this file applies where they differ.

| | Before | Now |
|---|---|---|
| Checker 006C builds on | 006B, `8ca8ed8b4b69315a71b842b01c7f30a128ecdc0e` | the accepted candidate of 006B2 |
| Condition for starting 006C | independent acceptance of 006B | **independent acceptance of 006B2**, then Dan's go-ahead |
| 006B2 registration | — | `1a5658e55f5b12652517ad2b1f3ae7dbb06a4ab0`, branch `rlt-rv-006b2` |
| 006B2 candidate and acceptance | — | pending |

Consequences:

- Parts 1 and 2 of the 006B acceptance record are still decided on their own, and no longer open the way to 006C.
- Finding 001 stays attached to 006B permanently. An accepted 006B2 would resolve it for the standalone checker from that version on.
- "Byte-identical 006B files" in 006C's boundary now means the files of the accepted 006B2 candidate.
- 006C takes the reading of statement forms from 006B2. It therefore also inherits the limit to standard axioms and the pinned core definitions.
- 006C's binding controls BA01 to BA16 and mutant MA06 stay. They test the integrated path separately.
- Once 006B2 is accepted, 006C is repinned and its controls are checked again before implementation.

RV-DEV-013 stays open until both the RLT-RV and the SDK reconciliation paths are independently accepted.

## Added 2026-12-23: 006B2 candidate

006B2 now has a developer candidate, `3ba94cb77ba236e1ba57ca4bbb77c2c0b9b530ba`. **Its independent acceptance is pending**, so 006C stays unimplemented. The candidate adds the formats `execution-claim/2`, where each case states its inputs, and `execution-correspondence/2`. 006C's controls are checked against them after acceptance, before any code.
