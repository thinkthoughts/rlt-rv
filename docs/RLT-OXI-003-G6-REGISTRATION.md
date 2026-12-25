# RLT-OXI-003-G6: outcome documents with closures and executable identity

2026-12-24. **REGISTERED FOR REVIEW, NOT IMPLEMENTED.** Priority to be assigned by Dan; proposed P1.

## The defect

`rlt-rv/declaration-outcomes/1` holds each declaration's **local** outcome, the engine's name and the export digest. It leaves out whether anything under the declaration was rejected, which executable gave the answer, and what is known of its dependencies.

The accepted O2 matrix shows the difference: pinned Nanoda accepts 251 of 263 records locally and 243 with their closures. In version 1 documents, eight of these records read `PASS` while something under them failed or stayed open. Version 1 is shown beside a structural comparison and changes no status there, so no false success is known from it.

## Rule

`rlt-rv/declaration-outcomes/2` gives, for each declaration, the local outcome, the closure outcome and the dependency state; and for the document, the export digest, engine, executable digest, identity state of G3, limits, run status and outcome specification.

1. A closure that contradicts its local outcome is refused.
2. A version 1 document reads as `NOT_STATED` for everything it leaves out, and never as a verification.
3. Fields added to a version 1 document are refused.

## Coordination

| With | Agreement |
|---|---|
| **RV-DEV-018** | Supplies the dependency state in its own words: `COMPLETE`, `INCOMPLETE`, `NOT_ASSESSED`. It publishes `correspondence-result/2` with a closed schema, and G6 leaves that untouched |
| **RLT-SDK-018** | Presents correspondence results. It keeps reading version 1 outcomes |
| **G3** | Supplies the identity state, so G6 follows it |

**Consequence:** version 2 outcomes can be written and checked, and appear beside a correspondence result only in a later version of that format, with its own registration.

## Controls and boundary

[11 controls and 4 mutants](evidence/rlt-oxi-003-corrections/rlt-oxi-003-g6-controls.json), all NOT_RUN; the file lists the files that may change.

## Gates

1. RV-DEV-017, RV-DEV-018, RLT-SDK-018 and G3 are independently accepted.
2. Dan approves this registration, assigns the priority and gives the go-ahead.
3. Controls, mutants and accepted suites.
4. **Stop** at a pinned candidate for independent acceptance.
