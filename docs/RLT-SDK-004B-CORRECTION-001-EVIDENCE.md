# RLT-SDK-004B — Correction 001: developer evidence

Branch `rlt-sdk-004b-integrity`. Registration `dec4a5f` (docs/RLT-SDK-004B-CORRECTION-001.md) precedes the implementation commits `3c5db58` and `d620b0b`.

**New pinned candidate: `d620b0badf15be5f614a8456dcaad881ba2bc4e8`** (tree `5c03de1ab89e5ef4b817aacd3bbec3e5f7fc1f91`).

The code under test is identical to the previous candidate `7a89954`: the commits since then touch only `scripts/sdk004b-acceptance.sh`, the registration document and the new helpers in `docs/evidence/rlt-sdk-004b/correction-001/`. B1–B5 are as before; SDK-004C is not begun; nothing is merged or deployed.

## Preserved

- Previous candidate `7a89954` and evidence commit `8603422` remain in history.
- Every file listed in `docs/evidence/rlt-sdk-004b/SHA256SUMS` (184 entries, digest `69929d94…5bfa`) is unchanged, including `check.py`, `procedure-controls.sh`, `docs/RLT-SDK-004B-EVIDENCE.md` and runs 1–3. Stage B0-INVENTORIES of the new procedure verifies it, together with the 004A and addendum inventories.

## What changed in the procedure

| Weakness | Correction | Where |
|---|---|---|
| Producers ran under `\|\| true` | Each producer's exit status is captured (`c=0; … \|\| c=$?`) and passed as `--producer-exit`; the stage check requires 0. The only accepted nonzero status is the original probe harness's exit 1 on the candidate, together with complete records whose sole `PROBE_ERROR` is P-003 carrying the amendment-002 signature. | `acceptance.sh`; `check.py` `producers_ok`, `_complete`, `c_probes` |
| Summarizer trusted labels and `-` rows | Exact header, four fields per row, statuses in {PASS, FAIL, UNAVAILABLE}, UNAVAILABLE only for B7-04/B7-08. A PASS stands only when its record lies inside the run, parses strictly, names the same stage and the expected check, holds no failures and carries that check's passing status. Every stage now writes such a record (new checks: inventories, kernels, offline-install, cli, discovery, present, identities). | `check.py` `STAGE_CHECKS`, `_summarize` |
| Identities and seal optional | Mandatory stage **B8-IDENTITIES** (candidate commit/tree cross-checked with B0-IDENTITY, host, tool versions from successful commands, kernels, both distributions, wheels, backends with provenance, browser). The run is sealed, and `finalize` verifies the seal (complete, no unlisted or altered file, stage table, summary, identities and every stage record covered) and recomputes the summary; its result is the procedure's exit status. | `check.py` `c_identities`, `c_seal`, `c_finalize` |

## Consolidated developer run — `runs/run-4-d620b0b/`

Full run with kernels, both optional backends and the test browser: **25/25 stages PASS, final PASS (exit 0), seal VERIFIED** over 148 files (manifest `31cdbe79…b19f`). The committed copy re-verifies with `check.py finalize`.

- Identities: kernels rlt `06763c7`, rv `58f1d40`, audit `5b89f97` (observed host-build digests; cross-machine identity stays open without independently supplied digests); backends oxilean-verify `f6b54318…`, nanoda pinned `49091e5c…`, patched `76eee3f4…` (equal to the SDK-003 records); Chrome for Testing 153.0.8010.12; distributions 0.4.0+sdk003/0.1.0.dev3/0.1.0.dev1 (baseline) and 0.4.0+sdk004b/0.1.0.dev4/0.1.0.dev2 (candidate).
- B6-01 accepted the candidate probe harness's exit 1 under the registered exception (P-003, amendment-002 signature, 33 complete records).
- Console: `runs/run-4-d620b0b.console.txt` (kept beside the run, since the sealed directory admits only sealed files).

## Controls

- **Correction controls** (`runs/correction-001-controls-d620b0b/`): **32/32** observe their registered exit status — C-01…C-11 producer exits, S-01…S-13 summarizer, I-01/I-02 identities, E-01…E-06 seal. Each failing control's log names the intended fault (for example C-06 `producer exit status(es) [0] in [1]`, C-04 the amendment-002 signature, S-08 `record names stage B7-01-RLTRV-SUITE`, E-04 the omitted record).
- **Earlier procedure controls** (`runs/procedure-controls-d620b0b/`): the unchanged `procedure-controls.sh` passes **24/24** against `d620b0b`. PC-17…PC-23 call the superseded `docs/evidence/rlt-sdk-004b/check.py` summarizer; the corrected summarizer gives exit 1 on all seven of those tables, since their PASS rows carry `-` in place of records. The correction's S-controls cover that ground.

## Independent VPS acceptance

```
git checkout d620b0badf15be5f614a8456dcaad881ba2bc4e8
sh scripts/sdk004b-acceptance.sh OUT        # optional: RLT_004B_EXPECT_SHA256_{RLT,RV,AUDIT}, backend and browser variables
```

Acceptance asks for exit 0 with `OUT/final.json` reporting `overall: PASS` and `seal: VERIFIED`. Work stops here for that independent acceptance.
