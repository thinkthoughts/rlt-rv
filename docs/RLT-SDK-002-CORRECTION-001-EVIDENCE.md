# RLT-SDK-002 — Correction 001: candidate and developer evidence

**Candidate: `2fb24b8c2b3150ac612f8886c04bb2c77f4a9919`** (branch `rlt-sdk-002-workspace`). It replaces `9ce83d3`, whose independent acceptance failed. Later commits on the branch add this record only. Cause and change: [RLT-SDK-002-CORRECTION-001.md](RLT-SDK-002-CORRECTION-001.md).

These are developer results. Independent VPS acceptance is pending.

## Run the independent acceptance

As the ordinary VPS user, with PATH as it normally is. Both directories are new, so the failed run's source and evidence stay where they are.

```sh
export RLT_SDK_OXILEAN_VERIFY="$(find ~/.local/share/rlt-backends -name oxilean-verify -type f | head -n 1)"
S=$(mktemp -d ~/rlt-sdk-002-c1-source.XXXXXX); O=$(mktemp -d ~/rlt-sdk-002-c1-acceptance.XXXXXX); echo "$S $O"
git clone https://github.com/thinkthoughts/rlt-rv "$S" && cd "$S"
git checkout --detach 2fb24b8c2b3150ac612f8886c04bb2c77f4a9919
sh scripts/sdk002-acceptance.sh "$O" --build-nanoda \
   --candidate 2fb24b8c2b3150ac612f8886c04bb2c77f4a9919 2>&1 | tee ~/rlt-sdk-002-c1-acceptance.log
```

It took 53 minutes here and 43 on GitHub Actions. Two early lines show that the corrected condition is being met:

- `backends discoverable on this host's PATH:` should name the two executables in `~/.local/bin`, resolved to their files.
- `W03 backend-absence-established: PASS` follows. On FAIL the procedure stops there.

Expected last line: `RLT-SDK-002 ACCEPTANCE: PASS (2fb24b8c…)`, from 36 stages. The permanent installation is only read: its PATH entries are listed, and the named `oxilean-verify` is run.

## Results

Both hosts had both backends on PATH, as links, with no build record beside Nanoda.

| | Cloud workspace, uid 30033, Python 3.10.20 | GitHub Actions ([run 49649750215](https://github.com/thinkthoughts/rlt-rv/actions/runs/49649750215)) |
|---|---|---|
| Host PATH, variables unset | OxiLean and Nanoda discoverable | OxiLean and Nanoda discoverable |
| Stages | 36 PASS, 0 FAIL, 0 NOT_RUN | 36 PASS, 0 FAIL, 0 NOT_RUN |
| W01–W08 | PASS | PASS |
| Nested SDK-003, G1–G7 | PASS | PASS |
| Installed SDK tests, backends absent | 116 ran, 107 passed, 9 skipped | the same |
| Installed SDK tests, backends present | 116 ran, 116 passed | the same |
| RLT-RV regression, absent and present | 262 ran: 257 passed, 5 skipped; 261 passed, 1 skipped | the same |

The other four CI jobs succeeded. Of the 18 skips, 16 name an optional backend in a stage without it; the other two need `RLT_RV_EXTRA_PYTHONS`.

| New stage | Shows |
|---|---|
| `backend-absence-established`, `installed-backend-absence` | the SDK's own discovery finds neither backend, before the nested procedure and before the workspaces |
| `sdk003-absence-evidence` | the nested absent stage's SDK reported neither backend |
| `backend-isolation-controls` | 10 controls: PATH only, one backend only, links and duplicates, a variable left set, a wrong executable, mislabelled evidence |
| `lean-absence-in-evidence` | no optional obligation ran, for developer and reviewer |
| `installed-backends-identified`, `lean-identities-in-evidence` | exactly the named executables were discovered, and each obligation ran on them, by SHA-256 |
| `path-only-exposure-reproduced` | with the real backends: exposed, all six run; isolated, none does |

Further checks, outside the procedure:

- With isolation deliberately broken, the procedure recorded FAIL at its first stage, ran nothing else and exited 1.
- Thirteen single edits, each removing or weakening one check in the two new scripts, all made the new tests fail.

## Blast radius, measured

| | Compared with candidate `9ce83d3` |
|---|---|
| Obligation outcomes | 124 rows from both new runs (native status, stable fields, test obligation, expectation) are identical to its passing GitHub Actions run, for developer and reviewer |
| Package contents | all 76 files of the `rlt-sdk` wheel and all 62 of the `rlt-rv` wheel are byte-identical |
| Repository outside `docs/` | 2 files changed, 3 added; no SDK or RLT-RV source |
| RV004 digest | `7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63`, recomputed |

The wheel files have new digests, because wheels carry the commit time: `rlt_sdk-0.1.0.dev3` `96ed91f1941286b118a5d1273859009d400163616694533ebf83009445dd848b`, `rlt_rv-0.4.0+sdk003` `91907254fb2113a409a1668a64185db12cbc80b2a70f80fa8be1301ea3eb4660`.

Records: [`evidence/rlt-sdk-002-correction-001`](evidence/rlt-sdk-002-correction-001).
