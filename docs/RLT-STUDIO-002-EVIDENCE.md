# RLT-STUDIO-002 — Developer evidence

2026-12-22. **Developer rehearsal PASS, awaiting independent acceptance.** Candidate `78e52864ec61d0bf45e0f7bacd9468aaa9ee1903`. Registration `3cbe1d6`, committed before the procedure. [How to run it](RLT-STUDIO-002-ACCEPTANCE-PROCEDURE.md).

| Control | Result | Record |
|---|---|---|
| B1 original stages on today's Studio | PASS: S01–S06 and S08, 71 tests, 0 skipped | [steps](evidence/rlt-studio-002/developer/steps.tsv) |
| B2 only this procedure's files are added | PASS | stage accepted-files-unchanged |
| B3 the original procedure on the base commit | fails at S07 accepted-files-unchanged, as predicted; every other stage that ran passes | [steps](evidence/rlt-studio-002/developer/b3-original-procedure-steps.tsv), [changed files](evidence/rlt-studio-002/developer/b3-changed-files.txt) |
| B4 one altered SDK file | FAIL, as required: refused in the checkout, the wheel and the installation, although all Studio tests pass | [steps](evidence/rlt-studio-002/developer/b4-altered-sdk-steps.tsv) |
| B5 the SDK is the accepted one | PASS at the checkout, wheels, installation, and after the tests | [steps](evidence/rlt-studio-002/developer/steps.tsv) |
| B6 altered SDKs refused | 14 of 14, and 2 accepted cases accepted | [cases](evidence/rlt-studio-002/developer/pin-controls.json) |

B4 shows why the separate check matters: **Studio's own tests pass on an SDK that was changed.**

B3 ran with the nested SDK-002 procedure and the browser stages skipped, because the failing stage comes before both. B4 ran on the previous candidate, `5a5c0a6`, which differs in one line of the control program.

## Earlier runs, kept

1. `dd30a3a`: original-stages failed. The two texts were identical; my minimum length was wrong (60 lines, the section has 48). [steps](evidence/rlt-studio-002/developer/first-run-dd30a3a-steps.tsv)
2. `5a5c0a6`: sdk-pin-controls failed. A throwaway commit inside a control met this machine's commit-signing setting. [steps](evidence/rlt-studio-002/developer/second-run-5a5c0a6-steps.tsv)

Neither run touched Studio, the SDK or a registered expectation.

## Environment

Ubuntu 24.04, Python 3.13, Rust 1.97.0, an ordinary user, Chromium headless, Nanoda supplied from earlier builds. The VPS differs in Ubuntu and Python versions.
