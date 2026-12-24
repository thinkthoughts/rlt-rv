# RLT-RV-006C: amendment 005, four interface items

Registered 2026-12-24. **For review, not implemented.** Dan authorized this amendment alone, for items I1 to I4 of [RLT-SDK-013](https://github.com/thinkthoughts/rlt-rv/blob/rlt-sdk-013-registration/docs/RLT-SDK-013-REGISTRATION.md). The freeze holds for everything else. The candidates 006B, 006B2 and 006B3 and all earlier documents stay byte-identical; this file applies where it differs from them.

## I3: a checker identity that comes from outside

**Naming the expected identity is too weak by itself.** I altered a checker so that contradictions read as agreement, and let it state the registered identity. The 006B3 caller, given that identity, returned `CONSISTENT` for Velvet C16. This matches 006B3's documented trust boundary. A measurement by code outside the package told the two apart.

So two things are needed:

1. **Registered outside.** The requirements registry gains a `checker` field: label, version, source digest, and the digest of the measuring program. `--expect-requirements` fixes it. A v2 registry without the field is refused.
2. **Measured outside.** A small separate program lists every file of the installed package with its digest. It imports nothing from the package. RLT-RV reads the measurement and compares; the files are measured again after the checker ends.

| Identity | Condition |
|---|---|
| `MEASURED_MATCH` | the outside measurement equals the registered identity |
| `MEASURED_DIFFERS` | it differs |
| `SELF_REPORTED` | only the package vouches for itself, whatever it states |

**A package version, a label, a digest in a report and a renewed digest all count as self-reported.**

Three rules join KA1 to KA10:

| Rule | Place | When | Entry result |
|---|---|---|---|
| KX1 | after KX0 | `MEASURED_DIFFERS` | BLOCKED |
| KX2 | after KX1 | `SELF_REPORTED`, without a contradiction | BLOCKED |
| KX3 | before KA4 | `SELF_REPORTED`, with a contradiction | CONTRADICTION_OPEN |

An unmeasured checker therefore settles nothing, in required and optional entries alike.

**What remains:** an altered RLT-RV could also ignore the measurement. The acceptance procedure therefore runs the measuring program first and reads its output directly. A hostile process of the same user can still interfere, as documented for 006B3.

## I1: judging a stored outcome again

A public, pure function takes the report, the record's bytes, the registered digest, the invocation, the stored process facts and the registered identity. It applies every condition of the 006B3 contract that needs no process, including rebuilding the result from the record.

- It lives in the new lane module. `src/rlt_rv/execution/` stays byte-identical.
- It is for consumers that read results back, such as the SDK. **RLT-RV's own reconciliation still runs the caller every time (XC08).**
- Its result says `judged again from storage`, and counts as no reproduction.

## I2: one table of entry rules

The rules become an importable, pure table with a digest. A consumer may add rules only if they make a result stricter.

Links come from the neutral theorem report and its **assessment**. The status words differ between engines: for a missing theorem, OxiLean gives `BLOCKED` and the planned native engine `FAIL`.

| Assessment | Link |
|---|---|
| `VERIFIED_PASS`, with axioms and dependencies judged by content | INDEPENDENT |
| `PROOF_REJECTED`, `NOT_ESTABLISHED` | DISAGREES |
| anything else, or a report that omits its basis | UNLINKED |

Two engines that differ give `DISAGREES`. No majority decides.

## I4: a label for each build

A build with the lane gets its own distribution label. This replaces the sentence in the registration that keeps the label. A label helps people choose a build and **proves nothing** about its files.

## Coordination

| Work | Shared point | Who defines it |
|---|---|---|
| RV-DEV-016 | `rlt-rv/theorem-report/1`, its assessment words, name-blind statement identity | RV-DEV-016, if Dan approves its question 3; 006C only reads it |
| Finding A1 | standard axioms recognised by name **and** statement | its own correction; without it, OxiLean reports give no `INDEPENDENT` link here |
| Finding A2 | closures include the constants behind literals | its own correction; the same consequence |
| RV-DEV-016's new module | changes the package, hence its identity | the later of the two registers a new identity (IL05) |

Order: **A1 and A2, then the report format, then 006C.**

## Controls

[amendment.json](evidence/rlt-rv-006c/amendment-005/amendment.json) adds 34 controls and 13 mutants, for **189 controls and 55 mutants** in all.

| Group | Added | Covers |
|---|---|---|
| IC01–IC16 | 16 | identity (I3) |
| IJ01–IJ06 | 6 | stored outcomes (I1) |
| IT01–IT07 | 7 | the table and theorem links (I2) |
| IL01–IL05 | 5 | labels (I4) |

The [self-check](evidence/rlt-rv-006c/amendment-005/check_amendment.py) covers 270 combinations. With a measured identity, all 72 earlier combinations keep their answers, and so do the 32 table controls of amendment 001. Without one, no combination settles an entry or leaves it harmless.

**New mandatory gate CG3:** IC01 to IC16 and IL03, with independent evidence. If it fails, 006C stays unaccepted. CG1 and CG2 are unchanged.

## Boundary

- One more new file, `tools/measure_checker.py`. The source limit rises from 700 to 850 lines.
- Everything else in the registered boundary holds.

## Open point, outside I1 to I4

RLT-RV reconciles afresh each time and keeps no list of earlier contradictions. RLT-SDK-013 does. Extending that to RLT-RV needs its own authorization.

## Standing

006C stays unimplemented. It starts only after independent acceptance of 006B2 and 006B3, the A1 and A2 corrections, a repin with a new check of its controls, and Dan's go-ahead. **RV-DEV-013 stays open.**
