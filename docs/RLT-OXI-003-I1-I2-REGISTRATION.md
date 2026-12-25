# RLT-OXI-003-I1 and I2: mandatory successor corrections

2026-12-24, by Dan's decision 5. **REGISTERED, NOT IMPLEMENTED.** Each becomes a new candidate with its own pin. The frozen candidates stay as they are.

> No option may waive an incomplete dependency assessment for a verification success.

## Rule for both

1. Exit 0 and every word that reads as success require dependencies `COMPLETE`, as RV-DEV-018 defines it.
2. `INCOMPLETE` gives exit 1, naming the missing constants. `NOT_ASSESSED`, a missing field or an unlisted Lean version gives exit 3.
3. A narrower question may still be asked. Its answer has a name of its own, and an exit that no script can take for success.

## I2 · successor of A

| | Frozen A | Successor |
|---|---|---|
| Scope `kernel`, every required kernel accepts | `ACCEPTED`, exit 0 | **`KERNELS_ACCEPT`, exit 3**, whatever the dependency state |
| Scope `full` | always `INCOMPLETE` | reads the dependency state and the axiom identities; `ACCEPTED`, exit 0, only with a registered statement, accepted identities and `COMPLETE` |
| `Fx.target` in `LitSorry.ndjson` | `ACCEPTED`, exit 0, with OxiLean alone | `NOT_ESTABLISHED`, exit 1, naming `sorryAx`, in both scopes |
| Requests and evidence | version 1 | version 2. Version 1 evidence stays checkable, and its `ACCEPTED` reads as `KERNELS_ACCEPT` |

It follows RV-DEV-018 and an accepted A.

## I1 · successor of B

| | Frozen B | Successor |
|---|---|---|
| `lean compare --verdict-exit`, two kernels accept, dependencies unassessed | exit 0 | **exit 3** |
| The same with `INCOMPLETE`, or with `sorryAx` behind a literal | exit 0, unless `sorryAx` is declared in the file | exit 1 |
| All rows `COMPLETE`, provisionally identified builds | exit 0 | exit 0 |
| Without the option | exit 0 for a completed comparison | the same; the first line names the dependency count, as RLT-SDK-018 registers |

It follows RLT-SDK-018 and an accepted B, and starts from the accepted RLT-SDK-018. Its control DC01, "exit as accepted", concerns the command without the option and stays as registered.

## Controls and gates

[i1-i2-controls.json](evidence/rlt-oxi-003-corrections/amendment-001/i1-i2-controls.json): 15 controls and 6 mutants, all NOT_RUN. Migration instructions and exit-code tests are required, on Dan's conditions of 2026-12-24.

1. The prerequisites above are independently accepted.
2. Dan gives the go-ahead.
3. Controls, mutants, the controls of the frozen candidate with every changed expectation listed, and the accepted suites.
4. **Stop** at a pinned candidate for independent acceptance.
