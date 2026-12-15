# RLT-SDK-002 — Research workspaces

Registration: [RLT-SDK-002-REGISTRATION.md](RLT-SDK-002-REGISTRATION.md), amended by [RLT-SDK-002-IMPLEMENTATION-BASELINE.md](RLT-SDK-002-IMPLEMENTATION-BASELINE.md). Branch `rlt-sdk-002-workspace`, from `d8463e8`. Status: awaiting independent VPS acceptance. Candidate `9ce83d3` ([developer evidence](RLT-SDK-002-EVIDENCE.md)) failed it on its acceptance environment; [correction 001](RLT-SDK-002-CORRECTION-001.md) gives the cause and the change, and [its evidence](RLT-SDK-002-CORRECTION-001-EVIDENCE.md) the current candidate.

| Distribution | Version | Note |
|---|---|---|
| `rlt-sdk` | 0.1.0.dev3 | adds `rlt_sdk.workspace`; the operational installation stays at 0.1.0.dev2 |
| `rlt-rv` | 0.4.0+sdk003 | source byte-identical to the accepted `f4669d1` |

A workspace records, compares and repeats. Mathematical verdicts come from the pinned RLT kernel, export replay from the optional Lean engines, comparisons from RLT-RV-004 and structure from `rlt_sdk.correspond`. The workspace reports their statuses unchanged.

## The cycle

```sh
rlt-sdk workspace example arithmetic x
rlt-sdk workspace register x/registration.json ws
rlt-sdk workspace acquire ws --from x/materials
rlt-sdk workspace execute ws --allow-exec
rlt-sdk workspace reconcile ws
rlt-sdk workspace freeze ws                       # prints the manifest digest: keep it outside the workspace
rlt-sdk workspace report ws
rlt-sdk workspace export ws ws.zip
rlt-sdk workspace replay ws.zip --out review --expect-manifest DIGEST --allow-exec     # elsewhere, by a reviewer
```

```python
from rlt_sdk.workspace import Workspace, export, replay
ws = Workspace.register("x/registration.json", "ws")
ws.acquire("x/materials"); ws.execute(allow_exec=True); ws.reconcile()
manifest = ws.freeze(); ws.report(); export(ws, "ws.zip")
replay("ws.zip", "review", allow_exec=True, expect_manifest=manifest)["status"]
```

| Step | From | To | Effect |
|---|---|---|---|
| register | none | `REGISTERED` | fixes question, statements, artifacts, obligations, expectations and budget |
| acquire | any state before the freeze | `ACQUIRED` | copies local files whose size and SHA-256 are the registered ones |
| execute | `ACQUIRED`, `EXECUTED`, `RECONCILED` | `EXECUTED` | adds one run; earlier runs stay |
| reconcile | `EXECUTED`, `RECONCILED` | `RECONCILED` | adds one result; earlier results stay |
| freeze | `RECONCILED` | `FROZEN` | inventories every file; nothing changes after it |
| report | `FROZEN` | `REPORTED` | derives `report.json` and `report.md` |

Other commands: `validate`, `status`, `verify` (integrity), `inspect` (a package, without executing it) and `impact` (reach of an amendment). `--json` gives the documents.

Exit status: 0 done; 1 a required obligation contradicted, or a replay differs; 2 refused, with a stable code; 3 unresolved or incomplete; 64 usage.

## Registration

Written before anything runs, and never changed. An amendment is a new registration with its own id that names the parent's id and digest; `register --parent` checks the link.

An **obligation** has a workflow, a question, a `spec`, a `required` flag, a role and an expectation:

- `role: claim` expects the workflow's positive status. `role: control` registers any definite outcome, usually a negative one.
- Only definite outcomes can be expected. A timeout, an error or an absent tool leaves the obligation unresolved and cannot be registered as success.
- `expect.fields` fixes stable fields, for example `checked_goal` or `outcome:simple_add`.

