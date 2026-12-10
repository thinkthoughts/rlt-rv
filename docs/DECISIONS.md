# RLT-RV-001 — implementation decisions and known limitations

## Decisions

1. **Claims and results live in separate vocabularies.** Reviewer statuses
   (`PASS FAIL BLOCKED NOT_RUN NOT_APPLICABLE`), engine statuses (`PASS FAIL
   BLOCKED`) and consolidated statuses are distinct types (`rlt_rv/models.py`).
   `VERIFIED_*` is reachable only through an engine result; the reconciliation
   tests assert that unanimous PASS claims with a declared `VERIFIED` basis stay
   `CLAIMED_PASS`.
2. **An independent result outranks agreement, and disagreement stays visible.**
   An engine PASS/FAIL that a claim opposes yields `CONTRADICTORY`, never a quiet override.
3. **Evidence problems block consensus.** A PASS/FAIL claim whose evidence is
   unresolved, ambiguous, unsafe, absent or hash-mismatched makes the requirement `UNRESOLVED`.
4. **Coverage gaps are reported beside the status.** One PASS from one of two
   reviewers gives `CLAIMED_PASS` with coverage `1/2` and a "no claim" issue.
5. **Executable checks come only from the workspace owner** (`import checks`),
   run without a shell, need `--allow-exec`, and use assets copied into the
   workspace and re-hashed before each run. Submissions are data only.
6. **Standard library only.** JSON registries (no TOML/YAML dependency), `argparse`
   CLI, `unittest` tests.
7. **Determinism.** Sorted keys and iteration, no timestamps, workspace-relative
   paths only, engine logs record the argv template (`{python}`) instead of local
   paths. Example archives are built with fixed metadata (stored zip, ustar). The
   committed example workspace is byte-identical on Python 3.10–3.13 in testing.
8. **Workspace pinning.** Each import keeps a copy of the archive, a per-file
   manifest and a tree digest; every `validate` re-hashes them.
9. **Euler adapter.** Header-name matching with a positional fallback
   (ID = column 0; status, basis, evidence, notes = columns 5–8), matching the
   pilot's `COMPLIANCE.tsv` shape: ID plus four template columns, then four reviewer columns.
   Blank status rows count as "no claim".
10. **Five CLI operations.** `import` takes a kind (`submission`, `requirements`,
    `checks`) so requirement registration and check registration stay inside the
    requested command set. The consolidated replay is `scripts/replay.sh`.

## Known limitations

- The Euler adapter was designed from the pilot's compliance-table structure;
  its exact header names were not available here, so imports of a real pilot
  package rely on the positional fallback (reported as `COLUMNS_POSITIONAL`).
  A first import of the real package is the recommended next check.
- Evidence locators (`sec 3`, `(header)`) are recorded, not interpreted.
- Embedded checksum lists other than SHA256SUMS-style text (e.g. TSV hash tables
  such as `ARTIFACT-HASHES.tsv`) are not parsed; add their globs only once a
  parser exists.
- The `lean` and `rlt` engines wrap `lake env lean FILE` and `rlt check FILE`
  with exit-code and output-pattern checks; richer result parsing (axiom reports,
  RLT JSON output) is future work. Neither engine modifies Lean or the RLT kernel.
- Reviewer identity is the id given at import; authenticity of a submission
  beyond its pinned digest (signatures, provenance) is out of scope.
- Archive byte-reproducibility of the example depends on `zipfile`/`tarfile`
  emitting identical headers; a differing Python build would surface as a digest
  difference in the replay, with the reconciliation itself unchanged.
- Engine runs execute sequentially; `--no-checks` reuses earlier results.

# RLT-RV-002 — verification semantics

## Review findings in RLT-RV-001 (all corrected)

1. `reconcile --no-checks` reused `results.json` without checking it against the
   current requirement, check spec or artifacts; a stale PASS could yield `VERIFIED_PASS`.
