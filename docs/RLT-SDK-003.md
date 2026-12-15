# RLT-SDK-003 — Correspondence integration and release consolidation

Registration: [RLT-SDK-003-REGISTRATION.md](RLT-SDK-003-REGISTRATION.md) at `1a93c6b401b3571b6b74074dde729cb4613bbadf`. Branch `rlt-sdk-003`. Status: release candidate, awaiting independent VPS acceptance. The permanent installation, the default branches and SDK-002 are untouched.

| Distribution | Version | Note |
|---|---|---|
| `rlt-sdk` | 0.1.0.dev2 | was 0.1.0.dev1 |
| `rlt-rv` | 0.4.0+sdk003 | `rlt_rv.__version__` stays `0.4.0`, see "Version" |

## Ancestry and preserved identities

The branch merges the correspondence candidate `8af8d0f` into the registered preview line `1a93c6b`. Both descend from the accepted baseline `a87d30e`. The two lines touched different files, so both histories are kept whole.

| Preserved | Value |
|---|---|
| RLT-RV-003 kernel | `58f1d40b3e07fb0e2681e5208da319a1f388a7ce` |
| RLT-RV-004 audit engine | `5b89f97a32f0628e5a810e3e47eb049352535107` |
| SDK kernel | `06763c72114953a9b1f2251b8e7d993aae9674a6` |
| Outcome specification 1.0.0 | `dc77329df900cfbcdd7ae556afd5290df44db9af3913b699e7d40da5cc05ec0c` |
| RLT-RV-004 assessment | `7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63` |

`tests/test_preservation.py` asserts these. The acceptance procedure also requires the formal artifacts, examples, sandbox, comparison code, OxiLean adapter and SDK client to be byte-identical to `a87d30e`.

**Version.** `rlt_rv.__version__` is written into result bindings and into the committed Euler workspace. Raising it would rewrite historical evidence, so it stays `0.4.0`. The distribution carries the local label `+sdk003`, and the SDK requires exactly that label. A wheel of this code is therefore distinguishable from the 0.4.0 already installed.

## Structural correspondence in the SDK

```python
from rlt_sdk import correspond
r = correspond("a.ndjson", "b.ndjson", profile="strict")     # or "kernel"; there is no default
r.status, r.different, r.error_code, r.boundaries, r.result_sha256
```
```sh
rlt-sdk correspond A.ndjson B.ndjson --profile {strict|kernel} [--target NAME]... [--out RESULT.json]
rlt-sdk verify-correspondence RESULT.json        # schema, digest and status of a saved result
```

| Status | Exit | Meaning |
|---|---|---|
| `CORRESPONDS` | 0 | every level of every compared declaration is identical under the profile |
| `DIFFERS` | 1 | a level differs, or a declaration is on one side only |
| `REFUSED` | 2 | an input was refused; `error.code` says why |
| `NOT_ESTABLISHED` | 3 | a dependency closure is incomplete, or the selection was empty |
| (usage) | 64 | the command line is wrong, for example without `--profile` |

It needs no RLT executable, Lean or optional backend.

**Profiles.** `strict` compares every recorded field. `kernel` erases binder names, binder information, `mdata`, `nondep` and universe parameter names. The profile covers all six levels: declaration, header, statement, body, dependency closure, axioms.

**What a result leaves open.** Every document carries this block, and its schema fixes the values:

| Boundary | Value |
|---|---|
| definitional equality | `NOT_ESTABLISHED` |
| proof replay | `NOT_RUN` |
| source fidelity | `NOT_ESTABLISHED` |
| physical evidence | `NOT_ASSESSED` |

An invalid proof corresponds to itself. The SDK tests and the acceptance include that case.

**Format.** `rlt-rv/correspondence-result/1`, schema [`spec/correspondence-result-1.schema.json`](../spec/correspondence-result-1.schema.json). Documents are deterministic and hold no local paths. `result_sha256` covers everything else in the document. `verify-correspondence` recomputes the status from the rows, so an altered status is detected even when the digest is recomputed.

**Error codes** are stable: `UNREADABLE_INPUT`, `UNSUPPORTED_FORMAT`, `MALFORMED_EXPORT`, `AMBIGUOUS_IDENTITY`, `TARGET_NOT_FOUND`, `DUPLICATE_TARGET`, `INVALID_OUTCOMES`, `OUTCOME_BINDING_MISMATCH`. A refused input is a result in Python as well. `ValueError` and `TypeError` mean the call itself is wrong.

The research report of RLT-OXI-002 (`python -m rlt_rv.correspondence A B`, format `rlt-rv/declaration-correspondence/1`) remains available.

## Corrections to the candidate

The candidate's reader was probed with inputs outside its own tests before it became an SDK interface.

| Finding in `8af8d0f` | Now |
|---|---|
| Duplicate JSON keys were accepted, last one wins | `AMBIGUOUS_IDENTITY` |
| `true` or `1.0` was accepted as an index; wrong types in `isUnsafe`, `safety`, `hints`; repeated universe parameters; numerals such as `007` or `²`; `NaN` | refused |
| Cyclic levels, unpaired surrogates, runaway nesting, an undefined name in a name list and a malformed header raised untyped exceptions | refused with a code |
| A valid name chain thousands of components long exhausted the stack | read |
| With `--targets`, the diagnosis explained the byte difference of the whole files | says how many constants were left out |
| A renamed universe parameter used only in `levelParams` was called strict-identical | `KERNEL_PROFILE_IDENTICAL` |
| `«A.rec»` and `A.rec` had the same row name | both rows carry `name_components` |

