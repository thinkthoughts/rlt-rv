# RLT-OXI-001-F1 — Minimal reproduction and root cause

2026-12-22. Developer evidence, held for independent acceptance. Decides the hypotheses of [registration 001](RLT-OXI-001-F1-REGISTRATION.md). Subject: OxiLean 0.1.7, source `906967a92fe89636fbf6c03b4baba748c0d30345`, unmodified.

## Minimal reproduction

[Min.ndjson](evidence/rlt-oxi-001-integration/f1/fixtures/Min.ndjson) holds two declarations, `Eq` and `Quot` (65 lines, 3.5 kB).

```sh
oxilean-verify --decl-fuel 837 Min.ndjson   # Eq unsupported, Quot REJECTED, exit 1
oxilean-verify --decl-fuel 838 Min.ndjson   # both verified, exit 0
```

`Eq` needs 838 units of fuel. At every level tested below that, `Quot` is rejected with "`Eq` must be declared (as an inductive type) before quotients". The default is 16,777,216.

## Root cause

**A dependency that the kernel needs and the record leaves unnamed escapes the "unsupported" cascade.** In `crates/oxilean-export/src/replay.rs`:

1. `Eq` exceeds its budget. It is correctly marked unsupported and left out of the environment.
2. `Replayer::blocked_by_an_earlier_failure` looks for failed names in the terms of the next record. `Quot : {α : Sort u} → (α → α → Prop) → Sort u` leaves `Eq` out, so the record goes on to the kernel.
3. `Environment::add_quot` requires `Eq` (`oxilean-kernel/src/env/quot.rs`, `check_eq_present`) and fails.
4. `replay_quot_core` wraps the failure as `SeamFailure::Reason`, a plain string. The code describes that variant as "a rejection with a pre-rendered reason (no cascade applies)", so the link to `Eq` is lost.
5. `map_failure` then asks whether a resource limit was hit. Every record gets a fresh budget, and `Quot` itself used little, so the answer is no. The record becomes `Rejected`.
6. `Quot` joins the rejected set, and every record that mentions it is rejected in turn.

**Causal contrast (X1).** `Quot.lift` needs the same missing `Eq`, and its type names it. With `Eq` over budget, `Quot.lift` is reported `unsupported (dependency on an unsupported declaration)`. The mention of the name is what separates the two outcomes.

## Hypotheses

| Id | Result | Evidence |
|---|---|---|
| H1 unnamed dependency on `Eq` | Held | false rejection at all 12 tested levels below 838, at none from 838 up |
| H2 `Quot` is the only root | Held on nine exports, 25 fuel levels each | three contain `Quot` and all three show it; the string-literal export gave no second root |
| H3 RLT-RV carries it to its assessment | Held | `O3.q` at fuel 256: `PROOF_REJECTED`; at the default: `VERIFIED_PASS` |
| H4 default-fuel results are free of it | Held | 23 exports (15 from O2, 8 from O3): zero resource-limited records, `Eq` verified in all 13 that contain it |

X1 was added after H1 to H4 were decided.

## Consequences

- **Severity:** a valid proof can be reported as `PROOF_REJECTED`, and can appear as a `kernel_disagreement` beside another engine. The error runs in one direction, from "no verdict" to "rejected". No false acceptance was seen.
- **Reach:** by this code path, any cause that leaves `Eq` unsupported should be enough. Fuel is the one demonstrated. The `corpus` preset's 30 s deadline is a possible route in principle; `Eq` is far too small to meet it in practice.
- **Accepted results:** O1 and O2 ran at the default fuel and stand.
- **Where the information is lost:** inside OxiLean, at step 4. The RLT-RV adapter receives an ordinary `rejected` verdict and maps it as registered.

Full record: [investigation.json](evidence/rlt-oxi-001-integration/f1/investigation.json).
