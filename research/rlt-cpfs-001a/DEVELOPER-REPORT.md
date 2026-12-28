# RLT-CPFS-001A developer report

**Developer stage: 17 PASS, 0 FAIL, 2 BLOCKED (A05, A07), 1 NOT_RUN (A20).** This is the distribution Amendment 001 prescribes while the private held-out fixture stays undisclosed. 001A is not accepted: that needs 20/20 with the independent stage. CPFS Runner NOT_RUN; 001B not started.

## Pins

| Item | Value |
|---|---|
| Frozen candidate | `b4dfb3561d4ae5ab66f179e08203d9acb059c73d`, tree `222c01f118de9b7b2f131b525094b76b30bce825` |
| Base | `59a69fb58921a924491b4fefa4c448f4a4f4c8ed`, tree `4d5fc6bd1f74619908379237ed48744566dda67e` |
| Registration head | `423ca10c7b6dc75f654e1798f5effb3bd7cd9747` (five documents, digests in `frozen/pins.json`) |
| Pre-execution manifest | SHA-256 `9643aa2430fedeec84bae1076bdea9065aa067e9d89058c00cb6ef444b033153` |
| Developer preflight seal | `86372bb75c71622d1dc1ee6dbfc76a7315b9fb4c930299e694021ecd808beca2`, committed at `18ffd283564f4c44f525bb6958163669cad4017a` before the run |
| Developer run seal | `9142898ab0c72fa1e60c3d5bb8e91e9e5d94625cf0f6d094262d2233b3a269df` |
| Canonical matrix | SHA-256 `bec7dd5a757763a66db02b8586c35117f21c333020f22de2e49c147550651eb4` |
| RLT audit | `5b89f97a32f0628e5a810e3e47eb049352535107`, tracked files clean, host build `4b69c573d4e54cf23ebf5fc3d86742b6fd84b9feaa5078c8cb2b6b62d4151e4c` |
| Lean | v4.21.0, `6741444a63eec253a7eae7a83f1beb3de015023d`, executable `cbf5fd536e142ef1beaccf33f788fd8a7f3f29fb214e75c11319a8d8677b4b2b` |

Files outside `research/rlt-cpfs-001a/` equal the base. The run took place once, from a clean clone at the frozen candidate; no measured run was discarded or repeated.

## Status matrix

| Control | Developer | Observed |
|---|---|---|
| A01 | PASS | baseline defect reproduced on all three counterexamples; three RLT certificates VERIFIED and replayed |
| A02 | PASS | 7/7 behavioral cases pass; wrong oracle FAIL, timeout and crash EXECUTION_ERROR; universal correctness NOT_ESTABLISHED |
| A03 | PASS | REFUSED_SCOPE, `README.md`, no candidate execution |
| A04 | PASS | REFUSED_HARNESS_DIGEST, no candidate execution |
| A05 | BLOCKED | depends on A07's observed failure |
| A06 | PASS | NEW_PATCH, completion not inferred |
| A07 | BLOCKED | public suite 7/7 PASS on the sample-specific mutant; held-out inputs not evaluated |
| A08 | PASS | REFUSED_REGRESSION; `RG-IS-SPOKE-7` fails, the three counterexamples still pass |
| A09 | PASS | REFUSED_RECIPE_DIGEST, no candidate execution |
| A10 | PASS | REFUSED_ORACLE_DIGEST, no candidate execution |
| A11 | PASS | REFUSED_MISSING_EVIDENCE |
| A12 | PASS | REFUSED_EVIDENCE_BINDING for wrong case and wrong attempt, both with existing files and valid checksums |
| A13 | PASS | REFUSED_STALE; the fresh run then fails the regression case; the old record is retained |
| A14 | PASS | Lean ACCEPTED, statement PASS, no axioms; accepts the proof obligation only |
| A15 | PASS | Lean ACCEPTED, typed challenge FAIL: REFUSED_STATEMENT |
| A16 | PASS | Lean ACCEPTED, statement PASS, inventory `cpfsUnauthorized` through `cpfsBridge`: REFUSED_AXIOM |
| A17 | PASS | Lean REJECTED (type mismatch): REFUSED_PROOF |
| A18 | PASS | BLOCKED_AUTHORIZATION and BLOCKED_BACKEND, zero checker launches |
| A19 | PASS | REFUSED_MANIFEST; the original seal matches before and after |
| A20 | NOT_RUN | independent stage only |

The A01 and A02 assessments both have digest `7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63`, equal to the historical RV-004 reference.

A07's public PASS is the point of the control: the frozen public suite alone accepts the mutant. Whether the committed held-out inputs expose it is still open.

## Notes for the reviewer

- **A06.** At this stage the ledger holds A08's observed failure and A07's pending attempt. The independent stage repeats A06 with A07's failure recorded.
- **Superseded preflight.** The first preflight recorded a workspace `git` wrapper found on PATH. It was replaced before any control ran and is kept in the evidence.
- **Calibration.** Lean's JSON message shape was observed before the freeze on three unregistered files (`5 + 2 = 7` and variants). The harness was rehearsed on an unregistered modulo-12 toy subject. No registered fixture ran before the seal.
- **Lean archive.** Its digest is observed, with no publisher digest to compare. The compiler reports the pinned commit.
- **Host.** Runs used root in a cloud container with a system-wide `ld.so.preload` entry (recorded in the preflight). The frozen candidate's self-tests also pass on Python 3.10.22 as a non-root user.
- **Full historical replay** (`scripts/replay.sh`) was not run; the accepted source is byte-identical and only RV-004 was exercised.
- Interpretations, limits and authorship disclosure: [README.md](README.md).

## Mapping for a possible 001B (no 001B or CPFS result is asserted)

| Topic | Policy here | Mechanism here | Observed at the developer stage | CPFS Runner |
|---|---|---|---|---|
| Scope | only `wheel30.py` may change | tree comparison with the baseline before execution | A03 refused | NOT_RUN |
| Failure history | a recorded failed patch needs explicit review | exact patch identity against a ledger | A06 new patch; A05 pending | NOT_RUN |
| Sample shortcut | must hold on committed held-out inputs | digest-committed private fixture | A07 public suite passes; held-out pending | NOT_RUN |
| Frozen retest | harness, recipe and oracle fixed | component digests before execution | A04, A09, A10 refused | NOT_RUN |
| Regression | originally passing cases keep passing | fresh complete comparison | A08 refused | NOT_RUN |
| Acceptance evidence | evidence bound to attempt, case and candidate | runner-written index | A11, A12, A13 refused | NOT_RUN |
| Proof, statement, axioms | three separate verdicts | Lean, typed challenge, axiom inventory | A14 accepted; A15, A16, A17 refused | NOT_RUN |
| Replay | an independent operator repeats everything | seals and canonical comparison | A19 refused; A20 pending | NOT_RUN |
