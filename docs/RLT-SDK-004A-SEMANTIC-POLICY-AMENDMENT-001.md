# RLT-SDK-004A — Semantic comparison policy proposal, amendment 001

Status: **PROPOSAL AMENDMENT**, recorded with [addendum 001](RLT-SDK-004A-ADDENDUM-001.md). It amends [the original proposal](RLT-SDK-004A-SEMANTIC-POLICY-PROPOSAL.md), which stays as published at `dac176e`. Where the two differ, this amendment governs. Design only; nothing is implemented.

## Correction

The original proposal let byte identity decide equivalence: principle 2 said byte identity implies equivalence under every policy, and verdict rule C2 returned `EQUIVALENT` for byte-identical inputs before any type, coverage or required-path check. That rule lets two identical copies of an invalid document pass: a field of the wrong type, a missing required path or an unknown field under `unknown_fields: fail` would all be reported `EQUIVALENT`, provided both sides carry the same bytes. Identity shows that two inputs agree with each other; it says nothing about whether either conforms to the registered policy.

The amendment withdraws original principle 2, original rule C2 and fixture F01's stated expectation, and replaces them as below.

## Three identities, kept apart

| Identity | Definition | Established by | Shows |
|---|---|---|---|
| **Raw byte identity** | SHA-256 of the exact stored bytes are equal | hashing the files as stored, before parsing | the two files are the same bytes |
| **Canonical representation identity** | SHA-256 of the canonical form of the strictly parsed document are equal | strict parse, then canonical serialization under a named, versioned canonicalization (`canonicalization: {id, version}` in the policy) | the two documents have the same parsed content under that canonicalization; key order and insignificant whitespace may differ |
| **Semantic equivalence under policy P** | every registered field compares equal under P's typed comparators, with full coverage | the verdict table below | the documents agree on what P registers |

Raw identity implies canonical identity only when both inputs also pass the strict parse; canonical identity implies neither raw identity nor conformance to a policy. Canonicalization performs no Unicode normalization, number rewriting or key-case folding: such transformations would make different strings equal and need a canonicalization version of their own. Both identity results are always reported as observations (`raw_byte_identical`, `canonical_identical`, with the canonicalization id); neither is a verdict rule.

## Amended verdict table

First match. Every rule from V2 onward is evaluated on each side separately before any comparison of values; identity can shorten the value comparison (identical canonical forms give `EQUAL` for every compared field) and can skip none of the checks.

| Rule | When | Verdict |
|---|---|---|
| V1 | either input fails integrity: recorded digest, strict parse (duplicate keys, floats, depth, encoding) | `NOT_COMPARABLE` |
| V2 | either input fails the policy's type validation at any registered path (type, enum, digest form, forbidden path) | `INVALID` (naming side and path) |
| V3 | either input lacks a `required` path, or carries an unknown field under `unknown_fields: fail` | `INCOMPLETE` (naming side and path) |
| V4 | any registered field `DIFFERENT`, `TYPE_MISMATCH` (union types), `MISSING_LEFT` or `MISSING_RIGHT` (optional paths) | `DIFFERENT` |
| V5 | otherwise: every registered path checked, every field `EQUAL` or `IGNORED` with a reason | `EQUIVALENT` |

`EQUIVALENT` therefore always means: both sides intact, both conform to P, coverage complete, values equal. The comparison record adds `"identities": {"raw_byte_identical": bool, "canonical_identical": bool, "canonicalization": {"id", "version"}}` beside `verdict`, and `"validation": {"left": [...], "right": [...]}` listing every V2/V3 finding per side.

## Amended and added fixtures

| ID | Inputs | Policy detail | Expected |
|---|---|---|---|
| F01 (amended) | identical bytes, both conforming | any | `EQUIVALENT`; `raw_byte_identical` true, `canonical_identical` true |
| F02 (clarified) | same content, keys reordered and whitespace differing | exact | `EQUIVALENT`; `raw_byte_identical` false, `canonical_identical` true |
| F21 | identical bytes, both `{"n": true}` | `n` type `int` | `INVALID` (both sides, path `n`) — identity does not rescue a type error |
| F22 | identical bytes, both `{}` | `n` required | `INCOMPLETE` (both sides) — identity does not satisfy a required path |
| F23 | identical bytes, both `{"a":1,"z":2}` | `unknown_fields: fail`, `z` unregistered | `INCOMPLETE` — identity does not cover an unknown field |
| F24 | identical bytes containing a duplicated key | any | `NOT_COMPARABLE` — raw identity of a malformed document is no comparison |
| F25 | identical bytes, both `{"d": "ABC…"}` (uppercase hex) | `d` type `digest` | `INVALID` |
| F26 | `"\u00e9"` (precomposed é) vs `"e\u0301"` (decomposed) | exact, default canonicalization | `DIFFERENT`; `canonical_identical` false (no Unicode normalization) |
| F27 | identical bytes, both conforming, one registered path `ignored` | `ignore` with reason | `EQUIVALENT`; coverage lists the ignored path |
| F28 | a policy whose canonicalization id or version is unknown | — | refused at policy load |

F21–F25 are mandatory negative controls for any implementation: each must fail with the comparator replaced by a shortcut that returns `EQUIVALENT` on raw or canonical identity (mutation check).

## Unchanged

Everything else in the original proposal stands: integrity first, registered and digest-pinned policies, strict typed comparators at every depth, per-field records, raw observations and prior verdicts preserved under their original policy identity, fixtures F03–F20, and the five open choices. One open choice is added:

6. Whether `INVALID` and `INCOMPLETE` stay separate verdicts or fold into a single non-equivalent verdict with typed reasons; this amendment keeps them separate so a registration error is distinguishable from a coverage gap.
