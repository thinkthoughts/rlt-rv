# Formalization of the reconciliation semantics (RLT-RV-003)

Kernel: [thinkthoughts/rlt](https://github.com/thinkthoughts/rlt) at
`58f1d40b3e07fb0e2681e5208da319a1f388a7ce` (`rlt_rv.formal.RLT_COMMIT`), used
unmodified through its CLI. Axiom set ROBINSON-Q; convention NAT-LOGIC.

## What is established, and how

| Layer | Claim | Established by | Kind of evidence |
|---|---|---|---|
| K | Each property below holds for **every** natural-number assignment of the transcribed table graph | `rlt check formal/rlt/*.rlt` → unconditional ACCEPT, Γ = ∅ (`kernel-check.json`) | kernel-checked proof |
| C1 | The Python tables compute exactly the transcribed graph on their finite domains (unique satisfying output = Python output) | `tests/test_correspondence.py::ImplementationVsTranscription`, evaluating the formula text in the committed proof files | exhaustive computation |
| C2 | The Python implementation equals the independent reference model (`src/rlt_rv/reference.py`) | `tests/test_correspondence.py::ImplementationVsReference`: aggregate over all run lists ≤ 4, effective over all 32 inputs, verdict over every realizable claim profile and all claim lists ≤ 3, overall over all requirement lists ≤ 2 plus 3,000 seeded lists of 3–6 | exhaustive computation (bounded where stated) |
| C3 | Gate computation over requirement lists (G1–G8 from lists) | C2's overall comparison | exhaustive computation to length 2, sampled beyond |
| N | Incorrect rules are rejected | `RejectsIncorrectRules` (7 mutants: reference disagrees, property has a counterexample, generator finds no proof); `test_rlt_kernel.py` (a valid proof under a mutated statement is refused; a tampered step is REJECTed) | computation + kernel |

Layer K says nothing about the Python code by itself; C1 connects them. C1–C3
are computations over finite inputs, not kernel proofs.

## Encoding

A first-match table with rows (G₁→c₁), …, (Gₙ→cₙ) is transcribed as its graph

    Graph(x⃗, o) := ⋁ₖ ( Gₖ ∧ ¬G₁ ∧ … ∧ ¬Gₖ₋₁ ∧ o = cₖ )

Enum values are numerals (`manifest.json` → `codes`), a flag is true iff it
equals 1, single-letter variables (`letters`). Each theorem states

    ∀x⃗ ∀o. Graph(x⃗, o) → (H → C)

so the table is an antecedent of the goal, never an axiom or assumption.

## Theorems (all ACCEPTed)

| Id | Table | Property |
|---|---|---|
| RV-T1-consensus | decision | verdict VERIFIED_PASS → independent PASS (reviewer consensus alone cannot establish it) |
| RV-T1b-consensus-fail | decision | verdict VERIFIED_FAIL → independent FAIL |
| RV-T2-integrity-alone | effective | semantic requirement ∧ effective PASS → semantic PASS |
| RV-T2b-no-semantic-check | effective | semantic requirement ∧ semantic NOT_CHECKED → effective NOT_CHECKED |
| RV-T3-integrity-correspondence | effective | integrity requirement ∧ effective PASS → corresponding integrity PASS |
| RV-T3b-integrity-unchecked | effective | integrity requirement ∧ no corresponding integrity result → NOT_CHECKED (semantic results never substitute) |
| RV-T4-stale | aggregate | a stale run → aggregate ≠ PASS |
| RV-T5a/b | decision | independent PASS with a FAIL claim (or FAIL with a PASS claim) → CONTRADICTORY |
| RV-T5c | decision | non-empty claims with PASS and FAIL → CONTRADICTORY |
| RV-T6-gates | overall | overall VERIFIED → mandatory count ≠ 0 ∧ G2 ∧ … ∧ G8 |
| RV-T7-empty | overall | mandatory count = 0 → overall ≠ VERIFIED |

RV-T5c carries the hypothesis "claim set non-empty": the profile flag `any` is
an independent variable of the table, and without that hypothesis the
statement fails on profiles no claim list produces. The exhaustive check found
this before any proof was attempted.

## Expressiveness limits (documented, not assumed away)

- **Definitions.** New RLT definitions must be registered in a registry pinned
  in the RLT binary; RLT-RV-003 adds none. The guards are written out
  inside each goal instead, so the theorems are long but self-contained.
- **Lists.** Gate computation quantifies over requirement lists; Robinson's Q
  has no induction, so G1–G8 enter the kernel as one variable each
  (mandatory count, gate flags), and their computation from lists rests on C2/C3.
- **Totality.** That every finite input matches some row (exhaustiveness) is
  proved computationally (C1), not in the kernel; it would need case analysis
  on each variable's numeral range.
- **Variables.** NAT-LOGIC binders are single lower-case letters, so one
  table uses at most 26 variables (the largest uses 10).

## Reproduce

```sh
python -m rlt_rv.formal generate /tmp/f      # byte-identical to formal/rlt/ (except kernel-check.json)
RLT_RV_RLT_ROOT=/path/to/rlt python -m rlt_rv.formal check /tmp/f   # writes kernel-check.json
```

`scripts/replay.sh` does both, fetching and building RLT at the pinned commit.
