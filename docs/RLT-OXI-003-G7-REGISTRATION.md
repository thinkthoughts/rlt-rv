# RLT-OXI-003-G7: verify reports bound to what they checked

2026-12-24. **P0 (Dan). REGISTERED FOR REVIEW, NOT IMPLEMENTED.**

## The defect

A `lean verify` report names no export, statement or axiom list that a reader could compare. The SDK workspace therefore takes any well-formed report.

[Probe](evidence/rlt-oxi-003-corrections/observed.txt), the same on the accepted base, A and B:

| Situation | Result |
|---|---|
| The report of a valid proof, recorded for an obligation on a rejected one | **`SATISFIED`, exit 0** |
| The package of that workspace, replayed on the registered export | `DIFFERS`, exit 1 |
| An honest run on the rejected proof | `CONTRADICTED`, exit 1 |

**Reach.** The wrong report has to be recorded consistently, by a fault or on purpose; the probe did it by substitution. The adapter itself checks its export, and a later edit of the evidence is refused.

**Until this is corrected,** a `VERIFIED_PASS` in a workspace counts only together with an independent replay on the registered export.

## Rule

1. `rlt-rv/lean-backend-report/2` carries a **subject**, covered by the report digest: SHA-256 and size of the export and of the challenge, targets with their registered statement digests, permitted axioms with their identities, permitted kinds, limits, executable digest and engine version. It holds no path.
2. The reader compares every part of the subject with the obligation and the registered artifacts. A difference is a problem, and the obligation is UNRESOLVED.
3. **A version 1 report has no established binding and satisfies nothing.** A subject added afterwards is refused.
4. Binding and dependencies are separate facts. Success needs both.

## Coordination

| With | Agreement |
|---|---|
| **RV-DEV-018** | Its `dependencies` field stays where it puts it, inside `dependency_closure`, and version 2 repeats it unchanged. Version 1 keeps the shape RV-DEV-018 gives it. Version 2 is made on request, as for `correspondence-result/2` |
| **RLT-SDK-018** | Version 1 reports are legacy there already: `NOT_ASSESSED`, exit 3. G7 adds the missing binding as a second reason and changes no further exit. No new workspace format is expected; that is to be confirmed against the published format 3 |
| **RV-DEV-017** | The axiom identities it accepts enter the subject |
| **RLT-SDK-013** | Follows G7, since it keeps `ops.py` as in its base |

None of these registrations is amended here. **Migration instructions and exit-code tests are required, on Dan's conditions of 2026-12-24.**

## Controls and boundary

[18 controls and 6 mutants](evidence/rlt-oxi-003-corrections/rlt-oxi-003-g7-controls.json), all NOT_RUN; the file lists the files that may change. The outcome specification, native kernels, workspace schemas, policies, Studio and all accepted evidence stay byte-identical.

## Gates

1. RV-DEV-017, RV-DEV-018 and RLT-SDK-018 are independently accepted, and so is the successor of B.
2. Dan approves this registration and gives the go-ahead.
3. Controls, mutants and accepted suites.
4. **Stop** at a pinned candidate for independent acceptance.

## Decision for Dan

Being P0, G7 could come **before** RLT-SDK-018. That would change `oxilean.py` under a registration that keeps it byte-identical, so it needs an amendment to RLT-SDK-018. **Recommended: keep the order above** and rely on replay in the meantime.
