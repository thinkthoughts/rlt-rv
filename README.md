# rlt-rv — reciprocal verification

RLT-RV is an independent Reading Level Test engineering project: a small Python
package that ingests reviewer submissions, registers machine-readable
requirements, resolves and hash-checks the evidence each reviewer cites,
reconciles every requirement across reviewers, and writes a consolidated
Markdown and JSON assessment.

Its central rule: **a reviewer's PASS is a claim.** A requirement reaches
`VERIFIED_PASS` only when a verification engine run by rlt-rv itself establishes
it. A reviewer-declared basis such as `VERIFIED` stays part of the claim.

The Euler 1747 reciprocal verification pilot serves as the first integration
fixture (`examples/euler1747/`); it informs the adapter design and governs
nothing else.

- Python 3.10+, standard library only (zero runtime dependencies)
- Safe archive handling (zip, tar, directories)
- Deterministic, byte-reproducible reports
- Extension points for layout adapters and verification engines (Lean, RLT, custom)

## RLT SDK (RLT-SDK-001, developer preview)

`sdk/` holds `rlt-sdk`, a Python interface to RLT (`prove`, `verify`, `audit`) and to
comparative verification, with a per-user installer from pinned sources and `rlt-sdk doctor`.
See `sdk/README.md` and `docs/RLT-SDK-001-REPORT.md`.

## Structural correspondence of Lean exports (RLT-SDK-003, release candidate)

`rlt-sdk correspond A.ndjson B.ndjson --profile strict|kernel` compares two lean4export files declaration by
declaration and gives a versioned, schema-checked result. It compares terms; checking a proof is a separate step.
See `docs/RLT-SDK-003.md`, which also covers the optional Nanoda regression fixture and the acceptance procedure
`scripts/sdk003-acceptance.sh`.

## Research workspaces (RLT-SDK-002, development candidate)

`rlt-sdk workspace` keeps one research question from registration to independent replay: exact statements and
expectations first, then artifacts held to their digests, execution with explicit consent, reconciliation, an
immutable freeze, a derived report, and a package another person can replay. See `docs/RLT-SDK-002.md`; the
acceptance procedure is `scripts/sdk002-acceptance.sh`.

## Comparative verification (RLT-RV-004)

Developer-preview scope: use trusted local fixtures only. Namespace isolation is not a hardened boundary for arbitrary hostile code; system directories remain readable (inherited mounts are read-only inside the sandbox since RLT-SDK-001; since RLT-RV-005 locked per-mount flags are preserved, the result is proved by mount ID and the subject holds no capabilities — see docs/RLT-RV-005.md). Result digests establish deterministic content identity, not authentication or complete environment identity.

`rlt-rv compare` checks a reported defect and its correction: a baseline and a
candidate commit run the same registered cases inside an isolated sandbox,
optional RLT `rlt-claim/1` certificates are audited by `rlt audit`, and a
deterministic JSON and Markdown assessment separates a reproduced defect from
an execution error, and a correction shown on registered cases from universal
correctness. See `docs/RLT-RV-004.md` and `examples/rv004-synthetic/`.

```sh
rlt-rv compare run examples/rv004-synthetic/experiment.json --out /tmp/rv004 --allow-exec --rlt-root PATH/TO/rlt
```

## Install

```sh
python3 -m pip install .            # from a checkout
rlt-rv --version
```

## Quick start (copy-paste)

The commands below build a two-reviewer workspace from nothing. They use only
files created on the spot.

