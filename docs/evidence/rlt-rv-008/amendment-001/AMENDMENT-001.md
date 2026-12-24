# RLT-RV-008: amendment 001, refinements of the semantics

Registered 2026-12-24, **before implementation**. Dan conditionally approved the semantics and the ID RLT-RV-008 on that day, subject to nine refinements. The [registration](../../../RLT-RV-008-REGISTRATION.md) at `7c2c5b6b02fbf19189b05785ecca8a110c9ee9ad`, its schemas, controls and results keep their exact bytes. **Where they differ, this text applies.**

State: **NOT IMPLEMENTED, all formats PROVISIONAL.** Stage A stays gated.

## 1. Four statements about an instrument stay separate

| Statement | About | Fills |
|---|---|---|
| `instrument.resolution` | the smallest step that the device shows or records | nothing else |
| `manufacturer_accuracy` (new) | what the maker states about the model | nothing else |
| `calibration` | this device, against a named reference, on a date | the item calibration |
| `uncertainty` | this result, as a whole | the item uncertainty |

A datasheet is no longer a calibration state. The report shows for each one whether it is stated. A contribution to the uncertainty names its source and whether its effect is random or systematic. The checker computes no uncertainty from the other three.

## 2. Documented means independently inspected and reproducible

`MEASUREMENT_DOCUMENTED` needs both:

- **Inspection:** every raw file was inspected by a person recorded as independent. The measurer, the claim's author, the author of the record and a developer do not count.
- **Reproducible analysis:** every step names its procedure by digest and its environment, and an independent recomputation from the raw data gives the registered value. The measurer's own rerun reads `SELF_ONLY` and leaves the grade at reported.

Rules O7 and O8 change accordingly. All other grading rules stay.

## 3. Fitted parameters are computational evidence with links

A fitted parameter has its own format, `fitted-parameter`, in the execution lane. It names the model, its assumptions, the procedure, and **each observation it rests on, by digest**. It is `LINKED`, `NOT_LINKED` or `LINK_REFUSED`, shows the grade of each observation, and receives none itself. Simulated inputs are listed as such.

A calibration function that was fixed before the run is a step of the observation. Constants fitted to the same data make it a model fit. A mean stays an observation.

## 4. An instrument's digital log can be raw data

Each file states how its numbers arose: a **mode** and a **path** from the first component to the last.

| Mode or path | Result |
|---|---|
| live, with a sensor or an observer at the start | may be raw data |
| live, without either; or with a simulator anywhere | refused, `NOT_AN_OBSERVATION` |
| simulation or self-test, whatever device is named | refused, `NOT_AN_OBSERVATION` |
| replay | refused, `REPLAYED_DATA`; the original file is asked for |
| unknown | origin unknown: reported |

A program's report of its own result stays an execution. A clock reading in the same file can be an observation of that computer's running time, and of nothing else.

## 5. The boundary with RLT-RV-007B

**What counts is where a number comes from and what the claim is about. Units play no part.** This replaces the earlier recommendation that 007B refuse physical quantities, which would have shut out legitimate calculations.

A small statement, `evidence-boundary`, accompanies a 007B record. The first matching rule decides:

| Rule | When | Result |
|---|---|---|
| B1 | nobody states where the number comes from | `ORIGIN_UNSTATED` |
| B2 | a claim about every case of a real system, from measurements | `FINITE_TRIALS_ONLY` |
| B3 | any other claim about what a real system does | `OUTSIDE_MATHEMATICS` |
| B4 | a measured number whose observation is not named | `MEASUREMENT_UNLINKED` |
| B5 | mathematics on a measured number | `CONDITIONAL_ON_MEASUREMENT` |
| B6 | mathematics on a simulated number | `CONDITIONAL_ON_SIMULATION` |
| B7 | otherwise | `MATHEMATICAL` |

Only the last three can meet a mathematical need. For B5 and B6 the strength belongs to the implication: *if the reading is 33516 J, then it is 9.31 Wh.* The reading keeps its own grade.

Five examples, run on 007B's reference model at `ae3a71b0374b`:

| Example | 007B alone | With the boundary |
|---|---|---|
| a 100 W load for one hour uses 360 000 J | `SUFFICIENT` | `MATHEMATICAL` |
| 33516 J is 9.31 Wh, observation named | `SUFFICIENT` | `CONDITIONAL_ON_MEASUREMENT` |
| the same, observation not named | `SUFFICIENT` | `MEASUREMENT_UNLINKED` |
| the computer used about 33516 J | `SUFFICIENT` | `OUTSIDE_MATHEMATICS` |
| no run ever deviates by more than 40 percent, read off finite runs | `SUFFICIENT` | `FINITE_TRIALS_ONLY` |

007B behaves as registered: it states that a person says what each piece of evidence shows. Its branch and its result words are untouched. **Proposal for its review:** a consumer of a 007B result asks for the boundary statement, and treats a missing one as `ORIGIN_UNSTATED`.

