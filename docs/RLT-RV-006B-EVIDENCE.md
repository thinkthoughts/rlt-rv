# RLT-RV-006B: developer evidence

2026-12-23. **Developer evidence, held for independent acceptance.** Candidate `8ca8ed8b4b69315a71b842b01c7f30a128ecdc0e`. Implements the [registration](RLT-RV-006B-REGISTRATION.md) and [amendment 001](RLT-RV-006B-AMENDMENT-001.md).

**RV-DEV-013 stays open.** The checker is standalone. RLT-RV's reconciliation, the SDK and Studio still behave as the [006A audit](RLT-RV-006A-AUDIT.md) found, including probe P-103. Closing the requirement needs the checker in RLT-RV's verification path, under its own registration.

## Result

| Group | Passed |
|---|---|
| Registered controls | 49 of 49 |
| Controls of amendment 001: termination ties and reading limits | 16 of 16 |
| Registered mutants detected | 10 of 10 |
| Mutants of amendment 001 detected | 6 of 6 |

[results.json](evidence/rlt-rv-006b/results.json) is identical on Python 3.10.20 and 3.13.18. The checker has 350 lines (limit 400). Its tests take about 15 seconds (limit 30).

The acceptance procedure passed 9 of 9 stages from a fresh clone as an ordinary user. The accepted suites give the counts of 006A plus the 19 new tests:

| Suite | Run | Result |
|---|---|---|
| RLT-RV | 304 (285 + 19) | OK, 17 skipped |
| SDK | 139 | OK, 24 skipped |

Skips are absent optional tools; this account had no RLT kernel. With the kernel, the SDK suite on the same candidate skipped 9, as in 006A. Every file of the accepted base `5b8a95e` is byte-identical; the change consists of new files.

## Velvet C16

The checker reports `CONTRADICTED`, exit 1. The proof block still shows PASS in OxiLean and Nanoda. The result names the export and the run log by digest.

## Termination evidence

It counts only when it names the same program, theorem, contract mode, proof document and case, and rests on an accepted theorem whose statement names that program. Controls T01 to T13 break these ties one at a time. No broken tie gives `CONSISTENT`.

## Notes from development

1. **C10's proof document comes from Nanoda alone.** OxiLean fails a dependent theorem in its own cell too, so a two-engine document would have hidden mutant M09.
2. **C09, C10 and C11 name an accepted termination theorem.** The first fixtures used the rejected theorem itself, and the new tie then changed the contract before rule X2 applied. A test now checks that each C control gives the rules exactly its registered inputs.
3. **A quoted value must be whole.** At first `some 5` could be quoted out of `some 55`. Such a record is now refused with `PARTIAL_VALUE`, and each result shows the full log line. This is stricter than the registration.
4. **The procedure was repinned once.** At `5120eb8` it printed a wrong label for one stage. Only `acceptance.sh` changed.

## Limits

- The operator says which value the theorem states, and that the termination theorem means termination. Every result repeats the value reading and marks it `"checked": false`.
- "The statement names the program" is a check on names. It leaves the statement's meaning to the reader.
- For a native Lean check (C15), the program and axioms are the operator's statement as well.
- Proof documents are trusted by digest. The checker reads their outcomes and replays no proof.
- C01 to C05 and C15 use O3 and Velvet 001A evidence that awaits independent acceptance. They count as developer evidence until then.
- The four comparison documents come from developer builds of OxiLean and Nanoda. These passed the accepted identity checks; their executable digests differ from those accepted on the VPS.
- The author wrote both the checker and its controls. A reviewer's own cases would add the most.

## Independent acceptance

About 15 minutes and under 200 MB. Python 3.10 or later, git and network access are enough.

```sh
git clone -b rlt-rv-006b https://github.com/thinkthoughts/rlt-rv rv006b && cd rv006b
git checkout 8ca8ed8b4b69315a71b842b01c7f30a128ecdc0e
C006B=8ca8ed8b4b69315a71b842b01c7f30a128ecdc0e sh docs/evidence/rlt-rv-006b/acceptance.sh ~/rv006b-acceptance
```

Expect nine `PASS` lines, `RLT_RV_006B_ACCEPTANCE=PASS` and exit 0. Integration, merging and installation are separate decisions.
