# Correspondence and record semantics, draft 2

Registered 2026-12-24 on Dan's approval of the roadmap, **before the revised reader was written**. State: **PROVISIONAL**. These rules govern the prototype and the later registration of Studio 003 and 004. They are no accepted production standard.

Formats of this draft end in `/2-draft`. The reviewed drafts, `/1-draft`, stay unchanged in [reviewed/](reviewed/).

## Two questions, two answers

| | Question | Set by |
|---|---|---|
| Kernel verdict | Is the formal statement proved? | a checker's own result, in the accepted SDK's words |
| Correspondence verdict | Does the formal statement say what the written claim says? | recorded reviews, by the rules below |

**K1.** Neither verdict is an input to the other. A proved statement without an independent review is `UNREVIEWED`, whatever the kernel says.

## What a review records

| Field | Meaning |
|---|---|
| `reviewer.id`, `name`, `kind` | who read it; `kind` is `person` or `model`, stated for disclosure |
| `reviewer.role` | `claim-author`, `formalization-author` or `independent-reader` |
| `independence` | `independent`: true, false or null (unrecorded); with `basis` and `recorded_by` |
| `claim_sha256`, `source_version` | the exact claim record, and the version of its source |
| `statement`, `statement_text_sha256`, `statement_version` | the exact formal statement, and the version it was read at |
| `scope` | the parts reviewed, and what was left out |
| `items`, `context` | one answer for each part, and for each convention, definition or assumption examined |
| `rationale`, `evidence_refs` | why, and which evidence was consulted; the list may be empty and is always present |
| `supersedes` | the digest of the same reviewer's earlier review, or null |

**I1.** Independence is what the record says. It follows from no name, account or model identity, in either direction.
**I2.** Both author roles record `independent: false`. An author role with true or null is refused, `INDEPENDENCE_CONFLICT`. This includes a claim author who reads somebody else's formalization, because the claim is their own work.
**I3.** An independent reader counts only when `independent` is true. False or null leaves the review listed and uncounted.

## The result of one review

For each part the reviewer answers `SAME`, `FORMAL_STRONGER`, `FORMAL_WEAKER`, `DIFFERENT` or `UNMAPPED`. The result follows; a stored result that disagrees is refused, `RESULT_NOT_DERIVED`. First match wins:

1. `UNFAITHFUL`: a part is `DIFFERENT`, or a context entry disagrees, or every part is `UNMAPPED`.
2. `FAITHFUL_IN_PART`: a part is `FORMAL_WEAKER` or `UNMAPPED`.
3. `FAITHFUL`: every part is `SAME` or `FORMAL_STRONGER`, and all examined context agrees.

## The verdict for a statement

Only active reviews take part: those that no later review supersedes. First match wins:

| Verdict | Exact meaning |
|---|---|
| `UNREVIEWED` | no active review is recorded as independent. Author reviews are listed; one that is less than `FAITHFUL` is shown as an author's concern |
| `DISPUTED` | active independent reviews have different results; or an author's active result is less favourable than the independent one |
| `FAITHFUL`, `FAITHFUL_IN_PART`, `UNFAITHFUL` | all active independent reviews have this result, and no author objects |

Favourable order: `FAITHFUL`, `FAITHFUL_IN_PART`, `UNFAITHFUL`.

**C1.** An author can raise a dispute by objecting. An author's favourable reading never lifts a verdict.
**C2.** Majority never settles a dispute. It ends when a reviewer supersedes their own review, or when a new claim or statement version is reviewed afresh.
**C3.** A review supersedes only an earlier review by the same `reviewer.id`, of the same statement. Superseded reviews stay in the record.
**C4.** A review belongs to one claim digest, source version, statement text and statement version. Any other is refused, never carried over.

## Open gaps

**G1.** A requirement may block a statement. While it is `OPEN`, a `FAITHFUL` review of that statement is refused, `OPEN_GAP`. Closing it needs a stated basis.
**G2.** The heat record uses this rule: `RL.mode_convergence` stays blocked until a proof or an accepted convention connects its explicit wave to the classical heat equation.

## Standing and observations

- `standing` is `ACCEPTED`, `PROVISIONAL` or `NO_DECISION`. `ACCEPTED` needs a recorded decision to accept; the other two are refused beside one.
- An observation names who measured. Its status is `RECORDED_NOT_ESTABLISHED`, with its missing fields, and `NOT_INDEPENDENTLY_VERIFIED`. Studio has no stronger word until RV-DEV-014 is accepted.
- A claim of nature `synthetic-control` has no observation lane. Synthetic, simulated or modelled data offered as an observation is refused, `NOT_AN_OBSERVATION`.

## Import by reference

An artifact is `embedded`, `by-reference` or `digest-only`. A reference holds SHA-256, exact size and a locator. **Identity is the content**: the name and the place carry none.

| State | Meaning |
|---|---|
| `NOT_FETCHED` | nobody has offered the bytes to this reader |
| `MATCH` | size and SHA-256 agree |
| `REFERENCE_MISMATCH` | either differs; the import is refused |

A match establishes identity of bytes, and nothing about their content.

## What may be called frozen

A format is frozen when Dan approves its exact bytes by SHA-256. [schemas/STATUS.json](schemas/STATUS.json) lists bytes, digests and state. Approval of the roadmap approved this direction and these verdict words; it named no digest.
