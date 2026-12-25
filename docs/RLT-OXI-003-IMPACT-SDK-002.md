# RLT-OXI-003 impact assessment: SDK-002

2026-12-24, developer reading under [amendment 001](RLT-OXI-003-IMPACT-AMENDMENT-001.md), committed first at `aa22a1b`. **Awaiting review.** Read-only; no kernel was run, and no evidence or acceptance was changed.

## Result

> **Every satisfied `lean verify` obligation of SDK-002 is CONFIRMED AFFECTED by G7: 20 of 20. All four comparisons are CONFIRMED UNAFFECTED by G1. No sign of a wrong result was found.**

| Defect | Affected | Unaffected | Not applicable | Unassessed |
|---|---|---|---|---|
| **G1** | 0 | **4** | 76 | 0 |
| **G3** | 0 | 0 | 76 | **4** |
| **G7** | **20** | 0 | 60 | 0 |
| I1, I2 | 0 | 0 | 80 | 0 |

Unit: one obligation in one workspace, 80 in all. **Dependencies are `NOT_ASSESSED` for every one of them**, so none is a full verification.

## Packages

GitHub Actions still held both complete packages.

| | `9ce83d3`, first candidate | `2fb24b8`, accepted candidate |
|---|---|---|
| Run | 49612699118 | 49649750215 |
| Listed files that verify | 832 of 843 | 848 of 859 |
| Absent | 11 empty lock files | 11 empty lock files |
| Tie to the repository | the Lean packages have the freeze manifests that the published cross-machine replay names | the whole manifest equals the committed one |
| Its four Lean workspaces | manifests and histories verify | the same |

The artifacts expire on 2027-03-15.

## G7: four links hold, the first is missing

| Link | 20 satisfied verify obligations |
|---|---|
| **L1 request** | **missing in all.** The package holds its digest and no request |
| L2 export | holds: registered, staged and natively reported digests agree, for export and challenge |
| L3 execution | holds: raw output, exit status, arguments and executable digest are stored |
| L4 report | holds: read again through the accepted adapter, the raw output gives the same report |
| L5 obligation | holds: targets and axioms equal the registration |

They are one valid proof and four negative controls, for developer and reviewer in both packages. The controls count too, since a rejection of the wrong export would satisfy them just as wrongly.

**Corroboration, which changes no class:** a request rebuilt from the recorded facts gives exactly the recorded `request_sha256` in all 20 cases, and it names the registered export. This speaks strongly against a mix-up. It was rebuilt today, so under the rule it establishes no link.

**The cause is structural.** The accepted SDK stores reports and raw output and leaves the request out, in both candidates and at `5b8a95e`. Every `lean verify` success in a workspace made by these versions will therefore be affected.

## G1: unaffected

In all four comparisons the document names the registered export, the run recorded the staged bytes, and the stored raw output gives all outcomes and closures again. OxiLean's output names its input. **Nanoda's leaves it out, so its link rests on the run record alone.**

## G3: unassessed

Nanoda states a pinned build and a measured digest. OxiLean's entry gives only a version. Neither build record is in the package, and the rule asks for it. For `2fb24b8`, a separate file of the package records a measured digest for both.

## The eight entries of the first pass

| Published summary | OX-PASS | EN-COMPARE |
|---|---|---|
| Cross-machine replay, developer side | G7 **affected** | G1 **unaffected**, G3 unassessed |
| Cross-machine replay, reviewer side | unassessed | unassessed |
| Replay of the package without backends, reviewer side | unassessed | unassessed |
| Reproduction of the failure, developer side | unassessed | unassessed |

The last three workspaces were made on a cloud machine, and only summaries were published. Their stable digests equal the assessed ones. Equal digests are insufficient, so they stay UNASSESSED.

## Consequence

- Under the rule in force, **these 20 reports satisfy no obligation by themselves.** SDK-002's acceptance keeps its text. A note beside it is proposed, for Dan to decide.
- What SDK-002 was accepted for, the working of the workspaces, rests on more than these reports. All of these obligations are optional ones. Whether the acceptance stands is Dan's ruling.
- The acceptance itself was a run on the server. Its evidence is outside this reading and UNASSESSED, and the cause above lets the same finding be expected there.

## Limits

- One developer session wrote rules, script and reading. A reviewer starts from the packages.
- The adapters used for L4 are those of `5b8a95e`, later than the runs. They reproduce every stored report.
- The nested SDK-003 logs in the packages mention successes in plain text. They were left unread, and are UNASSESSED.
- **Two points of the amendment need a ruling.** "Complete" is defined by the files a manifest lists, while HB02 treats a missing request as affected; I followed HB02. For G3 there is no such control, so a missing build record gave UNASSESSED.
- **Exposure:** this pass opened SDK-002 evidence only. The first pass had searched by script a branch of RLT-RV-009 that holds copied registration files of 006C, for three success words; their content was neither shown nor used. The current text of RLT-SDK-013 amendment 003 was read earlier for coordination. This session should count as exposed, and be no blind reviewer of the 006 series.

## Files

[assessment.json](evidence/rlt-oxi-003-impact/sdk-002/assessment.json), [assess.py](evidence/rlt-oxi-003-impact/sdk-002/assess.py), and the [classification history](evidence/rlt-oxi-003-impact/classification-history.json). First-pass files are byte-identical. In the history, 16 entries for I2 and 4 for G3 move from "unaffected" to "not applicable", because nothing had been checked in them.
