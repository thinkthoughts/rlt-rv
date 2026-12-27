# RLT-OXI-HTT-001 — upstream issue record

- Date: 2026-12-27
- Upstream: [cool-japan/oxilean #9](https://github.com/cool-japan/oxilean/issues/9), opened by thinkthoughts with user approval.
- Title: False rejection of definitions with opaque reducibility hints under matched Lean 4.37.0-rc1.
- Status at posting: OPEN; awaiting maintainer review.
- Frozen report: [opaque-hint report](https://github.com/thinkthoughts/rlt-rv/blob/41a1c67822c687ed075b8d991b0a3d350b25da42/docs/RLT-OXI-HTT-001-OPAQUE-HINT-REPORT.md).
- Original [native fixture and genuine exports](https://github.com/thinkthoughts/rlt-rv/tree/479af2cab853e39130c7567e64a44e2f80f92fd5/docs/rlt-oxi-htt-001).

Before posting, searches for opaque and reducibility found no matching issue (one unrelated API coordination issue). The current default branch's get_hint source was also inspected; the same filtering pattern remains. No current-head binary has been tested.

The issue reports only a false-rejection finding. It does not claim a Lean proof defect, a tested patch, a proven cause of every HTT rejection, or independent checker acceptance. The separate comparator axiom-identity observation is deliberately not included in the issue. No upstream PR was opened. Existing sealed records and acceptance status remain unchanged.

Next gate: maintainer feedback or separately approved patch/replay registration; preserve both definition-hint and true-opaque regression controls.
