# RLT-RV-009: amendment 001, outside anchor, reset protection, interrupted writes

Registered 2026-12-24. **For review, not implemented.** Dan approved the [proposal](RLT-RV-009-REGISTRATION.md) at `43862350fd0788a9c97fba0eab2e2014f3d32a21` with three requirements, and made **independent acceptance of RLT-RV-009 mandatory before RV-DEV-013 closes**. The proposal and its controls stay byte-identical; this file applies where they differ.

## A hole in the proposal

The proposal let a new workspace state `--expect-history NONE`. Someone could delete the history folder, state `NONE`, and pass as new. **`NONE` is withdrawn.** Every workspace now starts with a genesis record, and its digest is anchored like any other.

## 1. History anchored outside

An **anchor file** outside the workspace holds one line per anchored state: workspace id, sequence number, newest record digest, number of unresolved contradictions, registry and execution-record digests, and the digest of the line before.

- **RLT-RV prints the line. The operator stores it.** RLT-RV never writes, creates or repairs the file.
- `VERIFIED` needs the newest record to *equal* its newest anchor line.
- A run that adds a record leaves the anchor behind, says so, and never exits 0.
- An anchor inside the workspace, or linked into it, counts as none.

| Newest record and anchor | State |
|---|---|
| equal | ANCHORED |
| history continues past the anchor | UNANCHORED |
| no file, or no line for this workspace | UNANCHORED |
| anchor unknown to the history: records removed, or an older copy restored | BROKEN |

**An anchor is as strong as its storage.** RLT-RV cannot check that, and reports `storage unverified`. The acceptance procedure has to name a store that the workspace's own user cannot rewrite.

## 2. Resetting an existing workspace

| Attempt | Result |
|---|---|
| delete the history folder | BROKEN |
| restore an older copy | BROKEN |
| `init` over a workspace, or part of one | refused |
| recreate the workspace under the same registry or execution records | RESET_SUSPECTED, from the anchor file |
| name the old workspace as predecessor while it has an unresolved contradiction | RESET_SUSPECTED until that is resolved |
| add history to an older workspace | ADOPTED; it never reaches `VERIFIED` |

An independent replay in its own workspace names the original in the same way. No command clears, shortens or rewrites history.

## 3. Interrupted writes

**Order, each step on disk before the next:** marker → old reports withdrawn → outcome stored → evidence → record → new reports → marker removed.

- While the marker stands, `reconcile` and `report` are refused, and the state is INTERRUPTED.
- Old reports are withdrawn first, so an interrupted run leaves no earlier `VERIFIED` in view.
- **Recovery is an explicit command.** It turns a stored contradiction into a record, adds an interruption record, and deletes nothing. It can itself be interrupted and repeated.
- An interruption holds back `VERIFIED` until the pinned registry acknowledges it by digest and a complete run follows. If the outcome was never stored, it reads UNKNOWN.
- A full disk, a refused write, or a write that reads back differently fails the command and leaves the marker.

## Verdict

These replace EH1 to EH3 of the proposal. Every one gives INCOMPLETE. An established contradiction still gives FAIL.

| Rule | State |
|---|---|
| EH1 | BROKEN, RESET_SUSPECTED |
| EH2 | unresolved contradiction of a removed entry |
| EH4 | INTERRUPTED |
| EH3 | UNANCHORED, ADOPTED |

**Only ANCHORED allows `VERIFIED`.**

## Controls

[amendment.json](evidence/rlt-rv-009/amendment-001/amendment.json) adds 38 controls and 14 mutants, for **77 controls and 26 mutants** in all.

| Group | Added | Covers |
|---|---|---|
| HA | 12 | the anchor |
| HX | 13 | resets, copies, successors, adoption |
| HW | 13 | interrupted writes and recovery |

The [self-check](evidence/rlt-rv-009/amendment-001/check_amendment.py) confirms:

- 4 of 864 combinations of facts are ANCHORED, and none has a gap;
- the 576 overall combinations of the proposal keep their results;
- in a model of the write order, stopping at any of 64 points loses no stored contradiction and leaves no `VERIFIED` in view. Four wrong versions of the order or recovery are each caught.

The model tests the design. **It is no evidence about software, which does not exist yet.**

**Mandatory gate HG-1:** HA01 to HA12, HX01 to HX13 and HW01 to HW13, with independent evidence, including real interruptions of a running process. If it fails, RLT-RV-009 stays unaccepted.

## Place in the sequence

`006C accepted` → `RLT-RV-009 implemented and independently accepted` → `RV-DEV-013 may close`, together with an accepted RLT-SDK-013.

The proposal's boundary holds. The source limit rises from 350 to 550 lines.

## Limits

- A reset that changes both the registry and every execution record, or leaves the workspace out of the anchor file, goes unseen. The report then says `no earlier workspace found in the anchor file supplied`.
- A contradiction whose new line was never stored outside can still be removed together with its record.
- Someone who can rewrite the anchor store as well can rewrite the history.
- Steps reach the disk as far as the operating system and drive report truthfully.

## Standing

No code exists. All acceptance holds and frozen candidates stand. Work stops here for Dan's review.
