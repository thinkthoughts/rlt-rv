# RLT Studio: from a written claim to a portable research record

2026-12-24. **State: PROPOSED, for Dan's review.** It takes effect only when Studio 002 is independently accepted. Everything here is a plan or a prototype; accepted code, evidence, branches and servers are unchanged.

## Recommendation

Build the workflow in two Studio releases, and leave the accepted SDK byte-identical.

- **Studio 003, claim and correspondence:** register a claim with its source, conventions and assumptions; link a formal statement; show the kernel verdict and the correspondence verdict side by side.
- **Studio 004, evidence and record:** import outside evidence, review replays and open requirements, export the portable record.
- **Studio 005, conditional:** proof–execution links, judged observations and strength of bounds. Each part waits for its RLT-RV acceptance.

One test explains why correspondence comes first. I registered the sentence "Is thirty-one the product of 2, 3 and 5?" beside the formula 30 = 2 × 3 × 5. **The accepted SDK reported `VERIFIED` and `OBLIGATIONS_SATISFIED`.** That is correct by its design, since it checks the formula and records its source fidelity as `NOT_ESTABLISHED`. A reader still needs somebody to compare the two, and a place to see the result.

## The gate: Studio 002

| Result of the independent run | What follows |
|---|---|
| PASS, 36 of 36 stages, 0 skipped, then Dan's acceptance | Base fixed at candidate `78e52864`. SISTER-P2-B starts, then Studio 003 |
| INCOMPLETE | The missing stages run first. This roadmap waits |
| FAIL | A correction gets its own registration and branch. The base here is repinned, and the probes and examples run again |

Studio 002 stands behind OXI O3 and F1 in the queue. Its disk budget TB-03 covers one run through 2027-01-31.

## The workflow

| Step | The researcher | Studio keeps |
|---|---|---|
| 1. Claim | writes or paraphrases it, names the source, splits it into parts | `claim.json`, fixed by digest at registration |
| 2. Conventions | states units, coordinates, definitions, assumptions | in the claim record, so a change is a new claim |
| 3. Formal statement | links an RLT or Lean statement to the parts it covers | statement text, identity, obligation |
| 4. Evidence | runs an obligation here, or imports outside results | three lanes: proof, execution, observation |
| 5. Verdicts | reads two answers to two questions | kernel word from the checker; correspondence word from reviews |
| 6. Replay and open items | sees who repeated what, and what is still open | replays, decisions, requirements |
| 7. Export | checks what leaves, then exports | a record that wraps the SDK's own package |

### Two verdicts

| | Kernel verdict | Correspondence verdict |
|---|---|---|
| Question | Is the formal statement proved? | Does it say what the claim says? |
| Set by | a checker's own result | people who compared the two |
| Words | `ESTABLISHED`, `ESTABLISHED_UNDER_ASSUMPTIONS`, `NOT_ESTABLISHED`, `NOT_RUN_HERE` | `FAITHFUL`, `FAITHFUL_IN_PART`, `UNFAITHFUL`, `DISPUTED`, `UNREVIEWED` |

- Neither changes the other. Each of the 20 pairs has one fixed sentence, and none says that the claim is proved.
- A review by the formalization's own author is listed and leaves the word at `UNREVIEWED`. A claim author or an independent reader counts.
- The word follows from the reviewer's answers for each part and convention. A stored word that disagrees with them is refused.

## What exists, what is new, what waits

| Need | Accepted today (SDK 0.1.0.dev5), or in Studio 002 | New Studio code | Waits for RLT-RV |
|---|---|---|---|
| Claim and source | a question, artifacts with digest and locator | claim record, parts, source and wording | – |
| Conventions, definitions, assumptions | convention, axiom set and assumptions for RLT statements; reading points | one form for every kind of claim | – |
| Formal statement | RLT statements and Lean exports as obligations | link from statement to parts of the claim | identity that ignores bound names: RV-DEV-011 |
| Proof evidence | RLT search and replay; OxiLean and Nanoda; axiom policy | import of outside results, in their own words | named results from native Lean: RV-DEV-016; strength and direction of bounds: RV-DEV-015 |
| Execution evidence | RV-004 comparisons; artifact inventory | import; reported, received and inspected kept apart | link between a theorem and a run: RV-DEV-013 |
| Physical observation | a recorded file, always `RECORDED_NOT_ESTABLISHED` | device, date, raw data, analysis, uncertainty, with gaps named | any stronger word: RV-DEV-014 |
| Kernel verdict | complete | its own panel | – |
| Correspondence verdict | structure of two exports; proof held to a challenge statement | reviews and the verdict | – |
| Replay | package replay with a reviewer's own consent | outside replays and decisions beside it | – |
| Open requirements | unresolved obligations, with reasons | requirements that name what they wait for | – |
| Portable record | sealed SDK package | outer record with claim, reviews, evidence, decisions | – |

**The path for RV-DEV-013 is longer than 006C.** 006C changes RLT-RV's own reconciliation. Studio reads the SDK's, which needs a further registration that does not exist yet. The order is 006B2, 006B3, 006C, SDK path, Studio 005. The 006 series stays frozen until independent evidence arrives.

## What the accepted SDK does with a claim

I ran seven probes on the accepted SDK in a scratch folder, before fixing the design.

