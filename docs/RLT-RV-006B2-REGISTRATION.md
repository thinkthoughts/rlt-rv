# RLT-RV-006B2: corrected standalone correspondence checker (registration 001)

Registered 2026-12-23, **before implementation**. Dan approved this correction the same day.

| Pin | Commit |
|---|---|
| Original 006B candidate, unchanged | `8ca8ed8b4b69315a71b842b01c7f30a128ecdc0e` |
| Branch point: 006B's head | `ab05d2cf383a54a3d17563340f76de0b4b136120` |
| [Finding 001](https://github.com/thinkthoughts/rlt-rv/blob/f2023123e73147dd2db1afefd59f080a16430ef3/docs/RLT-RV-006B-FINDING-001.md), open | `f2023123e73147dd2db1afefd59f080a16430ef3` |

006B's candidate, evidence, finding and independent replay stay as they are. 006B2 is accepted or refused on its own.

## The correction

006B accepted any proved theorem that names the program as evidence of termination. 006B2 reads the theorem's statement from the export and asks whether it says that **this program returns a result for this input**.

### Accepted forms

`p` is the registered program.

| Statement | Establishes |
|---|---|
| `∀ x…, p a… = some v` | a result for every input |
| `p a… = some v`, literal arguments only | a result for that input |
| `∀ x…, ∃ v, p a… = some v` | a result for every input |

- Each argument is a `Nat` or `String` literal, or a `Nat` or `String` variable of its own.
- Every variable is used as exactly one argument. A hypothesis is a variable no argument uses, so it breaks the form.
- **Every other statement fails closed**, including true ones written differently, such as `some n = count n`.

### Three further conditions

1. **The input matches.** Each case registers its inputs with type and value. A literal must be equal; a variable must have the same type.
2. **The theorem rests on `propext`, `Classical.choice` and `Quot.sound` at most.** A declared axiom can prove anything. `native_decide` relies on compiled code, which is the very thing under examination.
3. **`Eq`, `Option`, `Exists`, `Nat`, `String` and numerals are the real ones.** A Lean file can define its own `Eq`. In the fixture, both kernels accept a theorem that reads `count n = some n` for a program that is always `none`. Digests of the genuine definitions are pinned for Lean 4.35.0; other definitions fail closed.

## What stays the same

- Rules X1 to X7, and every `CONTRADICTED`, `NOT_ESTABLISHED` and refusal of 006B.
- Proof outcomes, axiom classes, and the marking of the operator's reading as unchecked.
- Record format `execution-claim/1` is still read.

## Compatibility changes

| Change | Effect |
|---|---|
| New record format `execution-claim/2` | each case adds `inputs` |
| `execution-claim/1` | states no inputs, so it can reach `CONTRADICTED` or `NOT_ESTABLISHED`, and never `CONSISTENT` |
| Native Lean records, such as Velvet S3 | carry no export, so they stay `NOT_ESTABLISHED` |
| New result format `execution-correspondence/2` | `used` becomes `returns_established`, per case; the statement and its form are shown |
| Lean versions other than 4.35.0 | `NOT_ESTABLISHED` where the core definitions differ |

Of 006B's 65 controls, **four change in the old format**: C04, C07, C15 and L03, from `CONSISTENT` to `NOT_ESTABLISHED`. With inputs stated in the new format, only C15 changes.

## Controls

[controls.json](evidence/rlt-rv-006b2/controls.json) holds the literal expected results.

| Group | Count | Covers |
|---|---|---|
| G01–G07 | 7 | statements that establish a result |
| N01–N32 | 32 | nontermination, mere mention, wrong input or domain, unsupported forms, axioms, counterfeit `Eq` |
| H01–H06 | 6 | closures, several cases, native and older records, the finding's own probe |
| F01–F06 | 6 | refused records |
| Q01–Q05 | 5 | what the result shows |
| K01–K08 | 8 | compatibility |
| **Total** | **64** | |
| W01–W17 | 17 | deliberately wrong versions |

006B's 65 controls and 16 mutants run as well. In the new form C10 no longer reaches the rule it was built for, so H01 takes over its part in detecting mutants M02 and M09.

The 29 theorems of [Shapes.lean](../tests/data/execution/b2/Shapes.lean) and the counterfeit one were compiled with Lean 4.35.0 and accepted by OxiLean and pinned Nanoda. Every G and N control uses one of them, and runs both as a partial and as a total contract. The runs themselves are synthetic.

## Boundary

- **May change:** `src/rlt_rv/execution/` and 006B's test file.
- **New:** one module for reading statements, two schemas in `spec/` and `src/rlt_rv/data/`, one test file, fixtures, documents.
- **Byte-identical:** every file of the accepted base `5b8a95e`; all documents, evidence, schemas and fixtures of 006A and 006B.
- At most 600 lines in `src/rlt_rv/execution/`, standard library only, both test files together under 60 seconds.

## Gates

1. All 64 controls match and all 17 mutants are detected. 006B's controls and mutants match as stated above. Deviations stay recorded.
2. The accepted RLT-RV and SDK suites give the same results.
3. **Stop** at a pinned developer candidate for its own independent acceptance. No merge, release or VPS action.

## Limits

- The operator states which inputs the run received. A recorded run stays a recorded run.
- The theorem speaks of the program as the kernel defines it. The run tests the compiled one. Their agreement for the listed cases is what the record reports.
- For a program that ends normally with `none`, `= none` is a real result. It still fails closed, because the same statement expresses nontermination for a `partial_fixpoint` program.
- `String` is pinned by its own record only, since its full dependencies vary between exports.
- The operator's reading of the *main* theorem is still unchecked.

RV-DEV-013 stays open.
