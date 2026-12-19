# RLT-SDK-004C — Supplement 001: exact contract, registered before implementation

Registered 2026-12-19 on branch `rlt-sdk-004c-semantic`, as gate C0 of [the SDK-004C registration](RLT-SDK-004C-REGISTRATION.md) (`c19f3759`). It fixes formats, the policy grammar, the canonicalization, verdict and exit mappings, the interface and the control roster before any code changes. Machine-readable parts:

| File | Holds |
|---|---|
| `docs/evidence/rlt-sdk-004c/controls-roster.json` (`483abf44…78fa`; `2a547435…9b1e` after amendment 001) | 106 controls with exact fixture bytes and expected baseline and candidate outcomes, 4 versioned probes, 8 mutants |
| `docs/evidence/rlt-sdk-004c/registered/policies/*.json` | the seven built-in policies, exact bytes (digests in §3.4) |
| `docs/evidence/rlt-sdk-004c/registered/make-policies.py`, `make-roster.py` | the generators of both |

Everything here is domain-neutral SDK engineering on synthetic fixtures. No research repository, collaboration or external service is a build, test or runtime dependency.

## 0. Baseline, ancestry and scope

- Software baseline: `d620b0badf15be5f614a8456dcaad881ba2bc4e8` (SDK-004B Correction 001), distributions rlt-rv `0.4.0+sdk004b`, rlt-sdk `0.1.0.dev4`, rlt-studio `0.1.0.dev2`. Independent acceptance record at `d9a82303` (operator-reported 25/25 PASS, seal VERIFIED; first failed run kept; no cross-machine byte-identity claim).
- Branch base `c19f3759` (registration), descending from `d9a82303`, `d3443435` and `d620b0b`.
- Selected findings: P-018 (current failed attempt hidden), P-021, P-022, P-023 (typed comparison, missing-field sentinel). The five 004B corrections (B1 strict JSON, B2 roster binding, B3 interrupted RLT-RV runs, B4 `--verdict-exit`, B5 SDK verdict checks) are left as they are; their files stay unchanged.
- All new behaviour lives in the SDK workspace layer (`sdk/src/rlt_sdk/workspace/`). RLT-RV code is unchanged apart from its version label. Studio code is unchanged apart from its version label; it reads the new records through the keys it already uses.

### Decisions taken where the registration left a choice

Each one is recorded here, so none is a silent redefinition. The operator may amend any of them before acceptance; a change would be registered as a supplement amendment and the affected controls re-run.

| # | Choice | Decision |
|---|---|---|
| D1 | How a workspace opts in | Registration format `rlt-ws/registration/2`; format 1 keeps its legacy rules in full |
| D2 | Where policies live | A built-in registry shipped with the SDK (digests pinned in code) plus an optional operator registry directory; never inside the workspace or package being judged |
| D3 | Policy byte form | The stored bytes must equal the policy's canonical serialization, so the raw digest and the canonical digest of a policy coincide |
| D4 | Path grammar | Rule paths are JSON arrays of segments (no escaping needed); findings use RFC 6901 JSON Pointers |
| D5 | Reconciliation comparison | Expectation mode: the registered fields are compared under the policy; the full observation is still validated |
| D6 | Status vocabulary of reconciliation/2 | SATISFIED, CONTRADICTED, UNRESOLVED as before, each with a typed class; exits 0, 1, 3 as before |
| D7 | Disagreeing definite attempts | UNRESOLVED (class ATTEMPTS_DISAGREE), judged under the policy |
| D8 | INVALID in replay | Row and overall status INVALID, exit 1 |
| D9 | Interrupted attempts | Registration/2 executions write an attempt marker first; an interrupted run names the run it would have been and what it selected |
| D10 | Mixed-format impact | Refused (FORMAT_MIXED); re-evaluation is the bridge |

## 1. Formats

New formats; every format-1 schema file stays byte-identical.

