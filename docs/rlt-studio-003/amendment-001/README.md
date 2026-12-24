# Amendment 001: developer evidence

2026-12-24. **For independent review. Every format stays PROVISIONAL.** The rules are in [AMENDMENT-001.md](AMENDMENT-001.md), registered at `8b40691` before the reader or a schema was changed. Base: `6f0b44df7120f0e31ab96e725284222569fb908c`, whose files are untouched.

## Result

| Group, against the amended reader | Number | Result |
|---|---|---|
| Amendment controls AM01 to AM35, 3 mandatory | 35 | 35 PASS |
| Amendment defective readers | 12 | 12 rejected |
| Published prototype controls | 40 | 40 PASS |
| Published controls that need Studio code or an RLT-RV acceptance | 20 + 7 | NOT_RUN |
| Published additional controls | 30 | 29 PASS, AC08 superseded |
| Published defective readers | 14 | 14 rejected |
| Published further defective readers | 12 | 11 rejected, 1 superseded with AC08 |

These are developer results on a prototype, by the session that wrote the rules. The superseded reader ignored an author's objection; its replacement here ignores a stated one and is rejected.

## What the review should look at

1. **`FORMAL_STRONGER` never gives `FAITHFUL`,** even with an entailment that a kernel checked. The entailment is shown apart. The route to `FAITHFUL` is a reviewed statement of the claim itself.
2. **"Material" is checked for completeness only.** A complete and mistaken objection holds a dispute.
3. **`FAITHFUL_IN_PART` covers both directions:** statements that say less, and statements that say more. The relation tells which.
4. **The heat record changed.** `RL.no_stage_matches` proves a difference at one named site, which is more than the claim says. Its author review moves from `FAITHFUL` to `FAITHFUL_IN_PART`. Both statements stay `UNREVIEWED`, and the open question about `RL.mode_convergence` stays open.
5. AM27 uses a real kernel result: the general law ∀x. 1 + x = x + 1, proved with commutativity assumed, beside a claim about 1 + 30. It says more in scope and less through its assumption, so it is `MIXED`.

## Notes

- An author's review that is less than `FAITHFUL` and states no discrepancy is labelled `UNSUPPORTED`, also when the author only records a stronger theorem. RV-S1 is such a case, and its rationale says so.
- `derive.js` is the rule set for a later page. The published interface page still shows draft 2.
- The first run of `run.py` stopped on an error in its own test helper, before any control ran. The helper was corrected; no registered expectation was touched.

```sh
cd docs/rlt-studio-003/amendment-001
sha256sum -c SHA256SUMS
python3 run.py                              # needs jsonschema and node
python3 record_check.py rlt-rl-001a-heat    # needs jsonschema
```
