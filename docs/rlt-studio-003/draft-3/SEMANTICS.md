# Correspondence and record semantics, draft 3

2026-12-24. State: **PROVISIONAL, for independent review.** This one text states the whole contract of draft 3. It consolidates four registered texts and adds no rule:

| Registered text | At |
|---|---|
| [SEMANTICS.md, draft 2](../SEMANTICS.md) | `9d0c8a8` |
| [Amendment 001](../amendment-001/AMENDMENT-001.md), approved by Dan at the semantic level | `8b40691` |
| [Amendment 002](AMENDMENT-002.md), dispute procedure | `069ca3c` |
| [Addendum 002A](ADDENDUM-002A.md), standing and dates | `58808c8` |

Where this text departs from them, that is a defect of this text.

## 1. Two questions

| | Question | Set by | Words |
|---|---|---|---|
| Kernel verdict | Is the formal statement proved? | a checker's own result, in the accepted SDK's words | `ESTABLISHED`, `ESTABLISHED_UNDER_ASSUMPTIONS`, `NOT_ESTABLISHED`, `NOT_RUN_HERE` |
| Correspondence verdict | Does it say what the written claim says? | recorded reviews and adjudications | `FAITHFUL`, `FAITHFUL_IN_PART`, `UNFAITHFUL`, `DISPUTED`, `UNREVIEWED` |

**K1.** Neither verdict is an input to the other. A proved statement without an independent review is `UNREVIEWED`.

## 2. A review

It records reviewer (`id`, `name`, `kind` person or model, `role`), independence with basis and recorder, claim digest, source version, statement with text digest and version, scope, one answer for each part, answers on context, discrepancies, rationale, evidence references, and what it supersedes.

**I1.** Independence is what the record says. It follows from no name, account or model identity, in either direction.
**I2.** `claim-author` and `formalization-author` always record `independent: false`. Anything else: `INDEPENDENCE_CONFLICT`.
**I3.** An `independent-reader` counts only with `independent: true`. False or null is listed and uncounted.
**I4.** One id has one standing. A claim author's id is independent nowhere in the record; a formalization author's id is not independent for that statement. Superseded reviews count here. Otherwise: `INDEPENDENCE_CONFLICT`.
**C3.** A review supersedes only an earlier one with the same `reviewer.id` and statement, `SUPERSEDES`. Superseded reviews stay.
**C4.** A review belongs to one claim digest, source version, statement text and statement version. Any other is refused: `OTHER_CLAIM`, `OTHER_SOURCE`, `OTHER_STATEMENT`.
**C5.** A review answers every part of its statement once, `INCOMPLETE_REVIEW`, and its scope names the same parts, `SCOPE_MISMATCH`.

## 3. The answer for one part

| Dimension | As claimed | Formal says more | Formal says less | Other |
|---|---|---|---|---|
| `conclusion` | `SAME` | `STRONGER` | `WEAKER` | `DIFFERENT` |
| `assumptions` | `SAME` | `FEWER` | `ADDED` | `CHANGED` |
| `scope` | `SAME` | `WIDER` | `NARROWER` | `SHIFTED` |

The relation follows, first match wins; a stored one that disagrees is refused, `RELATION_NOT_DERIVED`:

1. `DIFFERENT`: any dimension is in the last column.
2. `MIXED`: one says more and another says less.
3. `FORMAL_WEAKER`: one says less.
4. `FORMAL_STRONGER`: one says more.
5. `SAME`: all three are `SAME`.

A part that the statement leaves out is `UNMAPPED` and has no comparison. An added assumption that no case of the claim satisfies is `CHANGED`; a scope that contains no case of the claim is `SHIFTED`. The reviewer decides this.

**E1. Entailment is another question.** `NOT_SHOWN`, `ARGUED` or `KERNEL_CHECKED`, with a basis, is recorded and shown in its own place. **It is no input to the verdict.** It can be claimed only for a part that is `SAME` or `FORMAL_STRONGER`; otherwise `ENTAILMENT_CONFLICT`.

## 4. The result of one review

First match wins; a stored one that disagrees is refused, `RESULT_NOT_DERIVED`:

1. `UNFAITHFUL`: a part is `DIFFERENT`, or a context entry disagrees, or every part is `UNMAPPED`.
2. `FAITHFUL_IN_PART`: a part is other than `SAME`. The statement differs from the claim in recorded ways, and contradicts no part of it.
3. `FAITHFUL`: every part is `SAME` and all examined context agrees.

The way to `FAITHFUL` for a stronger theorem is to state the claim itself as a corollary, have the kernel check it, and review that statement.

**G1.** While a requirement that blocks a statement is `OPEN`, a `FAITHFUL` review of it is refused, `OPEN_GAP`. Closing it needs a basis, `NO_BASIS`.

## 5. Objections

An **objection** is an active author review whose result is less favourable than the independent one. Favourable order: `FAITHFUL`, `FAITHFUL_IN_PART`, `UNFAITHFUL`.