| Format | Where | Notes |
|---|---|---|
| `rlt-sdk/comparison-policy/1` | registry files | §3 |
| `rlt-sdk/comparison/1` | embedded in the records below | §5 |
| `rlt-ws/registration/2` | `specification/registration.json` | registration/1 plus required `policies`: array (≥1) of `{id, version, sha256}` |
| `rlt-ws/attempt/1` | `evidence/<run>/attempt.json` while a registration/2 run is in progress; removed before the run is recorded | `{format, run, selected, started}` |
| `rlt-ws/reconciliation/2` | `results/` | §6 |
| `rlt-ws/report/2` | `reports/report.json` | report/1 plus `policies`, `legacy_limitations: null`, row keys of §6 |
| `rlt-ws/replay/2` | `replay.json` | §7 |
| `rlt-ws/impact/2` | returned and printed | §7 |
| `rlt-ws/reevaluation/1` | a file the operator names, outside the workspace | §8 |

Unchanged for registration/2 workspaces: `workspace/1`, `event/1`, `procedures/1`, `run/1`, `execution/1`, `freeze/1`, `package/1`. The policy identities reach the freeze through the reconciliation/2 digest it already binds.

A workspace is registration/2 exactly when its registration's `format` says so. Every format-1 code path (reconciliation, report, replay, impact, interrupted-run handling) runs unchanged for registration/1.

## 2. Canonicalization

One registered canonicalization, `{"id": "rlt-sdk/json-canonical", "version": "1"}`: the strictly parsed value serialized as JSON with object keys sorted by Unicode code point, separators `,` and `:` with no whitespace, non-ASCII characters written as themselves, integers in decimal, UTF-8. Identical to the SDK's existing `canonical()`. No Unicode normalization, number rewriting or case folding. Strict parsing precedes it: duplicate keys, floats, NaN, invalid UTF-8, unpaired surrogates and nesting deeper than 64 levels are refused. Any other id or version is refused (POLICY_CANONICALIZATION_UNKNOWN).

## 3. Comparison policies

### 3.1 Document

```json
{"format": "rlt-sdk/comparison-policy/1", "id": "…", "version": "MAJOR.MINOR.PATCH",
 "applies_to": {"document": "…", "kind": "…"}, "canonicalization": {"id": "rlt-sdk/json-canonical", "version": "1"},
 "unknown_fields": "fail", "description": "…", "rules": [ … ]}
```

- Keys exactly these (`description` and `applies_to.kind` optional); any other key is POLICY_MALFORMED.
- `id`: `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`. `version`: `\d+\.\d+\.\d+` with no leading zeros.
- `unknown_fields`: only `"fail"`. A field reached by no rule makes its side INCOMPLETE (UNKNOWN_FIELD). The only exemption is an explicit `ignore` rule with a reason; there is no generic host-field exemption.
- Identity: `sha256` of the stored bytes, which must equal the canonical serialization (D3); otherwise POLICY_MALFORMED.
- Policies are data. No expression, code, regular expression or comparator name outside the finite list below is accepted.

### 3.2 Rules

```
rule      := typed | forbidden | ignore
typed     := {"path": PATH, "presence": "required"|"optional", "type": TYPE, "comparator": "exact"|"ordered"|"set" [, "duplicates": "invalid"|"different"]}
forbidden := {"path": PATH, "presence": "forbidden"}                     (a value at PATH makes its side INVALID)
ignore    := {"path": PATH, "comparator": "ignore", "reason": TEXT}      (value kept, never compared; counted)
PATH      := [SEG, …] (length ≥ 1)
SEG       := "exact key" | {"prefix": "text"} | {"any": true}
TYPE      := {"kind": "null"|"bool"|"int"|"string"|"digest"|"object"|"json"}
           | {"kind": "enum", "values": ["text", …]}          (non-empty, distinct)
           | {"kind": "list", "items": TYPE}
           | {"kind": "union", "of": [TYPE, TYPE, …]}          (≥ 2 members, distinct kinds, no union inside a union, at most one list)
```

