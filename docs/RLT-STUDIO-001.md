# RLT-STUDIO-001 — Local-first research interface

Registration: [RLT-STUDIO-001-REGISTRATION.md](RLT-STUDIO-001-REGISTRATION.md). Branch `rlt-studio-001`, from `d432ab1`. Launch instructions: [studio/README.md](../studio/README.md). Status: development candidate `241163b`, awaiting independent VPS acceptance ([developer evidence](RLT-STUDIO-001-EVIDENCE.md)).

| Distribution | Version | Note |
|---|---|---|
| `rlt-studio` | 0.1.0.dev1 | new; depends on `rlt-sdk==0.1.0.dev3` and nothing else |
| `rlt-sdk`, `rlt-rv` | 0.1.0.dev3, 0.4.0+sdk003 | every accepted file is byte-identical |

Studio shows, plans, asks for consent and keeps records. It contains no rule that decides whether a statement holds, whether a digest fits or what a lifecycle step allows: those are calls to `rlt_sdk` and `rlt_rv`.

## Views

| View | What it does | Interfaces used |
|---|---|---|
| Workspaces | register, acquire, execute, reconcile, freeze, report, export; runs, artifacts, files, history, amendment, impact | `rlt_sdk.workspace` |
| Prove | one written expression: bounded search, or replay of a certificate | `RLT.claim`, `RLT.audit` |
| Audit | a registered claim in its dimensions; a claim file; a saved result's identity | workspace reconciliation, `RLT.audit`, RLT-RV's digest checks |
| Compare | structural correspondence; proof replay on selected checkers; a proof held to its statement | `correspond`, `compare_engines`, `OxiLean.verify` |
| Evidence | records by kind and by role; integrity; package inspection; independent replay | `inspect`, `replay`, `Workspace.verify` |
| Reading points | observation, convention, expression, linked result, physical record | Studio records |
| System | pins, kernel identity, checkers, storage, limitations; `doctor` with consent | `rlt_sdk.discovery`, `rlt_sdk.doctor` |

## What is kept apart

| Distinction | How |
|---|---|
| Convention, written expression, proved relationship, physical record | four lines wherever a statement is shown. An unfilled line stays visibly open. The third is filled only from a digest-checked kernel result with `ESTABLISHED` or `ESTABLISHED_UNDER_ASSUMPTIONS`, and shows the kernel's own goal |
| Mathematical, computational, physical, structural | separate groups, from the SDK's `evidence`. Controls are never listed as evidence |
| Artifact identity, structural correspondence, proof replay | separate rows of `dimensions`; a structural result shows `Proof replay: NOT_RUN` beside it |
| Registered and observed | side by side on every obligation; the registered side is never coloured as a result |
| Developer and reviewer | separate workspaces, roles and consent. A replay on the same installation and host says so |
| Available, identified, selected, authorized | see the next section |

A tool's status appears in the tool's own word, with a shape beside it, so nothing depends on colour.

**Pi, π and Π** (expand, extend, resist) are marks on a reading. RLT's `conventions/pi.yaml` leaves the formal meaning of these signs open, so the mark asserts nothing, and the interface says so.

**A reading has no proof status.** It can link a kept kernel result. On every read the link is resolved again: the result must still match its own digest, and must concern the same expression under the same convention. Otherwise the line says what is wrong and stays open.

## Execution

Every run takes two requests.

1. `plan` returns what would run, on which executables by SHA-256, which obligations would stay unresolved and why, which subject code is involved, and the plan's digest. It runs no checker.
2. `execute` repeats the request with the consent: the plan's digest, `run_checkers: true`, the subjects trusted by SHA-256, and `as_reviewer: true` for a replay. The plan is computed again. A different digest is refused (`PLAN_CHANGED`), and so is a second use (`PLAN_USED`).

| Rule | |
|---|---|
| Consent to checkers | authorizes no subject code |
| Trust in a subject | one per experiment file, by digest. Without it the obligation is recorded as not run |
| Reviewer | consents separately. The developer's consent and trust are neither copied nor suggested |
| Uploads, inspection, registration, planning, structure | run no checker |
| Package replay | needs an earlier inspection; `replay` then verifies everything again |

**Checker identity.** `rlt-studio backend register` names an executable for a slot and records its digest. The browser cannot register one. The SDK's identity check gives `ESTABLISHED`, `UNESTABLISHED` or a refusal, and only an established build can be selected. A selection names the slot and the digest; a file changed since registration is `CHANGED` and refused. The pinned Nanoda and the patched candidate are different slots and are never run together.

**No PATH discovery.** The SDK falls back from its variables to PATH. Studio therefore runs checkers in a worker process with an environment built from nothing: a PATH holding links to `git` and `unshare` only, and SDK variables for exactly the selected executables. What the launching shell offered is listed under System and not used. The kernel is the one the SDK locates; `RLT_SDK_RLT_ROOT` and `RLT_SDK_RLT_BIN` remain the launcher's explicit choice, under the SDK's strict identity check.

**Jobs.** One checker job runs at a time, two reading jobs, and at most eight wait. Each has a time limit. Cancelling, stopping Studio or losing the server ends the worker and everything it started. An interrupted run becomes the SDK's `interrupted-NNNN`. An unfinished replay moves to `incomplete/`, or is removed when it had executed nothing.

