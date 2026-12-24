# RLT Studio 003, semantics amendment 002: resolving a disputed correspondence

Registered 2026-12-24, **before the draft 3 reader or record format was written**. State: **PROVISIONAL**. Dan approved [amendment 001](../amendment-001/AMENDMENT-001.md) at the semantic level on the same day and asked for this procedure. Digests stay unfrozen.

## Purpose

A dispute ends for a stated reason, given by a named person, after every point of the objection was answered. **An objection is never removed, and silence is never agreement.** The kernel verdict is no input at any step.

## Procedure

| Step | Who | What is recorded |
|---|---|---|
| 1. Object | an author | a review with at least one discrepancy, as in amendment 001. The verdict becomes `DISPUTED` at once, whether or not step 2 follows |
| 2. Open | anyone keeping the record | a dispute entry that names the objection by digest |
| 3. Answer | an independent reviewer of the same statement | one answer for **each** discrepancy, by its number: `ACCEPTED` or `NOT_ACCEPTED`, with a reason |
| 4. Reply | the objector, after a dated invitation | `WITHDRAWN`, `MAINTAINED` or `NO_REPLY` |
| 5. Settle | see below | one of the four ways out |

## Four ways out

| Way | Condition | Verdict |
|---|---|---|
| **Withdrawal** | the objector supersedes the objection with a new review | follows from the active reviews |
| **Revision** | the independent reviewers supersede theirs | follows from the active reviews |
| **New version** | claim or statement is corrected and reviewed afresh, in a new record that names the old one and its open disputes | starts at `UNREVIEWED` |
| **Adjudication** | steps 1 to 4 are complete, and an adjudicator decides each discrepancy | see below |

A dispute with none of these stays `DISPUTED`. That is a valid, lasting result.

## Adjudication

**D1. Adjudicator.** Recorded as independent, with a basis, and with an `id` that belongs to no reviewer of the statement. An adjudicator is no additional reviewer.
**D2. Complete.** Every discrepancy has an answer from step 3 and a finding, `UPHELD` or `NOT_UPHELD`, each with a reason.
**D3. Heard.** The objector was invited and replied, or `NO_REPLY` was recorded and at least **14 days** passed between invitation and adjudication.
**D4. Result.** With a discrepancy `UPHELD`, the result is `FAITHFUL_IN_PART` or `UNFAITHFUL`. With none upheld, it equals the independent result. An adjudicator can therefore lower a verdict and never raise one above the independent reviews.
**D5. Bound to what was read.** The adjudication lists the digests of all active reviews of the statement. Any later active review makes it `LAPSED`, and the verdict returns to `DISPUTED` where an objection stands.
**D6. Several objections.** Each needs its own adjudication. The least favourable result applies.
**D7. Scope.** Adjudication decides author objections. Independent reviewers who differ from each other settle it by revision or a new version; no single person outvotes one of them.
**D8. Visible.** An adjudicated verdict always carries a notice that an objection existed, how it was decided, and whether the objector maintains it.

"The kernel accepts the proof" answers no discrepancy, since the discrepancy is about what was proved. The reader cannot detect such an answer. A reviewer or adjudicator has to.

## History

**H1.** Answers, replies and adjudications are lists that only grow. Reviews stay, superseded or active.
**H2.** A later record names its predecessor by digest. The successor check refuses it, `HISTORY_LOST`, when a review, dispute, answer, reply or adjudication is missing or altered.
**H3.** With a new claim or statement version, the new record names every dispute that was open before.
**H4.** One record alone cannot reveal that its history was cut. That takes the predecessor, or its digest kept elsewhere.

## Confirmed, unchanged

| Rule | Where it is visible in draft 3 |
|---|---|
| Author standing and independent standing are separate | author readings and independent reviews are counted and shown apart; authors never enter the independent count |
| Checked entailment differs from faithful correspondence | entailment has its own place, and is no input to the verdict |
| AC08 stays in the record with its original result | [controls/history.json](controls/history.json), after the reader is built |

## Effect on formats

| Format | Draft 3 |
|---|---|
| `claim`, `evidence`, `requirements` | `/2-draft`, bytes unchanged |
| `correspondence` | `/3-draft`, bytes unchanged from amendment 001 |
| `research-record` | becomes `/3-draft`: disputes, predecessor, and open disputes before |

[controls/controls.json](controls/controls.json) registers 36 controls, DP01 to DP36, six of them mandatory.