- `bool` is `true`/`false` only; `int` is a JSON integer and never a boolean; `digest` is a string of 64 lowercase hexadecimal characters; `object` is any object (compared exactly, recursively, unless child rules govern it); `json` is any strictly parsed value compared exactly, recursively. There is no float kind (pending a separately registered numeric policy).
- `ordered` and `set` need a `list` type (or a union whose list member is the compared value); `set` needs `duplicates`. `exact` on a list means element-wise in order. With `duplicates: "invalid"` a repeated element makes that side INVALID (DUPLICATE_IN_SET); with `"different"` it is a definitive difference (finding DIFFERENT). Sets are never deduplicated silently. Multiset and tolerance comparators are deferred.
- Wildcard segments (`prefix`, `any`) take presence `optional` or `forbidden`, never `required`.
- Children: a rule whose path has length n > 1 needs a rule with path[:n−1] (the parent). The parent must be typed with kind `object` or a union containing `object`, comparator `exact`. Child rules apply when the parent's value is an object; when children exist, every key of that object must match a child rule, else UNKNOWN_FIELD. An `object` rule without children covers its subtree whole.
- Matching at one level, for a concrete key: an exact-key rule; else the rule with the longest matching prefix; else an `any` rule; else unknown. Two rules with equal paths (including equal prefixes) are POLICY_MALFORMED. List elements are not addressed by rules; the list rule's type and comparator govern them.

### 3.3 Registries and authority

- Built-in registry: `rlt_sdk/workspace/policies/`, one file per policy named `<id>@<version>.json`, digests pinned in `rlt_sdk.workspace.semantic.BUILTIN`. An altered built-in file is refused (POLICY_DIGEST_MISMATCH).
- Operator registry: a directory the operator names (`policy_registry=` / `--policy-registry`). It may hold only regular files named `<id>@<version>.json` whose content carries that id and version (POLICY_MALFORMED otherwise); anything else, including a link or a subdirectory, is POLICY_REGISTRY_MALFORMED. The same id@version in both registries must have identical bytes (POLICY_CONFLICT otherwise).
- Independence: the operator registry must lie outside the workspace being judged and, in a replay, outside the package or frozen workspace under review and outside the replay directory (POLICY_NOT_INDEPENDENT). A package may carry policy bytes as an ordinary artifact; they are never consulted.
- Registration/2 names policies by `{id, version, sha256}`. Each reference must resolve (POLICY_UNREGISTERED) to bytes with that digest (POLICY_DIGEST_MISMATCH). `applies_to` must be `{"document": "rlt-sdk/stable-reading/1", "kind": K}` (POLICY_NOT_APPLICABLE). Every workflow kind the registration uses has exactly one listed policy (POLICY_MISSING, POLICY_AMBIGUOUS). These refusals happen at registration and whenever the reconciliation is recomputed (verify, freeze, report, export, replay), always against the registry of whoever runs the step: in a replay, the reviewer's.
- Each registered expectation `{"native": …, **fields}` is validated under its kind's policy at registration: every path must reach a typed rule, values must conform (the full value, required children included), and an expectation on an ignored path is refused. Failure: INVALID_EXPECTATION.

### 3.4 Built-in policies (version 1.0.0)

Document `rlt-sdk/stable-reading/1` = `{"native": <native status>, **<stable fields>}` of one reading. Each policy types `native` as the kind's definite statuses and every stable field the SDK's reading emits; full text in the registered files.

