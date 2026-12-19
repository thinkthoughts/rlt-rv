# RLT-SDK-004A — Addendum 001: reproduction hardening, inventory verification and policy amendment

Recorded 2026-12-18 on branch `rlt-sdk-004-audit`, after review of the [audit](RLT-SDK-004A-AUDIT.md) (`dac176e`).
Status: **ADDENDUM PUBLISHED — STOPPED FOR REVIEW.** Developer-side run; acceptance of 004A remains Dan's decision.

## Scope

The review provisionally supported the audit's findings and its five-item SDK-004B batch, and asked for four corrections before acceptance:

1. a fail-closed reproduction procedure;
2. verification of the registered evidence inventory, with negative controls for the procedure's own failure propagation;
3. an amended semantic policy proposal in which byte identity cannot bypass type validation, registered field coverage or required-path checks, and raw byte identity is distinct from canonical representation identity;
4. the original findings and evidence preserved, with the correction recorded separately.

Everything here is a new path. The original audit documents, evidence, probe harness, results and `reproduce.sh` are unchanged since `dac176e`, and the hardened procedure checks this on every run. The original findings, classifications and the SDK-004B proposal stand as published. No accepted implementation, SDK-004B work, deployment or merge.

## 1. Correction: the original reproduce.sh could report success after failures

The original `docs/evidence/rlt-sdk-004a/reproduce.sh` printed problems and carried on. Its exit status was 0 in each of these cases (line numbers in that file):

| Weakness | Where |
|---|---|
| a missing registered ancestor only omitted a line of output | line 20 |
| files changed outside the audit paths were listed, then `\|\| true` | line 23 |
| a reused kernel directory was trusted whenever `target/release/rlt` existed: no commit, clean-tree or digest check | line 29 |
| each failed test suite became `echo "... FAILED"` | lines 46–48 |
| a failed probe harness became `echo "probe harness reported PROBE_ERROR"` | line 52 |
| outcomes were compared by position with `zip`: missing, extra and duplicated IDs went unseen, and a mismatch only printed | lines 53–57 |
| no inventory verification, no check that the tests ran in the registered number, no check that the installed packages came from the checkout | — |

The audit's recorded results came from direct runs and are unaffected; the gap lay in the procedure offered for reproducing them. The original script stays in place as published, and the addendum adds a separate procedure, so the record shows both.

## 2. Hardened procedure

[`addendum-001/reproduce-hardened.sh`](evidence/rlt-sdk-004a/addendum-001/reproduce-hardened.sh) with [`verify.py`](evidence/rlt-sdk-004a/addendum-001/verify.py) (standard library only). Registered exit statuses: **0** every stage ran and every check held; **1** a check failed; **2** usage or environment error; **3** a partial run (`RLT_004A_ONLY`) whose selected stages held — a partial run never returns 0.

| Stage | Checks (each fails closed) |
|---|---|
| identity | `e3d413b`, `241163b`, `2fb24b8`, `d699da7`, `dac176e` are ancestors of HEAD, in registered order; planning blobs `e18e128…`/`75e43d8…` at `b26006d`; every change since `e3d413b` lies within the audit paths; the registration is unchanged since `d699da7`; the original audit findings and evidence are unchanged since `dac176e`; clean working tree |
| inventory | original `SHA256SUMS` pinned at `2f5474d8…`; both inventories well formed, without duplicate or unsafe entries, every digest verified, and the listed set equal to the files present in the covered paths (no missing, no unlisted) |
| kernels | for fresh and reused checkouts alike: git checkout at the pinned commit, clean tracked files, executable digest equal to the recorded one (`RLT_004A_ACCEPT_HOST_BUILD=1` accepts a different host build explicitly and writes that into the summary) |
| install | the interpreter imports `rlt_rv`, `rlt_sdk`, `rlt_studio` from an installation (not the checkout) whose files equal the checkout's |
| suites | exit 0, exactly one `Ran N` with N = 262 / 116 / 52, final status `OK`, no `FAIL:`/`ERROR:` entries |
| probes | harness exit 0 and a results file present; strict JSON (duplicate keys refused); unique IDs; ID set equal to the recorded run; same outcome and requirement per ID; summary consistent with the records; no `PROBE_ERROR`; no `SKIPPED` |

## 3. Inventory verification

The registered inventory of the original audit (`docs/evidence/rlt-sdk-004a/SHA256SUMS`, digest `2f5474d88c4ff0af29bde3bd92019810ce1ec232d75e03d75ad02f046882cc0c`) verifies completely: **18 of 18 entries** match, covering the three audit documents and every file under `docs/evidence/rlt-sdk-004a/` outside this addendum, with no unlisted file. The addendum has its own inventory, `addendum-001/SHA256SUMS`, checked the same way. As before, digests identify bytes; they authenticate no operator and make no run independent.

