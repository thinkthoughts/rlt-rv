| Requirement | Mandatory | reviewer-a (claim) | reviewer-b (claim) | Integrity | Semantic | Independent | Consolidated | Rule |
|---|---|---|---|---|---|---|---|---|
| P-01 | yes | FAIL | FAIL | NOT_CHECKED | NOT_CHECKED | NOT_CHECKED | **CLAIMED_FAIL** | S2/D9 |
| P-02 | yes | PASS | FAIL | PASS | NOT_CHECKED | NOT_CHECKED | **CONTRADICTORY** | S2/D6 |
| P-03 | yes | PASS | PASS! | NOT_CHECKED | NOT_CHECKED | NOT_CHECKED | **UNRESOLVED** | S2/D7 |
| R-A-01 | yes | BLOCKED | BLOCKED | NOT_CHECKED | NOT_CHECKED | NOT_CHECKED | **BLOCKED** | S2/D11 |
| R-A-02 | yes | PASS | PASS | NOT_CHECKED | NOT_CHECKED | NOT_CHECKED | **CLAIMED_PASS** | S2/D8 |
| R-A-03 | yes | BLOCKED | PASS | NOT_CHECKED | NOT_CHECKED | NOT_CHECKED | **UNRESOLVED** | S2/D12 |
| R-A-04 | yes | PASS | FAIL | NOT_CHECKED | NOT_CHECKED | NOT_CHECKED | **CONTRADICTORY** | S2/D6 |
| R-A-05 | yes | PASS | PASS! | NOT_CHECKED | NOT_CHECKED | NOT_CHECKED | **UNRESOLVED** | S2/D7 |
| R-A-06 | yes | NOT_RUN | PASS! | NOT_CHECKED | NOT_CHECKED | NOT_CHECKED | **UNRESOLVED** | S2/D7 |
| R-A-07 | yes | — | — | NOT_CHECKED | NOT_CHECKED | NOT_CHECKED | **MISSING** | S2/D5 |
| R-A-08 | yes | PASS | — | NOT_CHECKED | NOT_CHECKED | NOT_CHECKED | **CLAIMED_PASS** | S2/D8 |
| R-A-09 | no | PASS | PASS | NOT_CHECKED | PASS | PASS | **VERIFIED_PASS** | S5/D3 |

`!` marks a claim whose cited evidence has a problem; `—` marks no claim. Rule = effective-independent rule / decision rule (see docs/DECISION_TABLE.md).
