# RLT-STUDIO-002 — Independent acceptance procedure

Operator: Dan Hawkley, on the VPS, as an ordinary user. It covers today's Studio (0.1.0.dev3) on the accepted SDK. [Registration](RLT-STUDIO-002-REGISTRATION.md). It fits after O3 and F1 in the queue, and is independent of both.

## Run

```sh
git clone -b rlt-studio-002-acceptance https://github.com/thinkthoughts/rlt-rv studio2 && cd studio2
git checkout --detach 78e52864ec61d0bf45e0f7bacd9468aaa9ee1903
export RLT_SDK_OXILEAN_VERIFY=…        # the executable accepted under O1, with its provenance record beside it
sh scripts/studio002-acceptance.sh ~/studio2-acceptance --candidate 78e52864ec61d0bf45e0f7bacd9468aaa9ee1903
```

- **Nanoda** is built during the run. To use the builds accepted under O1 and O2, add `--nanoda PINNED PATCHED` with the paths of the two `rlt-oxi-nanoda-perdecl` executables.
- **Needs** 3 GiB free, cargo, and network access for the builds and the test browser. Studio itself is tested without network.
- **Time:** the rehearsal took about four minutes on two cores with Nanoda supplied.
- `~/.local` installations are listed before and after, and must be unchanged.

## Reading the result

The last line must be `RLT-STUDIO-002 ACCEPTANCE: PASS` with the candidate commit. All 36 stages must pass, with 0 skipped tests.

| Stage of S07 | What a PASS says |
|---|---|
| accepted-files-unchanged | the candidate only adds this procedure, its checker, controls and documents |
| dev1-record-preserved | the first procedure, its acceptance record and its evidence are as recorded |
| accepted-records | the SDK-004C, O1 and O2 evidence verifies |
| original-stages | the test stages are the first procedure's own text |
| sdk-pin-checkout, -wheels, -installed, -after-tests | the SDK is the accepted one at each point |
| sdk-pin-controls | the pin check itself refuses 14 altered SDKs |

The pin check can also be run alone, on any clone: `python3 -I scripts/studio-sdk-pin.py`. Its accepted tree ids can be compared by hand with `git rev-parse 59a69fb:sdk` and `git rev-parse 1ce59dd:src`.

## Limits

- Chromium only, as before.
- Build records of the checkers are unsigned.
- Acceptance would cover this Studio on this SDK. P2-B changes Studio, and will need its own run.