| id | kind | sha256 |
|---|---|---|
| rlt-sdk.stable.op-001 | RLT-OP-001 | `c8b58736498134dff59ec246be1390ca9f3d6abe1bb8b18f876f4a1d7b3dd269` |
| rlt-sdk.stable.op-002 | RLT-OP-002 | `520b11ba413ba39d2d3c26bcae59ce821b1dd86224e05e1c9808896c68ae1b36` |
| rlt-sdk.stable.op-003-verify | RLT-OP-003-verify | `7a485595642909098030e8bcbf4c9080913f2efcf8bf3beadb359399c83f900f` |
| rlt-sdk.stable.op-003-compare | RLT-OP-003-compare | `867a2650a13711dd684872f6a78b364a1c803f8c5052d6d7abdeda467cbd4264` |
| rlt-sdk.stable.op-003-correspond | RLT-OP-003-correspond | `c91d1eb0bbc5cd7f0056a2fcf9eb1d974258ff1fc5207bdeddcb46420c1fb143` |
| rlt-sdk.stable.op-004 | RLT-OP-004 | `aa179df58ec8dbf5184b7c2f545452b1e086f4abfc3268c311b573ee477fe7df` |
| rlt-sdk.stable.op-005 | RLT-OP-005 | `f24a1f2a3b606a335302b55bb1c2adabe162770674cdbd24b6bd6a68d0669a63` |

Lists of distinct names (cases, controls, files, declarations, checksum entries) are `set` with `duplicates: "invalid"`; ordered readings (open obligations, case observation pairs, axioms) are `ordered`/`exact`. The shipped files must be byte-identical to the registered ones (checked by the acceptance procedure).

## 4. Comparison and verdicts

`compare(policy, left, right, mode)` takes two inputs, each either exact stored bytes (with an optional recorded SHA-256) or a derived projection (an already validated document plus a description of its source). Per side, in this order and before any value comparison:

1. Integrity: recorded digest against the bytes (if given); strict parse (bytes only). A failure ends with NOT_COMPARABLE.
2. Validation under the policy: types, enumerations, digest form, forbidden paths, set duplicates under `invalid` (INVALID findings); required paths, unknown fields (INCOMPLETE findings). Both sides are always validated.
3. Values (only when no V1–V3 finding): each rule-governed path compared with its comparator.

| Rule | When (first match) | Verdict |
|---|---|---|
| V1 | either input fails integrity | NOT_COMPARABLE |
| V2 | either side has a TYPE_INVALID, FORBIDDEN_PRESENT or DUPLICATE_IN_SET finding | INVALID |
| V3 | either side has a REQUIRED_MISSING or UNKNOWN_FIELD finding | INCOMPLETE |
| V4 | any finding DIFFERENT, TYPE_MISMATCH, MISSING_LEFT or MISSING_RIGHT | DIFFERENT |
| V5 | otherwise | EQUIVALENT |

- Raw byte identity and canonical identity are reported as observations and never decide a verdict. For a derived projection, `raw` is `{"available": false, "sha256": null, "boundary": "<text>"}` and `raw_byte_identical` is null.
- Findings (value comparison): EQUAL, DIFFERENT, TYPE_MISMATCH (both values valid, different JSON kinds, e.g. union members or inside `json`/`object` subtrees), MISSING_LEFT, MISSING_RIGHT, IGNORED, and in expectation mode NOT_REGISTERED (an observed path the expectation does not register; validated, not compared). Validation findings: TYPE_INVALID, FORBIDDEN_PRESENT, DUPLICATE_IN_SET, REQUIRED_MISSING, UNKNOWN_FIELD, each with side and pointer.
- Exact comparison is recursive and typed at every depth: `null`, missing, `false`, `0`, `""`, `[]`, `{}` are different; booleans never equal integers; there is no in-band missing sentinel.
- Deterministic: findings sorted by pointer, then status; the record is canonical JSON; swapping the inputs swaps sides (MISSING_LEFT ↔ MISSING_RIGHT, left ↔ right) and leaves the verdict unchanged.
- Inputs are never modified; ignored and unregistered values are reported by pointer only.

Expectation mode (reconciliation): left is the registered expectation (partial: only its top-level keys are compared; each value is complete), right the observation (validated in full). A registered path missing from the observation is REQUIRED_MISSING when the rule is required (INCOMPLETE) and MISSING_RIGHT when optional (DIFFERENT).