## 6. Comparisons use the uncertainty of the difference

With standard uncertainties `u₁`, `u₂`, and for each shared cause its parts `a`, `b` and correlation `r`:

`variance of the difference = u₁² + u₂² − 2 Σ r·a·b`

| Result | When |
|---|---|
| `AGREES` | difference² is below multiple² × the lowest possible variance |
| `DISAGREES` | difference² is at or above multiple² × the highest possible variance |
| `UNDECIDED` | neither, for example because a correlation is not known |
| `NOT_COUNTED` | shared causes were not examined, a distribution is missing, or the pair is not independent |

An unknown correlation is taken through its whole range from −1 to 1. The arithmetic is exact. When the highest possible variance is zero, equal values are undecided and unequal ones disagree.

**A shared systematic error cancels in the difference, so agreement cannot reveal it.** The report therefore lists every shared cause as untested, also beside `MEASUREMENT_CORROBORATED`. `UNDECIDED` leaves the grade at documented.

## 7. Finite trials give no universal bound

Every value carries `covers: recorded-trials`. An observed maximum or minimum describes those trials, however many there are. Offered as a universal bound it gives `FINITE_TRIALS_ONLY`. A documented value beyond a claimed universal bound is listed as a conflict with that claim; a theorem's own verdict stays.

Exhaustive checks of finite mathematical sets are untouched. They belong to 007B.

## 8. Conflicts and failed recomputations stay visible

- **A set** lists every record, note and fit by digest, and names its predecessor. A later set only adds. If something is missing from it: `HISTORY_LOST`.
- **A differing recomputation stands**, whatever matches later. An independent `resolution` that names the cause, with evidence, lets the grade proceed. The differing run stays in the report.
- A run that ended without a value is listed, and counts neither way.
- **A disagreement appears on the first lines at every grade,** and is never outvoted.
- A corrected record names the one it corrects. Both stay.

One set alone cannot show what was left out. That takes its predecessor, or a digest kept elsewhere, and the report says so.

## 9. A genuine measurement is its own milestone

**RV-DEV-014-M1: OPEN, NONE HELD.** It is reached when a genuine physical measurement, with raw data that RLT may inspect, gets `MEASUREMENT_DOCUMENTED` or higher through the accepted stage A and stage B. Fixtures, simulations and unaccepted code never complete it. A genuine measurement that ends at reported is recorded as an attempt.

The milestone blocks nothing. Accepting the software and reaching the milestone are reported apart.

## Coordination

| Work | Effect |
|---|---|
| RV-DEV-015, 007B | section 5; its registration is unchanged, the proposal goes to its review |
| Studio 005 | displays grades, the four instrument statements, conflicts and differing runs first, fits in the execution lane with links. Draft 3 is unchanged and stays with its independent review. Its EES example marks "up to 40 percent" as an upper bound; under section 7 it is the largest observed deviation |
| quantum.sister.now | fitted error rates stand in the execution lane and link to shot records; a noise model of a device is a simulation; step Q6 is milestone M1. QSN-001 is unchanged, and its observation lane stays empty |
| SDK-013, 006C, 007C | stage B order as registered |

## Controls

[effective.json](effective.json) is what an implementation must meet. [controls-001.json](controls-001.json) records every change, with the replaced text.

| | Registered | Now |
|---|---|---|
| Controls | 137 | **249**: 112 added, 10 replaced, none removed |
| of these, stage A / stage B / milestone | 120 / 17 / – | 209 / 35 / 5 |
| Mandatory | 69 | 152 |
| Deliberately wrong versions | 43 | 72 |

| New group | Count | Refinement |
|---|---|---|
| U | 10 | 1 |
| V, GA | 10 + 4 | 2 |
| F | 12 | 3 |
| L | 12 | 4 |
| B | 13 | 5 |
| H | 19 | 6, with literal numbers for eleven |
| E | 8 | 7 |
| P | 14 | 8 |
| KA, Z | 5 + 5 | stage B; 9 |

All are NOT_RUN. The [self-check](check_amendment.py) confirms the registered files, 1,280 grading and 40 boundary combinations, the literal comparisons, and the rule for unknown correlations against 864 cases on a grid. It caught two errors before publication: one wrong expected result (H09) and one undefined case (zero variance).

## Boundary

- New files in this folder only. No code, merge, VPS work or deployment.
- The size limit of stage A rises from 700 to 1,000 lines, for the comparison, set and link rules.
- `evidence-boundary` is used in stage B. Its schema is fixed now, so that 007B's review can rely on it.

## Readings to confirm

1. A developer's inspection never counts, nor does one by the author of the record. For the EES photographs, an RLT session that wrote the record could not inspect them.
2. The measurer's own rerun is not enough for documented.
3. A differing recomputation needs an independent resolution. More matching runs do not clear it.
4. The milestone asks for documented or higher, so a reported measurement stays an attempt.
5. Two measurements calibrated against one reference can still corroborate, with the shared reference listed as untested.
