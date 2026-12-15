# RLT-SDK-003 — Procedural amendment 001: the PATH it is run with

Registered with [RLT-SDK-002-CORRECTION-001](RLT-SDK-002-CORRECTION-001.md). It amends how the accepted procedure is invoked. `scripts/sdk003-acceptance.sh`, `sdk/scripts/acceptance.sh`, the SDK-003 registration, its acceptance and its evidence keep their accepted bytes.

## Exposure

The procedure unsets the backend variables, and the SDK then falls back to PATH. On a host with `oxilean-verify` or `rlt-oxi-nanoda-perdecl` on PATH, some stages meet a backend nobody named.

Measured with wrappers reachable only through PATH that log every execution:

| Stage | PATH-only backend discoverable | Executions | Effect |
|---|---|---|---|
| `regression-backends-absent` (256 tests, without `test_replay`) | yes | 0 | none: these tests use variables and stubs |
| `sdk-backends-absent` | yes; the doctor lists both as available | 0 | the stage's label is wrong in the doctor's output only: its absence tests set their own PATH |
| `nanoda-pinned`, both backends named | yes | 0 | none |
| `regression-backends-present` | yes | 0 | none |
| `sdk-backends-present` | yes | 3, all Nanoda | `rlt-sdk lean demo` looks for Nanoda by the default search, so a build with no established identity took part beside the named ones |

By reading: with no OxiLean named, the Nanoda regression would take one from PATH as its reference.

## Amendment

Run the procedure on a PATH without either name:

```sh
P=$(sh scripts/backend-free-path.sh NEW_DIRECTORY) && PATH=$P sh scripts/sdk003-acceptance.sh OUT_DIR ...
```

Backends still take part where `RLT_SDK_OXILEAN_VERIFY` and `--build-nanoda` (or the two Nanoda variables) name them. `scripts/sdk002-acceptance.sh` does this itself for its nested SDK-003 stage, establishes absence beforehand, and afterwards checks what the nested stage reported.

## Effect on the accepted result

The accepted SDK-003 results stand as recorded. No stage expectation, pin, digest or verdict changes. The measured exposure is limited to the doctor's listing and to the Nanoda rows of one demonstration. The same procedure passes with neither backend on PATH, in the cloud workspace and on GitHub Actions. Whether the VPS acceptance of SDK-003 itself met a PATH-only backend is not recorded, and is not inferred here.
