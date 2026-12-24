# RLT-RV-008: physical observation evidence (registration 001)

2026-12-24. **REGISTERED FOR REVIEW, NOT IMPLEMENTED.** Addresses RV-DEV-014. It follows the [assessment](RLT-RV-008-ASSESSMENT.md). The ID is proposed: 007 went to RV-DEV-015 while this was being written. The 006 series stays frozen and untouched.

Base: accepted code `5b8a95e3541be478cee18e3a52305681daa41641`. All schemas are drafts.

## What it does

It reads the record of one measurement and says **how well that measurement is documented**. It never says that the measurement is true. A measurement can hold back a verdict that asks for one, and can never create a proof or a `VERIFIED`.

## Four kinds of evidence

| Kind | What it is | Lane |
|---|---|---|
| Mathematical proof | an argument for all cases | proof |
| Computational execution | a program ran on given inputs | execution |
| Simulation | an execution whose output stands for a real system | execution, marked as simulation |
| **Physical observation** | an instrument or a person recorded a real thing, at a time, under conditions | observation |

No lane fills, raises or lowers another. An empty observation lane is always printed, as `NONE_RECORDED`.

## Grades

| Grade | Meaning |
|---|---|
| `MEASUREMENT_REPORTED` | somebody reports a measurement, and something needed to judge it is missing or unchecked |
| `MEASUREMENT_DOCUMENTED` | the record is complete, somebody other than the measurer inspected the raw data, and the value was recomputed from them. **It still rests on its measurer alone** |
| `MEASUREMENT_CORROBORATED` | also, a counted independent observation agrees |
| `MEASUREMENT_CONFLICTING` | also, a counted independent observation disagrees |
| `FIXTURE_ONLY` | invented data that test the software |

The words start with `MEASUREMENT_` because Studio already uses `REPORTED` for possession of a file. One word with two meanings caused condition A07 in 006B3.

The first matching rule decides:

| Rule | When | Result |
|---|---|---|
| O1 | any input is modelled, simulated, synthetic or a program's output | refused, `NOT_AN_OBSERVATION` |
| O2 | the file speaks of a simulator or synthetic data, and no outside inspection explains it | refused, `ORIGIN_CONTRADICTED` |
| O3 | the bytes differ from the registered digest | refused, `RAW_DATA_MISMATCH` |
| O4 | the record is a fixture | `FIXTURE_ONLY` |
| O5 | the origin of an input is unknown | reported |
| O6 | a required item is missing | reported |
| O7 | nobody but the measurer inspected the raw data | reported |
| O8 | no recomputation from raw data, or one that differs | reported |
| O9 | a counted second observation disagrees | conflicting |
| O10 | a counted second observation agrees | corroborated |
| O11 | otherwise | documented |

## What a record holds

**Ten required items:** measurer, subject, date, instrument, specimen (this one device), calibration, conditions, raw data, analysis, uncertainty. An unknown item is `null` and is named in the report. Words such as "unknown" are refused. Quantity, unit and origin are needed for a record to be read at all.

- **Origin is given for each column**, never for a whole file, and follows the data through every step. One simulated input makes the result nonphysical. A parameter fitted to measurements belongs to the execution lane; the readings behind it stay observations.
- **Raw** means as first recorded. A table made later is a `table`, and leaves the raw data missing.
- **Calibration:** a datasheet accuracy is listed and leaves the item missing. A count by eye may state why calibration does not apply.
- **Units** come from a registered table with exact factors. Values are decimals in text, compared exactly.
- **Uncertainty** covers the whole result. A display step is one contribution and never fills the item.

The record stays unchanged. Later work is added as separate notes that name its digest: `inspection`, `recomputation`, `comparison`, `decision`.

## Recomputation is not observation

| | Recomputation | Second observation |
|---|---|---|
| Repeats | the arithmetic | the measurement |
| Starts from | the same raw data | new raw data |
| Can show | the value follows from the data | another measurement agrees |
| Effect | needed for `DOCUMENTED` | decides `CORROBORATED` or `CONFLICTING` |

