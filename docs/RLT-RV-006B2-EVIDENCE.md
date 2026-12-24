# RLT-RV-006B2: developer evidence

2026-12-23. **Developer evidence, held for its own independent acceptance.** Candidate `3ba94cb77ba236e1ba57ca4bbb77c2c0b9b530ba`. Implements the [registration](RLT-RV-006B2-REGISTRATION.md) `1a5658e55f5b12652517ad2b1f3ae7dbb06a4ab0`, published before any code.

006B's candidate, evidence, finding 001 and independent replay are unchanged. **RV-DEV-013 stays open**: this checker is standalone, and 006C is unimplemented.

## Result

| Group | Passed |
|---|---|
| Registered controls | 64 of 64 |
| Registered mutants detected | 17 of 17 |
| 006B's controls, with the registered change to C15 | 65 of 65 |
| 006B's mutants, with H01 in place of C10 | 16 of 16 |

- [results.json](evidence/rlt-rv-006b2/results.json) and [results-006b-controls.json](evidence/rlt-rv-006b2/results-006b-controls.json) are identical on Python 3.10.20 and 3.13.18.
- The checker has 555 lines (limit 600). Both test files together took 53 to 55 seconds (limit 60).
- The acceptance procedure passed 9 of 9 stages from a fresh clone as an ordinary user.

| Accepted suite | Run | Result |
|---|---|---|
| RLT-RV | 315 (285 + 30) | OK, 17 skipped |
| SDK | 139 | OK, 24 skipped: optional tools absent, no RLT kernel in this account |

## The finding, tried again

| Record from finding 001 | 006B | 006B2 |
|---|---|---|
| `O3.stuck i = none`, a theorem of nontermination | `CONSISTENT` | `NOT_ESTABLISHED` |
| `RLT.Case.unused ≠ some 0`, which only mentions the program | `CONSISTENT` | `NOT_ESTABLISHED` |
| `O3.count 5 = some 5`, offered for input 7 | `CONSISTENT` | `NOT_ESTABLISHED` |

Across every fixture export there are 1,842 pairs of a theorem and a program that it names. The reader accepts 11. Each one was read by eye and says that the program returns a result.

## Compatibility

- Every `CONTRADICTED`, `NOT_ESTABLISHED` and refusal of 006B was compared with 006B's own code, side by side. Results, rules and refusal codes are the same.
- `CONSISTENT` changes only to `NOT_ESTABLISHED`: C04, C07, C15 and L03 in the old format, C15 alone in the new one.
- One addition: text that has no UTF-8 form is now refused (note 3).

## Found during development

These go beyond the registered controls. Each has a test.

1. **Look-alike names.** `«Option.some»` is one name with a dot inside, unlike Lean's `Option.some`. The first draft read them alike, so a theorem about a counterfeit gave `CONSISTENT`. Nanoda accepts the [fixture](../tests/data/execution/b2-found/Alias.lean). OxiLean's report writes such names without their marks, and the accepted SDK refuses to admit it. A test keeps the flawed version and shows the difference.
2. **Line separators.** U+2028 may stand inside a string. The first draft ended a record there and crashed.
3. **Unwritable characters.** A lone surrogate in a record crashes 006B, and a crash exits 1, the code of `CONTRADICTED`. 006B2 refuses the record with exit 2.
4. **Damaged exports.** 8,000 randomly damaged exports exposed one crash, on a variable outside its scope. After the fix, the same 8,000 gave only refusals and `NOT_ESTABLISHED`.

## Limits

- The operator states which inputs a run received. That statement, and the reading of the *main* theorem, stay unchecked.
- The theorem speaks of the program as the kernel defines it. The run tests the compiled program.
- Many true theorems of termination have an unsupported form and stay `NOT_ESTABLISHED`: hypotheses, `isSome`, `∧`, types other than `Nat` and `String`, programs that return something other than `Option`.
- Core definitions are pinned for Lean 4.35.0 only. `String` is pinned by its own record, without its dependencies.
- Native Lean records, such as Velvet S3, cannot reach `CONSISTENT`, since they carry no export.
- Proof documents are trusted by digest. The comparison documents come from developer builds of OxiLean and Nanoda.
- The runs in the G and N controls are synthetic.
- The author wrote the correction, its controls and this review, and also wrote the defect in 006B. A reviewer's own theorems would add the most.

## Independent acceptance

About 20 minutes. Python 3.10 or later, git and network access are enough.

```sh
git clone -b rlt-rv-006b2 https://github.com/thinkthoughts/rlt-rv rv006b2 && cd rv006b2
git checkout 3ba94cb77ba236e1ba57ca4bbb77c2c0b9b530ba
C006B2=3ba94cb77ba236e1ba57ca4bbb77c2c0b9b530ba sh docs/evidence/rlt-rv-006b2/acceptance.sh ~/rv006b2-acceptance
```

Expect nine `PASS` lines, `RLT_RV_006B2_ACCEPTANCE=PASS` and exit 0. This is separate from the replay of 006B. Integration, merging and installation are separate decisions.
