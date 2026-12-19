# RLT-SDK-004A — Versioned semantic comparison policies (RV-DEV-006 proposal)

Status: **PROPOSAL (gate A05)**. Design only: no code, schema or test in the accepted lineage changes. Implementation belongs to a separately registered SDK-004C.

A research collaboration motivated this requirement. The design below is domain-neutral, uses synthetic fixtures only, and carries no research-specific logic, data or identity.

## 1. What exists today (inventory)

| Place | What it compares | How | Observed in the audit |
|---|---|---|---|
| `sdk/.../workspace/core.py` `_reconcile_one` | registered `expect` (native status and fields) vs the observed reading | `!=` plus a top-level `type(...) is type(...)` check; a missing field contradicts | top-level bool/int and missing fields contradict (P-024); a nested `false` equals an observed `0` (P-023) |
| `sdk/.../workspace/package.py` `_fields` (replay, impact) | developer vs reviewer stable fields | Python `!=`, missing field rendered as the text `"(absent)"` | `true` equals `1`, so a row is REPRODUCED beside two different stable digests (P-021); a missing field equals the text `"(absent)"` (P-022) |
| `ops.stable_digest`, `package._stable` | canonical JSON digest of `{native, **stable}` | byte identity of a canonical form | computed and reported, never reconciled with the field comparison |
| `src/rlt_rv/compare/registry.py` `strict_loads`; `workspace/_io.py` `parse` | parse-time integrity | duplicate keys, floats, NaN, depth refused | holds (P-005) |
| `rlt_rv/outcomes.py` | the outcome vocabulary | versioned, digest-pinned, historical versions kept | the model this proposal follows |

The comparison rule is code, with no identity of its own. A verdict therefore records neither which rule produced it nor whether a later rule would agree.

## 2. Principles

1. **Integrity first.** Inputs are parsed strictly and checked against their recorded digests before any comparison. An integrity failure ends the comparison as `NOT_COMPARABLE`; it is never a semantic difference and never equivalence.
2. **Three separate results.** Integrity (are these the recorded bytes?), byte identity (are the canonical forms equal?) and semantic equivalence (are they equal under policy P?) are reported side by side. Byte identity implies equivalence under every policy; equivalence never implies byte identity.
3. **Policies are registered data.** A policy is a document with an id, a semantic version and the SHA-256 of its canonical bytes, registered independently of the documents it compares and of the party whose results it judges.
4. **Strict typed comparators.** JSON types are distinct at every depth: `null`, missing, `false`, `0`, `""`, `[]` and `{}` are seven different values. No in-band sentinels.
5. **Explicit coverage.** Every field is compared, ignored with a stated reason, or unknown. Unknown fields fail closed unless the policy says otherwise for that path.
6. **Raw observations stay as they are.** Comparison writes a new record. It never edits a native document, a stable reading or an earlier verdict.
7. **Verdicts keep their policy.** Each verdict names the policy identity and digest it was produced under; reading it later uses that version (as `outcomes.for_evidence` does).

## 3. Policy document — `rlt-rv/comparison-policy/1`

```json
{
  "format": "rlt-rv/comparison-policy/1",
  "id": "synthetic-inventory-stable",
  "version": "1.0.0",
  "applies_to": {"document": "rlt-ws/stable-reading", "workflow": "RLT-OP-005"},
  "unknown_fields": "fail",
  "fields": [
    {"path": "native", "type": "enum", "values": ["INVENTORY_COMPLETE", "INVENTORY_INCOMPLETE", "INVENTORY_ALTERED"], "presence": "required", "comparator": "exact"},
    {"path": "artifact:*", "type": "enum", "values": ["MATCH", "MISSING", "MISMATCH"], "presence": "required", "comparator": "exact"},
    {"path": "checksums", "type": "object|null", "presence": "required", "comparator": "exact"},
    {"path": "checksums.verified", "type": "list<string>", "comparator": "set"},
    {"path": "checksums.unparsed_lines", "type": "int", "comparator": "exact"},
    {"path": "saved_result:*", "type": "enum", "values": ["CONSISTENT", "INCONSISTENT", "NOT_CHECKED"], "presence": "optional", "comparator": "exact"}
  ],
  "ignored": [{"path": "host.*", "reason": "host-dependent, reported never judged"}]
}
```