```sh
set -e
D=$(mktemp -d) && cd "$D"

# 1. requirements registry
cat > requirements.json <<'EOF'
{"schema": "rlt-rv/requirements/v1",
 "requirements": [
   {"id": "R-1", "title": "Statement fidelity", "mandatory": true},
   {"id": "R-2", "title": "Finite computation",  "mandatory": true}]}
EOF

# 2. two reviewer submissions (rlt-rv native layout: compliance.json + evidence/ + SHA256SUMS)
for rv in alice bob; do
  mkdir -p $rv/evidence && echo "notes from $rv" > $rv/evidence/r1.txt
done
cat > alice/compliance.json <<'EOF'
{"schema": "rlt-rv/compliance/v1", "claims": [
  {"requirement": "R-1", "status": "PASS", "basis": "READ", "evidence": ["evidence/r1.txt"]},
  {"requirement": "R-2", "status": "PASS", "basis": "VERIFIED", "evidence": ["r1.txt"]}]}
EOF
cat > bob/compliance.json <<'EOF'
{"schema": "rlt-rv/compliance/v1", "claims": [
  {"requirement": "R-1", "status": "FAIL", "evidence": ["evidence/r1.txt"]},
  {"requirement": "R-2", "status": "PASS", "evidence": ["evidence/r1.txt"]}]}
EOF
for rv in alice bob; do (cd $rv && sha256sum compliance.json evidence/r1.txt > SHA256SUMS && zip -qr ../$rv.zip .); done

# 3. one independent check: R-2 is established by a program rlt-rv runs itself
cat > checks.json <<'EOF'
{"schema": "rlt-rv/checks/v1",
 "checks": {"R-2": [{"engine": "command",
                     "argv": ["{python}", "-c", "print('RESULT', 'PASS' if sum(range(10)) == 45 else 'FAIL')"],
                     "expect_stdout": "^RESULT PASS$"}]}}
EOF

# 4. the five operations
rlt-rv init ws --requirements requirements.json
rlt-rv -w ws import submission alice.zip --reviewer alice
rlt-rv -w ws import submission bob.zip   --reviewer bob
rlt-rv -w ws import checks checks.json
rlt-rv -w ws validate
rlt-rv -w ws reconcile --allow-exec
rlt-rv -w ws report
cat ws/reports/matrix.tsv
```

Expected matrix: `R-1` is `CONTRADICTORY` (alice PASS, bob FAIL) and `R-2` is
`VERIFIED_PASS` (independent check PASS, no contradicting claim). Without
`--allow-exec`, the command engine reports `BLOCKED` and `R-2` stays
`CLAIMED_PASS`.

## Commands

| Command | Purpose |
|---|---|
| `rlt-rv init DIR [--requirements FILE] [--title T]` | create a workspace |
| `rlt-rv import submission ARCHIVE --reviewer ID [--adapter A] [--sha256 HEX] [--replace]` | safely extract a submission, parse its compliance table, resolve evidence, check embedded SHA-256 lists, pin every file |
| `rlt-rv import requirements FILE_OR_ARCHIVE [--adapter A] [--replace]` | register requirements from JSON, TSV/CSV, or a compliance *template* inside an archive |
| `rlt-rv import checks FILE [--replace]` | register independent checks and their assets |
| `rlt-rv validate [--json] [-v]` | structure, evidence and integrity findings; exit 1 on errors |
| `rlt-rv reconcile [--allow-exec] [--cached \| --no-checks] [--strict]` | run independent checks; write `reports/reconciliation.json`, `matrix.tsv`, `matrix.md` |
| `rlt-rv report [--print]` | write `reports/assessment.md` and `assessment.json` |

`-w/--workspace DIR` selects the workspace (default: current directory). Exit
codes: 0 success, 1 validation errors (`validate`, or `reconcile --strict`), 2 usage or input errors.

## Verification semantics

All decisions come from pure first-match tables in `src/rlt_rv/semantics.py`,
rendered in `docs/DECISION_TABLE.md` (kept in sync by the tests):

1. **Kinds.** Each check establishes `integrity` (an artifact equals a pinned
   digest: `sha256`, or `command` with `"kind": "integrity"`) or `semantic`
   (a mathematical or behavioural property: `command`, `lean`, `rlt`). Each
   requirement declares `"verification": "semantic"` (default) or `"integrity"`.
   Integrity checks alone leave a semantic requirement `NOT_CHECKED`, and a
   failed or blocked integrity precondition turns a semantic PASS into `BLOCKED`.
2. **Effective independent result** (rules S1–S5, I1–I4) from the integrity and
   semantic outcomes.
3. **Consolidated verdict** (rules D1–D12) from the effective result and the
   claim profile.

