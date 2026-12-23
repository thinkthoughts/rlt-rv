# RLT-STUDIO-002 — Acceptance of the current Studio: registration

Registered 2026-12-22, before the procedure was written. Approved by Dan Hawkley as step P2-0 of [SISTER-P2](https://github.com/thinkthoughts/sister/blob/sister-p2-draft-handoff/docs/SISTER-P2-REGISTRATION.md). **It adds a procedure and records. Studio, the SDK, RLT-RV and all accepted evidence stay byte-identical.**

## Why a second procedure

Studio 0.1.0.dev1 was accepted at `241163b` with [studio001-acceptance.sh](../scripts/studio001-acceptance.sh). Its stage S07 requires every file outside Studio to equal commit `d432ab1`. The accepted SDK-004B, 004C, O1 and O2 work changed 26 of those files, so that script fails on today's code by design. The script and the [dev1 acceptance record](RLT-STUDIO-001-INDEPENDENT-ACCEPTANCE.md) stay as they are.

## Subject

| | |
|---|---|
| Base | `5b8a95e3541be478cee18e3a52305681daa41641`: code of the accepted O2 candidate `1ce59ddcb6811c83fde614ace26968620033bde8`, plus its acceptance records |
| Studio | 0.1.0.dev3, `studio/` tree `50597ee8901607a315c41c71bf000f0543404904` |
| Accepted SDK pin | `rlt-sdk` 0.1.0.dev5, `sdk/` tree `b891b732f38908e7a93205c196e2c1a8d0fdbe64`, unchanged since SDK-004C at `59a69fb` |
| RLT-RV | `src/` tree `94988075c43424a2ec94e2d0c10222d6da340319`, accepted under O2 |

## Gates

| Gate | Content |
|---|---|
| S01–S06 | the original stages, with the same tests |
| S07 | **replaced.** Ancestry of the accepted candidates; every file of the base unchanged; the dev1 script and record unchanged; the seals and the archive of the SDK-004C, O1 and O2 records verify; the independent SDK pin check; Studio's SDK-004C tests |
| S08 | the original stages |

- **Text identity.** The test-suite section and the closing S08 section are the original's text, and the procedure compares them with the original on every run.
- **Nested SDK-002 run.** The original repeated it and took its wheels, kernel source and Nanoda builds from it. Here the wheels are built directly, the kernel source is fetched, and Nanoda is built or supplied. The accepted SDK-004C record stands in place of the repeat.
- `NOT_RUN` keeps the result at INCOMPLETE, as before.

## Independent SDK pin check

`scripts/studio-sdk-pin.py` imports neither the SDK, RLT-RV nor Studio. It holds the accepted identities as literals and compares them with:

1. the Git trees of the candidate commit, and the bytes of each file on disk;
2. Studio's dependency line and the SDK version;
3. every file inside the built wheels;
4. every installed file, before the test suites and again after them.

## Controls

| Id | Case | Required result |
|---|---|---|
| B1 | S01–S06 and S08 on the base | PASS, with no stage skipped |
| B2 | base compared with the candidate | only the new procedure, checker, controls and their documents are added |
| B3 | the original procedure on the base commit | `accepted-files-unchanged` fails and names files outside Studio; the output is kept |
| B4 | the new procedure on a commit with one altered SDK file | FAIL |
| B5 | the SDK pin check on checkout, wheels and installation | all equal |
| B6 | one changed byte in the checkout, the wheel or the installation; an added SDK file; a changed dependency line; a path file that would load another SDK | refused, each |

## Stop line

A developer rehearsal and a procedure ready for Dan's independent run. Acceptance is his. Changes to Studio belong to P2-B and wait for it.