- **Types:** `null`, `bool`, `int`, `string`, `enum`, `digest` (64 lowercase hex), `list<T>`, `object`, and unions written `A|B`. Floats stay excluded by the strict parser; a future numeric type with tolerance needs its own policy version and an explicit unit.
- **Presence:** `required` (missing is `MISSING_LEFT` / `MISSING_RIGHT`), `optional` (missing on both sides is equal; on one side is a difference), `forbidden`.
- **Comparators:** `exact` (type and value, recursively), `set` (lists compared as sets of exactly typed values; duplicates are a difference), `ordered` (element-wise exact), `ignore` (needs a reason; counted in coverage).
- **Identity:** `policy_sha256` = SHA-256 of the canonical JSON (sorted keys, no insignificant whitespace). A changed policy without a new version cannot load (as with `verification-outcomes`).
- **Registration:** policies live in a registry the comparing party controls (a workspace registration names them by id, version and digest); a package or a subject can never supply the policy that judges it.

## 4. Comparison record — `rlt-rv/comparison-result/1`

```json
{
  "format": "rlt-rv/comparison-result/1",
  "policy": {"id": "synthetic-inventory-stable", "version": "1.0.0", "sha256": "<64 hex>"},
  "inputs": {"left": {"sha256": "<64 hex>", "integrity": "MATCH"}, "right": {"sha256": "<64 hex>", "integrity": "MATCH"}},
  "byte_identical": false,
  "fields": [
    {"path": "native", "status": "EQUAL"},
    {"path": "checksums.unparsed_lines", "status": "TYPE_MISMATCH", "left": {"type": "int", "value": 0}, "right": {"type": "bool", "value": false}},
    {"path": "note", "status": "UNKNOWN_FIELD", "side": "right"}
  ],
  "coverage": {"compared": 5, "ignored": 1, "unknown": 1, "registered_paths_unmatched": []},
  "verdict": "DIFFERENT",
  "rule": "unknown field with unknown_fields=fail"
}
```

Field statuses: `EQUAL`, `DIFFERENT`, `TYPE_MISMATCH`, `MISSING_LEFT`, `MISSING_RIGHT`, `UNKNOWN_FIELD`, `IGNORED`.

Verdict, first match:

| Rule | When | Verdict |
|---|---|---|
| C1 | either input fails integrity (digest, strict parse) | `NOT_COMPARABLE` |
| C2 | byte identical | `EQUIVALENT` (all fields `EQUAL` by construction) |
| C3 | any `DIFFERENT`, `TYPE_MISMATCH`, `MISSING_*`, or `UNKNOWN_FIELD` under `fail` | `DIFFERENT` |
| C4 | a registered required path matched nothing on either side | `INCOMPLETE` |
| C5 | otherwise | `EQUIVALENT` |

The table is finite and first-match, so it can join `rlt_rv.semantics` and the kernel-checked formal artifacts in a later stage.

## 5. Integration points (for SDK-004C, not now)

- **Replay** (`package._fields`): each row cites the policy identity; `REPRODUCED` requires `EQUIVALENT`; the row also carries `byte_identical`. A row whose stable digests differ while the policy finds them equivalent says so explicitly.
- **Reconciliation** (`_reconcile_one`): registered `expect.fields` are compared under the registered policy (strict at every depth). The default policy for format 1 is the current behaviour, written down as `legacy-1.0.0`, so existing frozen workspaces recompute byte-for-byte.
- **Impact** (`package.impact`): the same comparator, with its identity recorded.
- **Re-evaluation:** applying a new policy to old evidence writes a new comparison record beside the old verdict. The old verdict, its policy identity and the raw observations stay untouched.