2. A `sha256` (integrity) check alone produced `VERIFIED_PASS`, so a digest
   match counted as mathematical verification.
3. Duplicate claims from one reviewer kept the first; PASS then FAIL read as a clean PASS.
4. Overall `VERIFIED` ignored validation errors (including workspace tampering)
   and had no explicit gate on registered mandatory checks.
5. An engine exception aborted reconciliation; an unknown engine status passed through.

## Decisions

- Decisions are pure functions over finite enums (`semantics.py`): `aggregate`,
  `effective_independent`, `decide`, `overall`. The tests enumerate every input
  (2 × 4 × 4 effective cases; 4 × all consistent claim profiles) and check every
  rule is reachable.
- Kinds: `integrity` versus `semantic`; requirement field `verification`.
- Binding fields listed in the README; the binding digest is canonical-JSON SHA-256.
- STALE aggregates as BLOCKED, so a partially invalidated requirement never reads PASS.
- Duplicate claims become `INVALID` for that reviewer.
- Engine exceptions and unknown statuses become `BLOCKED` with the error text.

## Known limitations

- A reused result's *status* is trusted from `results.json` when its binding
  matches; the binding guards against changed inputs, while a hand-edited status
  needs a default (executing) `reconcile` to correct. Reports mark reused runs.
- `command` checks see only files declared in `"inputs"` plus assets as bound
  inputs; undeclared reads (environment, network, other files) are outside the binding.
- The Euler fixture's requirements come from a TSV template, so all are
  `semantic`; P-02's integrity checks therefore leave it `NOT_CHECKED`.

# RLT-RV-003 — kernel correspondence

## Findings and changes

- **Rules I1–I4 (RLT-RV-002)** let a semantic PASS establish an integrity
  requirement (old I4: "some PASS, none FAIL/BLOCKED"). Integrity requirements
  now take exactly the outcome of their *corresponding* integrity checks
  (declared `artifacts` ⊆ bound inputs); kernel theorems RV-T3/RV-T3b.
- **Cached results** were presented like fresh ones. Runs now carry provenance
  `executed` / `cached` (with `"authenticated": false`) / `stale`, a record
  digest invalidates altered cache entries, and gate G8 keeps overall VERIFIED
  for freshly executed results.
- **RLT engine** checked only an exit code. It now binds to the kernel commit
  (pinned, tracked files unmodified), crate versions and binary digest, the
  proof digest, and the registered statement (checked goal, kernel form, mode,
  Γ, axiom set and digest, convention); an accepted proof of another statement
  is BLOCKED. Record mode uses `rlt explain --format json`.
- **Tables as data.** Guards are a small expression language, so one source
  feeds evaluation, documentation and RLT export.

## Decisions

- The table enters each theorem as an antecedent (`Graph → (H → C)`), so the
  theorems are unconditional under ROBINSON-Q with Γ = ∅ and add no axioms,
  definitions or kernel changes.
- The proof generator is untrusted; its proofs count only through kernel ACCEPT.
- REJECT maps to BLOCKED by default, following RLT's own reading (a rejection
  leaves the statement's truth undetermined); `reject_as: FAIL` serves
  certificate-validity requirements.
- The reference model takes concrete inputs (claim lists, run lists,
  requirement lists) and states each rule as set conditions, sharing no code
  with the implementation.

## Known limitations

- Kernel theorems cover the transcribed graph; their link to the Python code is
  the exhaustive computation C1 (`formal/README.md`).
- Gate computation from requirement lists and table totality rest on
  computation (bounded for lists of length > 2), since Robinson's Q has no induction.
- RLT kernel identity covers commit, tracked-file cleanliness, crate versions
  and binary digest; that the binary was built from that commit is assumed
  (the replay builds it from the pinned commit itself).
- Cached records are integrity-checked by digest but unauthenticated; they can
  never satisfy G8.
- The `lean` engine is unchanged from RLT-RV-002 (exit code and output patterns).
