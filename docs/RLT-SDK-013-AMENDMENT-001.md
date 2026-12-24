# RLT-SDK-013: amendment 001

Registered 2026-12-24. **For review, not implemented.** Dan approved the [registration](RLT-SDK-013-REGISTRATION.md) at `491bfe2e93b273e8ab8ea9289e31d0685392b0cf` on eight conditions. The registration and its controls stay byte-identical; this file applies where they differ.

| Condition | Met by |
|---|---|
| 1. Amendment 005 of 006C, for I1 to I4 only | [amendment 005](https://github.com/thinkthoughts/rlt-rv/blob/42860a4210f3bd79d7dad1c0762ec4ed6a8d15a8/docs/RLT-RV-006C-AMENDMENT-005.md) at `42860a4210f3` |
| 2. Externally registered checker identity | part 1, AI01–AI10 |
| 3. Earlier contradictions preserved | part 2, AH01–AH14 |
| 4. Operation apart from verification; strict mode | part 3, AO01–AO10 |
| 5. A reproduced contradiction is never success | part 4, AR01–AR05 |
| 6. Required and optional entries | part 5, AQ01–AQ07 |
| 7. Hold on 006B2 | [acceptance hold](RLT-RV-006B2-ACCEPTANCE-HOLD.md) |
| 8. Coordination with RV-DEV-016, A1 and A2 | part 6, AL01–AL08 |

## 1. Checker identity

My registration relied on naming the expected identity. **That was too weak:** an altered checker that states the registered identity still passed. The SDK therefore measures RLT-RV's installed files itself, from outside that package, before and after each call, and compares them with the pinned registration.

| Identity | Effect, required or optional |
|---|---|
| measured, equal | rules apply as registered |
| measured, different | BLOCKED |
| stated by the checker only | BLOCKED; a contradiction becomes CONTRADICTION_OPEN |

The SDK calls its *own* identity self-reported. The acceptance procedure measures it with the separate program and reads that output directly. An altered SDK or a hostile process of the same user remains outside what this can detect.

## 2. Earlier contradictions

A contradiction stays in force across attempts and across amended registrations. It counts as resolved only when **all five** hold:

1. An amended registration names its parent and the parent's freeze manifest.
2. It names the contradiction by entry, attempt and evidence digest.
3. A registered artifact with a digest shows the cause.
4. The program, theorem, record or run command behind it has changed.
5. The parent verifies, and its whole list of contradictions is carried over.

An explanation with unchanged inputs leaves it open. So does removing the entry. A resolved contradiction stays listed as `resolved by amendment`, with cause, evidence, date and operator.

## 3. Operation and verification

Every result has two fields, in text and in JSON (`rlt-ws/command-result/1`):

- **`operation`**: COMPLETED, REFUSED or FAILED
- **`verification`**: SATISFIED, CONTRADICTED, UNRESOLVED, PIN_REQUIRED or NOT_RECONCILED

By default, `freeze`, `verify`, `export`, `inspect` and similar commands exit 0 when the operation completes. **`--strict` works on every workspace command:**

| Operation | Verification | Strict exit |
|---|---|---|
| COMPLETED | SATISFIED | 0 |
| COMPLETED | CONTRADICTED | 1 |
| COMPLETED | anything else | 3 |
| REFUSED | any | 2 |
| FAILED | any | 70 |

`--strict` also works on formats 1 and 2. There it counts optional contradicted obligations too, and says `correspondence: NOT_ASSESSED`, since those formats link no runs. Velvet C16 in an old format can therefore still exit 0, with that sentence beside it. Default behaviour of old formats stays byte-identical.

In Python, a result cannot be used as true or false, and `strict()` raises unless verification is SATISFIED.

## 4. Reproduction

Replay and verification are decided separately. The first match decides:

| When | Verification | Exit |
|---|---|---|
| either side found a contradiction | CONTRADICTED | 1 |
| the replay differs or is invalid | UNRESOLVED | 1 |
| the replay is incomplete | UNRESOLVED | 3 |
| either side is unresolved | UNRESOLVED | 3 |
| no outside pin | PIN_REQUIRED | 3 |
| reproduced, both satisfied | SATISFIED | 0 |

A reviewer who finds agreement where the developer found a contradiction resolves nothing. `REPRODUCED` always says what was reproduced.

## 5. Required and optional

| Entry result | Required | Optional |
|---|---|---|
| CONTRADICTED | exit 1 | exit 1 |
| CONTRADICTION_OPEN | exit 3 | exit 3 |
| BLOCKED, including left out | exit 3 | exit 3 |
| **NOT_ESTABLISHED** | **exit 3** | **listed; exit unaffected** |
| CONSISTENT | no effect | no effect |

*Optional* means one thing: missing support is tolerated. It never excuses a contradiction, an unread result or a skipped check.

## 6. Shared interfaces

| Interface | Owner | Used here for |
|---|---|---|
| `rlt-rv/theorem-report/1` | RV-DEV-016, awaiting Dan's review | proof links, by assessment |
| axioms by name and statement (A1) | its own correction, unregistered | links; without it none is INDEPENDENT |
| constants behind literals (A2) | its own correction, unregistered | the same |
| entry rules, stored-outcome test, measuring program | 006C amendment 005 | shared implementation |
| `registration/3` | this work | RLT-RV-008 stage B extends it later |

- A theorem that rests on an axiom outside the permitted ones **never establishes a contradiction**. The entry stays CONTRADICTION_OPEN and names the axiom.
- Comparison obligations judge no axioms and give no link.
- The native engine will change the RLT-RV package, and so its identity. Whichever lands later registers a new one.

`A1 and A2 → theorem report → 006B2, 006B3 → 006C → SDK-013 → acceptance → RV-DEV-013 may close → Studio 005`

[dependencies.json](evidence/rlt-sdk-013/amendment-001/dependencies.json) is current; the earlier file is kept as history.

## Controls

[amendment.json](evidence/rlt-sdk-013/amendment-001/amendment.json) adds 54 controls and 16 mutants, for **140 controls and 44 mutants** in all. It replaces the expectations of SR01, SV15 and SG06.

The [self-check](evidence/rlt-sdk-013/amendment-001/check_amendment.py) confirms:

- of 23,328 single-entry cases, 34 exit 0, and none has a contradiction, an unresolved earlier one, an unmeasured checker or a missing pin;
- required and optional differ only for NOT_ESTABLISHED;
- all 31 table controls of the registration keep their results, and shared inputs agree with 006C amendment 005;
- one of 15 strict combinations and one of 72 replay combinations exit 0.

**New gate SG-6:** AO01–AO10 and AR01–AR05. SG-3 now includes AI01–AI10, and SG-4 includes AH01–AH14 and AQ01–AQ07. The source limit rises from 900 to 1,200 lines.

## Limits

- A new registration that hides an earlier workspace cannot be detected. The report says that no parent was stated.
- The evidence for a resolution is registered and shown. Whether it convinces is for a reviewer.

## Standing

No code exists. Work stops here for Dan's review. **RV-DEV-013 stays open.**
