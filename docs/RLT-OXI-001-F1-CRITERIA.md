# RLT-OXI-001-F1 — Correction criteria and negative controls (registration 002)

Registered 2026-12-22, after the [root cause](RLT-OXI-001-F1-ROOT-CAUSE.md) was committed and before any of these checks was measured. Literal expectations: [criteria.json](evidence/rlt-oxi-001-integration/f1/criteria.json). No implementation is proposed here.

## What a correction has to achieve

| Id | Criterion | Uncorrected build |
|---|---|---|
| K1 | With `Eq` over budget, `Quot` and everything resting on it is `unsupported`; exit 0 | expected to fail |
| K2 | An export that verifies fully at the default fuel has zero rejections at any lower fuel | expected to fail |
| K3 | The RLT-RV request for such a proof is `UNRESOLVED` | expected to fail |
| K4 | Verdicts move only from `rejected` to `unsupported`, and stay the same at the default fuel | baseline recorded for a later comparison |
| K5 | Upstream gates and tests, O1 and O2 controls, and the RLT-RV suite pass | for a candidate build |

K4 is the safety condition: a correction may withdraw a rejection, and may never create an acceptance.

## What must stay rejected

| Id | Input | Why the rejection is genuine |
|---|---|---|
| N1 | `Eq` missing from the file, at the default fuel and at fuel 1 | absence is an error in the file, and differs from running out of resources |
| N2 | a well-formed `Eq` of the wrong shape | quotients over it would mean something else |
| N3 | an ill-formed `Eq` | the rejection starts at `Eq` |
| N4 | an altered `Quot.mk` | the record differs from the canonical primitive |
| N5 | an ill-typed proof resting on quotients | the proof is wrong |
| N6 | an ill-typed proof away from quotients | the proof is wrong |
| N7 | `Eq` declared after `Quot` | the order is wrong |

In all seven, a record rejected at the default fuel must be verified at no level.

## Can the checks tell a good correction from a careless one?

Five rules are applied to the recorded verdicts. The ideal rule W0 must meet everything. Careless rules W1 to W4 must each be caught by the checks named in `criteria.json`.

## Boundary for a later correction

- Two places are possible: OxiLean's replayer, where the information is lost, or an RLT-RV adapter rule. The second would have to infer the cause from a message text, and would need its own outcome-rule registration.
- Specification v1.0.0 already assigns this case to UNSUPPORTED and stays unchanged.
- O3's U01 and V05 stay recorded as deviations of the uncorrected build. A corrected build would be a new subject with its own run.

## Amendment 001, 2026-12-22, after the first measurement

The first measurement had two defects of its own. `criteria.json` is unchanged.

- **N2 was unmeasured.** The generated `WrongEq.ndjson` had name indices off by one, and OxiLean refused the file with exit 2. The script read the refusal as an empty result. The fixture is regenerated, and a refused file now stops the run.
- **W0 to W4 misread one name.** The rules took `LawfulMonad.mk'` as `LawfulMonad.mk`, leaving one dependent behind.

The text above requires each careless rule to be caught by the checks *named*. The script had demanded exactly those checks; being caught by further ones is now accepted and listed. W0 must still be caught by none.
