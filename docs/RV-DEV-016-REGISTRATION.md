# RV-DEV-016: theorem results from native Lean (registration 001)

2026-12-24. **REGISTERED FOR REVIEW, NOT IMPLEMENTED.** Implementation needs Dan's approval of this document.

| Pin | Value |
|---|---|
| Accepted base, unchanged | `5b8a95e3541be478cee18e3a52305681daa41641` |
| Requirement | [BACKLOG.md](../BACKLOG.md), RV-DEV-016, at `d989f28` |
| Evidence behind the design | [assessment](RV-DEV-016-ASSESSMENT.md), 29 probes |
| Lean versions | 4.35.0 `eb6cafb7290e`, 4.37.1 `6be762c4573d` |

## What a user gets

A check names one theorem, its registered statement and the axioms it may use. The new engine builds the source, exports the theorem with everything it rests on, and has Lean's kernel judge each part by name.

The result says: *this source, under this Lean version, proves this statement from these axioms.* It says nothing about the written claim, the compiled program or termination.

The accepted `lean` engine stays as it is, and grants no theorem result.

## Requirements

| ID | Requirement |
|---|---|
| **T1** | A result names the theorem, statement identity, axioms, source digests, export digest and Lean identity |
| **T2** | The kernel verdict covers the theorem and every declaration it rests on, each by name |
| **T3** | Statement, dependencies and axioms are read by RLT from the export. Printed text and exit status decide nothing |
| **T4** | Failed, stopped or missing runs leave the theorem open, and never reject it |
| **T5** | Each kernel keeps its own result. None fills, outvotes or confirms another |
| **T6** | Compiled code and termination are shown as unassessed |
| **T7** | OxiLean and Nanoda stay optional, and so does Lean |

## Design

| Step | Work | Trusted for the verdict |
|---|---|---|
| 1 | Compare every registered digest: sources, imports, Lean executables and core library | yes |
| 2 | Build the source in isolation, without network | no; its output is untrusted |
| 3 | Export the named theorem with `leanexport` | for the link to the source only |
| 4 | Read the export with RLT's reader: identity, closure, axioms | yes |
| 5 | A small RLT program gives the export to Lean's kernel, one declaration at a time, in a separate process | yes |
| 6 | Accept its report only if complete and bound to this call and this export | yes |
| 7 | Decide by the table below | yes |

**Two facts stay apart:** the kernel's verdict on the export, and the link from the source to that export. The link rests on Lean's elaborator and exporter.

- **Statement identity** uses the accepted name-blind `kernel` profile, over the statement and all definitions it mentions. It is registered as a digest or a challenge file.
- **Standard axioms are recognised by name and statement.** An axiom named `propext` with another statement is counterfeit.
- **The closure includes the constants behind literals.** An export without them is incomplete and goes to no kernel.
- **Unsafe and partial records are never sent to the kernel,** because it accepts them (probes T06, X01).

### Decision

The first matching rule decides:

| Rule | When | Assessment | Engine status |
|---|---|---|---|
| D1 | a tool, source or export differs from the registered one | `INVALID` | BLOCKED |
| D2 | the source gave no compiled module | `UNRESOLVED` | BLOCKED |
| D3 | RLT's reader refuses the export | `INVALID` | BLOCKED |
| D4 | the kernel rejects the theorem or something it rests on | `PROOF_REJECTED` | FAIL |
| D5 | the theorem is absent, or the name belongs to something else | `NOT_ESTABLISHED` | FAIL |
| D6 | it states something else | `NOT_ESTABLISHED` | FAIL |
| D7 | `sorry`, a forbidden axiom or a counterfeit one | `NOT_ESTABLISHED` | FAIL |
| D8 | a dependency is missing, unsafe or partial | `NOT_ESTABLISHED` | FAIL |
| D9 | no statement was registered | `UNRESOLVED` | BLOCKED |
| D10 | the kernel gave no usable verdict | `UNRESOLVED` | BLOCKED |
| D11 | otherwise | `VERIFIED_PASS` | PASS |

The words are those of the accepted OxiLean adapter. **`FAIL` concerns this artifact. The truth of the statement stays open.**

### Kernel replies

| Reply | Outcome, specification 1.0.0 |
|---|---|
| accepted | PASS |
| ten typed type-checking errors | FAIL |
| time, memory or recursion limit | UNSUPPORTED, `resource_limit` |
| unknown constant | FAIL if undeclared or itself rejected; otherwise UNSUPPORTED, `dependency` |
| already declared | ERROR, `malformed_input` |
| interrupted, or an untyped message | ERROR, `execution_failure` |

An untyped message can hide a real rejection. ERROR withholds the pass without claiming one, and keeps the message.

## Three kernels

| | Native Lean, new engine | OxiLean | Pinned Nanoda |
|---|---|---|---|
| Implementation | C++, driven from Lean | Rust | Rust |
| Its PASS means | the official kernel accepts these records | OxiLean accepts them | Nanoda accepts them |
| Role here | the result of this engine | optional second observation | optional second observation |

- A disagreement is shown with both reports. **No majority decides.**
- The native result has basis `export_replay`, and its source build is a separate observation. It appears under its own engine name, apart from `lean`.
- `leanchecker`, the source build and this engine share one kernel. Bundled `nanoda_bin` and pinned Nanoda are one family. Neither pair counts twice.
- Every comparison states what all of them share: the export, its producer and RLT's reader.

## Trust boundaries

