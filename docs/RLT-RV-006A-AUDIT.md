# RLT-RV-006A: audit of RV-DEV-013, 014 and 015

2026-12-23. **Audit complete, held for Dan's review.** Developer-side run. IDs 006A and 006B are proposed.

Code audited: `5b8a95e3541be478cee18e3a52305681daa41641`, the O2 closeout. Its `src`, `sdk`, `studio`, `spec` and `tests` equal the accepted O2 candidate `1ce59dd`. It is SDK-004C `59a69fb` plus the accepted O1 change to `src/rlt_rv/backends/engines.py`. Backlog read at `e66213a`.

## Result

| Requirement | Verdict | In place today | Missing |
|---|---|---|---|
| **RV-DEV-013** proof and execution | **CONFIRMED_GAP** | Timeouts withhold PASS. Correspondence words are refused as declaration outcomes. Axioms are found and named per theorem | Contract mode, termination evidence, any link between a theorem and a run, a class for compiler-trusting axioms |
| **RV-DEV-014** physical observation | **CONFIRMED_GAP**, fails safe | An observation is never promoted: it stays `RECORDED_NOT_ESTABLISHED` beside any proof. An empty lane prints "none" | Device, date, raw-data digest, analysis, uncertainty. A simulator log is accepted as an observation |
| **RV-DEV-015** strength of a bound | **CONFIRMED_GAP** | The SDK lists kernel proofs, Lean replays and recorded bytes apart. Assumptions lower a proof to `ESTABLISHED_UNDER_ASSUMPTIONS` | Direction of a bound, certificate or reviewed argument as a strength, combined statements, soundness and completeness of a census |

These requirements were written after the accepted code. The gaps are new work, and every earlier acceptance stands.

## Probes

18 probes: 6 HANDLED (one is the harness self-check), 8 EXCLUDED, 2 ABSENT, 2 BOUNDARY, 0 skipped, 0 errors. Two complete runs gave identical bytes. Accepted suites on the same code: RLT-RV 285 run, OK, 18 skipped; SDK 139 run, OK, 9 skipped. Skips are absent optional tools and count as unrun.

| Probe | Requirement | What the accepted code does | Class |
|---|---|---|---|
| P-100 | harness | false checks give `VERIFIED_FAIL` | HANDLED |
| P-101 | 013 | Velvet C16's theorem and the run that contradicts it sit in one workspace: `OBLIGATIONS_SATISFIED`, exit 0 | EXCLUDED |
| P-102 | 013 | one requirement holding a passing proof check and a failing run becomes `VERIFIED_FAIL`; two requirements stay apart, unlinked | BOUNDARY |
| P-103 | 013 | an agreeing run of a partial contract, with "termination evidence: none" written beside it, gives overall `VERIFIED` | EXCLUDED |
| P-104 | 013 | a timed-out run gives `INCOMPLETE` | HANDLED |
| P-105 | 013 | the outcome specification refuses correspondence words | HANDLED |
| P-106 | 013 | `native_decide`'s axiom is named in one flat list with all others | ABSENT |
| P-107 | 013 | the engine-comparison workflow reports no axioms | EXCLUDED |
| P-111 | 014 | the five observation fields are refused as unknown | ABSENT |
| P-112 | 014 | a file that says `backend=simulator` is listed as physical evidence, under either of two artifact roles | EXCLUDED |
| P-113 | 014 | the observation row reads the same with its raw data present or missing | BOUNDARY |
| P-114 | 014 | an empty lane prints "none" | HANDLED |
| P-115 | 014 | a verified kernel proof leaves the observation unestablished | HANDLED |
| P-121 | 015 | "the minimum is exactly 2" is `VERIFIED` by a check of "at least 2"; the true minimum is 3 | EXCLUDED |
| P-122 | 015 | a checked calculation and "reviewed by hand" both read `VERIFIED_PASS` | EXCLUDED |
| P-123 | 015 | a combined claim marked `kernel_checked` over a reviewed part is `VERIFIED`; the keys `strength`, `bound` and `combines` are dropped silently | EXCLUDED |
| P-124 | 015 | "2, 3, 5 are all the primes below 10" is `VERIFIED` by a soundness check | EXCLUDED |
| P-125 | 015 | kinds of evidence and assumptions stay visible in the SDK | HANDLED |

P-101 replays no proof. That both kernels accept the theorem comes from O3 control E02, whose independent acceptance is pending. In P-121, P-122 and P-124 the operator's own check is weaker than the claim's text; the gap is that the record has nowhere to say so.

## Findings

1. **P-103 is the most serious result.** It turns a run that supports nothing yet into overall `VERIFIED`, which the requirement forbids.
2. **A fixed list of axiom names would miss current Lean.** In Lean 4.35 each `native_decide` or `bv_decide` proof adds its own axiom, such as `O3.compiled._native.native_decide.ax_1_1` ([Lean source, `Native.lean`](https://github.com/leanprover/lean4/blob/eb6cafb7290e8bd5f2937522d8d804f58f02bafc/src/Lean/Meta/Native.lean#L75)). The class has to follow the naming rule.
3. **Closure outcomes matter.** `rlt-rv/declaration-outcomes/1` holds each declaration's own outcome. A theorem over a rejected dependency can read PASS there. The comparison document also holds the closure outcome, which is the one to use.
4. **Unknown requirement keys are dropped silently** (P-103, P-123). An operator can write a safeguard and lose it unseen. This is a separate small correction to accepted code, and is left out of the candidate.

## Work that can be reused

| Work | Offers | State |
|---|---|---|
| O3 E01–E07 (`018f214`) | a tested first form of the 013 rule, with fixtures | awaiting independent acceptance |
| Velvet 001A (`ff04165`) | contradicting runs, and 391 agreeing cases | awaiting independent acceptance |
| QSN-001 record builder | lanes, bound direction, weakest-part rule | awaiting independent review |
| RLT-EXT-001F registry | measurement gates capped at `evidence-submitted` | unmerged, research acceptance pending |

## Recommended order

1. **RV-DEV-013**, as [RLT-RV-006B](RLT-RV-006B-REGISTRATION.md). It closes a forbidden positive verdict, its rule has already been exercised, and it fits in new files alone.
2. **RV-DEV-015.** It has the most excluded results. A useful fix must tie strength to registered requirements, so it needs a new requirement format and changes to accepted code. QSN-001's review should settle the vocabulary first.
3. **RV-DEV-014.** Today's behaviour is conservative, and we hold no observation of our own to test it on. A file can always be mislabelled, so the format can require a declared source and refuse known simulator records, and can go no further.

## Proposed backlog change, held for approval

On `main`, move RV-DEV-013, 014 and 015 from Intake to Assessed with a link to this audit. `BACKLOG.md` is unchanged for now.

## Limits

- Fixtures are synthetic apart from the public O3 files. OxiLean, Nanoda and Lean were absent, so no Lean proof was replayed here.
- Studio was read, and its tests were left unrun.
- The probe harness first used printed text as a failure signal, which the command engine ignores. P-100 was added when this was found, and all recorded results come from the corrected harness.

## Reproduce

```sh
git worktree add --detach /tmp/acc 5b8a95e && python3 -m venv /tmp/v && /tmp/v/bin/pip install /tmp/acc /tmp/acc/sdk
/tmp/v/bin/python -I docs/evidence/rlt-rv-006a/probes/probes.py --out /tmp/r.json \
  --rlt-root BUILT_RLT_AT_06763c7 --o3-fixtures O3_CHECKOUT/docs/evidence/rlt-oxi-001-integration/o3/fixtures
```
