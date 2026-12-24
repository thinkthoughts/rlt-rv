# RLT-RV-009: persistent contradiction history (proposal 001)

2026-12-24. **PROPOSAL, REGISTERED FOR REVIEW. NOT IMPLEMENTED.** Requested by Dan after RLT-SDK-013 registered such a history for the SDK. The frozen 006 series stays as it is; this would follow 006C as its own step.

## The gap

**Accepted RLT-RV forgets a failure when it runs again.** In a workspace whose check failed once and then passed, the overall verdict went from `FAIL` to `VERIFIED` under the same registration, and no file showed the first run. Replacing the registry had the same effect. ([Probe](evidence/rlt-rv-009/history_probe.py), [result](evidence/rlt-rv-009/history-probe-5b8a95e.json), two identical runs on `5b8a95e`.)

006C as registered would treat its new execution entries the same way: each reconciliation starts afresh.

## The proposal

RLT-RV keeps an append-only history of contradictions between a theorem and a run. **A contradiction stays in force until a valid resolution, and both stay on record for good.**

### What is recorded

Every entry result `CONTRADICTED` or `CONTRADICTION_OPEN`, before any report is written.

| Part | Content |
|---|---|
| **Evidence** | checker report, record, logs, repeated-run output and theorem report, copied under their SHA-256. Originals stay in place. Oversized or missing items keep their digest and read `NOT_HELD` |
| **Scope** | requirement, entry, cases, inputs and values; other cases are named as unaffected |
| **Subject** | digests of program, theorem, export, record and run command |
| **Provenance** | registries, checker identity and its measurement, invocation, time, operator label |

Records form a hash chain in `history/`. Each report prints the digest of the newest one, to be kept outside the workspace.

### Effect on the verdict

| Rule | Place in 006C's tables | When | Result |
|---|---|---|---|
| KH1 | after KA5 | the entry has an unresolved earlier contradiction | CONTRADICTION_OPEN |
| EH1 | before EA3 | the history is missing, altered or too short | INCOMPLETE |
| EH2 | after EH1 | an unresolved contradiction belongs to a removed entry | INCOMPLETE |
| EH3 | after EH2 | no history digest came from outside | INCOMPLETE |

An established contradiction still gives `FAIL`. **History can hold back `VERIFIED` and can never create it.** A new workspace states `--expect-history NONE`.

### Resolution

The same five conditions as in RLT-SDK-013, all required:

1. the requirements registry is amended and names the previous registry's digest;
2. it names the contradiction by entry, occurrence and evidence digest;
3. a registered artifact shows the cause;
4. the program, theorem, record or run command has changed;
5. the history verifies in full.

- A resolution is a further record. The contradiction keeps its bytes.
- It covers the cases it names. The item stays open until all are covered.
- The same subject contradicting again **reopens** the item, and the earlier resolution stays listed.
- A reviewer's submission can never resolve anything.

## Bounds

- **Only 006C's execution entries.** Ordinary requirements that failed earlier stay unrecorded, and every report says so.
- v1 workspaces stay byte-identical.
- One format, shared with RLT-SDK-013. Histories of the two are never merged or copied silently.
- **New:** one module, one schema, tests, documents. **May change:** the lane module, `workspace.py`, `reconcile.py`, `report.py` and `cli.py`, as accepted with 006C. Everything else is byte-identical.
- At most 350 added source lines, standard library only.
- Outside: backfilling old workspaces, SDK or Studio code, VPS work, merging, release.

## Controls

[controls.json](evidence/rlt-rv-009/controls.json) holds 39 controls and 12 mutants.

| Group | Count | Covers |
|---|---|---|
| HE | 11 | verdicts |
| HR | 9 | recording, evidence and scope |
| HS | 7 | resolution and reopening |
| HT | 6 | altered, shortened or replaced histories |
| HC | 6 | compatibility and reports |

The [self-check](evidence/rlt-rv-009/check_registration.py) covers 810 entry and 576 overall combinations. Without an unresolved history, all 540 entry combinations keep 006C's answers. With one, none becomes harmless. The resolution rule equals the SDK's.

## Dependencies

`006C accepted` → `RLT-RV-009 approved and released by Dan` → implementation → pinned candidate → independent acceptance

Until then, an accepted 006C could lose an earlier contradiction. That is a limit of 006C and belongs in its acceptance decision.

## Limits

- It begins when it is installed. Earlier contradictions are unrecoverable, and the report states the start.
- An operator who opens a new workspace leaves the old history behind.
- Someone who can rewrite the workspace **and** the outside digest can rewrite the history. A hostile process of the same user stays outside what this detects.
- A run stopped between the checker's answer and the record leaves only a marked, interrupted attempt.
- Whether a resolution convinces is for a reviewer.

## Decisions for Dan

1. **Approve this proposal**, to follow 006C?
2. **Must it be accepted before RV-DEV-013 closes?** Recommended: yes, since the SDK path already requires it.
3. **Require the outside history digest for `VERIFIED`** (EH3)? Recommended: yes. Without it, deleting the newest records goes unseen.
4. **Extend it later to ordinary failed requirements?** The gap is the same there. Recommended: a separate assessment, since it touches accepted v1 behaviour.
