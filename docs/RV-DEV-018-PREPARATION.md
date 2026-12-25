# RV-DEV-018: developer report on the preparation

2026-12-24. **Nothing is implemented, and nothing here is an acceptance.** The defect is reproduced on both unmodified trees, and the harness for the later code is ready.

| Pin | Value |
|---|---|
| [Registration](RV-DEV-018-REGISTRATION.md) | `6e07ebea516165b0c1a298c616eb5fc35df7f40f` |
| [Amendment 001](RV-DEV-018-AMENDMENT-001.md), [plan](RV-DEV-018-PLAN.md) and expected results, committed before the harness | `439270a731ed931c8a0c77dd614ebce3a5acedeb` |

## Baseline

| | Accepted base `5b8a95e` | RV-DEV-017 candidate `1b4ef3c` |
|---|---|---|
| Controls as registered | 1 of 24 | 1 of 24 |
| **Passes that hide a defect** | **15** | **15** |
| Passes under a Lean version that is unassessed, nothing else wrong | 6 | 6 |
| Statement digests of the 17 accepted exports (LC19) | unchanged | unchanged |

Results are byte-identical on Python 3.13.18 and 3.10.20: [5b8a95e](evidence/rv-dev-018/preparation/baseline-5b8a95e.json), [1b4ef3c](evidence/rv-dev-018/preparation/baseline-1b4ef3c.json). Most controls fail here by design, because the rule does not exist yet.

## Findings

1. **RV-DEV-017 alone leaves its own defect reachable through a literal.** When `String.ofList` rests on a false axiom named `propext`, the candidate still answers `VERIFIED_PASS` and lists no axiom (LC06). Its evidence states this limit in general; here it is shown for a counterfeit axiom.
2. **Correspondence has the same gap.** The genuine export and the one with `sorryAx` behind the literal give `CORRESPONDS`, with closure and axioms `IDENTICAL`. Decision 3 of the plan concerns this.
3. **The registered version table contradicted LC22.** Amendment 001 resolves it.

## Is the harness itself sound?

| Check | Result |
|---|---|
| An independent oracle computes the 25 expected dependency states | 25 of 25 agree |
| LM01 to LM08, applied to the oracle | 8 of 8 noticed, each by exactly its registered controls |
| LM09, LM10 | need the implementation |
| The harness on a correct implementation | **untested**, since none exists |

## Limits

- The same developer session wrote the registration work, the oracle, the fixtures and the harness.
- **The stand-in accepts every record,** so that the rule alone decides. Several fixtures are ill-typed on purpose, and a real checker may refuse them earlier. Pinned OxiLean was run only for the registered probe, which is LC04, and was not run again here.
- Fixtures are altered copies of one genuine Lean 4.37.1 export. Its genuine form, and `simple_add`, are the positive controls.

## Replay

```sh
git clone https://github.com/thinkthoughts/rlt-rv && cd rlt-rv && git checkout rv-dev-018-preparation
sh docs/evidence/rv-dev-018/preparation/replay.sh ~/rv-dev-018-out
```

Git and Python 3.10 or later; no packages, Lean or OxiLean. The last line is `RV_DEV_018_PREPARATION=PASS`. This confirms the baseline and accepts no code.

Developer replay from a fresh GitHub clone at `5d87ecbc669086d4b705ad7a1f8a355b9ff1962f`, as an ordinary user: PASS in 41 s on 2 cores.

## Next

1. Scope-qualified independent acceptance of RV-DEV-017, by its [handoff](https://github.com/thinkthoughts/rlt-rv/blob/rv-dev-017-axiom-identity/docs/RV-DEV-017-HANDOFF.md).
2. Dan has approved RV-DEV-018 and settled the plan's four decisions: [amendment 002](RV-DEV-018-AMENDMENT-002.md).
3. The code, in the order the plan gives. [Holds and dependencies](RV-DEV-018-HOLDS.md).
