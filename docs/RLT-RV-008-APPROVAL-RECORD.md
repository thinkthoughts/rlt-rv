# RLT-RV-008: approval record

2026-12-24. **Registration approved. Implementation is not authorized.** This record changes none of the approved files.

| Question | State | Basis |
|---|---|---|
| Semantics and exact formats | **APPROVED** by Dan Hawkley | the ten files below, at `ee249cdba80bc5c4cdcef62027737b0bf2bdb3c3` |
| Do the files have the listed bytes? | **10 of 10** digests and byte counts match | independent check by ChatGPT, as reported by Dan; its output is not held here |
| Semantic review by an independent reader | **NONE RECORDED** | the digest check covers bytes, and leaves the meaning of the texts open |
| Software acceptance | **NONE** | no software exists; all controls are NOT_RUN |
| Milestone RV-DEV-014-M1, a genuine physical measurement | **OPEN, NONE HELD** | |

These are separate questions. An answer to one gives none to another.

## Approved files

Folder [amendment-001](evidence/rlt-rv-008/amendment-001/). The files keep the word *draft* in their names, since a new name would change the approved bytes. The `STATUS.json` there still reads PROVISIONAL, as it did when Dan approved it. **This record holds the current state.** Any change to one of the ten files needs a new approval.

| File | Bytes | SHA-256 |
|---|---|---|
| `AMENDMENT-001.md` | 10291 | `5aff612efd84f6ce6dc84f10230f014fda8db2d767d12fba0ab6f0978750543b` |
| `effective.json` | 70613 | `d598fb6f0c313b1c461618bd0520e3721dfac412621549a546738ef32eabb20c` |
| `schemas/evidence-boundary-1-draft.schema.json` | 1995 | `bd88dfbab003d4d75b31f350d6993418bb85d42ab866ca4da68a663eaa77ccd1` |
| `schemas/fitted-parameter-1-draft.schema.json` | 4911 | `60f44131ca054e4ce16b44b46d3cda7ffb6bc8d5fa75e1f9b8d79abc803cc1b1` |
| `schemas/nonphysical-1-draft.schema.json` | 1531 | `e22baae69719c20bdb7e6c7e9412fc90cd231e926fba7b476c3f5a8aedbd78c1` |
| `schemas/observation-2-draft.schema.json` | 20918 | `b109498edde036f4c1aea749210e3b82541a6dd63bbfcadfe1814dc2c0f40708` |
| `schemas/observation-need-2-draft.schema.json` | 1620 | `083c54b6056278050927047adc58690b564dd4c5721167a11f948f67ab59607f` |
| `schemas/observation-note-2-draft.schema.json` | 12224 | `a53f01034606911744ba476c03534fb19a720418c36154a84b74a12a3025101e` |
| `schemas/observation-report-2-draft.schema.json` | 8668 | `a48d8301f2829c8d706fce6c2fb5223cdf2bdc6c59a7cc8a2ca87d995d5e3254` |
| `schemas/observation-set-1-draft.schema.json` | 1310 | `b01b20e35f2c956ceaef0452c128976c7d92268bee0b0e97d10b4df5b3d69033` |

## Readings confirmed

1. An inspection by a developer, or by the author of the record, never counts as independent.
2. The measurer's own rerun is not enough for documented.
3. A differing recomputation clears only through an independent resolution, however many matching runs follow.
4. The milestone asks for documented or higher.
5. Two measurements calibrated against one reference can corroborate each other, with the reference listed as untested.

**Clarification of reading 5, by Dan.** Such agreement holds relative to the shared reference. It is no independent validation of the reference, and it establishes no absolute accuracy.

It is registered as a rule with five mandatory controls, SR01 to SR05, and two deliberately wrong versions, in [clarification.json](evidence/rlt-rv-008/approval-001/clarification.json). They stand beside the approved files and outside the ten digests. An implementation has to meet them too: **254 controls and 74 mutants in all.** The approved schemas already have the fields for it.

## Gate

**The work stops here.** Stage A, the standalone checker, needs a separate authorization by Dan after the P0 acceptance work. Stage B keeps its own dependencies.

## Check

```sh
python3 -I docs/evidence/rlt-rv-008/approval-001/check_approval.py
```

It compares the ten files with their approved bytes, at the commit and in the checkout.
