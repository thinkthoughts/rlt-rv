# RLT-RV-007A: assessment of RV-DEV-015, strength and direction of a proved bound

2026-12-24. **Assessment complete, held for Dan's review.** Developer-side run in the cloud. IDs 007A and 007B are proposed; they leave the frozen RLT-RV-006 series as it is.

| Pin | Commit |
|---|---|
| Accepted RLT-RV code assessed | `5b8a95e3541be478cee18e3a52305681daa41641` |
| RLT with QEC-002a and 002b | `6514e29a59e2805b7feded176763318afe05b1d5` |
| Earlier audit, [RLT-RV-006A](RLT-RV-006A-AUDIT.md) | `77f6467ddf69d265434fd85ff40c27e5620c1b44` |
| Studio 003 draft 3 candidate; branch head | `502b1754125fc29d00a5eed91e4e94f19dd6d696`; `0772692f1cb3cc6dcacc080993a12815c5c48e48` |

## Result

**The gap found in 006A is confirmed on real research.** Accepted RLT-RV gave `VERIFIED` to 12 false claims and 4 open ones, each backed by true but weaker evidence. A registered check that tests the claim itself gives `FAIL` for all 12 false claims. The engine works; the record has no field for what a check shows. The operator chose the weaker check, and nothing in the report reveals that.

RV-DEV-015 stays **Assessed**. The proposed candidate is [RLT-RV-007B](RLT-RV-007B-REGISTRATION.md).

## Seven kinds of evidence, in our own research

| Kind | What it settles | Example |
|---|---|---|
| Exact equality | one value | rank ∂2 = 41 in QEC-002b: a 41 × 41 minor gives ≥, four kernel vectors give ≤ |
| Upper bound | values above are excluded | d_X ≤ 10, from one cycle of weight 10 |
| Lower bound | values below are excluded | d_X ≥ 8, from a census and boundary witnesses |
| Strict inequality | the end itself is excluded | for the integer d_X, `> 7` equals `≥ 8`; for a real quantity it is weaker |
| Numerical approximation | a computed value near the true one, with no proved error | mean gap 0.39313… at 10 qubits in RLT-BH-001B |
| Reviewed argument | as good as the review | completeness of the QEC-002a census, level R |
| Kernel-checked certificate | as good as the kernel, the axioms and the reading | `RL.no_stage_matches` in RLT-RL-001A |

"Certificate" has two meanings here. In QEC-002 a small Python checker accepts it, level V. A kernel check is level K. **QEC-002 has no kernel-checked result of its own.** The upstream Lean theorem `base_logical_floor` is reported, and O-6 is open.

## QEC-002, statement by statement

| Statement | Direction | Strength | Rests on |
|---|---|---|---|
| rank ∂1 = rank ∂2 = 41 | exact | certificate | the checker |
| k = 8 | exact | certificate | both ranks, and a dimension argument that was reviewed once |
| d_X ≤ 10 | upper | certificate | one cycle, which also shows that d_X exists |
| the 46 listed masks are cycles | soundness | certificate | the checker |
| the list is complete up to weight 7 | completeness | **reviewed argument** | the splitting argument and its program |
| d_X ≥ 8 | lower | **reviewed argument** | the completeness above |
| 8 ≤ d_X ≤ 10 | interval | **reviewed argument** | its weakest part |
| d_X = 8, 9 or 10 | exact | open | RLT-QEC-002c |
| code distance min(d_X, d_Z) | | open | O-8 |

Both reproductions passed again today in this workspace. The comparison with the upstream source was skipped, because its checkout was absent.

## Counterexamples

[cases.json](evidence/rlt-rv-007b/counterexamples/cases.json) registers them. In every row the weaker statement is true and accepted RLT-RV reports `VERIFIED` for the stronger one.

### False claims

