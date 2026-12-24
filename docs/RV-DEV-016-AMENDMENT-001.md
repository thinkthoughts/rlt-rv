# RV-DEV-016: amendment 001, conditional approval

2026-12-24. **Approved by Dan with conditions. NOT IMPLEMENTED.** The [registration](RV-DEV-016-REGISTRATION.md), its controls and the [assessment](RV-DEV-016-ASSESSMENT.md) stay as written at `7abe8239668fea7b4ce8c1e1e7c653aad72d9384`. Where they differ, this amendment applies.

## Decisions

| | Decision |
|---|---|
| 1 | **No implementation before the correction of A1, [RV-DEV-017](https://github.com/thinkthoughts/rlt-rv/blob/rv-dev-017-axiom-identity/docs/RV-DEV-017-REGISTRATION.md), is independently accepted** |
| 2 | A2 is registered separately as [RV-DEV-018](https://github.com/thinkthoughts/rlt-rv/blob/rv-dev-018-literal-closure/docs/RV-DEV-018-REGISTRATION.md). Until it is accepted, no engine claims a complete dependency assessment |
| 3 | `FAIL` for conclusively established missing, changed or `sorry`-dependent theorems. Missing evidence, exhausted resources and failed executions stay `BLOCKED` |
| 4 | Development of `rlt-rv/theorem-report/1` is approved, subject to independent review and compatibility |
| 5 | Lean 4.35.0 (`eb6cafb7290e8bd5f2937522d8d804f58f02bafc`) and 4.37.1 (`6be762c4573d467cf3159beda61a8e74cc269a36`) are approved |
| 6 | A successful compilation under the older `lean` engine is never presented as a verified theorem by a new consumer |

## Corrections to the assessment

**The challenge route is affected by A1 too.** The assessment said that a challenge file catches a counterfeit axiom. Its probe refused for another reason: the challenge held records that the solution lacked. With all records present the accepted adapter answers `VERIFIED_PASS`.

**The strict digest is unsuitable for pinning axioms.** The assessment found the same digest in two Lean versions. In other genuine exports it differs, since Lean's exporter shares terms that differ only in variable names. RV-DEV-017 pins a name-blind identity instead.

## What counts as conclusive

`FAIL` needs a report that was admitted, an export that RLT read, and tools and sources that match their registration. The decision table changes in one place: **D5 to D8 give `FAIL` only then**, and D1 to D3 come first, as registered.

| Observation | Status |
|---|---|
| The export was read, and the named theorem is absent, is something else, or states something else | FAIL |
| It rests on `sorryAx`, a forbidden axiom or a counterfeit one | FAIL |
| The kernel gave a typed rejection | FAIL |
| The build failed, or the exporter gave no export at all | BLOCKED |
| **The exporter panicked and wrote an export without records** | **BLOCKED**, unless the compiled module is separately shown to lack the name |
| An axiom is permitted by name alone | BLOCKED |
| A constant is missing from the closure | BLOCKED, since the export may be incomplete |
| Limit, crash, missing or unusable report | BLOCKED |

This changes the registered status of three controls: TI04, KE07 and KE08, from `FAIL` to `BLOCKED`. A panic shows a failed tool, and a missing constant shows missing evidence. Absence is conclusive when the module's own list of declarations was read and lacks the name; TI01 to TI03 use that list.

## Theorem report

`rlt-rv/theorem-report/1` will name no engine. Its draft has to provide:

| Consumer | Needs |
|---|---|
| 006C, controls CA01 to CA04 | export digest, theorem, closure outcome, axioms, engine identity |
| SDK, including the path registered as RLT-SDK-013 | outcome words of specification 1.0.0, request and report digests, stable reading apart from times and paths |
| Studio 005, control RV07 | theorem, statement identity, axioms, Lean version |
| RV-DEV-017 | identity and basis of each axiom |
| RV-DEV-018 | `dependencies`: `COMPLETE`, `INCOMPLETE` or `NOT_ASSESSED` |

It also states what the verdict rests on (`export_replay`, or `source_build`), and keeps termination and compiled code as `NOT_ASSESSED`. The draft gets its own registration with schema, examples and controls, and stops for independent review before any consumer reads it. No draft exists yet.

## Older `lean` results

The engine stays byte-identical and its stored results stay valid as what they are: *this file compiled*.

| Control | Expected |
|---|---|
| **LG01** | a new consumer given a `PASS` of engine `lean` shows it as `compiled`, never as a theorem result |
| **LG02** | the same with a printed `#print axioms` line and a matching `expect_stdout` |
| **LG03** | the same when the requirement reads `VERIFIED_PASS` in RLT-RV: the consumer names the engine and the missing theorem |
| **LG04** | a hand-made theorem report that names engine `lean`, or basis `compiled`, is refused by the schema |
| **LG05** | a cached or imported `lean` result grants no link in 006C |
| **LG06** | a requirement checked by `lean` and by a theorem engine shows both, and only the second supports a theorem |

Mutants: **MU26** treats exit 0 of `lean` as a theorem result (LG01, LG03); **MU27** accepts `expect_stdout` as evidence of axioms (LG02).

**A limit to know:** in the accepted RLT-RV itself, a requirement with a passing `lean` check still reads `VERIFIED_PASS`. That word belongs to accepted code and to a kernel-proved decision table. New consumers have to look at the engine behind it.

The registration now has **89 controls and 27 mutants**.

## Order

`RV-DEV-017 accepted` → `RV-DEV-018 approved, implemented, accepted` → complete dependency claims

`RV-DEV-017 accepted` → `theorem report reviewed` → `RV-DEV-016 implemented` → `accepted` → SDK → Studio 005

RV-DEV-016 could be implemented before RV-DEV-018 is accepted. It would then report `dependencies: NOT_ASSESSED`, and give no pass for a theorem whose closure holds a literal.