| Kind | Condition | Effect |
|---|---|---|
| `MATERIAL_DISCREPANCY_STATED` | at least one discrepancy: `ref`, `claim_says`, `statement_says`, `why_material` | `DISPUTED` |
| `UNSUPPORTED` | none | verdict unchanged; listed with its rationale |

- `ref` must be answered adversely in the same review, `DISCREPANCY_MISMATCH`. Equal texts are refused, `DISCREPANCY_EMPTY`.
- The reader checks completeness. Whether a discrepancy is material is a human judgement.

## 6. The verdict for a statement

Active reviews only, first match wins:

1. `UNREVIEWED`: none is recorded as independent. Author readings are listed.
2. `DISPUTED`: independent results differ.
3. `DISPUTED`: an author's `MATERIAL_DISCREPANCY_STATED` objection stands, unless section 7 has decided every such objection.
4. Otherwise the common independent result.

An author's favourable reading never lifts a verdict. Majority settles nothing.

## 7. Resolving a dispute

**An objection is never removed, and silence is never agreement.** The kernel verdict is no input at any step.

| Step | Who | Recorded |
|---|---|---|
| 1. Object | an author | a review with a discrepancy; `DISPUTED` at once |
| 2. Open | anyone keeping the record | an entry naming the objection by digest, `DISPUTE_REFERENCE` otherwise |
| 3. Answer | an independent reviewer of the statement, `ANSWER_BY` otherwise | for each discrepancy `ACCEPTED` or `NOT_ACCEPTED`, with a reason |
| 4. Reply | the objector, invited once every discrepancy has an answer | `WITHDRAWN`, `MAINTAINED` or `NO_REPLY` |
| 5. Settle | one of four ways | below |

| Way out | Condition | Verdict |
|---|---|---|
| Withdrawal | the objector supersedes the objection. A reply `WITHDRAWN` beside an active objection is refused, `REPLY_CONFLICT` | section 6 |
| Revision | the independent reviewers supersede theirs | section 6 |
| New version | the claim or statement is corrected and reviewed afresh in a new record | starts at `UNREVIEWED` |
| Adjudication | D1 to D8 | the adjudicated result |

Without any of these the statement stays `DISPUTED`. That is a valid, lasting result.

**D1.** The adjudicator is recorded as independent, reviewed this statement never, and is no claim author of the record. Otherwise `ADJUDICATOR_CONFLICT`.
**D2.** Every discrepancy has an answer dated on or before the adjudication, `ANSWER_INCOMPLETE`, and exactly one finding, `UPHELD` or `NOT_UPHELD`, `FINDING_INCOMPLETE`.
**D3.** The objector was invited after every discrepancy had an answer, and replied; or `NO_REPLY` is recorded and at least 14 days passed since the invitation. Otherwise `REPLY_MISSING`.
**D4.** With a discrepancy upheld: `FAITHFUL_IN_PART` or `UNFAITHFUL`, and nothing more favourable than the independent result. With none upheld: the independent result. Otherwise `ADJUDICATION_RESULT`.
**D5.** It names the digests of all active reviews of the statement. After any later active review it is `LAPSED`, and the verdict is `DISPUTED` again where an objection stands.
**D6.** Each objection needs its own adjudication. The least favourable result applies.
**D7.** It decides author objections only. Where independent results differ, or none exists: `ADJUDICATION_SCOPE`.
**D8.** The verdict carries a notice: an objection existed, was adjudicated, and is or is not maintained.

States of a dispute: `UNFILED`, `OPEN`, `WITHDRAWN`, `SUPERSEDED`, `REVISED`, `ADJUDICATED`, `LAPSED`.

"The kernel accepts the proof" answers no discrepancy. The reader cannot detect such an answer; a reviewer or adjudicator has to.

## 8. History

**H1.** Answers, replies and adjudications only grow. Reviews stay.
**H2.** A later record names its predecessor by digest. The successor check refuses, `HISTORY_LOST`, when a review, dispute, answer, reply or adjudication is missing or altered.
**H3.** With a new claim or statement version, the new record names every dispute that was `OPEN`, `LAPSED` or `UNFILED` before.
**H4.** One record alone cannot reveal that its history was cut. That takes the predecessor, or its digest kept elsewhere.

## 9. Standing, observations, references

- `ACCEPTED` needs a recorded decision to accept; `PROVISIONAL` and `NO_DECISION` are refused beside one, `STANDING`.
- An observation names who measured. It reads `RECORDED_NOT_ESTABLISHED`, with its missing fields, and `NOT_INDEPENDENTLY_VERIFIED`. No stronger word exists until RV-DEV-014 is accepted.
- Synthetic, simulated or modelled data offered as an observation is refused, `NOT_AN_OBSERVATION`.
- An artifact is `embedded`, `by-reference` or `digest-only`. **Identity is SHA-256 and size.** States: `NOT_FETCHED`, `MATCH`, and `REFERENCE_MISMATCH`, which refuses the import. A match says nothing about content.

## 10. Freezing

A format is frozen when Dan approves its exact bytes by SHA-256. [STATUS.json](STATUS.json) lists them. Approval of a rule approves no digest.