## 5. Comparison record `rlt-sdk/comparison/1`

```json
{"format": "rlt-sdk/comparison/1", "mode": "symmetric"|"expectation",
 "policy": {"id", "version", "sha256"}, "canonicalization": {"id", "version"},
 "inputs": {"left": INPUT, "right": INPUT},
 "identities": {"raw_byte_identical": true|false|null, "canonical_identical": true|false|null},
 "validation": {"left": [{"pointer", "code", "rule"}], "right": […]},
 "findings": [{"pointer", "status", "rule", "left"?, "right"?}],
 "coverage": {"paths": n, "compared": n, "ignored": n, "unknown": n, "not_registered": n, "ignored_paths": […], "unmatched_rules": [rule index, …]},
 "verdict": "…", "rule": "V1".."V5", "reason": "…"}
INPUT := {"label", "integrity": "MATCH"|"FAILED"|"NOT_RECORDED", "detail", "canonical_sha256"|null,
          "raw": {"available", "sha256", "boundary"}, "source": {…}}
```

A value in a finding is `{"kind", "value"}`, or `{"kind", "sha256", "bytes"}` when its canonical form exceeds 4096 bytes. `rule` is the index of the governing rule, null for an unknown field. `coverage.paths` = compared + ignored + unknown + not_registered.

## 6. Reconciliation/2 and the current attempt

Per obligation, from its recorded attempts (oldest first) and the interrupted attempts that selected it:

- **current attempt**: the most recent one, recorded or interrupted (§6.1);
- **last definite observation**: the most recent COMPLETED attempt whose native status is definite for the kind (may be the current one), kept intact and identifiable;
- **present acceptance**: decided from the current attempt only.

| Class (first match) | When | Status |
|---|---|---|
| NOT_ATTEMPTED | no attempt, recorded or interrupted (reason names whether it was ever selected) | UNRESOLVED |
| CURRENT_ATTEMPT_UNSUCCESSFUL | current attempt ERROR, TIMEOUT, UNAVAILABLE, NOT_RUN, INTERRUPTED, or COMPLETED with a non-definite native status | UNRESOLVED |
| NOT_COMPARABLE | the current reading contradicts its record or native document | UNRESOLVED |
| ATTEMPTS_DISAGREE | an earlier definite attempt is not EQUIVALENT to the current one under the policy | UNRESOLVED |
| STALE | the current attempt was recorded for another registration, obligation digest or input bytes | UNRESOLVED |
| OBSERVATION_INVALID | expectation-mode verdict INVALID | UNRESOLVED |
| OBSERVATION_INCOMPLETE | verdict INCOMPLETE (or NOT_COMPARABLE) | UNRESOLVED |
| CURRENT_DEFINITE_DIFFERENT | verdict DIFFERENT | CONTRADICTED |
| CURRENT_DEFINITE_EQUIVALENT | verdict EQUIVALENT | SATISFIED |

A process failure never becomes CONTRADICTED and never erases an earlier success: the retained observation, its run and its comparison are shown beside the unsuccessful current attempt and its reason. Overall, over required obligations: any CONTRADICTED → OBLIGATIONS_CONTRADICTED (exit 1), else any UNRESOLVED → OBLIGATIONS_UNRESOLVED (3), else OBLIGATIONS_SATISFIED (0) — the format-1 mapping.

Row keys: all reconciliation/1 row keys, with `execution` = the current attempt's execution (`status` may also be INTERRUPTED), `native`/`stable`/`run` = the reading shown (the current attempt's if definite, else the last definite observation's, else the current one's), `test_obligation` = `{status, class, reasons}`, plus `policy`, `comparison` (the expectation-mode record, or null when no comparison ran), `current_attempt` = `{run, execution, detail, native, interrupted}` or null, `last_definite` = `{run, native, stable_sha256, comparison_verdict}` or null, and `attempts` entries with `interrupted` (bool). Top level: reconciliation/1 keys plus `policies` (`[{id, version, sha256, kind, registry: "builtin"|"operator"}]`), `canonicalization`, `interrupted` (`[{name, would_be_run, selected}]`) and `overall.coverage` (`{required, current_definite, current_unsuccessful, not_attempted, attempts_disagree, stale, not_comparable, observation_invalid, observation_incomplete, retained_definite_not_current}`, each a list of ids except `required`).

