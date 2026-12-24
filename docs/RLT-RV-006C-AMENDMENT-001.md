# RLT-RV-006C: amendment 001

2026-12-23. **REGISTERED FOR REVIEW, NOT IMPLEMENTED.** Dan approved the [registration](RLT-RV-006C-REGISTRATION.md) at `1a73a80c3f1bebe6bed1d107078002c90b61a69a` on condition that 006B is independently accepted, and asked for these refinements first. The registration and its controls stay byte-identical. Where the two differ, this amendment applies.

## Approved

1. The registration, conditionally.
2. `FAIL` for established contradictions, `INCOMPLETE` for unresolved evidence.
3. Unknown fields are refused in v1 and v2.
4. Entries without an independent engine check stay open.

## A gap in 006B that this closes

006B asks that a termination theorem be proved and that its statement *name* the program. It leaves the meaning to the operator, and says so in its limits. A test on `8ca8ed8` shows what that allows ([probe](evidence/rlt-rv-006c/amendment-001/termination-probe-8ca8ed8.txt)):

| Offered as termination evidence | 006B result |
|---|---|
| `O3.stuck i = none`: the program **never** returns | `CONSISTENT` |
| `RLT.Case.unused ≠ some 0`: says nothing about termination | `CONSISTENT` |
| `O3.count 5 = some 5`, for a case the operator labels input 7 | `CONSISTENT` |
| a theorem about another program | `NOT_ESTABLISHED` |

Both kernels accept the theorems. The runs in the probe are synthetic. 006B behaves as registered, and its accepted meaning should be read with this in mind. 006C must refuse the first three.

## 1. Recorded and reproduced runs

A digest shows that a log is unchanged. Whether the log is true, and who made it, stay open. Each entry therefore has an origin:

| Origin | Condition | Effect |
|---|---|---|
| `RECORDED` | only the log and its digest | settles nothing alone |
| `REPRODUCED` | a registered command ran in this reconciliation, bound the same program source digest, received the registered input, and printed the record's exact value lines | can settle an entry |
| `DIFFERS` | such a command ran and printed something else | BLOCKED |

So a **recorded** contradiction gives `INCOMPLETE`, and a **reproduced** one gives `FAIL`. For Velvet C16 as archived, the entry shows 006B's `CONTRADICTED` and the overall verdict is `INCOMPLETE` until the program is run again. A recorded agreeing run also leaves its entry unresolved.

## 2. Binding termination to program, input and run

An entry gains a `termination_binding` section: the termination theorem, the program (declaration and source digest), the input domain, and the input of each case. RLT-RV reads the theorem's statement from the export. Only these shapes count, where `p` is the program:

| Statement | Covers |
|---|---|
| `∀ x…, p x… = some v` | every input |
| `∀ x…, ∃ v, p x… = some v` | every input |
| `p a… = some v` with literal arguments | exactly that input |

- Each argument is a literal or its own bound variable. Every bound variable must be an argument, so a hypothesis breaks the shape.
- The first version reads `Nat` and `String` arguments.
- A case is bound when the theorem covers its input and the reproducing command received that same input.
- Any other shape leaves the entry unresolved. **Naming the program is no longer enough, and an operator's reading cannot replace the shape.**

The export holds what this needs: `O3.count_eq` reads as `∀ (n : Nat), count n = some n`, and `O3.count_five` as `count 5 = some 5`.

A contradiction needs no termination evidence.

## 3. Pins supplied from outside

`VERIFIED` on a v2 workspace means acceptance grade and carries `grade: acceptance`. It requires `--expect-requirements`, and `--expect-checks` as well, because the checks registry names the engine and the reproducing command. Without both pins the verdict is `INCOMPLETE`.

- With the original pin, removing an entry, or making it optional, is refused before anything runs.
- Without a pin, removing an entry gives `INCOMPLETE`, never `VERIFIED`.
- `report --verdict-exit` on a stored v2-workspace result needs the same pins to return 0.
- A contradiction still gives `FAIL` without pins.

## 4. Duplicate keys, unknown schemas, downgrades

Fifteen controls (DA01–DA15) cover duplicate keys in every file read, unknown or missing schema labels, labels that disagree with the list name, and rewriting v2 as v1. The workspace records that it holds v2, so a v1 registry in its place is refused. `--replace` from v2 to v1 is refused too, which replaces original control B12.

