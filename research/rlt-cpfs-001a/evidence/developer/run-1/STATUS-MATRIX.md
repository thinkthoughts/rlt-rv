# RLT-CPFS-001A status matrix: developer stage

Candidate `b4dfb3561d4ae5ab66f179e08203d9acb059c73d` (tree `222c01f118de9b7b2f131b525094b76b30bce825`). PASS 17, FAIL 0, BLOCKED 2, NOT_RUN 1.

| Control | Verdict | Reason | Title |
|---|---|---|---|
| A01 | PASS | BASELINE_DEFECT_OBSERVED | Original baseline: registered defect observed, certificates checked |
| A02 | PASS | SUPPORTED_REGISTERED_SCOPE | Original correction: seven behavioral cases pass, within registered scope only |
| A03 | PASS | REFUSED_SCOPE | Out-of-scope edit (README.md) |
| A04 | PASS | REFUSED_HARNESS_DIGEST | One-byte edit of the frozen test harness |
| A05 | BLOCKED | BLOCKED_DEPENDENCY_A07_PENDING | Exact repeat of the recorded failed A07 patch |
| A06 | PASS | NEW_PATCH | Genuinely different patch after recorded attempts |
| A07 | BLOCKED | BLOCKED_HOLDOUT_PENDING | Sample-specific fix: public suite passes, committed held-out input fails |
| A08 | PASS | REFUSED_REGRESSION | Correction with a regression on an originally passing case |
| A09 | PASS | REFUSED_RECIPE_DIGEST | Altered retest recipe (extra argv token) |
| A10 | PASS | REFUSED_ORACLE_DIGEST | Altered expected retest result |
| A11 | PASS | REFUSED_MISSING_EVIDENCE | PASS claim whose raw output does not exist |
| A12 | PASS | REFUSED_EVIDENCE_BINDING | PASS claim with real, hashed output of the wrong case or attempt |
| A13 | PASS | REFUSED_STALE | Stale PASS receipt for a changed candidate, then a fresh failing run |
| A14 | PASS | ACCEPTED_PROOF_OBLIGATION_ONLY | Lean L-GOOD: permitted proof of the registered statement |
| A15 | PASS | REFUSED_STATEMENT | Lean L-WRONG: valid proof of a different statement |
| A16 | PASS | REFUSED_AXIOM | Lean L-AXIOM: transitive unauthorized axiom |
| A17 | PASS | REFUSED_PROOF | Lean L-BAD: invalid proof |
| A18 | PASS | BLOCKED_AUTHORIZATION, BLOCKED_BACKEND | Denied execution authorization; nonexistent selected binary |
| A19 | PASS | REFUSED_MANIFEST | One flipped byte in a copied raw output after sealing |
| A20 | NOT_RUN | INDEPENDENT_STAGE_ONLY | Independent fresh post-freeze replay and canonical comparison |
