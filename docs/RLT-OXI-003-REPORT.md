# RLT-OXI-003: developer report

2026-12-24, developer results of one cloud machine. **Awaiting independent acceptance.** [Registration](RLT-OXI-003-REGISTRATION.md) · [guide](RLT-OXI-003-GUIDE.md) · [acceptance instructions](RLT-OXI-003-ACCEPTANCE.md) · [evidence](evidence/rlt-oxi-003/developer/)

| | Branch | Candidate |
|---|---|---|
| Registration, before any code | `rlt-oxi-003` | `9afac552` |
| **Part A**, cross-kernel controls | `rlt-oxi-003` | `62febda11adfcbf1abe5066507f76cf75d5b0f10` |
| **Part B**, SDK correction, on top of A | `rlt-oxi-003-c1` | `893fb448a99930f79fb5047c90a409ff0d0ca083` |

## Status of the programme

| Item | State |
|---|---|
| **Completed** | O0, O1, O1-F01 and O2, accepted. Reused here and not repeated |
| **Pending** | O3 (47 of 50) and F1, both waiting for an independent run; RV-DEV-017, likewise; now this stage |
| **Blocked or on hold** | F1-C1 until O3 and F1 are accepted; RV-DEV-016 and 018 until 017 is; O4 and SDK-004D by your decision of 2026-12-22 |
| **Upstream** | Nanoda's indexed-projection panic: candidate patch, no issue filed. OxiLean's rejection at very low fuel: F1, no issue filed. Both stay unreported until accepted |

**SDK-004D is registered as the independent acceptance of the SDK batch.** Backend integration belongs to RLT-OXI-001 and RV-DEV-009. Its hold is kept.

## What was wrong

The adapters corrected in O1 hold. The gaps were in the code that reads their results, reproduced on unmodified `5b8a95e` with real kernels.

| Id | Finding | State |
|---|---|---|
| G1 | A comparison made on a valid proof was taken for an obligation on a rejected one: `SATISFIED` | corrected in B: `UNRESOLVED` |
| G2 | Closures, row classes and engine status were believed as written | corrected in B |
| G3 | A program that accepts everything passes as Nanoda without a build record | listed as open in B; refused in A. **Your ruling** |
| G4 | `lean compare` ended with 0 after a rejection or a crash | `--verdict-exit` in B, opt-in |
| G5 | A proof resting on `sorryAx` counted as `agree_pass`, without a word about axioms | refused in A and by `--verdict-exit` |
| G6 | Declaration-outcomes documents hold neither closures nor executable identity | **open**, needs a new format |
| G7 | The reader of `lean verify` reports has the gap of G1 | **open**, needs a new report format |
| G8 | Two valid theorems with different axioms give `UNRESOLVED` when requested together | **open**, fails safe; after RV-DEV-017 |

G1, G2 and G7 need a wrong document that was recorded consistently. A plain edit of workspace evidence was already refused.

## Results

| Check | Result |
|---|---|
| Registered result controls, amendment 003 included | 46 of 46 |
| Evidence controls | 15 of 15 |
| Deliberately wrong versions | 17 of 17 caught |
| SDK correction, K01 to K10 | all as registered; on the accepted base the same tests show the old behaviour |
| Corpus with real kernels, against the **accepted O2 matrix** | 789 of 789 cells, local and closure |
| Live targets with real kernels | **9 of 10.** L08 deviates |
| Accepted suites, base / A / B | RLT-RV 285 / 289 / 289 and SDK 139 / 139 / 148 run, none failed; the same 13 and 15 skipped as at the base |

**L08 stays a deviation.** I registered `NOT_ESTABLISHED` for a proof that both kernels reject, as the O2 matrix already showed. L10 covers the case that was meant.

**Two errors in my first implementation** were found in review: a target that is itself an axiom, and unsafe declarations under a target, both ended as `ACCEPTED`. A06 and A07 were registered, seen to fail, then corrected. The first 59 controls had missed them, which is a reason for the reviewer to bring cases of their own.

## Backend compatibility

| | Lean 4 | OxiLean 0.1.7 | Nanoda, pinned | Nanoda, patched candidate | Doppio |
|---|---|---|---|---|---|
| Reads | source | export | export | export | outside this stage |
| Verdict per declaration | none from a module check | yes, per record | yes, through the RLT harness | the same | to be established in RLT-DOP |
| "Unsupported" apart from "rejected" | – | yes, **except at very low fuel (F1)** | panics are `ERROR` | the same | – |
| Output names its input's digest | – | **yes** | **no** (E15) | no | – |
| Corpus, 263 records, local PASS / FAIL / ERROR | – | 250 / 13 / 0 | 251 / 4 / 8 | 256 / 7 / 0 | – |
| Role here | refused as declaration evidence until RV-DEV-016 | registered | registered | registered, never beside the pinned one | no profile; refused by name |

Their abilities differ, and the controls accept that: an engine that cannot check something is counted as not covering it.

## Limits

- `ACCEPTED` in scope `kernel` means that the named programs accepted these bytes. Correctness of a kernel and fidelity of the export to its source are outside it. Axioms are matched by name until RV-DEV-017 is accepted.
- **`full` cannot succeed yet**, by design: it waits for RV-DEV-017 and 018.
- The checker rebuilds results with the same code that made them. It finds altered evidence, and shares any error in that code.
- A build record is written by whoever builds. The digest in the request is the outside anchor.
- Nanoda's output can be replaced consistently (E15). Only a new run exposes that.
- Developer executables differ from those accepted on the VPS, and are marked `OTHER_BUILD`. Source, lock file and toolchain are the registered ones.
- All formats are PROVISIONAL. The Studio suite: 54 tests, none failed, 28 skipped, the same at the base and in part B. The RLT kernels were not installed here, so tests that need them were skipped at the base and in both candidates alike; they belong to the independent run.

## Stopped here

The next step is an [independent acceptance](RLT-OXI-003-ACCEPTANCE.md) of both candidates. Nothing was merged or released. Accepted files are unchanged in part A; part B changes three SDK files on its own branch.

Proposed line for the Priority Register, which I left untouched: *RLT-OXI-003 · cross-kernel controls · P0 · developer candidates `62febda1` (A) and `893fb448` (B), awaiting independent acceptance; G3 needs a ruling; G6, G7 and G8 open.*