A hundred matching recomputations leave the grade at documented. **A second observation counts only if** it has another measurer, another device and other raw data; its independence is recorded with a basis; it is itself documented; both concern the same quantity; and the agreement criterion was registered before it began. The two agree when their difference is smaller than the registered multiple of its standard uncertainty. Independence is recorded and never inferred, as in Studio's rule I1.

## Reported by an author, or accepted

Acceptance is a decision beside the grade, and never changes it. `ACCEPTED` needs a documented or corroborated measurement, an independent recomputation from raw data, a stated scope, and a person who is neither the measurer nor the claim's author. If the grade falls later, the decision reads `LAPSED`.

## Keeping synthetic data out

Three barriers, each with mandatory controls: the declared origin; a list of [known nonphysical files](evidence/rlt-rv-008/cases/nonphysical.json) by digest; and a scan of text files for words such as "simulated".

**The limit is stated in every report: a complete, consistent lie passes them.** An unmarked, altered simulator file stays at `MEASUREMENT_REPORTED` until another person inspects it and vouches for its origin. A program cannot do better than that.

## The cases

| Case | Registered result |
|---|---|
| RLT-EES-001, socket run | `MEASUREMENT_REPORTED`, attributed to Raphael Fischer. Missing: specimen, calibration, raw data, analysis, uncertainty |
| RLT-EES-001, photo run | `MEASUREMENT_REPORTED`, attributed to him. Missing: instrument, specimen, calibration, uncertainty. Its photographs match by digest and are uninspected |
| RLT-QEC-002 | `NONE_RECORDED` |
| RLT-MARQOV-001 | refused as an observation; its results stay in the execution lane |
| SDK spoke count | refused as an observation; the accepted SDK example stays as it is |

**No real record reaches `DOCUMENTED`, because RLT holds none that could.** Only a marked fixture exercises the higher grades, and its report says `FIXTURE_ONLY`.

## Two stages

**Stage A, a standalone checker.** New files only: `src/rlt_rv/observation/`, schemas in `spec/` and `src/rlt_rv/data/`, tests, documents. Every file of `5b8a95e` stays byte-identical. Standard library, at most 700 lines; it starts no program and uses no network. Exit status 0 means that a complete report exists, for a grade or a refusal, as in 006B3's amendment 001 and in 007B. The status names no grade. It shares no code with the 006 or 007 series.

**Stage B, RLT-RV and the SDK.** A requirement or an SDK registration may ask for a grade:

| Rule | When | Overall |
|---|---|---|
| W1 | the accepted verdict is FAIL | FAIL |
| W2 | any observation asked for is refused or conflicting | INCOMPLETE |
| W3 | a mandatory need is unmet | INCOMPLETE |
| W4 | the accepted verdict is VERIFIED | VERIFIED |
| W5 | otherwise | INCOMPLETE |

