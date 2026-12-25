# Dependencies and holds

State of the repository on 2026-12-24, at `main` `f21a1ea22b407d5ba7690996d00298c5032aa8cc`. This page records; it changes no status.

| Item | State | Pin | Waits for |
|---|---|---|---|
| **RV-DEV-017** | candidate frozen, developer evidence complete | `1b4ef3c50cb` | **independent acceptance** |
| **RV-DEV-018** (P0) | registered, amended, prepared; no code | this branch | RV-DEV-017 accepted; Dan's approval naming three files |
| RV-DEV-016 | approved with conditions; no code | `b90572a44c5` | RV-DEV-017 accepted |
| 006B2 | frozen, **acceptance held** | `3ba94cb77ba` | independent adjudication of **both** observations, then Dan |
| 006B3 | frozen | `ddc92bc` | 006B2, then its own acceptance |
| 006C, with amendments 001 to 005 | registered; amendment 005 conditionally approved; no code | `6ea8679674b` | 006B2 and 006B3 accepted; the accepted 017 and 018 as its base |
| RLT-RV-009 | registered; no code | `97dc0de77ba` | the 006C path; Dan |
| RLT-SDK-013 | registration approved; no code | by ID only, see below | the 006B2 hold, 006C |
| RLT-RV-007B | registered; no code | `ae3a71b0374` | review of the registration |
| RLT-RV-008 | registered, digests approved; stage A not authorized | `43d62b1f47a` | the P0 acceptances; Dan |
| Studio 002 | developer evidence complete | `0b42a7fa8ff` | independent acceptance |
| Studio 003 | semantics and drafts; no production code | `8c94f08f4bc` | independent review; Studio 002 accepted |
| Studio 004, 005 | roadmap | – | Studio 003; for 005 also 006C, RLT-SDK-013 and RV-DEV-016 |
| RV-DEV-013 | open | – | 006C, RLT-RV-009 and RLT-SDK-013, all independently accepted |

- **The two observations on 006B2 remain separate, sealed and unadjudicated.** This work neither uses nor describes them.
- RLT-SDK-013's branch is left unlinked, because blind reviewers are asked to leave its history unread.
- No Studio 003 challenge fixture was opened.

## What RV-DEV-018 touches elsewhere

| Consumer | Effect once accepted |
|---|---|
| RV-DEV-016 | may report `COMPLETE`; until then `NOT_ASSESSED` |
| 006C | reads `dependencies`; anything but `COMPLETE` stays `UNLINKED` |
| SDK, Studio | same report format with one more field inside `dependency_closure`; moving them to the new base is its own step |

## Proposed for `main`, not applied

The backlog on `main` still lists RV-DEV-018 as High. Proposed: **P0** · High, "Assessed; registered with amendment 001; prepared; waits for RV-DEV-017".
