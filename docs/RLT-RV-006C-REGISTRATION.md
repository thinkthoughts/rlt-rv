# RLT-RV-006C: execution correspondence in RLT-RV's verdict (registration 001)

2026-12-23. **REGISTERED FOR REVIEW, NOT IMPLEMENTED.** Implementation needs both independent acceptance of 006B and Dan's approval of this document.

| Pin | Commit |
|---|---|
| 006B candidate, under independent replay | `8ca8ed8b4b69315a71b842b01c7f30a128ecdc0e` |
| 006B branch head: the candidate plus five evidence files | `ab05d2cf383a54a3d17563340f76de0b4b136120` |
| Accepted base below 006B | `5b8a95e3541be478cee18e3a52305681daa41641` |

The 006B branch stays as it is. If its replay leads to a new candidate, this registration is repinned and reviewed again.

## What changes for a user

A requirement that proves a theorem can list recorded runs of the program the theorem is about. RLT-RV then runs the 006B checker during `reconcile`.

- If a run contradicts the theorem, the overall verdict is `FAIL`. The theorem's own requirement stays `VERIFIED_PASS`, and the engine's report stays untouched.
- If the evidence is incomplete, the overall verdict is `INCOMPLETE`.
- If everything agrees, the overall verdict is whatever it would have been without the entry. **An entry can hold back `VERIFIED` and can never create it.**

## Requirements

| ID | Requirement |
|---|---|
| **Q1** | A contradiction, in a mandatory or an optional entry, excludes overall `VERIFIED` |
| **Q2** | Proof verdicts, engine reports, the decision tables and their kernel proofs keep their exact bytes |
| **Q3** | `CONSISTENT` needs an independent check, run in this reconciliation, of both the theorem and its termination theorem |
| **Q4** | Operator readings and recorded runs are shown as unchecked, apart from checked evidence |
| **Q5** | An unrecognized requirement field is refused or reported, and never lost |
| **Q6** | Existing workspaces give byte-identical results, and older RLT-RV versions fail closed on the new format |

## Design

### Registering an entry

A new file format, `rlt-rv/requirements/v2`, holds the v1 fields plus `execution`:

```json
{"schema": "rlt-rv/requirements/v2",
 "requirements_v2": [{"id": "R-PROOF", "title": "…",
   "execution": [{"id": "EX-1", "mandatory": true,
                  "record": {"path": "execution/ex1/record.json", "sha256": "…"},
                  "termination_requirement": "R-TERM"}]}]}
```

- **The new list name is deliberate.** Existing RLT-RV ignores the schema label of a stored registry. With the old list name it would skip the entries and report `VERIFIED`. With the new one it finds no requirements and reports `INCOMPLETE`. Both were tested ([baseline](evidence/rlt-rv-006c/baseline/accepted-5b8a95e.txt), Q3 and Q5).
- **One pin covers everything.** `--expect-requirements` fixes the registry, which fixes each record, which fixes every file the record names.
- Records live under `execution/` in the workspace. Submissions can never supply one.
- `termination_requirement` defaults to the requirement that holds the entry.

### Independent links

The 006B checker trusts its proof document by digest. Here, that is no longer enough. A theorem counts as independently checked only if a registered check meets all four conditions:

1. it ran in this reconciliation; a cached result is insufficient;
2. it passed with the engine's own report;
3. it names the same export digest;
4. it names the theorem among its targets.

The same test applies to the termination theorem. **Only the `oxilean` engine gives such a report today.** The `lean` engine reports a file and an exit code, and `rlt` checks RLT statements. An entry that rests on either stays open. This includes native Lean records such as Velvet S3.

### Rules

The first matching rule decides an entry:

| Rule | When | Entry result |
|---|---|---|
| K1 | the 006B checker refuses the record | BLOCKED |
| K2 | the proof document and the engine disagree about the theorem | BLOCKED |
| K3 | contradiction, theorem independently checked | CONTRADICTED |
| K4 | contradiction, theorem still unchecked here | CONTRADICTION_OPEN |
| K5 | the checker leaves the record open | NOT_ESTABLISHED |
| K6 | the theorem is unchecked here | NOT_ESTABLISHED |
| K7 | the termination theorem is unchecked here | NOT_ESTABLISHED |
| K8 | otherwise | CONSISTENT |

A second table then combines the entries with the accepted overall verdict:

| Rule | When | Overall |
|---|---|---|
| E1 | the accepted table gives FAIL | FAIL |
| E2 | any entry is CONTRADICTED | FAIL |
| E3 | any entry is CONTRADICTION_OPEN | INCOMPLETE |
| E4 | any entry is BLOCKED | INCOMPLETE |
| E5 | a mandatory entry is NOT_ESTABLISHED | INCOMPLETE |
| E6 | the accepted table gives VERIFIED | VERIFIED |
| E7 | otherwise | INCOMPLETE |

E4 includes optional entries, so altering a log cannot hide a contradiction.

The four accepted tables stay as they are, because the RLT kernel has proved 12 theorems about them. The two new tables get their own theorems in a separate folder, checked by the same pinned kernel: overall `VERIFIED` implies accepted `VERIFIED` and no blocking entry; a contradiction excludes `VERIFIED`; accepted `FAIL` stays `FAIL`; `CONSISTENT` implies both links.

### Results and reports