## 6. Synthetic fixture design

All fixtures are small JSON pairs with a policy; each states its expected verdict and field statuses. Positive fixtures must give `EQUIVALENT`; negative fixtures must give the stated non-equivalent verdict in both argument orders.

| ID | Left | Right | Policy detail | Expected |
|---|---|---|---|---|
| F01 | identical bytes | identical bytes | any | `EQUIVALENT`, `byte_identical` true |
| F02 | keys reordered, whitespace differs | — | exact | `EQUIVALENT`, `byte_identical` false |
| F03 | `{"verified":["a","b"]}` | `{"verified":["b","a"]}` | `set` | `EQUIVALENT` |
| F04 | same as F03 | same | `ordered` | `DIFFERENT` |
| F05 | `{"flag": true}` | `{"flag": 1}` | exact bool | `DIFFERENT` (`TYPE_MISMATCH`) — the P-021 case |
| F06 | `{"n": 0}` | `{"n": false}` | exact int | `DIFFERENT` (`TYPE_MISMATCH`) — the P-023 case |
| F07 | `{}` | `{"x": null}` | `x` required | `DIFFERENT` (`MISSING_LEFT`) |
| F08 | `{}` | `{"x": "(absent)"}` | `x` optional | `DIFFERENT` — the P-022 case |
| F09 | `{"x": null}` | `{"x": null}` | `x` type `string\|null` | `EQUIVALENT` |
| F10 | `{"a": 1}` | `{"a": 1, "b": 2}` | `unknown_fields: fail` | `DIFFERENT` (`UNKNOWN_FIELD`) |
| F11 | same as F10 | same | `b` ignored with reason | `EQUIVALENT`, coverage ignored 1 |
| F12 | `{"a":1,"a":2}` (duplicate key) | `{"a":2}` | any | `NOT_COMPARABLE` (strict parse) |
| F13 | valid document | document whose bytes differ from its recorded digest | any | `NOT_COMPARABLE` |
| F14 | `{"s":[1,1]}` | `{"s":[1]}` | `set` | `DIFFERENT` (duplicates are a difference) |
| F15 | `{"o":{"k":[true]}}` | `{"o":{"k":[1]}}` | exact, nested | `DIFFERENT` at path `o.k[0]` |
| F16 | document | same document | policy file edited without a new version | refused at load |
| F17 | evidence compared under `1.0.0` | re-read after `1.1.0` is published | — | the old verdict is read under `1.0.0`; a `1.1.0` comparison is a new record |
| F18 | registered path `c.d` present on neither side | — | `c.d` required | `INCOMPLETE` |
| F19 | `{"digest":"ABC…"}` (uppercase hex) | lowercase hex | `digest` type | `DIFFERENT` (`TYPE_MISMATCH`: left is outside the lowercase 64-hex type) |
| F20 | changed substantive observation (`native` differs) | — | exact | `DIFFERENT`; both raw observations retained unchanged |

Each fixture runs as a positive or negative control in both argument orders, and a mutation run (swap one comparator to Python `==`) must make F05, F06 and F08 fail.

## 7. Open choices for review

1. Whether `legacy-1.0.0` (today's behaviour, including its gaps) is written down as a policy so format-1 workspaces keep recomputing byte-for-byte, or whether format 1 is frozen and policies start with format 2.
2. Default for `unknown_fields`: `fail` everywhere, or `report` for host-dependent sub-trees named in `HOST_DEPENDENT`.
3. Where policies are registered: inside the workspace registration (digest-pinned) or in a separate policy registry referenced by digest.
4. Whether comparison verdicts join the kernel-checked formal tables (`formal/rlt`) in SDK-004C or a later stage.
5. Whether `set` comparison of lists that carry duplicates should be offered as a distinct `multiset` comparator.