| Status | Meaning |
|---|---|
| `VERIFIED_PASS` / `VERIFIED_FAIL` | effective independent result; every claim agrees or is silent |
| `CONTRADICTORY` | reviewers disagree PASS vs FAIL, or a claim opposes the independent result |
| `CLAIMED_PASS` / `CLAIMED_FAIL` | every answering reviewer agrees, evidence resolves and hashes hold; awaiting independent verification |
| `BLOCKED` | reviewers report BLOCKED (optionally NOT_RUN) |
| `UNRESOLVED` | mixed outcomes, invalid or duplicate claims, or evidence problems behind a PASS/FAIL |
| `MISSING` | no reviewer submitted a claim |
| `NOT_APPLICABLE` | every claim marks the requirement not applicable |

Every row of `reconciliation.json` carries an `explanation`: the decision rule,
the effective-independent rule, their inputs (required kind, integrity and
semantic outcomes, run statuses, claim profile, per-reviewer claims), whether a
check of the required kind is registered, and whether a result is stale.

**Overall** is `VERIFIED` only when gates G1–G8 all hold: mandatory requirements
exist, none is `VERIFIED_FAIL`, each has a registered check of the required
kind, each is `VERIFIED_PASS`, no claims target unregistered requirements,
validation reports no errors, no mandatory result is stale, and mandatory checks are freshly executed. It is `FAIL`
when a mandatory requirement is `VERIFIED_FAIL`, and `INCOMPLETE` otherwise.

### Integrity correspondence

An integrity requirement declares the artifacts it concerns
(`"verification": "integrity", "artifacts": ["path", …]`). Only integrity
checks whose bound inputs include every declared artifact *correspond* to it
and count toward its result (rules I1–I4); semantic results never substitute,
a semantic check registered for an integrity requirement is a validation error
(`CHECK_KIND_MISMATCH`), and an integrity requirement without declared
artifacts is a validation error (`INTEGRITY_ARTIFACTS_UNDECLARED`).

### Result binding, caching and provenance

Each independent run records a binding: requirement id and content digest,
check-spec digest, engine name and version, check kind, asset digests, digests
of the files it reads (implied by the engine or declared with `"inputs"`), the
engine's tool environment (for `rlt`: kernel commit, clean tracked tree, crate
versions, binary digest), and the rlt-rv version. Anything a program reads
beyond these (environment variables, network, undeclared files, system
libraries) is outside the binding.

`reconcile` executes every check by default (provenance `executed`).
`--cached` reuses a PASS/FAIL whose binding and record digest are unchanged
and executes the rest; `--no-checks` executes nothing, reuses unchanged
results and marks the rest `STALE` (counted as BLOCKED). Reused runs carry
provenance `cached` and `"authenticated": false`; a requirement resting on
any cached run has evidence basis `cached`, and overall `VERIFIED` requires
freshly executed checks (gate G8).

### Formalization

`formal/` holds RLT proofs, checked by the RLT kernel, of the central
properties (consensus cannot establish VERIFIED_PASS; integrity alone cannot
establish a semantic requirement; semantic results cannot substitute for
integrity; stale results cannot establish PASS; contradictions stay visible;
overall VERIFIED needs every gate and a non-empty mandatory set), plus the
exhaustive correspondence tests linking them to the code. See
`formal/README.md`.

## Evidence resolution and integrity

Evidence references are free text separated by the adapter's separator (`;`).
Each one resolves, in order, through adapter aliases (`this report` → `REPORT.md`),
an exact path under the submission root or an evidence root, a path-like token
with the remaining words kept as a locator (`REPORT.md sec 3`), a unique basename,
and finally a directory. Outcomes: `file`, `directory`, `unresolved`, `ambiguous`, `unsafe`.

Integrity has three layers: the archive digest (optionally pinned with
`--sha256`), the per-file manifest recorded at import and re-checked by every
`validate`, and SHA256SUMS-style lists inside the submission (GNU and BSD
formats). Each resolved evidence file is labelled `verified`, `mismatch`,
`missing` or `unlisted`.

## Layout adapters

Built-ins: `generic` (compliance.json), `generic-tsv`, `euler1747`. A custom
adapter is a JSON file with the fields of `rlt_rv.adapters.Adapter`:

