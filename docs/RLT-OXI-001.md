# RLT-OXI-001 — OxiLean as an optional, independent Lean-export verification backend

Branch `rlt-oxi-001` of thinkthoughts/rlt-rv, from `rlt-sdk-001` at
`dc997548d93013376939a6ce8a2f42f8f5f94557`. The research harness, the registered
controls, the comparative corpus, the evidence and the consolidated replay live on branch
`rlt-oxi-001` of thinkthoughts/oxilean (`rlt-oxi-001/REPORT.md` there has the results).

## What it adds

| Component | Where | Role |
|---|---|---|
| lean4export reader | `src/rlt_rv/backends/lean_export.py` | RLT's own reading of an export: declarations, records, dependency closure, axioms (incl. `sorryAx`), structural statement and record digests. Fails closed on anything it does not recognise. |
| OxiLean adapter | `src/rlt_rv/backends/oxilean.py` | Runs `oxilean-verify` and holds its report to account. Requirement-level, typed, deterministic, fail-closed. |
| Engine comparison | `src/rlt_rv/backends/engines.py` | Declaration-level join of OxiLean and Nanoda (per-declaration harness) with closure verdicts computed by RLT. |
| SDK interface | `sdk/src/rlt_sdk/lean_backends.py`, `lean_cli.py`, `demos/lean_demo.py` | `rlt_sdk.lean_backends.OxiLean`, `rlt-sdk lean status / verify / digest / compare / demo`. Optional. |
| Pins | `sdk/src/rlt_sdk/_pins.py` (`OXILEAN_*`) | New constants only; `RLT_COMMIT` and every earlier pin unchanged. |
| Tests | `tests/test_oxilean_backend.py`, `sdk/tests/test_lean_backends.py` | Run without OxiLean (a stub replays genuine captured reports); live tests run when `RLT_SDK_OXILEAN_VERIFY` is set. |

The RLT mathematical kernel is untouched. The three RLT identities are preserved:
`58f1d40b3e07fb0e2681e5208da319a1f388a7ce` (RV-003 formalization kernel, `src/rlt_rv/formal`),
`5b89f97a32f0628e5a810e3e47eb049352535107` (RV-004 audit engine, `src/rlt_rv/compare`),
`06763c72114953a9b1f2251b8e7d993aae9674a6` (RLT-SDK-001 installed executable, `sdk/src/rlt_sdk/_pins.py`).

## The assessment

A run counts only when every requirement is established; a zero exit status from
`oxilean-verify` is never enough (it also exits 0 for unsupported declarations, and for a file
whose declarations all type-check but rest on `sorryAx` or a foreign axiom).

| Requirement | Established when |
|---|---|
| `backend_identity` | executable SHA-256, `--version` (version and lean4export commit) and, when given, the build provenance (source commit, Cargo.lock digest, toolchain) all match the request |
| `export_identity` | the export (and challenge) match their registered SHA-256; the report names the same digest |
| `export_readable` | RLT's reader parses the file unambiguously (no dangling/duplicate index, no duplicate declaration name) |
| `backend_execution` | the process finished within its whole-run timeout and address-space limit, with exit 0, 1 or 3 |
| `backend_report` | the JSON report has exactly the documented fields and types, one verdict per record RLT read (same names, same order), totals and lists that agree, an exit status consistent with the report, and (with a challenge) an `established` flag that RLT recomputes from the reported fields |
| `target_present` | each target is declared with a permitted kind (default `thm`) |
| `target_verified` | the backend verified the target's own record |
| `dependency_closure` | every record in the target's closure (computed by RLT) is verified and every constant it names is declared |
| `axiom_policy` | the closure's axioms are permitted (`sorryAx` never is) and it holds no unsafe or partial declaration; with a challenge, RLT's axiom set equals the backend's |
| `statement_correspondence` | a challenge export, checked by OxiLean `--compare` **and** by RLT's structural digests (which must agree), or a registered `statement_closure_sha256`; otherwise UNRESOLVED |

Assessments: `VERIFIED_PASS` (all satisfied), `PROOF_REJECTED` (the backend rejected the target
or its closure — a rejection of the proof as written, never a refutation of the statement),
`NOT_ESTABLISHED` (another requirement failed: wrong statement, forbidden axiom, missing target
or dependency), `UNRESOLVED` (nothing failed, something unestablished: resource limits,
unsupported features, no registered statement, an RLT/backend disagreement, an execution
error), `INVALID` (request, identity, export or report not as registered).

As an rlt-rv verification engine (`{"engine": "oxilean", "request": {…}, "reject_as": "BLOCKED"|"FAIL"}`,
registered with the built-ins, needs `--allow-exec`), the result is PASS only for `VERIFIED_PASS`;
`PROOF_REJECTED` is BLOCKED unless the check says `reject_as: FAIL` (the convention of the `rlt`
engine: a kernel rejection leaves the statement's truth undetermined); everything else is
BLOCKED. Reconciliation can therefore reach `VERIFIED_PASS` only through an OxiLean run that
established every requirement.

## Using it

```sh
# build the backend (thinkthoughts/oxilean, branch rlt-oxi-001)
rlt-oxi-001/baseline.sh ~/oxi-build --skip-tests        # writes oxilean-verify + build-provenance.json
export RLT_SDK_OXILEAN_VERIFY=~/oxi-build/oxilean-verify  # provenance is found beside it

rlt-sdk lean status
rlt-sdk lean verify solution.ndjson --target simple_add --challenge challenge.ndjson
rlt-sdk lean digest challenge.ndjson simple_add          # register a statement without a challenge
rlt-sdk lean verify solution.ndjson --target simple_add --statement-digest simple_add=<digest>
rlt-sdk lean demo                                         # five situations + engine comparison
```

```python
from rlt_sdk.lean_backends import OxiLean
r = OxiLean().verify("solution.ndjson", ["simple_add"], challenge="challenge.ndjson")
r.assessment, r.passed, r.failed, r.unresolved, r.report_sha256
```

Exit status of `rlt-sdk lean verify`: 0 VERIFIED_PASS, 1 PROOF_REJECTED / NOT_ESTABLISHED,
3 UNRESOLVED, 2 INVALID, 69 backend unavailable. Without OxiLean, `rlt-sdk lean status` exits 0
and says so; every other SDK command behaves as before.

## Declaration-level outcomes (RLT-RV specification)

Engine comparisons use the reusable RLT-RV specification [`spec/verification-outcomes.json`](../spec/README.md)
(version 1.0.0): PASS / FAIL / UNSUPPORTED / TIMEOUT / ERROR / NOT_RUN beside each checker's native
verdict and diagnostic, an evidence rule under which a process exit is never PASS, and row classes
that keep kernel disagreements apart from coverage, export, execution and resource differences.
The engine comparison, this adapter and `python -m rlt_rv.outcome_report` load the same file and
record its SHA-256; unknown, missing or altered vocabulary is refused.

## Trust boundary

The adapter trusts the backend's *kernel verdicts* and checks everything around them. A
backend that forges a verdict consistently (one report-level check cannot see) is the case the
comparative layer exists for: run `rlt-sdk lean compare` or the research corpus, where an
independent engine's verdict is joined declaration by declaration.