## 5. Independence from OxiLean

The rules ask for a **theorem report**: export digest, theorem, closure outcome, axioms and engine identity. They name no engine. OxiLean's existing report is the first one that qualifies, and any engine that supplies the same facts gives links in the same way. A control uses a second engine to show this.

The native `lean` engine reports a file and an exit code, so it cannot yet say which theorem it checked. That is recorded as a separate requirement, **RV-DEV-016**, and is outside 006C.

## 6. Optional and mandatory unresolved evidence

Every report lists `unresolved mandatory` and `unresolved optional` separately, with names and reasons: `reconciliation.json`, `matrix.tsv`, `matrix.md`, `assessment.json`, `assessment.md` and the command-line summary. Empty lists read `none`. A `VERIFIED` reason names each optional unresolved entry. Open contradictions and blocked entries have their own heading, since they hold back `VERIFIED` even when optional.

## Amended rules

The first matching rule decides an entry:

| Rule | When | Entry result |
|---|---|---|
| KA1 | the 006B checker refuses the record | BLOCKED |
| KA2 | proof document and engine disagree | BLOCKED |
| KA3 | the program run here differs from the record | BLOCKED |
| KA4 | contradiction, theorem checked here, run reproduced here | CONTRADICTED |
| KA5 | any other contradiction | CONTRADICTION_OPEN |
| KA6 | the checker leaves the record open | NOT_ESTABLISHED |
| KA7 | the theorem is unchecked here | NOT_ESTABLISHED |
| KA8 | termination is unchecked here or unbound | NOT_ESTABLISHED |
| KA9 | the run is recorded only | NOT_ESTABLISHED |
| KA10 | otherwise | CONSISTENT |

Then the overall verdict:

| Rule | When | Overall |
|---|---|---|
| EA1 | the accepted table gives FAIL | FAIL |
| EA2 | an entry is CONTRADICTED | FAIL |
| EA3 | an entry is CONTRADICTION_OPEN | INCOMPLETE |
| EA4 | an entry is BLOCKED | INCOMPLETE |
| EA5 | a mandatory entry is NOT_ESTABLISHED | INCOMPLETE |
| EA6 | accepted VERIFIED, pins missing | INCOMPLETE |
| EA7 | accepted VERIFIED | VERIFIED |
| EA8 | otherwise | INCOMPLETE |

The planned kernel theorems follow these tables, with one more: `VERIFIED` implies pinned registries.

## Controls

[amendment.json](evidence/rlt-rv-006c/amendment-001/amendment.json) adds 70 controls and 11 mutants, for **137 controls and 31 mutants** in all.

| Group | Added | Covers |
|---|---|---|
| PA01–PA14 | 14 | recorded, reproduced and differing runs |
| BA01–BA16 | 16 | termination binding |
| NA01–NA12 | 12 | external pins, removed entries |
| DA01–DA15 | 15 | duplicate keys, schemas, downgrades |
| CA01–CA04 | 4 | engine independence |
| VA01–VA09 | 9 | optional and mandatory, on every surface |
| MA01–MA11 | 11 | mutants |

The original controls are read with a reproduced run and pinned registries. [check_amendment.py](evidence/rlt-rv-006c/amendment-001/check_amendment.py) confirms that all 25 original integration controls then keep their registered results. Over 125,280 combinations, the amended rules give `VERIFIED` or `FAIL` only where the original tables already did.

## Boundary changes

- One more new file, for reading statement shapes and theorem reports. Engines and backends stay byte-identical.
- The source limit rises from 450 to 700 added lines.
- Everything else in the registered boundary and gates holds: 006B unchanged, SDK and Studio unchanged, no VPS action, storage work, merge or release.

## When RV-DEV-013 can close

RV-DEV-013 stays open until **both** RLT-RV's reconciliation path and the SDK's reconciliation path are independently accepted. 006C covers the first. The second needs its own registration.

## Limits

- The operator registers the reproducing command. RLT-RV checks its source digest, input and output, and a command that only prints the expected line would pass. Registering it is therefore a reviewed act, and the reports say so.
- A run reproduced here shows this machine's behaviour once.
- RLT-RV can compare a pin with the registry. That the pin came from outside is a matter of procedure.
- The value the theorem states is still the operator's reading, and still marked as unchecked.
- Programs whose result has another form than `Option`, including Velvet S3, have no accepted termination shape yet and stay unresolved.
