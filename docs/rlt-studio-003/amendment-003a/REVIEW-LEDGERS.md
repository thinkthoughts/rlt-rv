# Two review ledgers for Studio 003, draft 3

2026-12-24. **State: at the review gate. No challenge has been executed, and no result exists in either ledger.** This supplements the [handoff](../amendment-003/REVIEW-HANDOFF.md) and the [review specification](../../RLT-STUDIO-003-REVIEW-SPECIFICATION.md).

## Ledger 1 and ledger 2 stay apart

| | Ledger 1: candidate | Ledger 2: policy |
|---|---|---|
| Question | Does the pinned candidate do what draft 3 promises? | Is the policy of amendment 003 and addendum 003A complete and clear, and does a later reader follow it? |
| Object | `502b1754125fc29d00a5eed91e4e94f19dd6d696` | [AMENDMENT-003](../amendment-003/AMENDMENT-003.md) and [ADDENDUM-003A](ADDENDUM-003A.md); a later reader, once one exists |
| Expectations from | `draft-3/SEMANTICS.md`, SHA-256 `18be8f19…93e7` | the two policy texts |
| Cases | at least 60 sealed challenges, and nine positive controls | group P, counted by itself |
| A failed case | is classed by the specification, and may hold the candidate | *policy newer than reader*: input for the next draft |
| Report | its own | its own |

- **A case belongs to one ledger, fixed at sealing.** Moving it later makes it a new case.
- A P case never counts towards the 60, SG22. A pass in one ledger shows nothing about the other.
- Coverage of the policy is reported as *not covered* until ledger 2 has its own sealed list.

## Part B registration

| Item | State |
|---|---|
| Sealed registration | **reported by Dan on 2026-12-24 as prepared by a separate ChatGPT review session** |
| Where it is registered, its commit or digest, its date | **to be supplied.** On 2026-12-24 no branch of `rlt-rv` or `rlt` carried a name that points to it |
| Seen by the author session | **no.** It stays unread here until the reviewer releases it |
| Executed | no |

### Needed before execution starts

1. **The pin:** digest of the sealed list, with its date, in a place where the reviewer cannot change it unnoticed.
2. **A person who signs for the result.** The specification allows a model session to help, and asks for a person's signature. A result signed by a model session alone is incomplete, SG23.
3. **That person's independence, with its basis.** The specification asks for somebody who took no part in writing the rules. Dan decided several of them, so if he signs, the report says so, and the independence of part B is qualified by that.
4. **What the review session had read before sealing.** Reports by the author session, the Priority Register, and the files listed as unread in the handoff describe the author's cases and findings. A challenge formed after reading them belongs to the informed round, outside the 60.
5. **The ledger of each case,** and the counts: 60, nine positive controls, the minimum in each group.

A separate session or another vendor's model shows a separate run. It proves independence in neither direction.

## Part C

**Two independent human readers remain to be arranged.** Each reads at least 12 claim and statement pairs alone, and is an author of none. Part C is `NOT_STARTED`. Part B can proceed without it, and part D waits for both.

## Unread until part B is sealed

In this folder: `controls.json`, `baseline.py`, `baseline.json`, `PENDING-CORRECTIONS.json` and `README.md`. The list in the handoff stays in force.
