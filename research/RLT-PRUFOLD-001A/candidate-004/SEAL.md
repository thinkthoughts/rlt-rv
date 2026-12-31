# Candidate 4 seal

Sealed 2026-12-31 by Claude, on Dan Hawkley's instruction, before any SP1 compilation or proof.

- **Candidate commit:** `df50a75b42e84ae3f746069393822340f6295f66`
- **SP1 pin:** `7534b7c89e2747b42a2b989abc9c2a7518118ab8`
- **Source tree after changes:** `2bb4e7b7a039466e624b9e78a19544bc15781f16`
- **Control registration:** CONTROL-REGISTRATION-001.md, in the same commit

| File | SHA-256 |
|---|---|
| `acquire.sh` | `a1b368d34d4c753bde94b557bbdb679996756d509a2db21960affb085a1a65ef` |
| `packages.txt` | `02ef54bb900956ad48b94559ec4dbd0868c7ef22f8d6c5e56807e6b5614dd79a` |
| `build.sh` | `5dbb58b1927ec8cc6980433f74a1b72f912c739048a6fe49ebc5c261073fff39` |
| `check_inputs.py` | `de2b9b82b2925ccb92035f3acb4057aff5cef6d3cfeef7d475eadb518e34f827` |
| `apply_changes.py` | `12be4817d7c869242ffae683c9cf8ee4e34cf8a636a4c96c80e42c3bfc28b6f1` |
| `rlt_verify.rs` | `2b9b2d16a9735827bab284d568d45d84cee20766af3783e5eb947deb20c0b3ee` |
| `../sp1_local_fib.rs` | `c928d3c0f40465c722cfd6c99dcc85523b4a12652061fcf7f3d5be377fae4ceb` |
| `../sp1_locked_build.rs` | `75fb7dac7b374dfd872c96ac238a2b1a31df41a45c499fe4e9eb98d04da44df5` |
| `CONTROL-REGISTRATION-001.md` | `ada9168b7db93f440876bae1295f2ba49295103b17e13fda4df4e511ed1b572d` |
| `test_check_inputs.py` | `bf73dc4daa6c38140c03eb166b7c3daa8e9cbc5ff49dcedaff5110446c206e6b` |
| `runner_controls.sh` | `5b6cc4f7feceeafee257f572cb869b10c9d36d3927acaa99237cbf5690b3919c` |

Any change to these files needs a new candidate. Run from the candidate commit, not the branch tip.

**Status at seal:** acquisition and `fetch` rehearsed in a sandbox. B02 build NOT_RUN. B03 to B05 NOT_RUN.
`rlt_verify.rs` is uncompiled, and no independent reviewer has read it. Compilation needs separate
authorization.

This seal records order and content. It is not an acceptance, and its date rests on the commit and push.