## 4. Negative controls of the procedure itself

[`addendum-001/negative-controls.sh`](evidence/rlt-sdk-004a/addendum-001/negative-controls.sh) injects one fault per control into a fresh clone of the addendum commit, a substitute interpreter (which forwards everything to the real one except the behaviour under test), a kernel directory or a results file, and requires the registered exit status. Result: **33 of 33 controls pass**, each failing at the intended check (logs: `results/negative-controls/`, table: `controls.tsv`).

| Group | Controls (expected status) |
|---|---|
| usage and partial runs | NC-00 no work directory (2); NC-01 unknown stage (2); PC-01 clean partial run reported as partial (3) |
| failed test suites | NC-02 suite exits nonzero; NC-03 zero tests with `OK`; NC-04 fewer tests than registered; NC-05 `FAILED` with exit 0 (all 1) |
| probe errors and outcome comparison | NC-06 harness reports a probe error; NC-07 harness exits 0 with no results; NC-08 one mismatched outcome; NC-09 missing ID; NC-10 extra ID; NC-11 duplicated ID; NC-12 skipped probe; NC-13 summary disagreeing with records; NC-14 duplicated JSON key (all 1) |
| ancestry and accepted files | NC-15 history rewritten without the registered ancestors; NC-16 accepted source altered and committed; NC-17 accepted source altered, uncommitted; NC-18/NC-19 an original finding rewritten together with a consistent inventory (caught by the git check and by the inventory pin); NC-20 registration edited (all 1) |
| inventories | NC-21 inventoried file altered; NC-22 unlisted file added; NC-23 inventoried file removed; NC-24 duplicated inventory entry; NC-25 unlisted file in the addendum (all 1) |
| reused kernel identities | NC-26 wrong commit; NC-27 modified tracked file; NC-28 substituted executable; NC-29 not a git checkout (all 1) |
| installed packages | NC-30 interpreter without the packages; NC-31 installed file differing from the checkout (all 1) |

**Positive control.** The full hardened procedure on a clean clone of the addendum commit (`7b2933b`), with a freshly created virtual environment (Python 3.13.18) and the three kernels reused and verified: **exit 0**, all twelve checks passing — RLT-RV 262, SDK 116 and Studio 52 tests run and OK, and all 33 probe outcomes identical to the recorded audit run (logs: `results/positive-run/`).

## 5. Semantic policy amendment

[RLT-SDK-004A-SEMANTIC-POLICY-AMENDMENT-001.md](RLT-SDK-004A-SEMANTIC-POLICY-AMENDMENT-001.md) withdraws the original proposal's rule that byte identity implies equivalence (principle 2 and verdict rule C2) and replaces it:

- three identities reported separately: **raw byte identity** (digests of stored bytes), **canonical representation identity** (digests of the strictly parsed document under a named, versioned canonicalization) and **semantic equivalence under a policy**;
- identity is an observation, never a verdict rule: integrity (V1), per-side type validation (V2, `INVALID`), required paths and unknown fields (V3, `INCOMPLETE`) are checked on each side before any value comparison, so `EQUIVALENT` always means intact, conforming, fully covered and equal;
- fixtures F21–F28, including identical copies of an invalid document (F21–F25), which any implementation must reject even when its comparator is mutated into an identity shortcut.

The original proposal document stays as published.

## Limitations

- Developer-side run: the controls show that the procedure propagates the injected faults, and the positive run shows that it can succeed here; neither is an independent verification.
- `RLT_004A_ACCEPT_HOST_BUILD=1` relaxes the executable digest check by operator choice (needed on hosts whose builds differ, as the SDK-002 cross-machine record shows); with it, a substituted executable at the right commit and clean tree would pass, and the summary records that the option was used.
- Optional OxiLean and Nanoda backends and the Studio browser tests remain outside the procedure, as in the original audit.
- The registered test counts (262/116/52) bind the procedure to this lineage; a later candidate needs its own registered counts.

## Deliverables (new paths)

| Path | Content |
|---|---|
| `docs/RLT-SDK-004A-ADDENDUM-001.md` | this record |
| `docs/RLT-SDK-004A-SEMANTIC-POLICY-AMENDMENT-001.md` | the policy amendment |
| `docs/evidence/rlt-sdk-004a/addendum-001/reproduce-hardened.sh`, `verify.py` | fail-closed procedure and checks |
| `docs/evidence/rlt-sdk-004a/addendum-001/negative-controls.sh` | the 33 controls |
| `docs/evidence/rlt-sdk-004a/addendum-001/results/` | control logs and table; positive-run logs, summary and probe results |
| `docs/evidence/rlt-sdk-004a/addendum-001/SHA256SUMS` | inventory of everything above |

Stopped for review.
