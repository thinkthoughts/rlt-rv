# RLT Studio 003, 004 and conditional 005: roadmap, draft 3

2026-12-24. **For independent review, then Dan's decision on exact digests.** Prototype and developer evidence only: no production code exists, and every format is PROVISIONAL. The [approved roadmap](RLT-STUDIO-003-ROADMAP.md) at `6f0b44df` stays as published. This text applies where the two differ.

| Item | Pin |
|---|---|
| Approved roadmap | `6f0b44df7120f0e31ab96e725284222569fb908c` |
| Semantics amendment 001, approved at the semantic level by Dan on 2026-12-24 | `cdaf07582382a726a5b170c8b0ca2ea6e575d4b4` |
| **Draft 3 candidate** | `502b1754125fc29d00a5eed91e4e94f19dd6d696` |

| Read | For |
|---|---|
| [SEMANTICS.md, draft 3](rlt-studio-003/draft-3/SEMANTICS.md) | the whole contract in one text |
| [Review specification](RLT-STUDIO-003-REVIEW-SPECIFICATION.md) | what an independent reviewer does |
| [STATUS.json](rlt-studio-003/draft-3/STATUS.json) | exact bytes and digests |
| [Developer evidence](rlt-studio-003/draft-3/README.md) | results, gaps found, limits |
| [Interface prototype](rlt-studio-003/draft-3/prototype/index.html) | download and open it |

## What changed since the approved roadmap

| Point | Now |
|---|---|
| Author objection | disputes only with a complete statement of a material discrepancy; otherwise it is listed as `UNSUPPORTED` |
| Stronger theorem | `FAITHFUL_IN_PART`; a checked entailment is shown apart and changes no verdict |
| **Settling a dispute** | object, open, answer each point, hear the objector, settle: by withdrawal, revision, new version or adjudication |
| **History** | answers, replies and findings only grow; a later record names its predecessor and carries open disputes along |
| **One person, one standing** | one id cannot be author and counted independent reader of the same statement |

An adjudicator can lower a verdict, and can never raise it above the independent reviews. The objection stays visible for good, and so does the fact that its author maintains it.

## Sequence

| Step | Work | Gate |
|---|---|---|
| 0 | Studio 002, candidate `78e52864` | independent run, then Dan's acceptance. **Prerequisite** |
| 1 | SISTER-P2-B, draft import | its own controls and acceptance. **Prerequisite** |
| 2a | Independent review of draft 3, parts A to C. It needs no server and may run beside steps 0 and 1 | a named reviewer; no holding finding |
| 2b | Exact digests for Studio 003: semantics, claim, correspondence | Dan, after 0, 1 and 2a |
| 3 | **Studio 003** | independent acceptance |
| 4 | Rulings on OXI O3 and F1; exact digests for evidence, requirements, research record | Dan |
| 5 | **Studio 004** | independent acceptance |
| 6 | **Studio 005**, one capability at a time | acceptance of the RLT-RV and SDK capability that it consumes |

## Scope by stage

| Stage | Scope | Dispute procedure |
|---|---|---|
| 003 | written claims, conventions, assumptions, linked formal statements, two separate verdict displays, reviews and objections | shows `DISPUTED`; ends it by withdrawal or revision, which need reviews only |
| 004 | evidence by reference, replay, requirements, portable research records | answers, replies, adjudication, predecessor and new versions, since all of them live in the research record |
| 005, conditional | theorem and execution links, judged observations, bounds, native Lean results | unchanged |

This split follows from the formats: the dispute entries sit in `research-record/3-draft`. **If Dan wants adjudication in Studio 003, that digest moves to step 2b.**

[DEPENDENCIES.md](rlt-studio-003/DEPENDENCIES.md) stays valid, with one addition: G-FORMATS-003 now also waits for the independent review.

## Examples

All five records and both earlier controls keep their verdicts in draft 3. The open points are unchanged:

- **Heat equation:** `RL.mode_convergence` bounds the distance to an explicit wave. No theorem links that wave to the classical solution. The question stays open.
- **RLT-EES-001:** the measurements are Raphael Fischer's. The record is PROVISIONAL and `NOT_INDEPENDENTLY_VERIFIED`.
- **31 against 30** stays a mandatory negative control, now also through a full dispute.
- **The spoke count** stays apart as a synthetic, nonphysical control.
- **New:** one worked dispute, with a real kernel result and invented reviewers.

## Controls

| Group | Number | Developer result |
|---|---|---|
| Draft 3 | 42, of which 8 mandatory | 42 PASS |
| Amendment 001 | 35 | 35 PASS |
| Added by Dan's conditions | 30 | 29 PASS; AC08 superseded, original PASS retained |
| Reviewed: prototype | 40 | 40 PASS |
| Reviewed: need Studio code | 20 | NOT_RUN |
| Reviewed: need RLT-RV acceptance | 7 | NOT_RUN |
| Defective readers | 58 | 57 rejected, 1 superseded with AC08 |

The first draft 3 reader passed its 36 controls and still let one id act as author and independent reader. Six further controls were registered, that reader failed them, and it was corrected. This is why the review asks for cases that the author has not seen.

## Decisions for Dan

1. **Who reviews.** No reviewer is named.
2. **Adjudication in Studio 004**, as proposed, or already in 003.
3. **The waiting time**, 14 days after an invitation.
4. **The adjudicator's reach:** one person decides author objections, and never a difference between independent readers.
5. **Lapse:** any later active review reopens an adjudicated dispute.

Points 3 to 5 are the draft's proposals. The review asks readers for an opinion on them.

## Boundaries

- Studio 002 candidate `78e52864`, the accepted SDK, and all earlier commits of this work are unchanged. This branch adds files under `docs/` only.
- No frozen format, production implementation, VPS run, merge, release or deployment.
- The RLT-RV-006 series, SDK-004D, OXI O4, F1-C1, hosted Studio, Veil and CSLib stay on hold.
