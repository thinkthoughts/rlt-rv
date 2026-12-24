# RLT-RV-006B3: developer evidence

2026-12-24. **Developer evidence, held for independent acceptance.** Candidate `ddc92bc129598c18226c4cfd149d57b24615c6d5`, stopped here. Implements the [registration](RLT-RV-006B3-REGISTRATION.md) with [amendment 001](RLT-RV-006B3-AMENDMENT-001.md), both published before any code at `2c116d0a1f0960ac94c60d5042dca6ee8682f4d5`.

## Result: preregistered controls

| Group | Result |
|---|---|
| Controls | **116 of 119 as registered**, 3 recorded deviations |
| Mutants detected | 27 of 27 |
| 006B2's controls and mutants, 006B's controls and mutants | unchanged results |

- [results.json](evidence/rlt-rv-006b3/results.json) is identical on Python 3.10.20 and 3.13.18. The new test file takes about 65 seconds (limit 120), and the package has 845 lines (limit 850).
- The acceptance procedure passed 9 of 9 stages from a fresh clone as an ordinary user. RLT-RV suite: 319 run (285 + 34), OK, 17 skipped. SDK suite: 139 run, OK, 24 skipped, since optional tools were absent.
- **`PASS` in that procedure means that the recorded results reproduce, including the three deviations below.**

### Three deviations

The registration stays as written. The [record](evidence/rlt-rv-006b3/deviations.json) gives the exact behaviour, and the tests require it.

| | Registered | Observed | Why |
|---|---|---|---|
| **D10** | a report that marks the reading as checked fails with `CONTRADICTORY_REPORT` | fails with `MALFORMED_REPORT` | the unchanged result schema already fixes this field, so an earlier condition fails |
| **A07** | the accepted specification refuses every failure code as a declaration outcome | it has an outcome of its own named `TIMEOUT` | the registration also demands `TIMEOUT` as a failure code; both cannot hold |
| **K03** | `check --out` leaves no file when its process is killed while writing | leaves a partial file, which is no valid JSON | a complete write needs a second file, and 006B's accepted control S04 forbids that. The older command's compatibility comes first |

- D10 and A07: the outcome is an execution failure without a verdict all the same. Renaming the code would meet A07 and miss P04 to P06.
- K03 concerns the older command only. The new `report` command leaves no file under the report's name when it is killed.

The first draft met K03 and broke S04. The accepted controls of 006B caught that.

## Discovered during implementation

**None of this was preregistered.**

| Defect, in an unpublished draft | Found by | Effect |
|---|---|---|
| A folder at the report path gave `CALLER_ERROR` instead of `NO_REPORT` | registered control M16 | wrong code, still a failure |
| A report could call a case open for an empty reason and still agree | review of the code; now a variant of D12 | **a contradictory report accepted** |
| A report could claim termination where the record registers no evidence | review of the code; now a variant of D12 | **a contradictory report accepted**, only when the report is altered and its digests renewed |

Beyond the controls, about 86,000 altered reports with renewed digests were judged. None gave a verdict other than the genuine one. The accepted alterations were in descriptive fields only: the theorem's statement and form, names of standard axioms, and the reason why a case stays open.

## Guarantees offered for acceptance

They take effect only with independent acceptance, and hold for callers that use `rlt_rv.execution.caller`.

1. A verdict is given only when all twelve conditions hold: a normal end with status 0, and one complete, valid, undamaged report that names this invocation, the registered record and the expected checker, and agrees with the rules and the record.
2. Every other ending is `EXECUTION_FAILURE` without a verdict, whether or not the checker could report its own failure.
3. A refusal is reported as `REFUSED`, without a verdict.
4. The exit status and the output of the checker never decide between verdicts.

## Known limitations

**These are gaps, written down. None of them is covered by a guarantee.**

- **Finding 002 stays open for 006B and 006B2**, whatever a reproduction or an acceptance of 006B2 says. This candidate offers a correction, which is unproven until its own acceptance.
- **The older `check` command** still uses status 1 for `CONTRADICTED`. A failed import, a killed process or a failing handler can still end with 1. Reading its status alone is deprecated and unsuitable for acceptance-grade verification.
- **`report` exits 0 for a contradiction and a refusal too.** A script that treats 0 as agreement is wrong.
- **No protection against a hostile program of the same user.** Reports carry no signature, and the checker states its own identity.
- Some facts reach the caller only through the report: closure outcomes, axiom names, the reading of the termination theorem, and why a case stays open. The caller checks that they fit together, and repeats no proof.
- If every case of a report uses rule X1, the caller accepts that the theorem never names the program, since only the export shows it. The result is then `NOT_ESTABLISHED`.
- The registered digest is as good as the place where the caller keeps it.
- A child process that starts a session of its own escapes the clean-up after a time limit.
- A killed `check --out` can leave a partial file under the requested name (K03).
- On a file system without hard links, a report is put in place in two steps. An interruption between them leaves an empty file, which the caller treats as malformed.
- Linux was tested. Other POSIX systems were not.
- "Disk full" is produced with a file-size limit. Failures of `fsync` and of putting the file in place are injected. Everything about signals, time limits and memory is real.
- The operator's statements stay unchecked, as in 006B2.
- The author wrote the code, the controls and this review.

## Independent acceptance

About 35 minutes, of which the RLT-RV suite took 25 here. Linux, Python 3.10 or later, git and network access are enough.

```sh
git clone -b rlt-rv-006b3 https://github.com/thinkthoughts/rlt-rv rv006b3 && cd rv006b3
git checkout ddc92bc129598c18226c4cfd149d57b24615c6d5
C006B3=ddc92bc129598c18226c4cfd149d57b24615c6d5 sh docs/evidence/rlt-rv-006b3/acceptance.sh ~/rv006b3-acceptance
```

Expect nine `PASS` lines, `RLT_RV_006B3_ACCEPTANCE=PASS` and exit 0. The [acceptance record](RLT-RV-006B3-ACCEPTANCE-RECORD.md) keeps reproduction, reviewer challenge and final acceptance apart.