| Workflow | `spec` | Interface used | Positive status |
|---|---|---|---|
| RLT-OP-001 | statement, convention, axiom set, assumptions, bounds | `RLT.audit` with discovery | `VERIFIED` |
| RLT-OP-002 | statement and a certificate: an artifact or an earlier RLT-OP-001 obligation | `RLT.audit` with the certificate | `VERIFIED` |
| RLT-OP-003 `verify` | export, targets, challenge or statement digests, axiom policy | `OxiLean.verify` | `VERIFIED_PASS` |
| RLT-OP-003 `compare` | export, targets, engines | `compare_engines` | `COMPARED`, with `PASS` registered for each engine |
| RLT-OP-003 `correspond` | two exports, profile, targets | `rlt_sdk.correspond` | `CORRESPONDS` |
| RLT-OP-004 | experiment and its files | `RLT.compare` (RLT-RV-004) | `SUPPORTED` |
| RLT-OP-005 | artifacts, checksum list, saved results | workspace inventory, recorded digests | `INVENTORY_COMPLETE` |
| RLT-OP-006 | (acts on a frozen workspace) | `export`, `inspect`, `replay` | `REPRODUCED` |

`COMPARED` says that the comparison was produced. It is an execution statement, so registration requires the declaration and closure outcome of every engine on every target as fields: `PASS` for a claim; `PASS`, `FAIL` or `UNSUPPORTED` for a control.

## What is kept apart

| Distinction | Where |
|---|---|
| Registered expectation and observed outcome | `registered` and `native`, `stable` in each result row |
| Native and normalized outcome | `native` is the tool's own status. `normalized` holds declaration outcomes of specification 1.0.0, for RLT-OP-003 `verify` and `compare` only |
| Execution error and mathematical rejection | `execution.status` is `COMPLETED`, `ERROR`, `TIMEOUT`, `UNAVAILABLE` or `NOT_RUN`. A rejection is a completed execution |
| Test obligation and verdict | `test_obligation`: `SATISFIED`, `CONTRADICTED` or `UNRESOLVED`. A control met by a rejection stays a rejection |
| Artifact identity and proof replay | `dimensions.artifact_identity` and `dimensions.proof_replay` |
| Structural correspondence and source fidelity | `dimensions.structural_correspondence`; `source_fidelity` is `NOT_ESTABLISHED` in every row |
| Mathematical, computational and physical evidence | `evidence`, by kind. Only satisfied claims are listed, never controls; physical records are `RECORDED_NOT_ESTABLISHED` |
| Developer and reviewer | `role` in every event, run and execution; a replay is a separate workspace with role `reviewer` |

Two cases show why. A valid proof of another statement is `STATEMENT_MISMATCH` with `proof_replay: ACCEPTED` and `statement: MISMATCH`. An admitted Lean proof replays (`ACCEPTED`, declaration outcome `PASS`) and fails the axiom policy, so its native status is `NOT_ESTABLISHED`.

The overall status is `OBLIGATIONS_SATISFIED`, `OBLIGATIONS_CONTRADICTED` or `OBLIGATIONS_UNRESOLVED`. It concerns the registered test obligations. One unresolved required obligation is enough to prevent the first.

## Layout and records

```
workspace.json            identity: registration digest, parent, pins, artifacts, obligations
specification/            registration.json, the exact bytes registered
inputs/  proofs/          acquired artifacts; certificates live in proofs/
checks/procedures.json    what each obligation runs, needs and asks consent for
evidence/run-0001/        run.json (consent, tools, host) and one directory per obligation:
                          execution.json, native.json, raw stdout and stderr, request, certificate, assessment
evidence/interrupted-0001/  output of a run that never finished; carries no result
results/                  reconciliation-0001.json, -0002.json, ...
lifecycle/                one event per step, each holding the digest of the one before
freeze/                   manifest.json and manifest.sha256
reports/                  report.json, report.md
```

Formats are `rlt-ws/<name>/1`, with schemas in [`spec/workspace`](../spec/workspace) and in the package. Every document is validated when written and when read.

**Reconciliation is a pure function** of registration, artifacts and evidence. It re-reads each native document, recomputes the tool's own digest, derives the status again and compares. `freeze`, `verify`, `report`, `export` and `replay` all recompute it. An edited result, a replaced artifact or a newer run therefore shows as altered or stale.

**Repeated runs.** The latest definite attempt counts. If definite attempts disagree in a stable field, the obligation is unresolved and the runs are named.

