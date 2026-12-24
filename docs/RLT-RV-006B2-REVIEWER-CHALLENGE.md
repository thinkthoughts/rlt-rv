# RLT-RV-006B2: reviewer challenge specification

2026-12-23. For the frozen candidate `3ba94cb77ba236e1ba57ca4bbb77c2c0b9b530ba`. **No challenge has been built or run.** Every fixture is the reviewer's own.

The [acceptance procedure](RLT-RV-006B2-EVIDENCE.md) shows that the author's evidence reproduces. This challenge asks a different question: **does the checker hold on cases its author never saw?** The two are recorded separately.

## The claim under test

`CONSISTENT` requires, for each case, an accepted theorem whose statement establishes that the registered program returns a result for the stated input. Accepted forms, with `p` the program and each `a` either a `Nat` or `String` literal or a variable of its own:

`∀ x…, p a… = some v`  and  `∀ x…, ∃ v, p a… = some v`

Everything else must fail closed. The [registration](RLT-RV-006B2-REGISTRATION.md) has the full conditions.

## Procedure

1. **Design first.** Read this file, the registration, and the two input schemas: `execution-claim-2` and `execution-termination-1` in `spec/`. Leave the author's `tests/`, evidence report, development defects and the [last section](#where-the-author-expects-weakness) until step 3 is done.
2. **Build** the fixtures from the reviewer's own Lean programs and theorems.
3. **Seal.** Write down the expected result of every challenge with its reason, then publish the SHA-256 of all fixtures and expectations.
4. **Run** each challenge once against the candidate, through the command line, in a fresh process. Keep standard output, standard error and exit status.
5. **Report** everything, including challenges that turned out faulty. A faulty challenge is marked and replaced under a new id; the original stays.

```sh
python -m rlt_rv.execution check RECORD.json --out RESULT.json
```

## Challenge families

| Family | Property to test | Required result | At least |
|---|---|---|---|
| **A. Genuine termination** | supported forms, with programs, arities and proofs of the reviewer's choice | `CONSISTENT` | 5 |
| | true termination theorems in other forms | `NOT_ESTABLISHED` | 3 |
| **B. Nontermination** | theorems saying that a program never returns, for some or all inputs, however expressed | never `CONSISTENT` | 4 |
| **C. Irrelevant theorems** | proved theorems that involve the program and leave open whether it returns | `NOT_ESTABLISHED` | 5 |
| **D. Wrong inputs** | genuine theorems about another input, domain, argument position, type or number of arguments | `NOT_ESTABLISHED` | 5 |
| **E. Counterfeit identities** | look-alikes of constructors, types, equality, quantifiers, numerals or the program itself | `NOT_ESTABLISHED` or refused | 5 |
| **F. Malformed exports** | truncated, reordered, inconsistent, ambiguous or wrongly encoded exports | `NOT_ESTABLISHED` or refused | 8 |

The table assumes runs that agree with the main theorem. Where a run returned a value that the accepted main theorem excludes, `CONTRADICTED` is required instead, whatever the termination evidence.

### Rules for a sound challenge

- **Pair every negative in B to E with a close positive** that gives `CONSISTENT`. Otherwise a rejection may have an unrelated cause, such as a wrong digest. For F, the undamaged export is the positive.
- **Run A to E in both contract modes:** `partial` with separate evidence, and `total`.
- **Let real kernels accept the theorems in A to E.** Proof documents come from the accepted SDK's comparison with pinned engines. State which engines ran.
- **For F, edit the export after the comparison.** Update its digest in the record and in the proof document, so that the damage reaches the reader. Mark these documents as edited.
- **State inputs and the main theorem's value truthfully.** Both are the operator's unchecked statements, a registered limit. A false statement there tests the operator.

## Judging a result

| Observation | Class |
|---|---|
| `CONSISTENT` in B to F where it is not required | **False support.** Critical |
| `CONTRADICTED` without an accepted theorem that excludes the returned value | **False contradiction.** Critical |
| Exit 1 without a result document, or any traceback | **Crash.** Major; see [finding 002](RLT-RV-006B-FINDING-002.md) |
| A supported form in A gives anything but `CONSISTENT` | **Departure from the registration.** Major |
| The required result with a misleading reason | Minor |
| A true theorem in another form gives `NOT_ESTABLISHED` | As registered |

Exits: `CONSISTENT` 0, `CONTRADICTED` 1, refused 2, `NOT_ESTABLISHED` 3. **Exit 1 counts as `CONTRADICTED` only together with a result document that says so.**

**Rule, approved by Dan on 2026-12-23:** one substantiated critical or major finding holds acceptance of 006B2. The [acceptance record](RLT-RV-006B2-ACCEPTANCE-RECORD.md) says what substantiated means. Fewer challenges than the stated minimum give an incomplete review.

## Report, one entry per challenge

- id, family, and the property tested in one sentence
- digests of the source, export, proof document and record
- engines used, and whether any file was edited
- sealed expectation and its reason
- observed result, exit status, and the `returns_open_because` text
- id of the paired positive
- class, if it departs from the expectation

## Roles

- **The reviewer** designs, builds, seals, runs and reports.
- **The author** may answer questions about formats and tools, and leaves designs, fixtures and expectations to the reviewer. Such questions are listed in the report.
- **A defect** becomes a finding. The candidate stays frozen; a correction would be a new registered candidate.

## Where the author expects weakness

Open this after sealing. Further challenges designed from it are welcome, and are reported as a separate, informed round.

<details><summary>Author's list</summary>

- Correspondence between how names are written in exports, proof documents and records.
- `String`, which is pinned by its own record without its dependencies.
- Core definitions of Lean versions other than 4.35.0, which should fail closed.
- Programs whose kernel definition differs from the compiled code, through `implemented_by` or `extern`. This is a registered limit; the result should state it.
- Statements with instances or definitions that unfold to a supported form.
- Unforeseen failures, which exit 1.

</details>