### 6.1 Interrupted attempts (registration/2 only)

`execute` writes `attempt.json` (`rlt-ws/attempt/1`: run name, selected obligations, start time) into its private directory before running anything and removes it just before the run is recorded. A run directory left unrecorded is renamed `interrupted-NNNN` as before; its marker (or, for a completed but unrecorded run, its `run.json`) gives the run it would have been and what it selected. An interrupted attempt with would-be run N is newer than recorded runs numbered below N and older than recorded runs numbered N or above (the rename always precedes the next run). A directory without a marker never started an attempt and affects no obligation; it is listed.

## 7. Replay/2 and impact/2

Replay compares, for each obligation in scope with definite developer and reviewer outcomes, the two `rlt-sdk/stable-reading/1` documents in symmetric mode under the registration's policy for its kind, resolved in the reviewer's registry. Both inputs are derived projections; their sources (run, native.json digest, stable digest) are named.

| Comparison verdict | Row status |
|---|---|
| EQUIVALENT | REPRODUCED |
| DIFFERENT | DIFFERS |
| INVALID | INVALID |
| INCOMPLETE | INCOMPLETE |
| NOT_COMPARABLE, or no definite outcome on either side | NOT_COMPARABLE |
| outside the review scope | OUT_OF_SCOPE |

Overall (first match): any DIFFERS → DIFFERS (exit 1); any INVALID → INVALID (exit 1); a required row not REPRODUCED, or an incomplete scope → INCOMPLETE (exit 3); else REPRODUCED with the reviewer's reconciliation exit. A reviewer contradiction forces exit 1, as in format 1. Rows keep `differences` (`[{field: <pointer>, developer, reviewer}]`), `developer`, `reviewer`, `reason`, and add `comparison` and `policy`. Top level adds `policies` and `registry: {"builtin": true, "operator": <path or null>}`.

Impact/2 compares the two workspaces' current definite readings per obligation in symmetric mode: `outcomes` = `{changed, unchanged, not_comparable, invalid, incomplete}`, each changed entry with `fields` (pointers, before, after) and `comparison`. Impact between a registration/1 and a registration/2 workspace is FORMAT_MIXED.

## 8. Re-evaluation (non-mutating)

`reevaluate(workspace, out, *, policies, policy_registry=None)` and `rlt-sdk workspace reevaluate DIR --policy ID@VERSION=SHA256 … --out FILE [--policy-registry DIR]` apply the §6 rules, under the named policies, to the evidence on disk and write `rlt-ws/reevaluation/1` to FILE (outside the workspace; an existing file is never replaced). Nothing in the workspace changes: no event, no file. The record names the workspace (registration digest, format), the recorded reconciliation (path, digest, format, per-obligation status) when it is current, the policies applied, and per obligation the re-evaluated status, class and comparison. Expectations the new policy refuses are reported per obligation (INVALID_EXPECTATION), not refused as a whole. Exit: 0 written, 2 refused. It works for format-1 and registration/2 workspaces alike; it is the only bridge from old evidence to a new policy (no automatic migration).

## 9. Legacy format 1 (kept as historical behaviour)

Format-1 records (registration, evidence, reconciliation, report, freeze, package, replay, impact) stay readable and are recomputed under the rules that created them, byte for byte; their digests are never reinterpreted. Known limitations of format 1, kept and documented (also as `rlt_sdk.workspace.model.LEGACY_LIMITATIONS`, cited in every reevaluation record):

