# Observation 001: genuine Lean definitions refused in some exports

2026-12-24. **Reported by the author, unadjudicated.** Concerns the frozen candidates 006B2 `3ba94cb` and 006B3 `ddc92bc`, which stay unchanged.

> **Reviewer of 006B2: please seal your challenge before reading on.** This belongs to the informed round.

## What happens

One compiled file, one theorem, Lean 4.35.0 and lean4export `5a9a355`. Only the names listed for export differ:

| Export command | `count_five` | `count_all` |
|---|---|---|
| `lean4export Shapes -- B2.count_five` | `CONSISTENT` | `CONSISTENT` |
| `lean4export Shapes -- OfNat B2.count_five` | `NOT_ESTABLISHED`: OfNat.ofNat differs from the pinned definition | `NOT_ESTABLISHED`: Option differs |

Both exports are unedited and hold Lean's own definitions. Both statements are supported forms.

## Cause

Record digests include the names of bound variables. The exporter writes equal terms once, under whichever variable name it meets first. In `OfNat.rec`, for example, one export says `val` where the other says `ofNat`. 006B2 pins its core definitions by these digests.

I compared all 67 declarations of the two exports ([script](evidence/rlt-sdk-013/probes/compare_exports.py)). Two have different digests, `OfNat.rec` and `Option.rec`. **Apart from bound names, all 67 have equal terms.**

This is the identity problem already registered under RV-DEV-011 (*a statement keeps its identity when only bound-variable names change*).

## Weight

- **It fails closed.** Genuine evidence is refused, and nothing false is accepted. `CONTRADICTED` needs no termination evidence and is unaffected.
- By the challenge specification, a supported form that gives anything but `CONSISTENT` is a **departure from the registration, class Major**. One substantiated major finding holds acceptance.
- **Whether it is substantiated is for the reviewer and Dan.** The proof document used here was adapted to each export and marked so; no second kernel ran on them. The refusal itself comes from the export alone.
- 006B2 lists other Lean versions as a limit. This occurs within Lean 4.35.0.

## Options

1. Hold 006B2 until a reviewer confirms it, then register a corrected candidate that ignores bound names. 006B3 would follow.
2. Accept 006B2 with this as a stated limitation. Users then list the theorem first when exporting.

Under option 2, the SDK path stays safe, and some genuine workspaces stay unresolved for a reason that a user will find hard to understand.

## Reproduce

Files are in [probes/exports](evidence/rlt-sdk-013/probes/exports/). Probe B07:

```sh
python -I docs/evidence/rlt-sdk-013/probes/probes.py --part checker --fixtures CHECKOUT_OF_ddc92bc/tests/data/execution --out OUT.json
```

Run it in an environment with that checkout installed.
