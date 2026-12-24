# Amendment 003: developer evidence

2026-12-24. **Reviewers of part B leave this file unread until sealing.** The policy is in [AMENDMENT-003.md](AMENDMENT-003.md), the handoff in [REVIEW-HANDOFF.md](REVIEW-HANDOFF.md).

**No reader, page or schema was modified.** [baseline.py](baseline.py) runs the registered controls against the draft 3 reader as published, to show what the policy will change.

| Controls | Number |
|---|---|
| Registered at `c722ae2a` | 36: 29 negative, 7 positive, 11 mandatory |
| The draft 3 reader already does as the policy says | 19 |
| **It departs from the policy** | **8** |
| NOT_RUN: 5 judge a review report, 4 need Studio 003 | 9 |

Of the eleven mandatory controls, 7 are met by the reader and 4 are NOT_RUN.

## The eight departures

| Control | Draft 3 today | Policy |
|---|---|---|
| AP13 | an invitation is a bare date, and is accepted | refused as undocumented |
| AP15 | a later `NO_REPLY` hides the objector's actual reply | refused |
| AP19 | one blank character passes as a reason | refused |
| AP22 | a second, more favourable adjudicator replaces the first | refused |
| AP27, AP28 | a corrected name reopens the dispute | stays adjudicated |
| AP31 | a bare or uncounted reading reopens the dispute | stays adjudicated |
| AP34 | after reopening, the old invitation serves again | a new invitation is needed |

AP13, AP15, AP19, AP22 and AP34 let an adjudication stand that the policy refuses. AP27, AP28 and AP31 err the other way, towards `DISPUTED`. These are developer observations. They are no independent evidence, and no acceptance result.

## Next, after Dan confirms the readings Q1 to Q6

A draft 4 of the reader and of `research-record`, with new digests. `SEMANTICS.md` then changes too. `claim` and `correspondence` keep their bytes.

```sh
cd docs/rlt-studio-003/amendment-003
sha256sum -c SHA256SUMS
python3 baseline.py        # needs jsonschema; rewrites baseline.json with the same bytes
```
