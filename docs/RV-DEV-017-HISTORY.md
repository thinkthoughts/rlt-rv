# RV-DEV-017: which earlier results does A1 touch?

2026-12-24. **No affected record was found. Some records stay unchecked, and are named below.** Original evidence and acceptances are unchanged; this page adds to them.

## What was read

52 repositories pushed since 2026-12-14, when the adapter was first written: the branches of RLT work, with archives and packed files. That gave 72 distinct adapter reports and 84 exports ([reports](evidence/rv-dev-017/history/reports.json), [exports](evidence/rv-dev-017/history/exports.json)).

A result can be affected only if it is a pass, rests on at least one axiom, and came through the adapter. **46 of the 72 reports qualify, and all 46 belong to the Kalman filter work.** Their exports are named by digest and were never stored, so I rebuilt them from their pinned sources. **Each rebuilt file has exactly the recorded digest.**

## Confirmed unaffected

| Record | Basis |
|---|---|
| RLT-KF-001A/B, 001C and 002 | exact export bytes rebuilt. All three standard axioms are canonical. The corrected adapter gives `VERIFIED_PASS` again for all 11, 57 and 46 targets |
| RLT-KF-003 | exact export bytes rebuilt, axioms canonical. The adapter was not run again: the accepted reader ran out of memory here on this 239 MB file |
| RLT-LEANQEC-CONTRIB-001B, both exports | exact bytes rebuilt with Lean 4.30.0, axioms canonical, corrected adapter passes |
| RLT-OXI-001 controls NC01 to NC16 | the one pass rests on no axiom |
| RLT-AC-001A, stage A4 | the one pass rests on no axiom |
| SDK 0.1.0.dev2 to dev5 and Studio, their Lean examples and packages | the example theorem rests on no axiom, and its other cases are refusals |
| RLT-PDE-001 and 002, stored exports | outside the adapter; standard axioms canonical |

[rebuilt.json](evidence/rv-dev-017/history/rebuilt.json) holds digests and results.

**All 53 genuine standard axioms in the stored exports are canonical.** The registration counted 55; two exports have since been removed from their branch, and were canonical when read. Three axioms are counterfeit, all in the fixtures `IllFormedEq`, `NoEq` and `WrongQuot` of OXI-001-F1, which damage `Quot.sound` on purpose. No pass rests on them.

## Affected

None found.

## Unchecked

| Record | Why | What would settle it |
|---|---|---|
| RLT-LEANQEC-CONTRIB-001A and 001A-R1, positive control `IND-sdk-gate-positive` | the export is neither stored nor named by digest in what I read | rebuild it from the pinned sources |
| Archives held only on the server, on DAN51SSD or in Backblaze | outside this workspace | run the audit command below on their exports |
| Private repositories | not opened | the same |
| RLT-BH-001, RLT-CERT-001, RLT-RL-001A and other studies whose own scripts compare axiom names | outside the adapter, so A1's correction leaves them as they are | the audit command, on their exports |
| Results on candidates whose acceptance is held or pending | left to their own reviews | – |

For the unchecked records there is a reason to expect no effect, which is no proof. Lean refuses a second `propext` in any file that imports its standard library, so a counterfeit needs an altered export or a file that replaces the prelude.

```sh
python -m rlt_rv.backends.axiom_identity EXPORT.ndjson      # every axiom, with CANONICAL, COUNTERFEIT or NAME_ONLY
```

## Finding A2 on the same records

In the rebuilt exports of KF-001A/B, 001C, 002 and LeanQEC-001B, the constants behind literals rest on no axiom. The gap registered as RV-DEV-018 therefore hides none there. KF-003 is unchecked for this.

## Limits

- One developer session made the search, the rebuilds and the tool. OxiLean was a developer build from the pinned source.
- The search finds adapter reports by their format name. A result that kept only a summary is found only if its scripts name the adapter.
- A canonical axiom says that the axiom is the usual one. It confirms nothing else about a record.
