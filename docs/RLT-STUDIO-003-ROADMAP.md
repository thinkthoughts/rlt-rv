# RLT Studio 003, 004 and conditional 005: development roadmap

2026-12-24. **Approved by Dan as the development roadmap, with conditions.** This branch publishes the plan, a prototype and developer evidence, and stops there. Studio 002 awaits independent acceptance; no Studio 003 production code exists.

| Read | For |
|---|---|
| [SEMANTICS.md](rlt-studio-003/SEMANTICS.md) | the exact verdict rules, conflicts and gaps |
| [DEPENDENCIES.md](rlt-studio-003/DEPENDENCIES.md) | what each capability waits for |
| [schemas/STATUS.json](rlt-studio-003/schemas/STATUS.json) | exact bytes and digests of the draft formats |
| [controls/](rlt-studio-003/controls/) | control registers, runner, results |
| [examples/](rlt-studio-003/examples/) | the five example records |
| [prototype/index.html](rlt-studio-003/prototype/index.html) | the clickable interface; download and open it |
| [reviewed/](rlt-studio-003/reviewed/) | the package as Dan reviewed it, byte for byte |

## Sequence

| Step | Work | Gate |
|---|---|---|
| 0 | Studio 002, candidate `78e52864` | independent run, then Dan's acceptance |
| 1 | SISTER-P2-B, draft import | its registered controls and its own acceptance |
| 2 | Approve exact digests: claim, correspondence, semantics | Dan |
| 3 | **Studio 003**: written claims, conventions, assumptions, linked formal statements, separate verdict displays | independent acceptance |
| 4 | Rulings on OXI O3 and F1; approve exact digests: evidence, requirements, research record | Dan |
| 5 | **Studio 004**: evidence imports, content-addressed by reference; replay; requirements; portable research records | independent acceptance |
| 6 | **Studio 005**, one capability at a time | acceptance of the specific RLT-RV and SDK capability it consumes |

A FAIL or INCOMPLETE of Studio 002 holds steps 1 to 6. The base is then repinned, and the probes and examples run again.

## Correspondence review

Claim authors, formalization authors and independent readers may all contribute. Each review records identity, role, independence with its basis, source version, formal statement version, scope, rationale and evidence references.

- **Independence is a recorded property.** It follows from no name and no model identity. Both author roles record it as false.
- **A kernel verdict never produces a correspondence verdict.** A proved statement without independent review reads `UNREVIEWED`.
- **An author can raise a dispute, and can never lift a verdict.** Majority settles nothing.
- **An open gap refuses `FAITHFUL`** for the statement that it blocks.

The mandatory negative control is a full record, [controls/thirty-one](rlt-studio-003/controls/thirty-one/): the claim says 31, the proved statement says 30 = 2 × 3 × 5. The accepted SDK reports its obligations as satisfied, and the verdicts read `ESTABLISHED` and `UNREVIEWED`. After an independent review that marks the difference, the second reads `UNFAITHFUL`.

## Examples

| Record | Standing | Open |
|---|---|---|
| RLT-THIRTY, finite | NO_DECISION, developer run | independent review and replay |
| RLT-QEC-002, finite bounds | ACCEPTED, X sector only | exact d_X; Z sector; strength rule |
| RLT-RL-001A, classical heat equation | ACCEPTED for the archive's finite formulas | **the correspondence question below** |
| RLT-BH-001B, numerical experiment | ACCEPTED as reproduced evidence | archive inspection; H5 |
| RLT-EES-001, physical observation | **PROVISIONAL**; the measurements are Raphael Fischer's | raw data, uncertainty, acceptance |

**The heat question is open.** `RL.mode_convergence` bounds the distance to an explicit decaying wave. In `RLHeat.lean`, `wave1_solution` covers 1 + cos(mx), and no theorem covers the wave used in the bound. Until a proof or an accepted convention supplies that relationship, the theorem shows nothing about the classical heat equation by itself.

**RLT-EES-001 is an attributed example.** RLT recomputed arithmetic on the published readings. It has verified none of the physical measurements, and the record says `NOT_INDEPENDENTLY_VERIFIED`. The data table is named by digest and link, and is absent from this branch.

**The nonphysical control stands apart**, in [nonphysical-control/](rlt-studio-003/nonphysical-control/): the accepted SDK's synthetic spoke count. Its observation lane is empty, and offering it as a device observation is refused.

## Controls

| Group | Number | Result |
|---|---|---|
| Reviewed, developer-tested | 40 | 40 PASS |
| Reviewed, need Studio code | 20 | NOT_RUN |
| Reviewed, need RLT-RV acceptance | 7 | NOT_RUN |
| **Reviewed controls** | **67** | `controls.json` is byte-identical to the reviewed file |
| Reviewed defective readers | 14 | 14 rejected |
| Added by Dan's conditions, registered before the revised reader | 30, of which 8 mandatory | 30 PASS |
| Further defective readers | 12 | 12 rejected |

- These are developer results on a prototype. They are no independent evidence.
- The reviewed controls ran against draft 2 of the reader. All of them read draft 2 records, so their inputs carry the new fields. CO04 and CO06 now use independent readers, because a claim author no longer counts, and PR07 compares the new rule. The registered cases and expected results are unchanged.
- **AC20 took one step more than registered.** Closing the heat gap alone gives `DISPUTED`, since the author's recorded `FAITHFUL_IN_PART` still objects. The author supersedes that review, and then the verdict is `FAITHFUL`. The control checks both steps.
- Eleven imports by reference were compared with the files in their repositories: ten by content here, and the 161,546,492-byte heat export stays `NOT_FETCHED`. See [references.json](rlt-studio-003/controls/references.json).

## State of the formats

**PROVISIONAL. Nothing is frozen.** Dan's conditions changed the reviewed drafts, so the five formats are now `/2-draft`. STATUS.json records their exact bytes. A format is frozen when Dan approves its digest, and becomes a production standard only through an accepted Studio release.

## Decisions carried into the semantics, for confirmation

1. A **claim author** is always uncounted, also when somebody else wrote the formalization, because the claim is their own work (rule I2).
2. An **author's objection** beside a favourable independent review gives `DISPUTED` (rule C1).
3. With author reviews only, the verdict stays `UNREVIEWED`, and an author's concern is shown beside it.

## Boundaries

- Studio 002 candidate `78e52864`, `sdk/` tree `b891b732`, `src/` tree `94988075` and `studio/` tree `50597ee8` are unchanged on this branch. It adds files under `docs/` only.
- No production implementation, VPS execution, main merge, release or deployment.
- The RLT-RV-006 series stays frozen. SDK-004D, OXI O4, F1-C1, hosted Studio, Veil and CSLib stay on hold.
- Each later acceptance run needs its own disk budget. TB-03 covers one Studio 002 run through 2027-01-31.

## Limits

- One developer session wrote the rules, the reader and the controls. An outside reviewer may find what they share.
- A false independence record passes the reader. It checks that independence is stated with a basis, and cannot check that it is true. Nothing is signed.
- The reader leaves verification of the inner package to the SDK's own `inspect`.
- The page was checked in Chrome at 360, 720 and 1180 pixels, without a screen reader.