A measurement that contradicts a theorem gives no FAIL: the theorem speaks about a model, so the report names the assumption that links the two. SDK registrations `/1` and `/2` keep `RECORDED_NOT_ESTABLISHED`, byte for byte. Three lessons from [RLT-SDK-013](https://github.com/thinkthoughts/rlt-rv/blob/491bfe2e93b273e8ab8ea9289e31d0685392b0cf/docs/RLT-SDK-013-ASSESSMENT.md) apply here too: the checker's identity comes from the registration, a stored report is judged again whenever it is read, and an optional entry can hold back success. **Stage B gets its own amended registration** once the formats it extends are accepted.

## Controls

[controls.json](evidence/rlt-rv-008/controls.json) is authoritative.

| Group | Count | Covers |
|---|---|---|
| G | 20 | grading rules |
| **N** | 20 | **synthetic, simulated and program output kept out** |
| M | 24 | required items, calibration, units, uncertainty, dates |
| T | 12 | transformations and recomputation |
| I | 15 | independence and comparison |
| D | 8 | acceptance decisions |
| S | 13 | separation of lanes, words, failed runs |
| C | 8 | the cases above |
| K | 17 | stage B |
| **Total** | **137** | 120 in stage A; 69 mandatory |
| Y | 43 | deliberately wrong versions: 13 of the rules, 30 of the code |

The [self-check](evidence/rlt-rv-008/check_registration.py) decides all 768 input combinations and finds that no nonphysical input and no fixture receives a grade. It confirms the 13 rule mutants, validates the schemas against the records, and compares the grades with the words of the other registers. **All 137 controls are NOT_RUN: there is no code.** The 30 code mutants wait for it too.

## Dependencies

`Dan's review` → `exact digests` → `go-ahead` → `stage A` → `independent acceptance` → `006C, 007C and SDK-013 accepted` → `stage B` → `Studio 005`

[dependencies.json](evidence/rlt-rv-008/dependencies.json) holds the full list.

- **RV-DEV-015** was registered in parallel as [RLT-RV-007B](https://github.com/thinkthoughts/rlt-rv/blob/ae3a71b0374bf987f66d84e61c463893a068e43d/docs/RLT-RV-007B-REGISTRATION.md). The two fit: 007B has no measurement among its bases and refuses one, and an uncertainty interval or an observed extreme is never a bound here. **One gap lies between them.** 007B lets a computation support an approximate value. I entered the published socket reading that way, and its reference model answers `SUFFICIENT`, reason `NUMERICAL`, without a strength (P-146). Its record has no field that says a quantity is physical. 007B is unchanged; this is a question for its review.
- **Formats:** 006C brings `requirements/v2`, 007C plans `v3`, and SDK-013 brings SDK registration `/3`. Stage B extends the last of these. Registering 007C and stage B with one shared `v3` would save a format.
- **Studio 005** displays the accepted report and computes no grade. Until stage B is accepted, Studio keeps its present words. Draft 3 is unchanged. Four questions for its independent review are listed in the dependency file; one is that the EES example marks "up to 40 percent" as an upper bound, while it is the largest difference in a finite set of runs.
- **QSN-001:** its word `OBSERVED` corresponds to documented or corroborated. Nothing changes there.
- **RV-DEV-014 closes** only when stage A and stage B are accepted. I propose that a real measurement going through the accepted path (roadmap step Q6) stays a separate, visible open item.

## Acceptance of stage A

1. All 120 stage A controls are answered. A deviation is recorded, and its expectation stays as registered.
2. All stage A mutants are caught by the controls named for them. Y38 to Y42 belong to stage B.
3. The accepted RLT-RV and SDK suites give their earlier counts, and every accepted file is byte-identical.
4. **Stop** at a pinned developer candidate. Reproduction, a reviewer's challenge with sealed cases, and Dan's decision follow as separate steps.

One nonphysical file that receives a grade above `MEASUREMENT_REPORTED` without a false inspection is a critical finding and holds acceptance.

## Decisions for Dan

1. Approve the semantics and the ID, or change them. Exact digests are in [STATUS.json](evidence/rlt-rv-008/STATUS.json) and need a separate approval.
2. **Is a datasheet accuracy enough for calibration?** Registered: no. This is strict; most published measurements with ordinary devices would stay at reported.
3. **Must another person inspect the raw data before `DOCUMENTED`?** Registered: yes.
4. **Does a parameter fitted to measurements belong to the execution lane?** Registered: yes, as the quantum roadmap says. Quantum error rates are often such parameters.
5. **Should 007B refuse a physical quantity, or state the limit?** Recommended: refuse it, so that every measured value passes through 008.
6. When may stage A start, beside the waiting P0 acceptance work?

## Reproduce

```sh
python3 -m venv /tmp/v && /tmp/v/bin/pip install jsonschema
/tmp/v/bin/python docs/evidence/rlt-rv-008/check_registration.py
```

The probes need the accepted packages, the Marqov file, Studio draft 3 and the 007B model; the header of [probes.py](evidence/rlt-rv-008/probes/probes.py) gives the command.