## Trust boundaries

| Boundary | Measure |
|---|---|
| Network | binds `127.0.0.1` only; there is no option for another address |
| Other web pages | `Host` must be a loopback name (DNS rebinding); `Origin` must equal `Host` when present and is required for changes; `Sec-Fetch-Site` must be same-origin; no CORS header |
| Forged requests, other local accounts | a 256-bit session key in a custom header on every API request, reading included. It is in the printed address after `#`, in a file only you can read, and changes at every start |
| Page content | content security policy without inline script or style; all evidence is set as text; files are sent as JSON text or downloads |
| Paths | a client sends names, not paths; files inside a workspace go through the SDK's path rules; symbolic links are refused at every level; the root is owner-only and cannot be inside the SDK installation or a directory holding other files |
| Archives | zip only; at most 5,000 members and 512 MiB declared, then the SDK's own extraction rules |
| Size, time, connections | JSON 16 MiB, uploads 64 MiB, `Content-Length` required, 30 s socket timeout, 32 connections, strict JSON |
| Storage | writing stops when less than 256 MiB would remain free |

What these do not give:

- Loopback and a browser are no sandbox. Checkers run with your account's rights. Subject code runs in RLT-RV's sandbox, which is meant for trusted fixtures.
- The session key is no authentication. It identifies nobody, and whoever holds it can do what the page can.
- Roles and operator names are recorded as stated.
- A program running under your own account can read the key and the data.
- Build records are unsigned. `ESTABLISHED` means that the record matches the pins and the file.

## API

Local and unversioned; it serves the page. Requests and answers are JSON, and errors are `{"error": {"code", "message"}}`, with the SDK's stable codes where it refused. An unknown field is refused.

| Request | |
|---|---|
| `GET /api/system`, `/api/options` | identity, pins, checkers, storage; conventions, axiom sets, examples |
| `GET, POST /api/workspaces` | list; register from `example`, `upload` or `registration` |
| `GET /api/{workspace,replay}/NAME`, `/files`, `/file?path=` | one workspace, read and recomputed by the SDK |
| `POST /api/workspace/NAME/{acquire,reconcile,freeze,report,export,verify}` | one step; runs no checker |
| `POST /api/plan/ACTION`, `/api/execute/ACTION` | `proof`, `engines`, `lean-verify`, `doctor`, `workspace`, `package` |
| `GET /api/jobs/ID`, `POST /api/jobs/ID/cancel` | progress and cancellation |
| `POST /api/packages/inspect`, `/api/structure`, `/api/saved-result`, `/api/impact` | reading; no checker runs |
| `GET /api/proofs`, `/api/comparisons`, `GET, POST /api/readings` | kept records |
| `POST /api/uploads`, `GET /api/download/...` | bytes in, bytes out |

Records are `rlt-studio/record/1`: added, never replaced, with the request, the consent, the executables and the tool's document unchanged. They are Studio's convenience and no part of a workspace's evidence. For evidence that can be frozen and replayed, use a workspace.

## Acceptance

`scripts/studio001-acceptance.sh OUT_DIR --candidate COMMIT`, as an ordinary user. It includes the accepted SDK-002 correction procedure, unchanged.

| Gate | Stages |
|---|---|
| S01 | wheels, clean install with no index, start and stop, process tests; everything after the build runs without network |
| S02 | positive, altered certificate, wrong goal, exhausted search, conditional: each document equal to a direct SDK call |
| S03 | arithmetic, evidence, Lean and contradicted studies; replay in a separate directory; explicit noncomparable obligations |
| S04 | no checker, PATH only, one, both; refused identities; native and normalized disagreement |
| S05 | consent, subject trust, reviewer consent; adversarial requests, paths, links and archives |
| S06 | readings, registers, every view at three widths and with enlarged text, light and dark: overflow, contrast, control names, keyboard |
| S07 | ancestry, byte-identical accepted files, the SDK-002 procedure with its nested SDK-003 gates |
| S08 | candidate, storage, screenshots, blast radius, uninstall, unchanged permanent installations |

A stage that cannot run is `NOT_RUN`, and the result is then `INCOMPLETE`.

## Limitations

- Studio uses some SDK helpers outside its public names (`rlt_sdk.workspace._io`, `model`, `ops`), for strict reading and the published procedure texts. The dependency is therefore pinned to 0.1.0.dev3 exactly.
- A kernel search writes the certificate it finds inside the kernel checkout (`target/rlt-audit`), as the SDK always has. Run from a permanent installation, Studio would add such files there.
- Structure and inspection run in the reading lane with a five-minute limit, so a very large export may need the command line.
- There is no delete function. Data is removed by deleting it from the root, with Studio stopped.
- Tested on Chromium. Firefox and Safari are untested.
- The older Nanoda build on the VPS has no build record. Studio lists it as `UNESTABLISHED`; that provenance question is outside this registration.

Out of scope, as registered: public deployment, authentication, remote or multi-user operation, package publication, autonomous agents, outreach, a merge to main, and changes to a permanent installation.
