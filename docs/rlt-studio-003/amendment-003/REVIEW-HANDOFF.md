# Handoff to independent review: RLT Studio 003, draft 3

2026-12-24. **Ready for a reviewer. None is named yet; Dan names them.** This supplements the [review specification](../../RLT-STUDIO-003-REVIEW-SPECIFICATION.md), which stays as published and governs everything unmentioned here.

| Item | Pin |
|---|---|
| Candidate under review | `502b1754125fc29d00a5eed91e4e94f19dd6d696` |
| Review specification | in commit `0772692f1cb3cc6dcacc080993a12815c5c48e48`, SHA-256 `803b257b735cd8ac66a18060566153fcfe36e6630c63b91bcee45e2e827a45f8` |
| Contract for the candidate | `draft-3/SEMANTICS.md`, SHA-256 `18be8f19741160d50ff408050c003b37f9b079449603851c3ee0a285787793e7` |
| Later policy, registered before any reader follows it | [AMENDMENT-003.md](AMENDMENT-003.md), at `c722ae2a69c217907cfb0c10d5da9c83f5f74379` |

## Approved by Dan, 2026-12-24

| Part | Who | Minimum |
|---|---|---|
| **A.** Reproduction | anyone but the author session | the commands in the specification |
| **B.** Sealed challenge | a separate independent reviewer | 60 sealed challenges, and nine positive controls, one for each group |
| **C.** Reading exercise | **two human readers**, working independently | 12 claim and statement pairs |
| **D.** Decision | Dan | after A, B and C |

- Each part has its own report and result. None stands in for another.
- In part C a model session is no reader. Neither reader is an author of a pair that they read. If the part B reviewer is also a reader, the report says so, and names who chose the pairs.

## How to treat amendment 003 in part B

The candidate is older than the policy, so the two differ by design.

1. **The 60 challenges follow `SEMANTICS.md`, draft 3.** They test what the candidate promises.
2. **Cases on a rule that amendment 003 changes** may be added as a tenth group, **P**, with expectations from the amendment. The section "What changes against draft 3" lists those rules. They are sealed like the others, counted apart, and stay outside the 60.
3. A P case that the candidate fails is recorded as *policy newer than reader*. It holds nothing by itself, and serves the next draft.
4. A case where draft 3 and the policy agree is an ordinary challenge.
5. The six readings Q1 to Q6 are proposals. The reviewer's opinion on them is welcome, as is any case that they leave open.

**A result for this candidate covers this candidate.** A later draft that follows amendment 003 changes at least groups R4 and R5. The reviewer then decides which sealed cases run again.

## Unread until part B is sealed

Beside the files named in the specification: `controls.json`, `baseline.py`, `baseline.json` and `README.md` in this folder, and the Priority Register. They hold the author's cases and what the reader does with them.

## What the reviewer sends first

Name, basis for independence including any relation to the author, the claim authors or Dan, what has been read, and the digest of the sealed list with its date. **Execution starts after that.** Questions go to Dan; answers from the author are listed in the report.

## What this handoff leaves in place

No digest is frozen. Production work waits for Studio 002 acceptance, SISTER-P2-B acceptance, this review, and Dan's approval of exact digests. The review itself needs an ordinary computer, and no server.
