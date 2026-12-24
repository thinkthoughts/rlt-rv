# RV-DEV-017: axioms are permitted by what they state (registration 001)

2026-12-24. **Registered before implementation.** Dan approved finding A1 as a separate P0 correction, to be independently accepted before any work on RV-DEV-016.

| Pin | Value |
|---|---|
| Accepted base | `5b8a95e3541be478cee18e3a52305681daa41641` |
| Finding | A1 of the [RV-DEV-016 assessment](https://github.com/thinkthoughts/rlt-rv/blob/7abe8239668fea7b4ce8c1e1e7c653aad72d9384/docs/RV-DEV-016-ASSESSMENT.md) |

## The defect

`rlt_rv.backends.oxilean` compares the **names** of the axioms a theorem rests on with a list of permitted names. An axiom named `propext` that states 2 + 2 = 5 passes, and with it any theorem.

**The scope is wider than A1 first said.** That assessment reported that a challenge file catches the case. The probe behind it refused for an unrelated reason: its challenge held records that the solution lacked. When the solution holds them all, the answer is `VERIFIED_PASS` by the challenge route too. Both routes are affected, and so is everything that calls the adapter: the `oxilean` engine of RLT-RV, `rlt-sdk lean verify`, SDK research workspaces and Studio.

## Canonical identity

The identity of an axiom is one SHA-256 over

1. its name, its kind and its statement;
2. **every constant its statement rests on**, transitively: name, kind, header, statement and body;
3. the constants that literals rest on: `Nat` for numerals; `String`, `String.ofList` and `Char.ofNat` for strings.

It uses the accepted name-blind `kernel` profile of `rlt_rv.correspondence`. Names of bound variables, binder brackets, sharing and record order leave it unchanged. Anything else changes it.

**The accepted strict digest is unsuitable here.** Lean's exporter merges terms that differ only in bound-variable names, so the strict digest of a genuine axiom depends on what else is exported. Of the 55 genuine standard axioms in historical exports, 5 have another strict digest and would be refused. The name-blind identity is the same in all 55.

| Axiom | Pinned identity |
|---|---|
| `propext` | `df74af1d82586071649238c1e89a88112956f96bf04f758ba5b83070bc389419` |
| `Classical.choice` | `83e0b7e1cba06418379ae9bdec30be95852f88c370aa118d0c2c8d6370b4aa0a` |
| `Quot.sound` | `a0286daa04d062ccbfd40424064f83fc117d6fd76da4240ca4f2864d901d8d44` |

They are the same in exports from Lean 4.32.0-rc1, 4.35.0, 4.36.0-rc1, 4.36.0, 4.37.0-rc1, 4.37.0 and 4.37.1.

## Rule

A name in `permitted_axioms` is necessary, and **never enough**. For each axiom the theorem rests on:

| Case | `axiom_policy` | Basis shown |
|---|---|---|
| `sorryAx` | FAILED | as before |
| name outside the permitted set | FAILED | as before |
| standard name, pinned identity | SATISFIED | `CANONICAL` |
| standard name, any other identity | FAILED | `COUNTERFEIT` |
| other name, identity equals the registered one | SATISFIED | `REGISTERED` |
| other name, identity differs from the registered one | FAILED | `DIFFERS` |
| other name, and the registered challenge declares the same axiom with the same identity | SATISFIED | `CHALLENGE` |
| other name, and the challenge declares it with another identity | FAILED | `DIFFERS` |
| other name, permitted by name alone | UNRESOLVED | `NAME_ONLY` |
| the identity cannot be established | UNRESOLVED | `NOT_ESTABLISHED` |

FAILED outranks UNRESOLVED. The assessment words and their meaning stay as accepted.

- The request gains one optional field, `axiom_identities`, from name to identity. Each name must be in `permitted_axioms`. Standard names and `sorryAx` are refused there, so a request can never redefine them.
- The report lists the identity and basis of every axiom, and names the rule: `rlt-rv/axiom-identity/1`.
- **The engine version rises from 1 to 2**, so a result stored under the old rule is never reused.
- `python -m rlt_rv.backends.axiom_identity EXPORT` prints the identity of every axiom in an export, for reviewers and for older records.

## Compatibility

| Change | Effect |
|---|---|
| Genuine standard axioms | same results as before |
| A non-standard axiom permitted by name alone, `native_decide` included | from `VERIFIED_PASS` to `UNRESOLVED`, until its identity is registered |
| Older RLT-RV reading the new field | refuses the request, as it does any unknown field |
| Reports written before this correction | read and assessed as before. **They show no identities**, which is how to recognise them |

## Controls

[controls.json](evidence/rv-dev-017/controls.json) holds the literal expected results.

| Group | Count | Covers |
|---|---|---|
| CA | 6 | genuine axioms pass, in every form |
| **NE** | 13 | counterfeit statements and definitions, by both routes |
| RG | 13 | non-standard axioms and malformed requests |
| PR | 7 | the correction reaches RLT-RV, the SDK and stored results |
| KO | 6 | compatibility |
| **Total** | **45** | |
| AM | 15 | deliberately wrong versions, each caught by named controls |

## Boundary

- **May change:** `src/rlt_rv/backends/oxilean.py`.
- **New:** `src/rlt_rv/backends/axiom_identity.py`, one test file with fixtures, documents and evidence.
- **Byte-identical:** every other file at `5b8a95e`, with all accepted evidence, `sdk/`, `studio/`, `spec/` and the outcome specification.
- At most 260 added source lines. Standard library only.
- **Outside:** finding A2 (RV-DEV-018), RV-DEV-016, the frozen 006 series, VPS actions, merges and releases.

## Gates

1. All 45 controls match and all 15 mutants are caught, on Python 3.10 and 3.13. The rule controls run with a stand-in backend that accepts everything, and again with pinned OxiLean. Deviations stay recorded.
2. The accepted RLT-RV, SDK and Studio suites give the same results as at `5b8a95e`.
3. Historical results are sorted into confirmed unaffected, affected and unchecked. Original evidence stays untouched.
4. **Stop** at a pinned developer candidate for independent acceptance.

## Limits

- An identity says which axiom it is. Whether an axiom is acceptable remains the operator's decision.
- The completeness of the *theorem's* closure for literals is finding A2. Until RV-DEV-018 is accepted, an axiom reached only through a literal's constants can be missed.
- SDK callers can register a non-standard axiom through a challenge or a complete request document. A dedicated SDK argument would change accepted SDK code and needs its own step.
- Studio 002's acceptance concerns the SDK on the accepted base. Moving Studio to a corrected base is a later decision.
