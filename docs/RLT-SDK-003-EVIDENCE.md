# RLT-SDK-003 — Release candidate and developer evidence

**Candidate: `f4669d152f37c38148eb3c63d69d9adda66cc3c5`** (tree `6f6303fdc3b3db39bc5757985a7d412dbaaff942`, branch `rlt-sdk-003`). Later commits on the branch add this record only.

These are developer results from an Anthropic cloud workspace and GitHub Actions. Independent VPS acceptance is pending.

## Run the independent acceptance

As the ordinary VPS user. Point the first variable at the installed `oxilean-verify`; its `build-provenance.json` is expected beside it.

```sh
export RLT_SDK_OXILEAN_VERIFY="$(find ~/.local/share/rlt-backends -name oxilean-verify -type f | head -n 1)"
git clone https://github.com/thinkthoughts/rlt-rv ~/rlt-sdk-003-source && cd ~/rlt-sdk-003-source
git checkout --detach f4669d152f37c38148eb3c63d69d9adda66cc3c5
sh scripts/sdk003-acceptance.sh ~/rlt-sdk-003-acceptance --build-nanoda \
   --candidate f4669d152f37c38148eb3c63d69d9adda66cc3c5 2>&1 | tee ~/rlt-sdk-003-acceptance.log
```

It took 43 minutes here and 38 minutes on GitHub Actions, longer than the estimate in the script header, and used about 200 MB in the output directory.

Expected last line: `RLT-SDK-003 ACCEPTANCE: PASS (f4669d15…)`. The record is `~/rlt-sdk-003-acceptance/{steps.tsv,skips.tsv,summary.json,SHA256SUMS}`. The procedure installs into temporary directories; from the permanent installation it uses only the `oxilean-verify` named above.

## Gates

Ordinary user (uid 30033), Ubuntu 24.04.5, Linux 6.18, Python 3.10.20, Rust 1.97.0, two cores. Every stage is in [`evidence/rlt-sdk-003`](evidence/rlt-sdk-003).

| Gate | Result | Evidence |
|---|---|---|
| G1 ancestry and pins | PASS | descends from `a87d30e`, `8af8d0f`, `1a93c6b`; three RLT pins; evidence files byte-identical to the baseline |
| G2 correspondence | PASS | 48 tests, 0 skipped |
| G3 outcomes and scope | PASS | 21 tests, 0 skipped; OxiLean identity |
| G4 RLT-RV-004 | PASS | recomputed `7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63`; refused without consent |
| G5 Nanoda fixture | PASS | both builds as registered; each refused under the other's name |
| G6 regression and installation | PASS | below |
| G7 procedure and record | PASS | `steps.tsv`, `skips.tsv`, `summary.json`, `SHA256SUMS` |

| G6 stage | Ran | Passed | Failed | Skipped |
|---|---|---|---|---|
| RLT-RV regression, optional backends absent | 262 | 257 | 0 | 5 |
| RLT-RV regression, optional backends present | 262 | 261 | 0 | 1 |
| Installed SDK tests, absent | 34 | 29 | 0 | 5 |
| Installed SDK tests, present | 34 | 34 | 0 | 0 |

Nine of the eleven skips name an absent optional backend. The other two are `test_extra_interpreters`, which needs `RLT_RV_EXTRA_PYTHONS`. `scripts/replay.sh` passed with both historical kernels, with formal artifacts and the Euler workspace identical. The offline installation, demonstrations and uninstall ran with the network removed from the first step.

**Without any optional backend** the same procedure ends `INCOMPLETE` (exit 3), as designed: 18 stages PASS, 0 FAIL, and 5 `NOT_RUN`, which are the three Nanoda stages and the two backends-present stages. Record: `evidence/rlt-sdk-003/backends-absent`.

**GitHub Actions** ([run 49549542666](https://github.com/thinkthoughts/rlt-rv/actions/runs/49549542666), on the candidate commit): all five jobs succeeded. They are the replay and SDK acceptance on Python 3.10 and 3.13, and this procedure with every backend.

## Historical results under the candidate

| Result | Outcome |
|---|---|
| Ten RLT-OXI-002 correspondence reports (evidence C) | 10/10 byte-identical |
| RLT-OXI-002 matrix (evidence D) | 12,024 rows, byte-identical |
| RLT-OXI-001 corpus, pinned Nanoda | 3,500 rows, 0 differ |
| RLT-NANODA-001 corpus, patched candidate | byte-identical; differs from pinned in the three registered `ProjRecIndexed` rows |
| `8af8d0f` against the candidate, 46 exports and 9 controls | 54/55 reports identical; `RecNameMixedStyle` gains `name_components` |

The Lean column of the matrix reuses the committed native record; Lean itself was not run. `evidence/rlt-sdk-003/historical/replay-historical.sh` is the script as run, with this workspace's paths. These replays used `88dd6e1`, whose `src/` and `sdk/src/` are identical to the candidate's.

## Identities

| Artifact | SHA-256 |
|---|---|
| `rlt_rv-0.4.0+sdk003-py3-none-any.whl` | `4c9482a5fb93f56252bfc327225adfcfee0646c4a16013f653a90de396fd983b` |
| `rlt_sdk-0.1.0.dev2-py3-none-any.whl` | `d5605f657a52b2de46e4007a00f8eed7d6739cf372fdcb9b9d3d7b9b994bb67e` |
| Nanoda harness, `pinned` | `49091e5c4886b621ba58d479b1287a1db16c679b246dbe92f47e8bcd8954b634` |
| Nanoda harness, `patched-candidate` | `76eee3f44cbf4f94d9407ffb02039ece7f17204cd8eb78648aaae99f5bd9bc44` |
| `oxilean-verify` 0.1.7, this workspace | `f6b543187edb1b40e02c5aaafc1b7cbf1d4f66ec239c33b861681e7103084ab0` |
| Nanoda regression result, `pinned` | `a97c24dc807c61831fc4065944f68953fa8c6118d836c882f80a63fd1baddaf7` |
| Nanoda regression result, `patched-candidate` | `5b4a512a6ac1c29002671ea3187870e90bd40366a530ee821f48be382e7c5088` |

Wheels are identical across builds of one commit with the same Python and setuptools. Each Nanoda variant built identically for two users in different directories; another machine may differ. The regression result digests include the backend digests, so they change with them. The procedure requires none of these values.

## Findings during acceptance

1. The first complete run (`88dd6e1`) ended `FAIL`: the two RLT-RV regression stages passed a wrong `unittest` argument and ran nothing. Corrected in the candidate.
2. Review after that run found that a failing middle step of two stages could be masked, because `set -e` has no effect inside a shell `&&` list. Those stages now run on their own.
3. That run's offline installation skipped RLT's generated library certificates, because PyYAML was missing. The candidate supplies it and requires the certificates.