1. Reconciliation checks registered field types at the top level only; nested booleans equal integers (P-023).
2. Replay and impact compare stable fields with Python equality and render a missing field as the text `(absent)` (P-021, P-022).
3. A later failed, timed-out or interrupted attempt leaves an earlier definite result SATISFIED with exit 0 (P-018).
4. No comparison policy identity is recorded; raw, canonical and semantic identity are not distinguished.

## 10. Interface contract

Python (additive): `Workspace(path, policy_registry=None)`, `Workspace.register(…, policy_registry=None)`, `replay(…, policy_registry=None)`, `impact(before, after, policy_registry=None)`, `reevaluate(…)`, module `rlt_sdk.workspace.semantic` (`canonicalization`, `load_policy`, `Registry`, `compare`, `BUILTIN`). CLI (additive): `--policy-registry DIR` on every `rlt-sdk workspace` subcommand; new `rlt-sdk workspace reevaluate`. Exit codes unchanged (0, 1, 2 refused, 3, 64 usage). Studio: no interface change; it uses the built-in registry and displays registration/2 records through the keys it already reads; a registration naming a policy outside the built-in registry is refused with POLICY_UNREGISTERED.

Versions: rlt-rv `0.4.0+sdk004c`, rlt-sdk `0.1.0.dev5` (depends on rlt-rv `==0.4.0+sdk004c`), rlt-studio `0.1.0.dev3` (depends on rlt-sdk `==0.1.0.dev5`). No publication, installation outside throwaway environments, deployment or merge.

## 11. Change boundary

May change: `sdk/src/rlt_sdk/workspace/{__init__,core,model,package,render,cli,semantic}.py`, new `sdk/src/rlt_sdk/workspace/schemas/*-2.schema.json`, `attempt-1`, `reevaluation-1`, `comparison-1`, `comparison-policy-1` schemas, `sdk/src/rlt_sdk/workspace/policies/`, version labels (`src/rlt_rv/__init__.py`, `pyproject.toml`, `sdk/pyproject.toml`, `sdk/src/rlt_sdk/_pins.py`, `studio/pyproject.toml`, `studio/src/rlt_studio/__init__.py`), package-data declarations, new tests (`sdk/tests/test_sdk004c.py`, `studio/tests/test_sdk004c.py`) and version assertions in existing tests, `scripts/sdk004c-acceptance.sh`, `docs/RLT-SDK-004C-*`, `docs/evidence/rlt-sdk-004c/`. Everything else stays byte-identical, in particular: `formal/`, `spec/`, `examples/`, `backends/`, `src/rlt_rv/` (except the version line), every format-1 schema, `sdk/src/rlt_sdk/workspace/{ops,_io,examples}.py`, the Studio sources and static files, earlier evidence and acceptance scripts, `docs/DECISION_TABLE.md`, the RLT kernel pins and specification 1.0.0. An unexpected change needs a registered amendment before further test runs; failed runs are kept.

## 12. Controls and gates

The roster lists every control with its expected outcome. Summary:

| Group | IDs | Candidate | Baseline (d620b0b) |
|---|---|---|---|
| Fixtures (symmetric fixtures in both orders, twice for determinism) | F01–F15, F18–F27, X01–X08, X10, X11, X11B, X18, X20–X23 (41) | registered verdicts and findings | UNSUPPORTED |
| Policy refusals | F16, F28, F28B, X09, X09B, X12, X12B, X13, X14, X14B, X15, X16–X16E, X17 (17) | registered refusal code | UNSUPPORTED |
| Authority | A01–A18, A07B (19) | registered code or ACCEPTED | UNSUPPORTED |
| Current attempt | CA-01–CA-13 | registered statuses, classes, exits | UNSUPPORTED |
| Integration | I-01–I-09 | as described | UNSUPPORTED |
| Legacy | L-01–L-07 | equal to the baseline | legacy behaviour |
| Versioned probes | P-018/004C-1, P-021/004C-1, P-022/004C-1, P-023/004C-1 | HANDLED | UNSUPPORTED_OPTION |
| Original audit probes | 33 | classes equal to the baseline's (P-003 PROBE_ERROR with its registered signature on both) | as recorded by run 4 of 004B |
| Mutants | M01–M08 | each makes its listed controls fail | — |

