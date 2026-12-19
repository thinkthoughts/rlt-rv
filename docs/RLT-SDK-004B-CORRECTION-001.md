# RLT-SDK-004B — Correction 001: acceptance-procedure hardening (registration)

Registered 2026-12-18, before implementation, after review of candidate `7a8995458ecf` and its evidence (`8603422`). Scope: the acceptance procedure only. B1–B5, the code under test, formats, pins and every earlier record stay as they are; SDK-004C is not begun.

## Preserved

- Previous candidate `7a89954` and evidence commit `8603422` stay in the branch history unchanged; every run record under `docs/evidence/rlt-sdk-004b/runs/` stays byte-identical.
- Every file listed in `docs/evidence/rlt-sdk-004b/SHA256SUMS` (the evidence inventory of `8603422`) stays unchanged, so that inventory keeps verifying; the new procedure checks it (stage B0-INVENTORIES).
- Corrected helpers live at new paths under `docs/evidence/rlt-sdk-004b/correction-001/`; `scripts/sdk004b-acceptance.sh` is revised in place (its earlier form stays at `7a89954`).

## Corrections

1. **Producer exit statuses.** Every producer's actual exit status is captured and validated by the stage check: control harnesses (both targets), original and versioned probes (both targets), workspace creation and verification, legacy and interface dumps, backend discovery, `replay.sh`, suites. Each must exit 0, with one registered exception: the original probe harness on the candidate exits 1 exactly when its records hold one `PROBE_ERROR`, P-003, with the amendment-002 signature, and the records are otherwise complete (33 probes with all fields, summary agreeing with the records, no other error or skip). An exit of 1 without that record, that record without an exit of 1, or any other nonzero exit prevents PASS.
2. **Summarizer.** The stage table must have the exact header and exactly four fields per row; statuses are `PASS`, `FAIL` or `UNAVAILABLE` (the latter only for B7-04 and B7-08, the registered `PASS_OR_UNAVAILABLE` stages); anything else fails. Every stage, including those previously recorded with `-`, writes a record. A `PASS` row counts only when its record exists inside the run directory, parses strictly, names the same stage and the expected check, has no failures, and carries that check's passing status. PASS requires an established PASS for every mandatory stage; a missing stage gives INCOMPLETE; a malformed or inconsistent one gives FAIL.
3. **Identity evidence and sealing.** A mandatory stage **B8-IDENTITIES** builds `identities.json` and fails when any required identity is missing or inconsistent: candidate commit and tree (equal to the identity stage's), host, tool versions (each obtained by a successful command), the three kernel records, baseline and candidate distributions, wheel digests, and — for stages that ran — backend executables with provenance and the test browser. Generation failures are recorded as failures, never suppressed. After summarizing, the run is sealed: `SHA256SUMS` must cover the stage table, summary, identities, every stage record, every producer output and every log, with no unlisted file in those places; `finalize` verifies the seal and recomputes the summary from the stage table. The final exit is PASS 0 only when the summary is PASS and the seal verifies; a seal failure is FAIL 1.

## Registered negative controls (`correction-001/procedure-controls.sh`)

| ID | Fault | Expected exit |
|---|---|---|
| C-01 | candidate control harness exits 1 while its records read all PASS | 1 |
| C-02 | baseline probe harness exits 1 | 1 |
| C-03 | candidate probe harness exits 1 with only P-003 erroring with the registered signature (partial run) | 3 |
| C-04 | candidate probe harness exits 1, P-003 error with another signature | 1 |
| C-05 | candidate probe harness exits 1, a further probe also errors | 1 |
| C-06 | candidate probe records hold the P-003 error, harness exits 0 | 1 |
| C-07 | candidate probe harness exits 2 | 1 |
| C-08 | candidate probe harness exits 1, records incomplete (a probe lacks a field) | 1 |
| C-09 | versioned probe harness exits 1 with records as registered | 1 |
| C-10 | workspace verification exits 1 while its record reads identical | 1 |
| C-11 | backend discovery exits 1 | 1 |
| S-01 … S-13 | summarizer: unknown status; three-field row; altered header; PASS with `-`; PASS with absent record; record of another check; record status not passing; record of another stage; record path outside the run; UNAVAILABLE for a non-optional stage (1 each); UNAVAILABLE for B7-04 (3); all valid (0); B8-IDENTITIES absent (3) | as listed |
| I-01 | identity stage run without kernel records (partial run) | 1 |
| I-02 | identities: candidate head differs from the identity stage's record | 1 |
| E-01 … E-06 | finalize: a sealed file altered; an unlisted file added; manifest absent; a stage record omitted from the manifest; valid seal of a passing run (0); summary edited to contradict the stage table | 1, 1, 1, 1, 0, 1 |

The earlier procedure controls (`procedure-controls.sh`, 24) are re-run against the new candidate with expectations unchanged.