**Effect on accepted results.** Old and new code were run on 46 real exports and nine registered controls. 54 of the 55 reports are byte-identical. The other is `RecNameMixedStyle`, which gains `name_components`. The digests of both profiles on `RLT001` are fixed in a test at their `8af8d0f` values.

## Native and normalized outcomes (G3)

Engine comparisons keep the registered vocabulary, row classes and evidence rule of specification 1.0.0. New fields say what each outcome is evidence of:

- `engines[].evidence_basis` is `export_replay` for OxiLean and Nanoda and `native_source` for Lean's own check.
- `evidence_scope` names the engines that read the shared export, its digest, and the trust boundary.
- `rows[].export_replay_class` applies the registered rule to the export-reading engines alone. A row where OxiLean passes and Lean accepts the source has registered class `agree_pass` and export-replay class `not_run`, because one checker read the export.

Outcomes can be shown beside a correspondence as `rlt-rv/declaration-outcomes/1` documents (`--left-outcomes`, `--right-outcomes`; `rlt_rv.backends.engines.declaration_outcomes` makes them). Each states its basis and is bound to the SHA-256 of the export or source it was produced on. A wrong digest is refused, and different bases are `NOT_COMPARABLE`. Outcomes leave the structural status unchanged.

## Nanoda indexed-projection regression (G5)

Optional, and separate from the SDK installation. See [`backends/nanoda/README.md`](../backends/nanoda/README.md).

| Build | Indexed projections (3 exports) | Malformed projections (3) | Non-indexed control |
|---|---|---|---|
| `pinned`, nanoda_lib `7aa17cf` as published | `ERROR`/`execution_failure` at `src/tc.rs:499` | `ERROR` (an internal stop, so no rejection) | PASS |
| `patched-candidate`, the same commit with patch `33ab0aa5…` | PASS | `FAIL` with a diagnostic | PASS |

```sh
sh backends/nanoda/build.sh pinned DIR                # or patched-candidate; the variant is required
rlt-sdk lean nanoda-regression --variant pinned --nanoda DIR/rlt-oxi-nanoda-perdecl
```

`AS_REGISTERED` means the build behaves as registered for its variant. For `pinned` that is reproducing the defect.

**Selection.** The installer leaves Nanoda alone. A build is accepted under a variant only when its build record and its own diagnostics agree with that name. A patched build found on `PATH` or in `RLT_SDK_NANODA_PERDECL` is reported and left unused. `rlt-sdk lean compare --nanoda-variant patched-candidate` uses it under the engine name `nanoda-patched-candidate`. The harness in the permanent installation has no build record: `lean compare` still uses it and reports it as unidentified, and the regression asks for a recorded build.

Upstream review of the correction is independent of this release.

## Independent acceptance

One procedure covers all seven gates. Run it as an ordinary user; it writes only to `OUT_DIR` and temporary directories.

```sh
git clone https://github.com/thinkthoughts/rlt-rv rlt-sdk-003 && cd rlt-sdk-003
git checkout --detach <candidate commit>
RLT_SDK_OXILEAN_VERIFY=$HOME/.local/share/rlt-backends/<…>/oxilean-verify \
  sh scripts/sdk003-acceptance.sh ~/rlt-sdk-003-acceptance --build-nanoda --candidate <candidate commit> 2>&1 | tee ~/rlt-sdk-003-acceptance.log
```

The candidate commit and the developer results are in [RLT-SDK-003-EVIDENCE.md](RLT-SDK-003-EVIDENCE.md). The final line is `PASS` (exit 0), `FAIL` (1) or `INCOMPLETE` (3: every stage that ran passed and some were `NOT_RUN`). Skipped tests are listed one by one in `skips.tsv`, apart from passes and failures.

Regressions run twice, with every optional backend absent and then with all present. With OxiLean or Nanoda missing, the second run is `NOT_RUN` and the result is `INCOMPLETE`.

## Limitations

- Linux x86_64 and Python 3.10+, developer preview; nothing is published to a package index.
- Equal digests mean equal terms up to the profile's erasures. Different digests leave definitional equality open.
- Checkers that read the same export share its export path. Native source checks, structural comparison and mutation controls each address part of that boundary; complete exporter correctness stays open.
- Reconstructing the eleven historical digests shows that the metadata change is sufficient. Custody of the original files is a separate question.
- The Nanoda result covers the registered fixture only.
- Comparative execution is for trusted local fixtures with `--allow-exec`.
- The OxiLean adapter has its own export reader (`rlt_rv.backends.lean_export`), accepted with RLT-OXI-001 and unchanged here. It accepts some malformed inputs that the correspondence reader now refuses, duplicate keys among them. In a check of one theorem record with duplicated `type` fields, OxiLean refused every such file and the adapter reported `UNRESOLVED`. Aligning the two readers is a candidate for later work.
- OXI-002 items that stay open: original developer exports, the upstream asserting gate, 59,710 mutation comparisons, the cross-machine OxiLean executable digest.