| Probe | Result | Consequence |
|---|---|---|
| P01 claim record as an ordinary artifact | registers, freezes, exports; replay `REPRODUCED` on the same machine | **no SDK change is needed** |
| P02 source fidelity in a result | always `NOT_ESTABLISHED` | the verdict belongs to Studio |
| P03 false sentence, true formula | `OBLIGATIONS_SATISFIED` | show both verdicts together |
| P04 a correspondence field in a registration | refused | accepted formats stay closed |
| P05 claim edited after registration | refused | an edit is an amendment |
| P06 a review added after the freeze | refused | reviews live beside the workspace |
| P07 a review added to an exported package | refused | the portable record wraps the package |

**One size limit needs work.** The accepted heat-equation export has 161,546,492 bytes. Studio's upload limit is 64 MiB. Studio 004 therefore adds import by reference from the command line, and shows the expected memory before a replay.

## Example records

| Type | Record | Standing | What it exercises |
|---|---|---|---|
| Finite, run here | Thirty from 2, 3 and 5 | the accepted SDK's synthetic study | the full path, with a real package |
| Finite, bounds | RLT-QEC-002 | accepted 2026-11-25 | three strengths of argument; an empty observation lane |
| Classical equation | RLT-RL-001A, heat | accepted 2026-12-21 | Lean theorems replayed by two other checkers; exact against approximate agreement |
| Numerical experiment | RLT-BH-001B | VPS PASS 49 of 49, as reported by you | rules fixed before the run; a result reported, with its archive uninspected in the public record |
| Physical observation | RLT-EES-001 | **not accepted; the measurements are Raphael Fischer's** | device and date present; raw log and uncertainty missing |

- **We hold no accepted physical observation.** RLT-EES-001 is the closest public case. It works as a test because it is incomplete. No upstream licence was found, so the record holds a digest and a link, and no data.
- **Writing the heat record turned up an open item.** `mode_convergence` bounds the distance to an explicit decaying wave. In `RLHeat.lean` I found no theorem saying that this wave solves the heat equation; the nearest, `wave1_solution`, covers 1 + cos(mx). The proof stands, and the reader supplies that step. My own reading is `FAITHFUL_IN_PART`, and as the formalization's author I do not count.
- RLT-KF-002 already has the author's readings on file. It is the natural first case for importing real reviews.

## Schemas and controls

Five draft formats, all marked `1-draft`: `claim`, `correspondence`, `evidence`, `requirements`, `research-record`. Unknown fields are refused. The claim has no field for a status, and the record has no field for an overall verdict.

| Controls | Number | State |
|---|---|---|
| answerable by the prototype | 40 | 40 PASS |
| need Studio code, 003 and 004 | 20 | NOT_RUN |
| need RLT-RV acceptance, 005 | 7 | NOT_RUN |
| deliberately wrong readers | 14 | 14 caught |

These are developer results on a prototype. The controls are proposed, and freeze when you approve them, before any production code.

## Sequence

| Step | Work | Gate to pass |
|---|---|---|
| 0 | Studio 002 | independent run, then your acceptance |
| 1 | SISTER-P2-B, draft import, as already registered | its controls T1–T13 and its own run |
| 2 | Freeze the 003 formats and controls | your approval of this roadmap |
| 3 | **Studio 003**: claim record, statement link, reviews, two verdicts | 21 prototype and 11 Studio controls; Studio 002 procedure with its base moved; independent run |
| 4 | Freeze the 004 formats and controls | your rulings on O3 and F1, since imported OxiLean results show their fuel |
| 5 | **Studio 004**: import, replay and requirement view, export | 19 prototype and 9 Studio controls; the five records out and back; independent run |
| 6 | sister.now phase 3 card, built from the 004 record | its own registration |
| 7 | **Studio 005**, one part at a time | the matching RLT-RV acceptance, then SDK acceptance |

- Two acceptance runs instead of six keep the load on the VPS low. Each needs a new disk budget; Studio 002 needed 3 GiB.
- P2-B comes first because it is approved and changes the same Studio base. Afterwards a draft can fill the claim form.
- Every candidate keeps `sdk/` at tree `b891b732` and `src/` at `94988075`, checked by the existing pin checker.

## Boundaries

- The package is separate from production code. No RLT package imports it, and Studio's branch is untouched.
- No push, merge, deployment, release or VPS run was made for this roadmap.
- SDK-004D, OXI O4, F1-C1, hosted Studio, Veil and CSLib stay on hold. The 006 series stays frozen.
- Names in a review are as stated, and nothing is signed. The correspondence verdict is a human judgement, shown as one.

## Decisions for you

1. **Approve the split** into 003, 004 and a conditional 005.
2. **Who counts as a reviewer?** I suggest claim authors and independent readers, with formalization authors listed only. The stricter choice counts independent readers alone.
3. **Approve the correspondence words.** I chose `FAITHFUL` and its relatives because `CORRESPONDS`, `MATCH` and `CONSISTENT` already have other meanings in the SDK and in RLT-RV.
4. **Accept RLT-EES-001 as the observation example**, shown as another author's incomplete record. The alternative is the SDK's synthetic spoke count.

## Limits of this work

- The probes and the replay ran in one cloud workspace, by the developer. They are no independent evidence.
- The reference reader trusts the SDK to verify the inner package. The production version calls the SDK's own `inspect`.
- The page was checked in Chrome only, at 360, 720 and 1180 pixels, without a screen reader.
