# RV-DEV-018 amendment 001: Lean 4.32.0-rc1 joins the table

2026-12-24. **Dan chose this resolution.** The [registration](RV-DEV-018-REGISTRATION.md) and its [controls](evidence/rv-dev-018/controls.json) stay byte-identical. Implementation is still not authorized: gate 1 stands.

## The conflict

- Rule 3 starts with Lean 4.35.0, 4.37.0 and 4.37.1, and rule 4 lets only `COMPLETE` support a pass.
- Control LC22 requires the accepted suites to keep their results.
- **The accepted `simple_add` fixtures come from Lean 4.32.0-rc1.** In five accepted RLT-RV test modules, traced here, every `VERIFIED_PASS` of the adapter rests on them. They would all become `UNRESOLVED`.

## The check that rule 3 asks for

[source-check.json](evidence/rv-dev-018/amendment-001/source-check.json) pins the Lean commit, the digests of the files read and what was found.

| Question | 4.32.0-rc1 against the other three |
|---|---|
| Constants the kernel builds a literal from | the same: `Nat.zero`, `Nat.succ`, `String.ofList`, `List.cons`, `List.nil`, `Char`, `Char.ofNat` |
| Type of a literal | the same: `Nat`, `String` |
| Code of the two expansions | the same, apart from the integer type of a loop counter |
| Commit named inside the fixture | the commit of the tag `v4.32.0-rc1` |

`List` and `Char` need no entry of their own: they follow from the type of `String.ofList`. `Nat.zero` and `Nat.succ` belong to the record of `Nat`.

## Change

The table is **4.32.0-rc1, 4.35.0, 4.37.0, 4.37.1**, compared as exact text.

| New control | Expected |
|---|---|
| LA01: `simple_add` from 4.32.0-rc1 | `VERIFIED_PASS`, `COMPLETE` |
| LA02: `4.32.0`, `4.32.0-rc2`, `v4.37.1`, `4.37.10` | `NOT_ASSESSED`, never a pass |

## Limit

One developer session read the source. The version is whatever the export's own header says, so an altered export can name any version.