```json
{"name": "my-layout", "format": "tsv",
 "compliance_globs": ["*/CLAIMS.tsv"], "evidence_roots": ["artifacts", "."],
 "checksum_globs": ["SHA256SUMS*"], "evidence_separator": ";",
 "aliases": {"main report": "REPORT.md"},
 "columns": {"status": "Outcome"}, "positional": {"id": 0, "status": 3, "evidence": 4}}
```

## Verification engines

Built-ins: `sha256` (integrity), `command` (semantic, or integrity with
`"kind": "integrity"`), `lean` (`lake env lean FILE`), `rlt` (structured RLT
verification, below). Engines that run programs need `reconcile --allow-exec`
and report `BLOCKED` when their tool is absent. Checks come only from
`import checks`; submissions never contribute executable checks. Check assets
are copied into the workspace, hashed, and re-verified before each run.

### `rlt` engine

```json
{"engine": "rlt",
 "proof": "requirements/assets/RV-T1-consensus.rlt",
 "proof_sha256": "…",
 "statement": {"checked_goal": "…", "kernel_form": "…", "mode": "unconditional",
               "assumptions": "Γ = ∅", "axiom_set": "ROBINSON-Q", "axiom_set_sha256": "…", "convention": "NAT-LOGIC"},
 "kernel": {"commit": "58f1d40b3e07fb0e2681e5208da319a1f388a7ce"}}
```

`"record": "statements/X.yaml"` (inside the RLT checkout, read with
`rlt explain --format json`) replaces `"proof"` for registered RLT statement
records. Set `RLT_RV_RLT_ROOT` to an RLT checkout (and optionally
`RLT_RV_RLT_BIN`). The engine returns PASS only when the checkout is at the
pinned commit with unmodified tracked files, the kernel ACCEPTs, and the
accepted statement equals the registered one field by field; an accepted
proof of a different statement is `BLOCKED`. A kernel REJECT leaves the
statement undetermined, so it is `BLOCKED` unless the check sets
`"reject_as": "FAIL"`. Each run stores structured evidence: kernel identity,
proof digest, registered and proved statement with digests, verdict, report digest.

Add an engine by implementing `name`, `requires_exec`, `check_spec(spec)` and
`run(spec, ctx) -> Result` (optionally `version`, `kinds`, `inputs(spec)`,
`environment(spec, ctx)`), then call `rlt_rv.engines.register(engine)` or
publish it under the `rlt_rv.engines` entry-point group.

## Example verification workspaces

- `examples/euler1747/`: a synthetic reviewer-input package and two synthetic
  reviewer submissions shaped like the Euler 1747 pilot, with the generated
  workspace committed (`examples/euler1747/workspace/`).
- `examples/rlt-semantics/`: rlt-rv verifies its own semantics through the
  `rlt` engine: 12 kernel-checked theorems as semantic requirements and the
  formal manifest as an integrity requirement; `build.sh` must reach overall
  `VERIFIED` (built by the replay, since it depends on the local RLT build).

## Independent replay

```sh
git clone -b rlt-rv-004 https://github.com/thinkthoughts/rlt-rv && cd rlt-rv
sh scripts/replay.sh
```

One command: fresh virtual-environment install; RLT fetched and built at the
pinned commit (or `RLT_RV_RLT_ROOT`); regression tests (recursive replay tests are skipped), including those
that run the RLT kernel; regeneration and kernel check of the formal artifacts
against the committed copies; the rlt-semantics workspace reaching
`VERIFIED`; byte-for-byte rebuilds of the Euler example. It ends with
`REPLAY PASS`. Includes the RV-004 comparative demonstration and a second pinned RLT build for the audit interface. Needs git, Rust/cargo, network access for the builds, and Linux user namespaces for comparative execution;
`RLT_RV_SKIP_KERNEL=1` skips the kernel steps and says so in its final line.

## Tests

```sh
python3 -m unittest discover -s tests -t .      # with the package installed, or PYTHONPATH=src
RLT_RV_RLT_ROOT=/path/to/rlt python3 -m unittest discover -s tests -t .   # adds the RLT kernel tests
```

Design decisions and known limitations: `docs/DECISIONS.md`.
