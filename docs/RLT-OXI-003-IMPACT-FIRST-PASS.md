# RLT-OXI-003 impact assessment: first pass

2026-12-24, developer reading under the [registered rules](RLT-OXI-003-IMPACT-REGISTRATION.md), which were committed first at `8902d2f`. **Partial, and awaiting review.** No evidence, acceptance or verdict was changed.

Read: published branches of `rlt-rv`, pinned in [first-pass.json](evidence/rlt-oxi-003-impact/first-pass.json): 2,116 distinct files, 25 archives opened, none unreadable.

| Defect | Confirmed affected | Confirmed unaffected | Unassessed |
|---|---|---|---|
| **G7** | 1: the stand-in report of RLT-SDK-018, a fixture | none among stored reports | 4 workspace successes whose reports are unpublished, in 3 files |
| **G3** | none found | **the accepted O2 result, both matrices**; 4 matrices from synthetic runs or runs without kernels | 4 workspace comparisons, in the same 3 files |
| **I1** | 1: a developer [probe](evidence/rlt-oxi-003-corrections/observed.txt) on `simple_add`, read by hand | none listed | none listed |
| **I2** | 4: targets L01 and L06 of part A, in the sealed developer evidence of A and of B | 16 other evidence sets of the same runs | none in the files read |

**No confirmed case has shown a wrong mathematical result.** Affected means that the record cannot carry its success by itself.

## What stands out

- **O2 is unaffected by G3.** Its preflight holds the complete build record of each engine. All 45 observations carry the digest that the record names. O2 was read with its own harness; G1, G7, I1 and I2 arise in other tools.
- **The accepted SDK-002 research workspaces are unassessed.** Obligations OX-PASS and EN-COMPARE are published as summaries, without the reports and engine identities behind them. The full packages may be on the server or in the archive.
- **81 further files mention a success** in another form, such as control tables, logs of results and probes. They are listed by name and stay UNASSESSED until each is read.

## Unread

- Eight branches: the 006 series, RLT-SDK-013, both because of the blind challenges, and the branch of this page.
- Plain text files were searched for three success words. A success stated in other words would be missed.
- `rlt`, `oxilean`, every research repository, and all archives on the server, in Backblaze and on DAN51SSD.

## Outside the order, for your decision

**G1 has a history too.** The accepted SDK's comparison reader has the same gap as G7. Dan's list names G3, G7, I1 and I2, so G1 was left out. Recommended: add it, since the same records would be read once.

## Checks

[survey.py](evidence/rlt-oxi-003-impact/survey.py) reads Git objects and runs no kernel. `survey.py --self-test -` gives HA01 to HA06 as registered. HA07 is met for the files read, by the list of unread parts above. An earlier draft of the script placed O2 among the affected through a wrong field name; reading the record itself corrected it. A reviewer should therefore check classes against the bytes as well as rerun the script.
