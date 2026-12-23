# RLT-OXI-001-F1 — Resource-exhaustion verdict propagation (registration 001)

Registered 2026-12-22 on `rlt-oxi-001-f1`, branched from the O3 evidence head `018f2148b21c1b20cedd353506b0706adef46b94`. A separate investigation, opened from O3 finding F1. `RLT-OXI-001-F1` is distinct from the closed O1 item `O1-F01`.

## What is preserved

The O3 registration `0926e4f`, amendment `57eea45`, candidate `6ade33b`, all O3 evidence, and the deviations **U01, V05 and Q03** stay exactly as recorded. Whatever F1 finds, U01 and V05 remain O3 deviations. Q03 is about control sensitivity and is outside F1.

## Question

When a declaration only runs out of resources, why can OxiLean 0.1.7 report later declarations as `rejected`, and how far does that verdict travel?

Specification v1.0.0 defines FAIL as "the checker explicitly rejects the proof" and gives resource limits to UNSUPPORTED. OxiLean's own documentation says a declaration over budget is "reported as unsupported, never rejected".

## Known before registration

From O3: with `--decl-fuel` up to 512 the seven-record export `QuotMin.ndjson` gives `Eq` unsupported and six rejections, and at the default 2^24 it verifies fully. The replay source has been read.

## Hypotheses and predictions

| Id | Hypothesis | Prediction | Refuted by |
|---|---|---|---|
| H1 | The cascade finds failed dependencies only through names in a record's terms. `Quot`'s type leaves out `Eq`, which quotient setup needs. | Two records, `Eq` and `Quot`, reproduce it. `Quot` is rejected at exactly the fuel levels where `Eq` is unsupported. | A fuel level with `Eq` verified and `Quot` rejected, or `Eq` unsupported and `Quot` otherwise |
| H2 | `Quot` is the only root of false rejections. | Over a fuel sweep of exports that verify fully at the default, every rejection without "depends on rejected declaration" names `Quot`. | Any other root |
| H3 | The accepted RLT-RV adapter carries the false rejection to its assessment. | A request for `O3.q` at low fuel gives `PROOF_REJECTED`. | `UNRESOLVED` |
| H4 | Results at the default fuel are free of the effect. | In the 15 O2 exports and the O3 exports at default fuel, no record is unsupported for a resource reason, and `Eq` is verified wherever it occurs. | A resource-limited record |

H2 includes a string-literal export, because the kernel expands string literals into constants (`Char.ofNat`, `String.ofList`) that the term leaves unnamed: a second place where the same weakness could occur.

## Method

`f1.py` runs the pinned OxiLean only, with explicit fuel, and records exit status and every verdict. Fuel sweep: 2^0 to 2^24 in powers of two, then a bisection for the threshold of `Eq`. Fixtures come from Lean 4.35.0 or from text edits recorded in a script.

## Order of work

1. This registration.
2. Reproduction and root cause, with H1 to H4 decided.
3. Correction criteria and negative controls, registered before their baseline is measured.
4. Baseline measurement of those criteria on the uncorrected build.
5. **Stop.** An implementation proposal needs Dan's review of steps 2 to 4.

Outside F1: changes to OxiLean, the accepted adapters or the specification; an upstream issue or pull request; O4; SDK-004D.
