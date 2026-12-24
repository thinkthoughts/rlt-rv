# Draft 3: developer evidence

2026-12-24. **Awaiting independent review. All formats are PROVISIONAL; nothing is frozen.** Base: amendment 001 at `cdaf07582382a726a5b170c8b0ca2ea6e575d4b4`. No published file was changed.

| Read | For |
|---|---|
| [SEMANTICS.md](SEMANTICS.md) | the whole contract in one text |
| [AMENDMENT-002.md](AMENDMENT-002.md), [ADDENDUM-002A.md](ADDENDUM-002A.md) | the dispute procedure as registered |
| [STATUS.json](STATUS.json) | exact bytes and digests offered for approval |
| [prototype/index.html](prototype/index.html) | the interface; download and open it |
| [controls/dispute/](controls/dispute/) | one dispute from objection to decision, with invented reviewers |
| [controls/history.json](controls/history.json) | AC08, superseded, with its original result |

A reviewer who takes the sealed challenge leaves this file and `controls/` unread until sealing.

## Results

| Group, against the draft 3 reader | Number | Result |
|---|---|---|
| Draft 3 controls DP01 to DP42, 8 mandatory | 42 | 42 PASS |
| Draft 3 defective readers | 20 | 20 rejected |
| Amendment 001 controls | 35 | 35 PASS |
| Roadmap controls added by Dan's conditions | 30 | 29 PASS, **AC08 superseded** |
| Reviewed prototype controls | 40 | 40 PASS |
| Reviewed controls that need Studio code, or an RLT-RV acceptance | 20 + 7 | NOT_RUN |
| Earlier defective readers | 38 | 37 rejected, 1 superseded with AC08 |

These are developer results on a prototype, by the session that wrote the rules. They are no independent evidence.

## Confirmations Dan asked for

| Point | Evidence |
|---|---|
| Author standing and independent standing are separate | **Two gaps were found and closed, see below.** DP30, DP37 to DP40; separate panels and counts on the page |
| Material objections and their history are preserved | DP03, DP04, DP22 to DP26; a dispute keeps every answer, reply and finding |
| Checked entailment differs from faithful correspondence | DP29: a kernel-checked entailment beside `FAITHFUL_IN_PART` |
| AC08 and its original result are retained | DP31 runs the original reader again: PASS, as published at `6f0b44df`. Draft 3 records it as superseded by AM03 to AM05 |
| 31 against 30 | DP27: `ESTABLISHED` throughout, while correspondence goes from a mistaken `FAITHFUL` to `DISPUTED` to `UNFAITHFUL` |

## What went wrong on the way

- **The first draft 3 reader passed all 36 registered controls and still broke the separation of standing.** One id could give an author reading and also a counted independent review, and a claim author could adjudicate a dispute about another statement. Dates could also run backwards. Addendum 002A registered six controls at `58808c8`; that reader failed all six; the corrected one passes them. The amendment 001 reader has the first gap too, and stays as published.
- The runner stopped several times on defects of its own, and of defective readers that crashed where they should have given a wrong answer. Two of those stops led to safer code in the reader. No registered case or expected result was changed.
- AM34's registered inputs use the older record format. DP33 repeats it on the converted files and stands for it.

## Limits

- **One session wrote the rules, reader and controls.** The gap above shows what such controls can miss.
- One person under two ids passes, as does a false date or a false basis for independence. Nothing is signed.
- The reader sees neither whether a discrepancy is material nor whether an answer addresses it.
- The page was checked in Chrome at 360, 720 and 1180 pixels, without a screen reader.

## Run

```sh
cd docs/rlt-studio-003/draft-3
sha256sum -c SHA256SUMS
python3 controls/run.py                     # needs jsonschema and node; about 20 seconds
python3 prototype/record_check.py controls/dispute
python3 prototype/record_check.py --successor OLD NEW
```
