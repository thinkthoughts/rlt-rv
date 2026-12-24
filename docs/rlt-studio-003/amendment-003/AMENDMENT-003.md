# RLT Studio 003, amendment 003: adjudication policy

Registered 2026-12-24, **before any reader or schema is modified**, from Dan's planning decisions of the same day. State: **PROVISIONAL**. No digest is frozen, and this amendment changes no format.

It applies where it differs from [SEMANTICS.md, draft 3](../draft-3/SEMANTICS.md). The draft 3 candidate `502b1754125fc29d00a5eed91e4e94f19dd6d696` and its developer evidence stay as published.

## Dan's decisions

**P1. Independent review.** Part B is a separate independent review with at least 60 sealed challenges and nine positive controls, one for each group. Part C needs **two human readers**, working independently on at least 12 claim and statement pairs. Parts A to D stay separate: none stands in for another.

**P2. Stages.**

| Stage | Disputes |
|---|---|
| Studio 003 | records and shows objections and `DISPUTED`. Withdrawal, review revision and new versions only where supported, see below |
| Studio 004 | answers, replies, invitations, adjudication, and durable dispute history |

**P3. Silence.** An unanswered objection waits at least **14 days after a documented invitation**. Silence is never agreement, and it settles nothing by itself. The end of the wait only permits an adjudication.

**P4. One adjudicator, provisionally.** One genuinely independent adjudicator may decide **author objections only**, when every discrepancy is answered, reasons are recorded, and the objector had an opportunity to reply. The result is never more favourable than the independent review findings. Disagreement between independent reviewers stays `DISPUTED`.

**P5. Reopening.** A new substantive review, or a changed review outcome, about the same statement reopens an adjudicated dispute. A merely administrative update does not.

## What "supported" means in Studio 003

| Way out | Support |
|---|---|
| Withdrawal, review revision | yes: a review supersedes an earlier one by the same reviewer, and both stay |
| New version | only while the earlier claim and its reviews are held beside it. The new version starts at `UNREVIEWED` and shows that the earlier one was `DISPUTED`. If the earlier one is not held, the function is refused, `PREDECESSOR_NOT_HELD` |
| Adjudication | none. Studio 003 reads no dispute entry, and the statement stays `DISPUTED` |

## Readings needed to make the policy exact

**These six are the developer's proposals. Dan's decisions do not state them, and they await his confirmation.**

**Q1. Documented invitation.** It records its date, who sent it, the means, the digest of the text sent, and where proof is kept. A date alone is refused, `INVITATION_UNDOCUMENTED`. Private addresses stay out of the record. `NO_REPLY` beside an actual reply to the same invitation is refused, `REPLY_CONFLICT`.

**Q2. Substantive review.** A review that can bear on the verdict: an independent review that counts, or an author review that states a material discrepancy. An author's favourable or unsupported reading, and a reading without recorded independence, are listed and reopen nothing. This follows Dan's earlier ruling that a bare objection leaves the verdict unchanged.

**Q3. Administrative update.** The same reviewer supersedes their own review, and only these fields differ: `id`, `date`, `supersedes`, `reviewer.name`, `independence.recorded_by`. **Every other difference reopens**, a reworded rationale or note included, since a program cannot tell a typing correction from a changed meaning. The update is kept in the history.

**Q4. One adjudication for one state of the reviews.** A second adjudication of the same dispute, with no reopening between, is refused, `ADJUDICATION_REPEATED`. Otherwise a more convenient adjudicator could replace the first.

**Q5. After reopening,** a new adjudication needs a new documented invitation, dated on or after the review that reopened the dispute. The objector gets to answer what is new.

**Q6. A late reply,** after the adjudication, is recorded and shown, and reopens nothing by itself. The objector can reopen with a review that states a discrepancy.

A reason that consists of blank characters is no recorded reason, `SCHEMA`.

## What changes against draft 3

| Rule in SEMANTICS.md | Now |
|---|---|
| Section 7, step 4 and D3: an invitation is a date | documented, Q1 |
| D5: any later active review makes an adjudication `LAPSED` | only a substantive one, Q2 and Q3 |
| D6: several adjudications of one dispute, the last one counts | one for each state of the reviews, Q4 |
| After `LAPSED`, the earlier reply can serve again | new invitation, Q5 |
| D1, D2, D4, D7, D8, history H1 to H4 | unchanged |

`LAPSED` remains the word for a reopened dispute. The verdict then follows from section 6, so it reads `DISPUTED` while an objection stands.

## Limits

- **"Genuinely independent" is a human judgement.** A reader checks that independence is recorded with a basis, and that the id belongs to no reviewer of the statement and no claim author. The basis should name any relation to the objector, the authors and the reviewers.
- A false invitation record passes a reader. Proof is checked by a person.
- Anyone recorded as independent can reopen a dispute again and again. Each review stays visible with its author.

## Effect on formats, later

Q1 needs new fields in `research-record`, and the check for blank reasons a stricter pattern. Both wait for Dan's confirmation of the readings, and then become a new draft with its own digest. `claim` and `correspondence` keep their bytes.

## Controls

[controls.json](controls.json) registers 36 controls, AP01 to AP36, with literal expected results; 29 of them are negative, eleven mandatory.
