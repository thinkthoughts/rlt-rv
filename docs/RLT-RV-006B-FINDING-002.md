# RLT-RV-006B: finding 002, a crash that reads as `CONTRADICTED`

2026-12-23. Concerns 006B, `8ca8ed8b4b69315a71b842b01c7f30a128ecdc0e`, which stays unchanged. **Discovered while implementing 006B2; it was never preregistered**, and no control of 006B or 006B2 covers it.

| | Status |
|---|---|
| In 006B | **Open**, permanently attached to that candidate |
| The known inputs, in 006B2 `3ba94cb77ba236e1ba57ca4bbb77c2c0b9b530ba` | Corrected by the developer; independent acceptance pending |
| The general weakness, in 006B2 | **Open** |

## Finding

The checker exits 1 for `CONTRADICTED`. Python also exits 1 when a program crashes. **A caller that reads only the exit status takes a crash for an established contradiction.**

In 006B a record can cause this. JSON can spell a lone surrogate, such as `\ud800`, which has no UTF-8 form. In a free-text field it passes validation and then crashes the checker with `UnicodeEncodeError`.

| Case | 006B | 006B2 |
|---|---|---|
| Untouched agreeing record | exit 0, `CONSISTENT` | the same |
| Surrogate in the theorem's value | **exit 1, traceback, no result** | exit 2, `INVALID_DOCUMENT` |
| Surrogate in the reading | **exit 1, traceback, no result** | exit 2, `INVALID_DOCUMENT` |
| Nine other damaged records, exports and proof documents | exit 2 | exit 2 |
| Error injected into the checker | **exit 1, traceback, no result** | **exit 1, traceback, no result** |

[Reproduction](evidence/rlt-rv-006b2/crash_classification.py), output for [006B](evidence/rlt-rv-006b2/crash-classification-8ca8ed8.txt) and [006B2](evidence/rlt-rv-006b2/crash-classification-3ba94cb.txt).

## Reach

- **Direction:** a crash can look like a contradiction. It can never look like agreement, which needs exit 0.
- **Written results are sound in this respect.** A crash writes no result document, so every existing `CONTRADICTED` document is a real decision.
- **006B's published controls are unaffected.** They compare results as well as exit statuses, and none contains such a character.

## Correction in 006B2

1. A record with a character that has no UTF-8 form is refused as `INVALID_DOCUMENT`, exit 2.
2. An encoding error while the result is written exits 2.

`test_unwritable_characters_are_refused` covers the first and fails when it is removed. The second has no test of its own.

## What remains

The correction covers known inputs. The last row of the table shows that **any failure nobody foresaw still exits 1**, in 006B2 as well. The candidate is frozen, so this stays recorded here.

- **Rule for readers until it is resolved:** exit 1 means `CONTRADICTED` only together with a result document that says so. Exit 1 without one is a checker failure and establishes nothing.
- **Proposed, awaiting a decision:** give unexpected failures an exit status of their own, in a later registered change.
