# RLT-OXI-003-G3: unidentified builds are diagnostic only

2026-12-24. **REGISTERED FOR REVIEW, NOT IMPLEMENTED.** Priority to be assigned by Dan; proposed P0, since this too permits a false success.

## The defect

SDK-003 allowed `lean compare` and workspaces to use a Nanoda harness without a build record. A workspace claim that rests on one ends as **`SATISFIED`, exit 0** ([probe](evidence/rlt-oxi-003-corrections/observed.txt)), and so would a program that accepts everything. Part B lists the build as open and lets the claim succeed.

## Rule (Dan, 2026-12-24)

> Unidentified builds may be used for diagnostics and must never satisfy an accepted verification obligation.

1. Every engine of a comparison has an identity state: `IDENTIFIED` or `UNIDENTIFIED`. A record that contradicts the pins or the executable is refused, as today. A missing state reads as `UNIDENTIFIED`.
2. An unidentified build may run. Its outcomes are kept and marked `DIAGNOSTIC`.
3. It satisfies nothing: neither a claim nor a registered negative control. The obligation is UNRESOLVED.
4. It counts for no agreement. Its disagreement is shown.
5. The rule holds for every engine, OxiLean included.

## Coordination

| With | Agreement |
|---|---|
| **RV-DEV-018** | It adds `dependencies` to the rows of a comparison. The identity state belongs to the engine list, so the two stay apart |
| **RLT-SDK-018** | Stored documents keep their bytes and are recomputed exactly; the state is shown on the first line. **`reconcile`, `report` and `replay` change from 0 to 3** where success rests on an unidentified build. Migration instructions and exit-code tests are required |
| **Part A** | Already refuses to run such builds, which is stricter |
| **Part B** | Its control K07 is replaced by IB01 in the successor |

## Effect on existing use

- **The permanent installation:** [SDK-003](RLT-SDK-003.md) records that its harness has no build record. Comparisons there become diagnostic until a build with a record is installed. That is a server action of its own.
- **Published evidence:** a search of all branches found no JSON file that marks an engine `unidentified`. Packed archives and records without the field were left unopened, so this is no clearance. A sorted list belongs in the evidence before any code.

## Controls and boundary

[15 controls and 5 mutants](evidence/rlt-oxi-003-corrections/rlt-oxi-003-g3-controls.json), all NOT_RUN; the file lists the files that may change.

## Limit

A build record is written by whoever builds. `IDENTIFIED` therefore says that record, pins and executable agree. A digest registered from outside, as part A and gate CG3 of 006C ask, is stronger and needs a field in a later workspace format. **Decision for Dan:** is the record enough for the SDK at this stage? Recommended: yes, with the limit shown.

## Gates

1. RV-DEV-017, RV-DEV-018, RLT-SDK-018 and the successor of B are independently accepted.
2. Dan approves this registration, assigns the priority and gives the go-ahead.
3. Controls, mutants and accepted suites.
4. **Stop** at a pinned candidate for independent acceptance.