| | Boundary | Treatment |
|---|---|---|
| B1 | written claim to formal statement | outside; correspondence review, RV-DEV-011 |
| B2 | source to compiled module | untrusted: source can run any program (T05). Isolated by the accepted RV-005 sandbox; without isolation, BLOCKED |
| B3 | compiled module to export | `leanexport` is trusted for the source link and named in every report |
| B4 | export to RLT's reader | trusted |
| B5 | export to Lean's kernel | trusted, with its version. Only registered versions run; none before 4.32.2, because of CVE-2026-72844 and CVE-2026-72711 |
| B6 | report to caller | detects stale, mixed-up and damaged reports. **A hostile process of the same user can forge one,** as documented for 006B3 |
| B7 | Lean release | pinned by digest; its build is the vendor's |
| B8 | compiler and compiled code | outside. Compiler axioms are listed apart and need permission by name; `implemented_by` reads `NOT_OBSERVED` |
| B9 | termination | outside; `NOT_ASSESSED`. The recursion form is listed as a fact |

## Controls

[controls.json](evidence/rv-dev-016/controls.json) holds the literal expected results.

| Group | Count | Covers |
|---|---|---|
| GP | 6 | genuine proofs pass |
| **TI** | 6 | missing, renamed or misused theorem name |
| **SI** | 9 | changed statement or definition; harmless renaming |
| **AX** | 6 | `sorry`, declared, compiler and counterfeit axioms |
| **KE** | 9 | rejected, altered, incomplete and unsafe exports |
| **RF** | 13 | limits, crashes, stale or missing reports |
| **ID** | 10 | changed tools or sources; hostile source |
| CP | 7 | the three kernels stay apart |
| TE | 5 | termination and compiled code |
| RP | 5 | reproducibility and stored results |
| CO | 7 | accepted code and formats |
| **Total** | **83** | of which 54 follow from the decision table |
| MU | 25 | deliberately wrong versions |

The [self-check](evidence/rv-dev-016/check_registration.py) tried all 2,592 combinations of facts. **Exactly one gives `VERIFIED_PASS`.** Each of the ten rule mutants changes exactly its registered controls. The other 15 need code.

## Dependencies

| Item | Relation |
|---|---|
| RLT-RV-006 series, frozen | **Not needed to build this engine, and left untouched.** Nothing is imported from its unaccepted code |
| RLT-RV-006C | consumer: links are granted from `rlt-rv/theorem-report/1`, which 006C names and leaves undefined. This work would define it |
| RV-DEV-013 | stays open; this engine supplies one side of the comparison |
| RV-DEV-011 | name-blind identity is used for this engine only; the general requirement stays open |
| OXI O3 and F1, acceptance pending | their lesson on limits is adopted; two O3 source fixtures are copied as inputs, not as evidence |
| SDK | needs its own registration to expose the result |
| Studio 005, control RV07 | waits for this engine's acceptance, an accepted SDK, and Studio 004 |
| Findings A1 and A2 | separate corrections of accepted code; this engine works without them |

## Boundary

- **New:** `src/rlt_rv/native_lean/`, one Lean program and its data, three formats (request, report, neutral theorem report), tests, fixtures, documents.
- **May change:** `pyproject.toml`, to register the engine through the existing extension point and to package its data.
- **Byte-identical:** every other file at `5b8a95e`, including `engines/builtin.py`, `backends/`, `semantics.py`, `spec/`, `sdk/` and `studio/`.
- At most 900 lines of Python and 200 of Lean. Standard library only.
- **Outside this work:** VPS actions, merges, releases, Lake dependency download, Mathlib, `compare_engines`, corrections A1 and A2.

## Gates

1. **Dan approves this registration.** Work stops here until then.
2. All 83 controls match and all 25 mutants are caught, on both Lean versions and on Python 3.10 and 3.13. Deviations stay recorded.
3. Accepted suites give the same results.
4. **Stop** at a pinned developer candidate for independent acceptance: reproduction, reviewer challenge and final acceptance apart.

An acceptance run needs its own disk budget. The two Lean releases take 6.3 GB unpacked; the peak is unmeasured.

RV-DEV-016 closes only after independent acceptance.

## Decisions for Dan

1. **Approve this registration?**
2. **`FAIL` or `BLOCKED` for a missing, changed or `sorry`-based theorem?** Recommended: `FAIL`, as the backlog says. The accepted OxiLean engine gives `BLOCKED` in these cases, so the two engines would differ in status and agree in assessment.
3. **Should this work define `rlt-rv/theorem-report/1`?** Recommended: yes. Then 006C can use a reviewed format.
4. **Register A1 as its own correction?** Recommended: yes, before this engine. It lets a false theorem reach `VERIFIED_PASS` in accepted code.
5. **Are 4.35.0 and 4.37.1 the right versions?** 4.35.0 matches the 006 fixtures; 4.37.1 is the newest stable release today.

## Proposed register changes, held for approval

- **Backlog:** RV-DEV-016 from Intake to Assessed, with links to both documents.
- **Backlog, new entry:** *Axiom and literal dependencies by content* (High, Intake). Standard axioms are recognised by name and statement; the closure includes constants behind literals. Source: A1 and A2.
- **Priority Register:** RV-DEV-016 as "REGISTERED, awaiting Dan's review", with its pin and the priority you choose.

`main` and the Priority Register are unchanged.

## Limits

- One developer session wrote the probes, rules and controls.
- Large modules may exceed the limits and then stay open.
- A bug in Lean's kernel, `leanexport` or RLT's reader can still give a wrong result. Naming them is no protection.
- The operator chooses the registered statement and the permitted axioms.
