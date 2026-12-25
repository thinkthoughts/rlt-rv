# RLT-OXI-003 amendment 001: disqualified reports and build identity

2026-12-24, by Dan's decisions 3 and 4. It amends the registrations of G3 and G7, which stay byte-identical. **Section 1 is in force now as a rule for people and records. The software enforces it once G3, G7, I1 and I2 are implemented and accepted.**

## 1. Disqualified reports

These satisfy no obligation by themselves, from today, whenever they were made:

| Cause | Disqualified |
|---|---|
| **G7** | a success resting on a `lean-backend-report/1` whose binding to the registered export is not established from its own record |
| **G3** | a success resting on an unidentified build |
| **I1** | exit 0 of `lean compare --verdict-exit` in part B |
| **I2** | `ACCEPTED` of part A in scope `kernel` |

For I1 and I2 the reason is the missing dependency assessment, which can be `COMPLETE` for nobody before RV-DEV-018 is accepted.

**The accepted SDK still prints `SATISFIED` and exit 0 for the first two.** A reader has to apply this rule by hand until the corrections are accepted.

**Fresh replay**

1. A replay on the registered export is a new record, with its own date, executables and digests. It is judged by itself and by every rule that holds on its day.
2. If it succeeds, the obligation rests on **the replay**. The defective report stays `DISQUALIFIED` and keeps its bytes.
3. Agreement of the two says nothing in favour of the old report.
4. A replay read through a version 1 report has the same defect. Its operator records the export's digest, measured before and after the run, beside it.
5. A replay establishes no more than its scope. Dependencies stay `NOT_ASSESSED` until RV-DEV-018 is accepted, so **no replay gives a full verification today**.

This replaces the wording "counts only together with an independent replay" in the freeze record and in G7: only the replay counts.

## 2. Three facts about a build

| Fact | Question | Values | Source |
|---|---|---|---|
| **Build identity** | which bytes ran? | digest `MEASURED` or `NOT_MEASURED`; with a matching record `PROVISIONALLY_IDENTIFIED`, otherwise `UNIDENTIFIED` | the checking side hashes the executable itself, before and after the run |
| **Provenance** | what does the builder say it was made from? | `BUILDER_REPORTED` or `ABSENT` | the build record |
| **Reproduction** | did someone else get the same from the same sources? | `REPRODUCED` with who, when and both digests; `DIFFERS`; `NOT_ATTEMPTED` | a separate record by a second party |

- **Measured means measured.** A digest copied from the build record, stated by the program or passed on by the builder counts as `NOT_MEASURED`.
- A matching record gives provisional identification. It never says that the sources were really used.
- `REPRODUCED` is never inferred from a matching record or from the builder building twice. Two parties are needed. Different bytes from the same sources are `DIFFERS`, with the known cause noted, and take nothing away from the measured identity.
- Every success shows all three. `PROVISIONALLY_IDENTIFIED` is enough at this stage; the word `IDENTIFIED` in the G3 registration reads as this.
- A record that contradicts the pins or the measured digest is refused, as before.

**From reading the accepted code:** the SDK already hashes the executable and compares it with the record when it looks for a backend. A second measurement after the run, and provenance and reproduction shown as facts of their own, are what G3 adds.

## Controls

[g3-amendment-001.json](evidence/rlt-oxi-003-corrections/amendment-001/g3-amendment-001.json) adds 6 controls and 2 mutants, and [g7-amendment-001.json](evidence/rlt-oxi-003-corrections/amendment-001/g7-amendment-001.json) adds 5 and 1. All are NOT_RUN.