| ID | True and checked | Reported `VERIFIED` | Shown false by |
|---|---|---|---|
| CE01 | a nontrivial cycle of weight 14 exists | d_X = 14 | the cycle of weight 10 |
| CE02 | rank ∂2 ≤ 41 | rank ∂2 < 41 | the 41 × 41 minor |
| CE03 | rank ∂2 ≥ 40 | rank ∂2 = 40 | the 41 × 41 minor |
| CE04 | each entry of the list {0} is a cycle | the list {0} is complete up to weight 7 | a face generator of weight 6 |
| CE05 | each listed cycle up to weight 7 is a boundary | every cycle is a boundary | the cycle of weight 10 |
| CE06 | every nontrivial cycle of a toy complex weighs ≥ 1000 | such a cycle exists and weighs ≥ 1000 | enumeration: there is none |
| CE07 | two computed values are the same floating-point number | the heat solution equals a stage of the exchange | `RL.no_stage_matches`, kernel-checked |
| CE08 | x(1 − x) ≤ 1 on [0, 1] | its maximum is 1 | the maximum is 1/4 |
| CE09 | the recorded gap rounds to 0.393 | the recorded gap is exactly 0.393 | the recorded value |
| CE10 | `check.py` accepts the census | its completeness is certificate-checked | the accepted record: level R |
| CE11 | the certificate for d_X ≤ 10 is accepted | 8 ≤ d_X ≤ 10 is certificate-checked | the accepted record: level R |
| CE12 | our record names the upstream theorem | RLT has kernel-checked it | the accepted record: O-6 is open |

CE04 uses our accepted `check.py` unchanged. It prints ACCEPT for the one-line list, as its document says it should: it tests soundness, and completeness rests on the argument.

CE10 to CE12 are false about the *strength* of a result. The mathematics in them may well be true.

### Open claims

These are kept apart, because nobody knows whether they are false: d_X = 10 from ≤ 10 (OP01), d_X = 8 from the interval (OP02), d_X > 8 from ≥ 8 (OP03), and code distance ≥ 8 from the X sector (OP04). Accepted RLT-RV reports all four as `VERIFIED`.

## Points the audit of 006A had left out

1. **Existence.** A lower bound on a minimum holds without content when there is nothing to minimize. QEC-002b handles this with its nonvacuity witness; the backlog entry never mentions it.
2. **One example has one direction.** For a minimum, a single witness gives an upper bound and existence, and nothing else.
3. **Whole numbers.** `> 7` and `≥ 8` agree only when the quantity is registered as an integer.
4. **A 99% interval is an estimate.** The entropy intervals of RLT-BH-001B enclose nothing by proof.
5. **Kernel strength depends on axioms.** `native_decide` adds trust in the compiler, and `sorryAx` proves anything.

## Coordination

| Work | Finding |
|---|---|
| Studio 003 draft 3 | It already uses the four strength words and the weakest part for QEC-002. A claim part has a bound type, and has no value, strictness or domain. **Draft 3 is awaiting independent review, so nothing in it changes.** Its control RV05 is carried over as L01, with V01 and V05 for the exact value |
| Correspondence | Sufficient evidence for a formal statement leaves open whether that statement says what the written claim says. A theorem that says more can be sufficient here and `FAITHFUL_IN_PART` there |
| RLT-RV-006 | Frozen, and untouched. 006C closes `requirements/v2`, so bounds need a later `v3`. Its termination evidence stays bound to kernel-checked theorems |
| QSN-001 | Same words and the same weakest-part rule. It is still awaiting independent review. 006A advised letting that review settle the words first; that is decision 1 of the registration |
| RV-DEV-006, 011, 013, 014 | tolerances and NaN, correspondence, compiler axioms, and observations keep their own entries |

## Limits

- One session chose the cases, wrote the programs and judged them.
- In each case the operator's check is weaker than the title. RLT-RV cannot read titles, so the result shows a missing field, and no fault in an accepted verdict.
- Existing workspaces were left unscanned for this mistake.
- CE07 cites the kernel check from RLT-RL-001A. Here it was repeated by exact rational arithmetic only.

## Reproduce

```sh
git worktree add --detach /tmp/acc 5b8a95e && python3 -m venv /tmp/v && /tmp/v/bin/pip install /tmp/acc
git clone https://github.com/thinkthoughts/rlt /tmp/rlt && git -C /tmp/rlt checkout 6514e29a59e2805b7feded176763318afe05b1d5
cd docs/evidence/rlt-rv-007b && sha256sum -c SHA256SUMS
python3 -I counterexamples/run.py /tmp/v/bin /tmp/rlt | cmp - counterexamples/results.json     # about 15 seconds
```
