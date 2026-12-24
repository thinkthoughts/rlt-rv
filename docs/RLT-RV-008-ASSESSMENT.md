# RLT-RV-008: assessment of RV-DEV-014, physical observation

2026-12-24. **Developer assessment, held for Dan's review.** It continues the [006A audit](https://github.com/thinkthoughts/rlt-rv/blob/77f6467ddf69d265434fd85ff40c27e5620c1b44/docs/RLT-RV-006A-AUDIT.md) and leads to [RLT-RV-008](RLT-RV-008-REGISTRATION.md).

| Read | At |
|---|---|
| Accepted code | `5b8a95e3541be478cee18e3a52305681daa41641` |
| Backlog on `main` | `d989f285a69b` |
| Priority Register, revision 20, and the quantum.sister.now roadmap | `dda586dc6ecd` in `thinkthoughts/rlt` |
| Studio 003 amendment 001; draft 3 candidate | `cdaf07582382`; `502b1754125f` |
| QSN-001 candidate | `fff30fb1c7fa` in `thinkthoughts/quantum` |
| RV-DEV-015, registered in parallel as RLT-RV-007B | `ae3a71b0374b` |
| SDK path of RV-DEV-013, registered in parallel as RLT-SDK-013 | `491bfe2e93b2` |

## Result

**The gap is confirmed, and today's behaviour fails safe.** The accepted SDK never promotes an observation. It also has no way to say what a measurement is, and it lists a simulator's output in the physical lane. **RLT holds no physical observation of its own.**

| Question | Accepted SDK today | Studio draft 3 (prototype) |
|---|---|---|
| Lanes kept apart | yes; one fixed word, `RECORDED_NOT_ESTABLISHED` | yes; same word |
| Simulator output refused | no | only where it is declared as a simulator's |
| Device, date, raw data, analysis, uncertainty | no fields | fields; the text "unknown" fills one |
| Calibration, conditions, device specimen, units | no fields | no fields |
| Raw data against a processed table | no distinction | a separate raw digest, without a word on who inspected it |
| Recomputation against a second measurement | no distinction | no distinction for observations |
| Author's report against accepted evidence | no distinction | measurer named; `NOT_INDEPENDENTLY_VERIFIED` |

## Probes

P-111 to P-114 of 006A were run again on the same code, with the same outcomes. P-115 was skipped, since it needs a built RLT kernel; its 006A result stands. Six new probes ran twice with identical bytes. In P-141 to P-145 every "observation" is a negative case built from simulator output or placeholder words. P-146 uses one published value.

| Probe | Question | Outcome |
|---|---|---|
| P-141 | Does the SDK keep a pinned Marqov simulator file, named `reference-observations.json`, out of the physical lane? | EXCLUDED: listed as physical, workspace satisfied |
| P-142 | Do two "independent" observations that rest on one file carry a notice? | EXCLUDED: two rows, no notice |
| P-143 | Does Studio's reader notice the same simulator file when it is declared as a device and all fields hold placeholders? | EXCLUDED: accepted, nothing missing |
| P-144 | Does the text "unknown" leave the uncertainty listed as missing? | EXCLUDED: it counts as filled |
| P-145 | Does Studio's reader refuse output declared as a simulator's? | HANDLED |
| P-146 | Can a measured reading enter RLT-RV-007B's reference model as a computation? | BOUNDARY: `SUFFICIENT`, reason `NUMERICAL`, no strength; offered openly as a measurement, it is refused |

EXCLUDED marks a gap against a target that was written later. BOUNDARY is documented behaviour that leaves the target partly unmet. Earlier acceptances stand, and Studio draft 3 claims no such protection.

## The contrasting cases

| Case | What it holds | What it teaches |
|---|---|---|
| **RLT-EES-001, socket runs, 2026** | Raphael Fischer's readings from a smart socket, one total per run, in a table | **Origin belongs to a column.** The table holds the measured energy beside CodeCarbon's estimate. The socket's log, its accuracy, calibration, firmware and serial number are absent |
| **RLT-EES-001, photo runs, 2025** | his meter readings, with 956 photographs of the display in the repository | **Raw data exist here**, unlike for the socket runs. The meter's model is inferred, and calibration and uncertainty are absent |
| **RLT-QEC-002** | certificates, a reviewed argument and program runs | the observation lane is empty, and has to say so beside an accepted proof |
| **RLT-MARQOV-001** | 10,800 comparisons between simulators, sealed and independently replayed | **a perfect replay of a simulation stays a simulation.** One of its files has "observations" in its name |
| **SDK spoke count** | a 23-byte synthetic file, registered as a `physical-record` | the word "synthetic" stands only in free text, where no program reads it |

Three details from the EES data shaped the rules:

1. **Units.** The column `power_draw_total_gt` holds joules, an energy. The program multiplies kilowatt-hours by 3.6 million. A record therefore names quantity and unit itself.
2. **Resolution is one contribution to uncertainty.** All 480 published socket totals are multiples of 36 J (0.01 Wh). This is our inference from the numbers. It says how finely values were recorded and leaves their accuracy open.
3. **Recomputation started from the table.** The 001B replay reproduced arithmetic on published values. It checked neither the socket nor the path from its log to the table.

## Vocabulary

| Term here | Closest term in the [International Vocabulary of Metrology](https://www.iso.org/sites/JCGM/VIM/JCGM_200e_FILES/MAIN_JCGM_200e/02_e.html) (JCGM 200) |
|---|---|
| repeated measurement by the same people and device | repeatability condition, 2.20 |
| independent observation | close to a reproducibility condition, 2.24; ours also asks for independence, on record |
| uncertainty; calibration; traceability | 2.26; 2.39; 2.41 |
| agreement of two measurements | metrological compatibility, 2.47 |

In that vocabulary "reproducibility" concerns measuring again. In software it usually means running a program again. **008 therefore says "recomputation" for the program and "second observation" for the measurement.**

## Limits

- Developer work, with no independent result.
- The two photographs of one run were fetched to register their digests. Nobody inspected them for this assessment, and none is copied here.
- The Studio reader is a prototype; the probes call it as published.