**Blast radius.** RLT-OP-004 measures, from the registered cases and the two source trees, which cases changed, were corrected or regressed, which controls kept their exact observation, and the lines changed. `impact` does the same for an amended workspace: obligations, outcomes by field, and unchanged controls.

## Independent replay

`export` writes the frozen workspace and its report as one zip. `replay` then:

1. unpacks under limits, verifies every digest, recomputes the reconciliation and the report, and compares the manifest with `--expect-manifest`;
2. registers the same registration bytes as a new workspace with role `reviewer` and copies in the input artifacts, leaving out evidence and results;
3. executes the registered workflows with the reviewer's installation and consent, reconciles and freezes;
4. reads the developer's outcomes only then, and compares stable fields one by one.

| Replay status | Meaning |
|---|---|
| `REPRODUCED` | every required obligation has definite outcomes on both sides, with equal stable fields |
| `DIFFERS` | a stable field differs; each difference is listed |
| `INCOMPLETE` | a required obligation was out of scope, or one side has no definite outcome |

`REPRODUCED` also describes a reproduced contradiction, so the reviewer's own overall status is reported beside it and sets the exit status. Host-dependent fields that differ are listed in `host_differences` and not judged.

## Consent and trust boundaries

- Registering, acquiring, validating, inspecting and verifying execute no checker and no subject. Nothing is downloaded; a `locator` is text for people.
- `--allow-exec` authorizes the pinned checkers for one call.
- RLT-OP-004 runs code from artifacts. It needs `--trust-subject` with the SHA-256 of the experiment file, which pins the subject, harness and claims. This trust is recorded for the run and does not travel in a package. The sandbox is for trusted fixtures and is no containment for hostile code.
- No format has a field for a command. The instructions in a package are text, and a package whose instructions were edited is refused.
- Digests show equal bytes. Someone who can rewrite a whole workspace can make it consistent again; the manifest digest kept elsewhere, and the replay, are the answers to that. Nothing is signed, and operator names are unauthenticated.
- Local users who can write to a workspace while it is being read are outside the model. Reads refuse symbolic links at every level, and tools get private copies of digest-checked bytes.
- The kernel, the SDK, Python and the host are trusted. A replay with the same kernel shares the kernel's correctness; a Lean export shares its export path among all engines that read it.
- A frozen workspace holds native documents as the tools wrote them. These can contain local paths, such as the Python interpreter's. Look before sharing.

## Limits

| Limit | Value |
|---|---|
| Obligation timeout, per checker process | registered, 1 to 3,600 s |
| One artifact | registered, at most 1 GiB |
| JSON document | 64 MiB, 64 levels, integers only (finite decimals in native documents) |
| Archive | 1 GiB packed, 2 GiB unpacked, 20,000 members, ratio 200 above 1 MiB |
| Raw output kept per stream | 16 MiB; longer output is cut, with its full length and digest recorded |
| Registration | 2,000 artifacts, 2,000 obligations |

The registered timeout does not bound structural correspondence, which runs in the calling process, nor an RLT-OP-004 comparison as a whole, which follows the limits in its experiment.

## Found during implementation

| Finding | Handling |
|---|---|
| The SDK's results keep the parsed response and drop the kernel's raw output, so an unparsable response lost its evidence | the workspace records raw stdout and stderr around the unchanged interfaces |
| RLT reports a malformed certificate as `NOT_VERIFIED`, the status of a rejected one | `proof_replay` separates `MALFORMED` from `REJECTED`, using the kernel verdict |
| An unparsable statement is RLT's `EXECUTION_ERROR` | an execution error, unresolved; never a rejection |
| In RV004 the negative control keeps its outcome (`FAIL` on both versions) while its observation changes | the blast radius lists it apart from the six unchanged controls |
| RLT-RV's archive reader refuses a `./` member, as `tar -C DIR .` writes | unchanged; archive the directories by name |

None of these changes an accepted result or interface.

## Scope

Synthetic arithmetic, the existing Lean fixtures and RV004 only. No graphical interface, external corpus, default-branch merge, package publication or change to the permanent installation. The Nanoda candidate and the default backend are unchanged.
