# RLT-SDK-004C — Correction 001: intact null roots are policy-invalid, not integrity failures (registration)

Registered 2026-12-19, before any change to the code under test, on branch `rlt-sdk-004c-semantic` after the developer evidence commit `5e64ef7` for candidate `ad6d366`.

## Operator decisions

The operator accepted D1–D10 of [supplement 001](RLT-SDK-004C-SUPPLEMENT.md) as the registered design decisions, and asked for the investigation below before independent acceptance. Scope: this defect only. SDK-004D, Studio design and deployment are out of scope.

## Finding (reproduced on `ad6d366`)

`semantic._prepare()` returns `None` as the document both when an input fails preparation (digest mismatch, unparseable bytes) and when the bytes parse to the JSON value `null`. `compare()` then reads `None` as an integrity failure. For intact null documents it returns NOT_COMPARABLE under rule V1, although both inputs report integrity MATCH. Its reason names no side ("integrity failed on the  input"), and it withholds canonical identity:

| Input | Observed on `ad6d366` | Registered contract |
|---|---|---|
| `null` against `{"a":1}` | NOT_COMPARABLE, V1, integrity MATCH/MATCH, canonical identity null | INVALID (V2): the root is not an object (TYPE_INVALID at the root pointer); canonical identity false |
| `null` against `null` (same bytes) | NOT_COMPARABLE, V1, canonical identity null | INVALID (V2) on both sides; raw and canonical identity true |
| `null` against ` null\n` | NOT_COMPARABLE, V1, canonical identity null | INVALID (V2); raw identity false, canonical identity true |
| `null` with a mismatched recorded digest | NOT_COMPARABLE, V1, integrity FAILED/MATCH, reason names the left side | unchanged: this one is correct |

Reproduction: `docs/evidence/rlt-sdk-004c/correction-001/reproduction-ad6d366/` (registered controls run against the unchanged `ad6d366` code).

Reach: only inputs whose parsed root is `null`, i.e. callers of the comparator on raw bytes (`semantic.compare` with `semantic.raw`). Workspace reconciliation, replay, impact and re-evaluation always compare object projections, so no workspace verdict recorded by the candidate depended on this path. The misclassification erred toward NOT_COMPARABLE, never toward EQUIVALENT. It mislabelled a policy-validity failure as an integrity failure, gave a reason naming no side, and withheld the canonical identity observation.

## Controls registered before the correction

Roster `docs/evidence/rlt-sdk-004c/correction-001/controls-roster.json` (`df6bd046a93160154e5c480490f292b0095faa90d5b1c7ed0e95a85900330639`): the registered roster (`2a547435…9b1e`) with N01–N07 and M09 appended; every earlier entry is unchanged. Generator: `correction-001/make-roster.py`. Each fixture runs in both input orders and twice for determinism, as before, and additionally checks per-side integrity (in both orders), whether each side's canonical digest is reported, and which sides a NOT_COMPARABLE reason names.

| ID | Inputs (left, right) | Verdict | Raw / canonical identity | Integrity | Canonical digest reported | Further |
|---|---|---|---|---|---|---|
| N01 | `null`, `{"a":1}` | INVALID | false / false | MATCH, MATCH | both | left root TYPE_INVALID |
| N02 | `null`, same bytes | INVALID | true / true | MATCH, MATCH | both | both roots TYPE_INVALID |
| N03 | `null`, ` null\n` | INVALID | false / true | MATCH, MATCH | both | both roots TYPE_INVALID |
| N04 | `null` with recorded digest 0…0, `null` | NOT_COMPARABLE | true / null | FAILED, MATCH | right only | reason names left |
| N05 | `{"a":1}` and `{"a":1}`, both with recorded digest 0…0 | NOT_COMPARABLE | true / null | FAILED, FAILED | neither | reason names left and right |
| N06 | `nul` (unparseable), `null` | NOT_COMPARABLE | false / null | FAILED, MATCH | right only | reason names left |
| N07 | `[]`, same bytes | INVALID | true / true | MATCH, MATCH | both | both roots TYPE_INVALID |
| M09 | mutant: an intact null root treated as an integrity failure | — | — | — | — | must make N01, N02, N03 fail |

Policy for N01–N07: one required int at `a`. Baseline (`d620b0b`): every N control UNSUPPORTED, as for all new-contract controls. Before the correction, N01–N03 fail on `ad6d366` and N04–N07 pass (reproduction record).

## Correction scope

- Code: `sdk/src/rlt_sdk/workspace/semantic.py` only. Preparation reports admission explicitly, so a document's value never stands for an integrity outcome. V1 applies exactly when a side's integrity is FAILED, and its reason names each failed side. Canonical identity is reported whenever both sides are admitted, whatever their root value. An intact non-object root then meets validation, as any other value does: TYPE_INVALID at the root pointer, verdict INVALID.
- Tests: one test in `sdk/tests/test_sdk004c.py` (SDK suite 138 → 139).
- Procedure: `scripts/sdk004c-acceptance.sh` uses the correction-001 roster, harness, checker and mutants. Its new checks: the previous 004C evidence inventory (`5e64ef7`, `3a004850…6973`) still verifies; files changed since `ad6d366` lie inside this correction's boundary; the roster is the registered one plus exactly the appended controls.
- Unchanged: every other source file, schema, policy, format, version label, exit mapping and earlier control expectation. Distribution labels stay `0.4.0+sdk004c`, `0.1.0.dev5`, `0.1.0.dev3` (the earlier candidate was never accepted or published); the wheel digests tell the two builds apart.
- Preserved: candidate `ad6d366`, evidence commit `5e64ef7`, every file listed in `docs/evidence/rlt-sdk-004c/SHA256SUMS`, including the supplement, roster, harness, checker and runs 1–2.

The corrected candidate is pinned after a successful consolidated developer run and the procedure controls, then stops for independent acceptance.
