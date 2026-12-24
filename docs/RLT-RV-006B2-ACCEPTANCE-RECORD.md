# RLT-RV-006B2: acceptance record

Opened 2026-12-23, before any independent result. Candidate, frozen: `3ba94cb77ba236e1ba57ca4bbb77c2c0b9b530ba`

**Three questions, answered separately. A good answer to one never stands in for another.**

| Part | Question | Answered by | Status |
|---|---|---|---|
| **1. Reproduction** | Did an independent run give the author's registered results? | VPS replay | PENDING |
| **2. Reviewer challenge** | Did the candidate hold on fixtures its author never saw? | Reviewer's report | PENDING |
| **3. Final acceptance** | Is the candidate accepted, for its registered scope and with its open findings? | Dan | PENDING |

## Part 1: reproduction

| Item | Expected | Received |
|---|---|---|
| Stages S00 to S08 | nine lines, each `PASS` | |
| Verdict line | `RLT_RV_006B2_ACCEPTANCE=PASS`, exit 0 | |
| `results.json` | SHA-256 `20bfb4641b4d96067d8e0f3936834dda7ed1ea1c4460f8914eecca474b102823` | |
| `results-006b-controls.json` | SHA-256 `e84488d5d20e11ff6c031eba8bdf59d50e3c38d0ae02feb7b9b157a78abb3810` | |
| Suites | RLT-RV 315 run, SDK 139 run, both OK; skips listed | |
| Machine, account, Python version, date | as reported | |
| Evidence state | *reported by the operator*, or *archive received and inspected* | |

**A pass means** that the candidate behaves elsewhere as it did here. It repeats the author's own cases, including any mistake in them.

## Part 2: reviewer challenge

| Item | Received |
|---|---|
| Digests of fixtures and expectations, with the date of sealing | |
| Challenges run, per family, against the required minimum | |
| Findings: critical / major / minor | |
| Informed round, after opening the author's list | |
| Outcome: *no holding finding*, *holding finding*, or *incomplete* | |

**Approved rule (Dan, 2026-12-23): one substantiated critical or major finding holds acceptance.**

A finding is *substantiated* when all of these are true:

1. The published fixture gives the same observation again on the frozen candidate.
2. The fixture meets the challenge rules, and its expectation follows from the registration.
3. The observation has a critical or major class in the [specification](RLT-RV-006B2-REVIEWER-CHALLENGE.md#judging-a-result).

A finding that is still being checked leaves part 2 *pending*. The author's disagreement is recorded beside it and settles nothing. A finding that proves faulty stays in the report, marked.

**The known limitation of [finding 002](RLT-RV-006B-FINDING-002.md)**, that an unforeseen failure exits 1 (rule approved by Dan, 2026-12-23):

| Observation | Counts as |
|---|---|
| The finding's own injected error gives exit 1 again | confirmation of the known limitation |
| A genuine record or export triggers it | **a new finding, major at minimum, which holds acceptance** |

## Known limitations and accepted guarantees

**A known limitation is a gap that has been written down. Writing it down, reproducing it or accepting the candidate beside it guarantees nothing and closes nothing.**

- **Finding 002 stays open for this candidate, whatever parts 1 to 3 say.** A successful reproduction confirms that the limitation is present.
- Its open part can be resolved only by another candidate, such as 006B3, after that candidate's own acceptance.
- If this candidate is accepted, the decision lists its guarantees and its known limitations separately. Anything missing from the guarantees is unguaranteed.

## Part 3: final acceptance

Decided by Dan, after parts 1 and 2 are complete. It takes both to consider acceptance, and neither grants it. The decision names the findings that remain open and the scope:

- the standalone checker, with the forms, inputs and limits of its registration;
- results read from the result document, since the exit status establishes no verdict.

| Decision | Date | Conditions |
|---|---|---|
| PENDING | | |

Acceptance here would leave three things as they are: **RV-DEV-013 stays open**, 006C stays unimplemented, and [006B3](https://github.com/thinkthoughts/rlt-rv/blob/rlt-rv-006b3/docs/RLT-RV-006B3-REGISTRATION.md) needs its own acceptance.
