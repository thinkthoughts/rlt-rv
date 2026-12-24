# RV-DEV-018: complete dependency closure for literals (registration 001)

2026-12-24. **REGISTERED FOR REVIEW, NOT IMPLEMENTED.** Finding A2, registered apart from A1 (RV-DEV-017) at Dan's request. Accepted base: `5b8a95e3541be478cee18e3a52305681daa41641`.

## The defect

Lean's kernel unfolds a string literal through `String.ofList` and `Char.ofNat`, and reads a numeral as a `Nat`. No term mentions these constants, so RLT's readers leave them out of what a theorem rests on.

**This hides axioms.** In [LitSorry.ndjson](evidence/rv-dev-018/probe/LitSorry.ndjson), `String.ofList` is defined by `sorryAx`. For the theorem `"ab" = "ab"`, the accepted adapter with pinned OxiLean answers ([result](evidence/rv-dev-018/probe/result.json)):

| | Genuine export | `String.ofList` by `sorryAx` |
|---|---|---|
| Assessment | `VERIFIED_PASS` | **`VERIFIED_PASS`** |
| Axioms reported | none | **none** |

The correction of A1 leaves this result as it is. Exports made by Lean itself carry the genuine definitions; the gap needs an altered export or a file that replaces Lean's prelude.

## Rule

1. **Edges.** A numeral literal rests on `Nat`. A string literal rests on `String`, `String.ofList` and `Char.ofNat`. Everything those rest on follows.
2. The rule applies wherever a literal stands: statement, value, recursor rule, or any dependency.
3. It holds for a registered table of Lean versions, starting with 4.35.0, 4.37.0 and 4.37.1. For any other version the closure is `NOT_ASSESSED` until its source has been checked.
4. Reports state `dependencies`: `COMPLETE`, `INCOMPLETE` with the missing constants, or `NOT_ASSESSED`. **Only `COMPLETE` supports a pass.**
5. **No engine may claim a complete dependency assessment before this rule is accepted.** This binds the native Lean engine (RV-DEV-016) and `rlt-rv/theorem-report/1`. A report without the field counts as `NOT_ASSESSED`.

## Compatibility

- **`statement_closure_sha256` keeps its value.** Registered statement digests in accepted records rest on it. A complete statement identity would be a new, separately named digest.
- A theorem without literals keeps its closure exactly.
- The version of each engine that uses the rule rises, so older stored results are never reused.

## Controls

[controls.json](evidence/rv-dev-018/controls.json): 22 controls, LC01 to LC22, and 10 deliberately wrong versions, LM01 to LM10.

## Boundary

- **May change:** `backends/lean_export.py`, `backends/oxilean.py`, `correspondence/lean4export.py`. All are accepted files, so approval of this registration has to name them.
- **Byte-identical:** everything else at the base, and all accepted evidence.
- **Base for implementation:** the accepted candidate of RV-DEV-017, since both corrections touch the same adapter.

## Gates

1. RV-DEV-017 is independently accepted.
2. Dan approves this registration.
3. All controls match, all mutants are caught, accepted suites agree.
4. **Stop** at a pinned developer candidate for independent acceptance.

## Limits

- Lean's kernel also computes some `Nat` operations by built-in code. It trusts that their definitions are the usual ones. Whether those definitions are genuine is a further question, and is outside this rule.
- The table of constants comes from Lean's source and has to be checked again for each new version.
