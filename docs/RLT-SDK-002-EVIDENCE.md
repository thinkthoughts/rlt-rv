# RLT-SDK-002 — Implementation candidate and developer evidence

**Candidate: `9ce83d3cb332e26855137a9ba2d04355cd195451`** (tree `b25ccf19fcb3eef9ec7947004ab9b1cb459c53b0`, branch `rlt-sdk-002-workspace`). Later commits on the branch add this record only.

These are developer results from an Anthropic cloud workspace and GitHub Actions. Independent VPS acceptance is pending.

## Run the independent acceptance

As the ordinary VPS user. The first line finds the installed `oxilean-verify`; its `build-provenance.json` is expected beside it.

```sh
export RLT_SDK_OXILEAN_VERIFY="$(find ~/.local/share/rlt-backends -name oxilean-verify -type f | head -n 1)"
git clone https://github.com/thinkthoughts/rlt-rv ~/rlt-sdk-002-source && cd ~/rlt-sdk-002-source
git checkout --detach 9ce83d3cb332e26855137a9ba2d04355cd195451
sh scripts/sdk002-acceptance.sh ~/rlt-sdk-002-acceptance --build-nanoda \
   --candidate 9ce83d3cb332e26855137a9ba2d04355cd195451 2>&1 | tee ~/rlt-sdk-002-acceptance.log
```

It took 53 minutes here and 44 on GitHub Actions, and left 193 MB in the output directory. For most of that time it is inside the SDK-003 stage, which prints only to `logs/sdk003.log`; progress is in `sdk003/steps.tsv`.

Expected last line: `RLT-SDK-002 ACCEPTANCE: PASS (9ce83d3c…)`. `INCOMPLETE` means that nothing failed and some stage was `NOT_RUN`. The record is `steps.tsv`, `skips.tsv`, `summary.json`, `identities.txt` and `SHA256SUMS`, with every workspace, package and replay under `workspaces/`. The procedure writes only to the output and temporary directories, and uses two temporary installations, one as developer and one as reviewer. From the permanent installation it uses only the `oxilean-verify` named above.

## Gates

Ordinary user (uid 30033), Ubuntu 24.04.5, Python 3.10.20, Rust 1.97.0. 28 stages PASS, 0 FAIL, 0 NOT_RUN. Record: [`evidence/rlt-sdk-002`](evidence/rlt-sdk-002).

| Gate | Result | Evidence |
|---|---|---|
| W01 registration | PASS | 9 tests: identifiers, duplicate keys and paths, escapes, malformed JSON, references, expectations |
| W02 arithmetic | PASS | 30 = 2 × 3 × 5 proved, replayed from its certificate; altered proof `NOT_VERIFIED`, wrong goal `STATEMENT_MISMATCH`; exact request, certificate and result kept |
| W03 Lean | PASS | five OxiLean controls (valid, wrong statement, changed dependency, invalid term, `sorryAx`) and an engine comparison, native and normalized; with the backend absent, six obligations explicitly unresolved |
| W04 RV004 | PASS | assessment `7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63`; the subject is not run unless named by digest |
| W05 integrity | PASS | 18 tests, and frozen-record controls on the command line |
| W06 package and replay | PASS | 11 tests; every example reproduced by the reviewer installation |
| W07 offline, consent | PASS | 17 tests; all workspace commands ran in a namespace with no network |
| W08 preservation | PASS | the accepted SDK-003 procedure, unchanged: G1–G7 PASS, 26 stages |

| Suite inside W08 | Ran | Passed | Failed | Skipped |
|---|---|---|---|---|
| RLT-RV regression, optional backends absent | 262 | 257 | 0 | 5 |
| RLT-RV regression, optional backends present | 262 | 261 | 0 | 1 |
| Installed SDK tests, absent | 105 | 97 | 0 | 8 |
| Installed SDK tests, present | 105 | 105 | 0 | 0 |

Of the 17 skips, 15 name an absent optional backend in a stage that removes it. The other two are `test_extra_interpreters`, which needs `RLT_RV_EXTRA_PYTHONS`.

**GitHub Actions** ([run 49612699118](https://github.com/thinkthoughts/rlt-rv/actions/runs/49612699118), on the candidate): all five jobs succeeded, including this procedure with every backend, 28 of 28 stages.

## Replay across machines

The five packages built on the GitHub runner (Ubuntu 26.04, Python 3.10.22) were replayed in the cloud workspace (Ubuntu 24.04, Python 3.13.18, another kernel build), each against its separately kept manifest digest. All five are `REPRODUCED`. 25 obligations had equal stable fields. In the backend-absent package the six optional Lean obligations are `NOT_COMPARABLE`, because the runner recorded no outcome there. Records: [`cross-machine-replay`](evidence/rlt-sdk-002/cross-machine-replay). Both machines were operated by the developer, so this shows portability and is not an independent review.

## Blast radius

**Of the RV004 correction, measured through a workspace:** one file, one line added and one removed; one file unchanged. Three cases corrected, none regressed. Six controls have identical observations. The negative control fails on both versions as registered, with a changed observation.

**Of this implementation on accepted code:**

| Accepted content | Change |
|---|---|
| `src/`, `tests/`, `examples/`, `formal/`, `backends/`, SDK-003 procedure | none, byte-identical to `f4669d1` |
| SDK client, discovery, process, results, correspondence, Lean and demonstration modules, and their tests | none, byte-identical to `f4669d1` |
| `rlt_sdk/cli.py` | the `workspace` command is added |
| `rlt_sdk/_pins.py`, `sdk/pyproject.toml` | version 0.1.0.dev3, one format name, package data |
| Three kernel pins, outcome specification 1.0.0, RV004 digest | unchanged |
| CI | the SDK-003 job is replaced by the SDK-002 job, which runs the SDK-003 procedure unchanged |

## Do the tests notice a missing guard?

Thirty-seven single edits, each removing or weakening one guard in the workspace code, were applied one at a time to the candidate. Its suite passes unedited and fails for every one of them. The first rounds left survivors, and they led to these corrections:

1. A comparison *claim* could register `ERROR` or `NOT_RUN` as an engine's expected outcome and be satisfied by it. Registration now accepts only `PASS` for a claim and `PASS`, `FAIL` or `UNSUPPORTED` for a control, for declaration and closure.
2. An additional file in `reports/`, a contradiction inside an incomplete replay, a run interrupted after a good one, and a comparison target absent from the export were handled correctly and had no test. Each has one now.

These edits were chosen by hand. They are evidence about those guards and no measure of overall coverage.

## Identities

| Artifact | SHA-256 |
|---|---|
| `rlt_sdk-0.1.0.dev3-py3-none-any.whl` | `4667d97a589c7b1ad8d69caf55123bfef6642700045a9185cfe40f923205f48c` |
| `rlt_rv-0.4.0+sdk003-py3-none-any.whl` | `c7669ec337b6c549b4ef0da911e996f637a4c4888062af2551005315751af831` |

The `rlt-rv` wheel has the accepted source and label. Its digest differs from the accepted wheel's because wheels carry the commit time and the README. The procedure requires neither value.

Limits, trust boundaries and implementation findings: [RLT-SDK-002.md](RLT-SDK-002.md).
