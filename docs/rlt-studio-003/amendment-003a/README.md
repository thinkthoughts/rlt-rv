# Addendum 003A: developer evidence

2026-12-24. **Reviewers of part B leave this file unread until sealing.** Rules: [ADDENDUM-003A.md](ADDENDUM-003A.md), registered at `0d52d4e8`. Review state: [REVIEW-LEDGERS.md](REVIEW-LEDGERS.md).

**No reader, page or schema was modified.** [baseline.py](baseline.py) runs the controls against the draft 3 reader as published.

| Controls SG01 to SG23 | Number |
|---|---|
| The draft 3 reader already does as the addendum says | 7 |
| It departs | 5 |
| NOT_RUN: 9 need a later draft, 2 judge a review report | 11 |

## Pending corrections

[PENDING-CORRECTIONS.json](PENDING-CORRECTIONS.json) holds two separate lists. None of the corrections is made.

- **The eight departures of amendment 003,** copied exactly from its `baseline.json`: AP13, AP15, AP19, AP22, AP27, AP28, AP31, AP34.
- **Three new observations:**

| Control | Draft 3 today | Addendum |
|---|---|---|
| SG04 | a correction dated before its original is accepted | refused, `CHRONOLOGY` |
| **SG08** | **a later record can exchange the evidence behind an unchanged evidence id** | refused, `EVIDENCE_BINDING` |
| SG09 | a later record can list the same reviews in another order | refused, `HISTORY_LOST` |

SG01 and SG11 depart for the same reason as AP27, and are counted there. These are developer observations, and no independent evidence.

```sh
cd docs/rlt-studio-003/amendment-003a
sha256sum -c SHA256SUMS
python3 baseline.py        # needs jsonschema; rewrites baseline.json with the same bytes
```
