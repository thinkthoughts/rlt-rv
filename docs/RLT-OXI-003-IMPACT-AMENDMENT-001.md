# RLT-OXI-003 impact assessment: amendment 001

2026-12-24, by Dan's decisions of this date. **Committed before any further record is examined.** The [registration](RLT-OXI-003-IMPACT-REGISTRATION.md), the [first pass](RLT-OXI-003-IMPACT-FIRST-PASS.md) and its data stay byte-identical. Where the rules differ, this page decides for every later classification.

## 1. Scope

**G1 joins** G3, G7, I1 and I2: the SDK reads a comparison without checking which export it concerns.

## 2. Four classes, one per record and defect

| Class | Meaning |
|---|---|
| **NOT APPLICABLE** | the defect cannot arise in this record: another tool or format made it, or no success rests on it. **Nothing was checked, so it is no good news about the defect** |
| **CONFIRMED UNAFFECTED** | the defect could arise, and the stored bytes positively establish the missing condition |
| **CONFIRMED AFFECTED** | the defect could arise, the complete record was read, and the condition is absent or contradicted |
| **UNASSESSED** | everything else, including every incomplete record. The default |

- **A success is any satisfied obligation**, a registered negative control included. A rejection that satisfies a control needs its binding as much as an acceptance does.
- "Complete" means that the record's own manifest is present, verifies, and lists every file that is needed.
- Affected says that the record cannot carry its success by itself. A separate column says whether anything points to a wrong result.

## 3. G7: what establishes a binding

All five links, for the same run:

| Link | Established by |
|---|---|
| L1 request | the original request, whole, with a canonical digest equal to `request_sha256` |
| L2 export | the digest of the bytes that were really read, measured at the run |
| L3 execution | the raw output with exit status, the executable's digest and the arguments |
| L4 report | the report follows from that raw output, and its own digest holds |
| L5 obligation | registration and obligation digests; targets, statement and axioms equal to the request's |

**Contemporaneous** means written by the run itself and sealed with it: listed in the run's record, which the workspace history and the freeze manifest cover. A request rebuilt later, a later replay and a note added afterwards establish no link.

**Matching stored digests alone are insufficient.** If a complete record lacks one link, the class is CONFIRMED AFFECTED, and the links that do hold are named. If the record is incomplete, the class is UNASSESSED.

## 4. G1: what establishes a binding

The comparison names the registered export; the run record holds the digest of the bytes staged for it; the raw output of each engine is stored; and the outcomes follow from that raw output. OxiLean's output names its input. Nanoda's output leaves it out, so its link rests on the run record alone, and is reported so.

## 5. Each defect by itself

A class for one defect says nothing about another. **Unaffected by G7 or G1 establishes neither dependency completeness, nor the identity of a checker, nor full verification.** Every table repeats the dependency state, which is `NOT_ASSESSED` for all records made before RV-DEV-018.

## 6. History

First-pass classes are kept. A revised class is a new entry with the old class, the new one, the rule and the reason, in `classification-history.json`.

## 7. Next records, and what stays closed

Authorized: the complete evidence packages of SDK-002, starting with its four workspace successes and four comparisons. Material reserved for blind reviewers stays closed: the 006 series and RLT-SDK-013, wherever a copy lies.

## 8. Controls, replacing HA01 to HA07 for later passes

| Id | Case | Class |
|---|---|---|
| HB01 | complete record, all five links | G7 unaffected |
| HB02 | all digests match, original request missing | G7 affected |
| HB03 | request present, raw output missing, record complete | G7 affected |
| HB04 | request present, written after the run | G7 affected |
| HB05 | a summary whose package is unavailable | unassessed |
| HB06 | a rejection that satisfies a negative control, no request | G7 affected |
| HB07 | a rejection that satisfies nothing | G7 not applicable |
| HB08 | comparison of the registered export, staged digest and raw output present | G1 unaffected |
| HB09 | comparison of another export, success stated | G1 affected |
| HB10 | comparison without raw output, record complete | G1 affected |
| HB11 | a build with matching record and measured digest | G3 unaffected |
| HB12 | a build without a record, success stated | G3 affected |
| HB13 | a record made before parts A and B existed | I1 and I2 not applicable |
| HB14 | unaffected by G7, dependencies unassessed | dependency state shown as `NOT_ASSESSED` beside it |
