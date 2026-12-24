# RLT-RV-006B3: deviation adjudication

Registered 2026-12-24. Candidate, unchanged: `ddc92bc129598c18226c4cfd149d57b24615c6d5`

**The registered-control result is 116 of 119, and stays 116 of 119.** Accepting a deviation means living with it. It never turns a missed control into a met one.

| Deviation | Dan's decision, 2026-12-24 | State of its conditions |
|---|---|---|
| **A07** | conditionally accepted | shown by the developer for today's code; the downstream part is a mandatory gate of 006C |
| **D10** | **accepted**: `MALFORMED_REPORT` is the appropriate rejection code | none |
| **K03** | accepted as a documented legacy compatibility limitation, with conditions | first shown by the developer; the second is a mandatory gate of 006C |

All three are decided. The conditions of A07 and K03 are carried into 006C by its [amendment 004](https://github.com/thinkthoughts/rlt-rv/blob/rlt-rv-006c-registration/docs/RLT-RV-006C-AMENDMENT-004.md). **If 006C fails one, that deviation's acceptance lapses.**

### Adjudication and verification are different things

| | Adjudication, this record | Independent verification |
|---|---|---|
| Answers | can this known departure stand? | does the candidate behave as stated? |
| Rests on | Dan's judgement and the developer's own demonstrations | a replay or a reviewer's own cases |
| State | decided | **none received** |

A decision here verifies nothing. The demonstrations below stay developer evidence until gates 1 and 3 of the [acceptance record](RLT-RV-006B3-ACCEPTANCE-RECORD.md) are complete.

[Machine-readable record](evidence/rlt-rv-006b3-acceptance/adjudication.json). The demonstrations come from [one script](evidence/rlt-rv-006b3-acceptance/deviation_demonstrations.py) and its [output](evidence/rlt-rv-006b3-acceptance/deviation-demonstrations.json), run against an untouched checkout of the candidate. **They are the developer's own and were written after the results were known.** They are neither registered controls nor reviewer challenges.

## A07: one word, two meanings

**Condition:** the failure code `TIMEOUT` and the specification outcome `TIMEOUT` are structurally distinguishable, and downstream interpretation cannot confuse them.

**Structure.** Three different events carry the word. Each was produced and classified by the caller:

| What ran out of time | `kind` | `verdict` | `code` | Where `TIMEOUT` stands |
|---|---|---|---|---|
| the checker itself | `EXECUTION_FAILURE` | empty | `TIMEOUT` | in `code` |
| a kernel engine, on the theorem | `VERDICT` | `NOT_ESTABLISHED` | empty | in the report's closure outcomes; rule X2 |
| the recorded program run | `VERDICT` | `NOT_ESTABLISHED` | empty | in the report's run status; rule X3 |

`kind` separates the first from the other two in every case. None of the three gives agreement or contradiction.

**Downstream.**

| Given to accepted code | Result |
|---|---|
| the whole outcome, to the specification's outcome check and to the engine table | rejected |
| the whole outcome as JSON, to each of the 28 schemas in the repository | rejected by all |
| **the bare word `TIMEOUT`, taken out of the outcome** | **accepted as a specification outcome** |

**The separation therefore holds while the outcome stays whole.** Code that copies `code` alone into an outcome field would confuse the two. Nothing in the candidate does so, since nothing uses the caller yet.

**Still open: 006C will be the first user.** Its registered control XC01 already requires every failure code, `TIMEOUT` included, to block an entry. *Approved by Dan on 2026-12-24, and registered as controls XC17 and XC18:*

1. The three events above appear side by side in one reconciliation and stay distinct in every report.
2. A failure code is stored and shown only together with its `kind`, and never enters a specification outcome field. Dan added: a failure code always keeps its outcome type **and its provenance**.

## D10: which condition rejects the report

**Accepted by Dan on 2026-12-24,** option 1 below. The registered expectation stays a miss. Control D10 alters one field of a genuine report, `reading.checked`, from `false` to `true`, and renews the digests.

| | Registered | Observed |
|---|---|---|
| Outcome | `EXECUTION_FAILURE` | `EXECUTION_FAILURE` |
| Verdict | empty | empty |
| **Code** | **`CONTRADICTORY_REPORT`** | **`MALFORMED_REPORT`** |
| Condition | B13 | B07 |
| Detail | | `correspondence-2.reading.checked: expected False` |

**What the codes mean:**

- `MALFORMED_REPORT`: the file is no valid document of its format. The checker can never write it, for any record.
- `CONTRADICTORY_REPORT`: the document is valid in form, and its contents disagree with each other, with the rules or with the registered record.

**Why the observed code is appropriate.** The schema of `execution-correspondence/2` allows only `false` in this field, because the checker never checks a reading. `true` is therefore outside the format for every record, and form is tested before content. A changed *text* of the reading is valid in form, and gives `CONTRADICTORY_REPORT`.

**A correction to the developer record.** It says that the unchanged schema made the registered code impossible. That is too strong. Registered condition B07 names only the schema of the report envelope. **Testing the inner result against its own schema at that point was an implementation choice.** With that test left out, the same report fails later with the registered `CONTRADICTORY_REPORT`. Both layers reject it.

**Options for Dan:**

1. *Accept the observed code.* The wording of B07 is then read as covering the inner result. **My recommendation:** form before content is the clearer rule. The tests of controls M06 to M08 apply it to the inner result too, though that was again my choice while implementing.
2. *Require the registered code.* That needs a new candidate, which tests the inner schema as part of B13.

By the registered classes this is a right outcome with a wrong code: minor.

## K03: a killed `check --out`

**Accepted as a documented legacy compatibility limitation.** The older command writes the requested file only, as 006B's accepted control S04 requires. If it is killed while writing, a partial file stays under the requested name.

**Condition 1: the new caller rejects partial reports.** Shown:

| Placed at the report path, with exit 0 | Result |
|---|---|
| the partial file left by the killed older command | `MALFORMED_REPORT` |
| a *complete* file of the older command | `MALFORMED_REPORT`, since it is bound to no invocation |
| a report of the new command, cut at every possible length | 3,351 cuts, all `MALFORMED_REPORT` |

One cut is harmless: removing only the final line break leaves the complete document, with its digest intact.

The new command, killed while writing, left no file under the report's name.

**Condition 2: 006C cannot bypass the caller. Open.** 006C is unimplemented, so nothing can be shown yet. Sixteen controls and nine mutants against a bypass are registered in its [amendment 003](https://github.com/thinkthoughts/rlt-rv/blob/rlt-rv-006c-registration/docs/RLT-RV-006C-AMENDMENT-003.md). In the candidate itself, control AA10 confirms that only the caller starts the checker.

**Approved by Dan on 2026-12-24:** 006C depends on an accepted 006B3, so waiting for condition 2 would block both. It is therefore carried into 006C's acceptance as a mandatory gate, together with the open part of A07. If 006C fails them, the acceptance of K03 or A07 lapses.

## Changes to this record

Decisions are added with their date. Earlier entries stay. [Reviewer challenges](RLT-RV-006B3-REVIEWER-CHALLENGE.md) are judged on their own, and an accepted deviation excuses no new finding.