- v1 workspaces keep `rlt-rv/reconciliation/v2`, byte for byte. v2 workspaces write `v3`, with an `execution` section.
- `report --verdict-exit` recomputes entries and verdict from the stored rows. It refuses a result whose entries were removed or edited.
- Each entry shows the reading, who gave it, and `checked: false`. A `VERIFIED` reason states how many readings and recorded runs are unchecked. The report separates checked evidence from unchecked statements.
- v2 results list axiom classes for every requirement whose engine names its axioms, and `unavailable` for the rest.

### Unrecognized fields

Today, `rlt-rv import` drops unknown keys and exits 0. A misspelt `mandatory` disappears the same way.

| Where | New behaviour |
|---|---|
| Importing a file, v1 or v2 | refused, exit 2, naming every unknown key; `fields` remains the place for free text |
| A stored registry that already holds one | validation error, so the verdict is `INCOMPLETE` |
| v1 free text named like a safeguard, such as `contract_mode` | a visible warning that it is never checked |
| The same name in v2 `fields` | refused |

This is the one intended change for v1 users. In the public repositories I found two distinct v1 registries with 24 requirements, and none has an unknown key or a safeguard name. Private and VPS workspaces are unscanned.

## Acceptance controls

[controls.json](evidence/rlt-rv-006c/controls.json) holds the literal expected results.

| Group | Controls | Covers |
|---|---|---|
| I01–I25 | 25 | entry and overall verdicts |
| U01–U11 | 11 | unrecognized fields |
| B01–B12 | 12 | v1 results, accepted SDK behaviour, 006B, older versions reading new files |
| A01–A13 | 13 | tampering, forged evidence, unsafe paths |
| L01–L06 | 6 | unchecked readings, axiom classes |
| **Total** | **67** | |
| M01–M20 | 20 | deliberately wrong versions, each caught by named controls |

[check_registration.py](evidence/rlt-rv-006c/check_registration.py) confirms that both tables are complete, that all 25 I controls follow from them, and that 13 table mutants change exactly the controls named. Over 7,056 combinations of verdicts and entries, none pairs `VERIFIED` with a contradiction or a refused record. The other 7 mutants need code.

## Boundary

- **May change:** `requirements.py`, `workspace.py`, `validate.py`, `reconcile.py`, `report.py` and `cli.py` in `src/rlt_rv/`.
- **New:** `src/rlt_rv/execution_lane.py`, two schemas, `formal/rlt-006c/`, tests, a frozen v1 corpus, and documents.
- **Byte-identical:** `semantics.py`, `reference.py`, engines, backends, existing `formal/`, existing `spec/` files, `src/rlt_rv/execution/`, existing tests, all of `sdk/` and `studio/`.
- **Size:** at most 450 added source lines, standard library only, new tests under 60 seconds with a stub engine. One run with real OxiLean is made in the cloud workspace and frozen.
- The SDK and Studio import none of the six files that may change.
- The version label stays as it is, since changing it would edit the accepted SDK. A release would need its own step.
- **Outside this work:** VPS actions, storage management, merging, installation, and unknown keys in *check* files, which are also accepted silently today (baseline Q8).

## Gates

1. 006B is independently accepted, and Dan approves this registration.
2. The frozen v1 corpus is recorded from the accepted code before any change.
3. All 67 controls match and all 20 mutants are caught. Deviations stay recorded.
4. Existing suites give the same results as the 006B candidate.
5. **Stop** at a pinned developer candidate for independent acceptance.

## What this would settle

**RV-DEV-013 stays open today.** After acceptance of 006C it would be met in RLT-RV's own path. The SDK's research workspaces reconcile separately: 006A probes P-101 and P-107 would still behave as before. They need a later registration that changes accepted SDK code.

### Implications for RV-DEV-014 (physical observation): assessed only

- The pattern fits: a separate section that can hold back a verdict and never create one.
- A recorded run is an execution. It must never fill an observation, so observations need their own section and format.
- v2 is closed. An observation field would need `requirements/v3` under another new list name, which again makes older versions fail closed.
- Still missing: device, date, raw-data digest, analysis, uncertainty, and a rule for refusing simulator output.

### Implications for RV-DEV-015 (strength of a bound): assessed only

- `strength`, `bound` and `combines` would be refused instead of dropped. That ends the silent part of probe P-123.
- P-121, P-122 and P-124 would stay `VERIFIED` on weaker evidence, because v2 has no way to state strength or direction.
- Termination here rests on a kernel-checked theorem. Accepting a reviewed argument would first need 015's strength levels.
- A weakest-part rule could use the same kind of second table, leaving the accepted ones alone.

## Limits

- A wrong reading still gives a wrong entry. The check of readings belongs to RV-DEV-011.
- Recorded runs show what the log says, and leave open who ran the program.
- Without `--expect-requirements`, whoever controls the workspace can remove an entry unseen.
- An installed engine plug-in runs as trusted code.
- 006B's own test for "nothing else uses the checker" searches for one spelling and would miss a relative import. I checked by syntax tree instead: nothing uses it at `8ca8ed8`. 006C replaces the reliance on that test with an import check and leaves 006B's file unchanged.

## Decisions for Dan

1. **Approve this registration**, to take effect once 006B is accepted.
2. **`FAIL` for a contradiction** of an independently checked theorem, or `INCOMPLETE`? Recommended: `FAIL`, matching the backlog's wording.
3. **Refuse unknown fields in v1 files too**, or only warn? Recommended: refuse. A warning keeps scripts running and is easy to miss.
4. **Entries without an independent engine check stay open**, including native Lean records. Recommended: yes. Otherwise an operator's file could stand in for a check.
