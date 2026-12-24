# Addendum 002A to amendment 002: standing of one person, order of dates

Registered 2026-12-24, **before the draft 3 reader was corrected**. State: **PROVISIONAL**. [AMENDMENT-002.md](AMENDMENT-002.md) stays as registered at `069ca3c`.

## Why

A check of the developer's own reader, after all 36 registered controls had passed, found two gaps. The rules already forbade both; the reader let them through.

| Gap | Rule concerned |
|---|---|
| One `reviewer.id` gives an author reading and also a counted independent review | author standing and independent standing are separate (I2, A1) |
| An adjudication is dated before an answer that it needs, or the 14 days start before the objector could read the answers | steps 1 to 4 come before step 5 (D2, D3) |

## Rules made explicit

**S1. One id has one standing.**
- An `id` that appears as `claim-author` in any review of a record is recorded as independent nowhere in that record.
- An `id` that appears as `formalization-author` of a statement is recorded as independent nowhere for that statement. For another statement of the record it may be.
- Superseded reviews count here: an author stays an author.
- Both cases are refused, `INDEPENDENCE_CONFLICT`. An adjudicator whose `id` is a claim author's anywhere in the record is refused, `ADJUDICATOR_CONFLICT`.

**S2. Dates follow the steps.**
- For an adjudication, only answers dated on or before it count. Otherwise: `ANSWER_INCOMPLETE`.
- An invitation counts from the day on which every discrepancy had an answer, and a reply counts from its invitation. Otherwise: `REPLY_MISSING`.

**Limit.** The reader compares ids and dates as written. One person under two ids, or a false date, passes. A reviewer has to look for these.

No format changes. [controls/additional.json](controls/additional.json) registers six controls, DP37 to DP42, two of them mandatory.