Amended F01–F20 expectations (original documents preserved in the 004A proposal): F01 (byte identity no longer a verdict rule), F05, F06, F19 (DIFFERENT → INVALID), F07, F10 (DIFFERENT → INCOMPLETE). F14 keeps DIFFERENT under the registered `duplicates: "different"` contract; X02 is the same input under `"invalid"`. F16 and F17 are workspace-level (A16/F16 policy refusals; I-06 re-evaluation).

Consolidated acceptance procedure `scripts/sdk004c-acceptance.sh`: stages C0-IDENTITY, C0-INVENTORIES, C0-KERNELS, C0-BASELINE-INSTALL, C0-BASELINE-PROBES, C0-BASELINE-CONTROLS, C0-REGISTERED-POLICIES, C6-CHANGED-FILES, C4-UNCHANGED, C6-WHEELS, C6-OFFLINE-INSTALL, C6-CLI, C1-C4-CANDIDATE-CONTROLS, C2-ORIGINAL-PROBES, C3-VERSIONED-PROBES, C4-REPLAY, C4-LEGACY-WORKSPACES, C4-LEGACY-CLI, C4-INTERFACES, C4-B1-B5, C5-MUTANTS, C6-RLTRV-SUITE, C6-SDK-SUITE, C6-STUDIO-SUITES, C6-BACKENDS-ABSENT, C6-BACKENDS-PRESENT (PASS or UNAVAILABLE), C6-BROWSER (PASS or UNAVAILABLE), C7-IDENTITIES; with the SDK-004B Correction 001 rules: every producer's exit status validated, strict stage table and records, mandatory identity evidence, sealed run verified by the finalizer. Procedure negative controls (producer exits, summarizer, identities, seal) are ported to the new stage roster. Historical acceptance procedures are not edited; 004B's own procedure is reproduced only at its pin, if at all.

## 13. Deferred

Multiset and numeric tolerance comparators, kernel-checked comparison decision tables, other coverage/correspondence work, backends, deployment, interface redesign, RV-DEV-008 author reading, RV-DEV-011 source anchors.

## Amendment 001 (2026-12-19, before any acceptance run)

Fixture X08 as registered at `534858e` wrote its forbidden rule as `{"path": ["secret"], "presence": "forbidden", "type": …, "comparator": "exact"}`, which §3.2 refuses (a forbidden rule has exactly a path and its presence). The first developer check of the fixtures against the comparator showed the contradiction. The grammar stands; the fixture's policy is corrected to `{"path": ["secret"], "presence": "forbidden"}`. Inputs and expected outcome (INVALID, left `/secret` FORBIDDEN_PRESENT) are unchanged; no other control changes. Roster digest: `483abf44…78fa` → `2a547435b36f3787fac67d59bff16ddbd86ca9a4fc276c70bf4ea039982a9b1e`. The original roster remains in history at `534858e`.

## Amendment 002 (2026-12-19, before any acceptance run)

§11 placed the new schema files in `sdk/src/rlt_sdk/workspace/schemas/`. The format-1 test `test_schemas_are_published_once` pins that directory to exactly the twelve format-1 schemas and to its mirror in `spec/workspace/`, which stays unchanged. Changing either would alter format-1 tests or the specification tree. The new schemas (`registration-2`, `attempt-1`, `reconciliation-2`, `report-2`, `replay-2`, `impact-2`, `reevaluation-1`, `comparison-1`, `comparison-policy-1`) therefore live in `sdk/src/rlt_sdk/workspace/schemas-2/`, which joins the change boundary; `schemas/` and `spec/` stay byte-identical. No format, control or expected outcome changes.
