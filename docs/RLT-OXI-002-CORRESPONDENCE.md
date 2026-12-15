# RLT-OXI-002 — Declaration correspondence (RLT-RV capability)

Status: implemented on branch `rlt-oxi-002` from the accepted RV-005 baseline `a87d30e9c5ceb7bf4955def99468bbfeca50ec01`. Pending independent acceptance; `main` is unchanged. The research record is in thinkthoughts/oxilean `rlt-oxi-002/`, registered at `2f8f992a7dde58d41f8a568e1aaf34f6f42ce4b4`.

The package `rlt_rv.correspondence` compares two lean4export NDJSON files declaration by declaration. It reports each correspondence level separately. A correspondence status is never a verification outcome, and no level checks a proof. The package adds no dependencies. It changes no pins, no SDK interface and no existing RLT-RV module.

```sh
python -m rlt_rv.correspondence LEFT.ndjson RIGHT.ndjson [--targets NAMES.txt] \
    [--left-source A.lean --right-source B.lean] [--left-outcomes A.json --right-outcomes B.json] [--out REPORT.json]
python -m rlt_rv.correspondence.controls (renumber|unshare|rename_binder|wrap_mdata|swap_field|add_axiom_use|remove_decl|set_meta) IN OUT [ARGS]
```

Exit 0 means a report was written; the findings are data. Exit 2 means the input was refused. The report format is `rlt-rv/declaration-correspondence/1`.

## Reading (fail closed)

The reader is `lean4export.read_export`. It refuses input in any of these cases:

- the `meta` header is missing, or there is a second one;
- the format is not `3.x`;
- a record is not JSON, or is of an unknown kind or has unknown fields;
- an index is defined twice, or uses the reserved index 0;
- a reference dangles, or names or expressions are cyclic;
- a binder carries invalid binder information;
- a constant is declared twice (an ambiguous identity).

References may appear in any order.

## Canonicalization (registered before use)

Digests are SHA-256 Merkle hashes over canonical JSON of each node, with each child replaced by its digest. They depend on structure only: index numbering, record order and sharing cannot change them. There are two profiles:

| Profile | Includes | Erases |
|---|---|---|
| `strict` | every recorded field | — |
| `kernel` | the fields Lean's kernel uses | binder names, binder information, `mdata` nodes (transparent), `letE.nondep`; universe parameters identified by position in the declaration's `levelParams` |

Limitations:

- Equal `kernel` digests mean syntactic equality up to those erasures. They do not mean definitional equality.
- Different digests do not show that two terms are definitionally different.
- No digest is a verification result.

## Levels

| Level | Compares | Statuses |
|---|---|---|
| source | source bytes, when given | IDENTICAL / DIFFERENT / NOT_RUN |
| export | file bytes; `meta` header | IDENTICAL / DIFFERENT |
| declaration | name exists on both sides, same kind | IDENTICAL / DIFFERENT / ABSENT |
| header | kind-specific fields (universe count, inductive counts, hints, safety, …), `kernel` profile | IDENTICAL / DIFFERENT |
| statement | type digest, `strict` and `kernel` | IDENTICAL / DIFFERENT |
| body | value; recursor rules | IDENTICAL / DIFFERENT / NOT_APPLICABLE |
| closure | completeness on both sides, same names, every member `kernel`-identical (header, statement, body) | IDENTICAL / DIFFERENT / NOT_ESTABLISHED (incomplete) |
| axioms | axioms and `Quot` primitives in the closure, with statements | IDENTICAL / DIFFERENT / NOT_ESTABLISHED |
| native | verification outcomes under `rlt-rv/verification-outcomes` 1.0.0 (unknown outcomes refused) | IDENTICAL / DIFFERENT / ABSENT / NOT_RUN |

Closure edges are the constants that a member's type, value or recursor rules use, plus every member of the same inductive record.

The diagnosis is conservative: `BYTE_IDENTICAL`, `CONSTANT_SETS_DIFFER`, `STRUCTURALLY_IDENTICAL_STRICT` (the byte difference is confined to numbering, order and sharing), `META_HEADER_ONLY` (every constant strictly identical; only the `meta` header differs), `KERNEL_PROFILE_IDENTICAL` or `STRUCTURAL_DIFFERENCES`.

## Tests

`tests/test_declaration_correspondence.py` has 21 tests on a real export: `RLT001.ndjson`, documented in `tests/data/correspondence/README.md`. They fall into four groups.

**Controls invisible at every structural level.** Bytes are asserted to differ in each:

- renumbering and reordering, three seeds;
- unsharing 200 subterms;
- both combined.

**Controls that must be detected:**

- binder rename and `mdata`: `strict` only;
- changed statement;
- changed proof;
- changed dependency: the dependent's own statement and body stay identical while its closure is DIFFERENT;
- added axiom: axioms, body and closure DIFFERENT, constant sets differ;
- removed dependency: the closure is NOT_ESTABLISHED;
- universe alpha-renaming: `kernel` only;
- header-only change (`set_meta lean.version`): `META_HEADER_ONLY`, also after renumbering.

**Refusals:** 14 malformed variants, a request for absent declarations, duplicate targets, CLI exit 2 and unknown outcomes.

**Native level:** outcomes are compared separately from structure, and NOT_RUN appears when no outcomes are given.
