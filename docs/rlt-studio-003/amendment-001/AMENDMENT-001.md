# RLT Studio 003, semantics amendment 001

Registered 2026-12-24, **before the reader or any schema was changed**, from Dan's review of roadmap commit `6f0b44df7120f0e31ab96e725284222569fb908c`. That commit, its files and its results stay as published. This text applies where it differs from [SEMANTICS.md](../SEMANTICS.md).

State: **PROVISIONAL, for independent review.** All five format digests stay unfrozen.

## A1. Authors, rule I2: approved

A claim author and a formalization author may each contribute reviews. Neither ever counts as independent, also when the claim author wrote no part of the formalization. The rule is unchanged.

## A2. Author objections, rule C1: clarified

An **objection** is an active author review whose result is less favourable than the independent one.

| Objection | Condition | Effect beside a favourable independent review |
|---|---|---|
| `MATERIAL_DISCREPANCY_STATED` | the review holds at least one discrepancy record | `DISPUTED` |
| `UNSUPPORTED` | it holds none | the verdict stays as it is |

Both kinds stay in the record and in the display, with their rationale. Withdrawal, by superseding, keeps the earlier objection too.

A **discrepancy record** has four parts, all required:

| Field | Content |
|---|---|
| `ref` | the part, convention, definition or assumption concerned |
| `claim_says` | what the written claim says there |
| `statement_says` | what the formal statement says there |
| `why_material` | what a reader would wrongly conclude |

- The same review must answer `ref` adversely: a part other than `SAME`, or a context entry that disagrees. Otherwise it is refused, `DISCREPANCY_MISMATCH`.
- Equal texts in `claim_says` and `statement_says` are refused, `DISCREPANCY_EMPTY`.
- **The reader checks that a discrepancy is stated completely. Whether it is truly material is a human judgement.** A complete but mistaken objection holds the dispute until its author supersedes it, or a new version is reviewed. This errs towards showing disagreement.
- Independent reviews that differ from each other give `DISPUTED`, with or without discrepancy records. That rule is unchanged.

## A3. Stronger statements: rule replaced

**Draft 2 let `FORMAL_STRONGER` give `FAITHFUL`. This is withdrawn.** For each part the reviewer now compares three things, and the relation follows from them:

| Dimension | As claimed | Formal says more | Formal says less | Other |
|---|---|---|---|---|
| `conclusion` | `SAME` | `STRONGER` | `WEAKER` | `DIFFERENT` |
| `assumptions` | `SAME` | `FEWER` | `ADDED` | `CHANGED` |
| `scope` | `SAME` | `WIDER` | `NARROWER` | `SHIFTED` |

First match wins:

| Relation | When | Result for the review |
|---|---|---|
| `DIFFERENT` | any dimension is in the last column | `UNFAITHFUL` |
| `MIXED` | one dimension says more and another says less | `FAITHFUL_IN_PART` |
| `FORMAL_WEAKER` | a dimension says less | `FAITHFUL_IN_PART` |
| `FORMAL_STRONGER` | a dimension says more | `FAITHFUL_IN_PART` |
| `SAME` | all three are `SAME` | `FAITHFUL`, if every part is `SAME` and all context agrees |

`UNMAPPED` parts have no comparison and keep their rule. A stored relation that disagrees is refused, `RELATION_NOT_DERIVED`.

- **Of the 64 combinations, exactly one can give `FAITHFUL`: the same conclusion, under the same assumptions, in the same scope.**
- `FAITHFUL_IN_PART` now means: the statement differs from the claim in recorded ways, and contradicts no part of it.
- An added assumption that no case of the claim satisfies is `CHANGED`. A scope that contains no case of the claim is `SHIFTED`. Either makes the proof silent about the claim. The reviewer decides this.
- **Entailment is recorded apart and is no input to the verdict:** `NOT_SHOWN`, `ARGUED` or `KERNEL_CHECKED`, with a basis. Beside a dimension that says less or something else, a claimed entailment is refused, `ENTAILMENT_CONFLICT`.
- **The way to `FAITHFUL` for a stronger theorem** is to state the claim itself as a corollary, have the kernel check it, and review that statement.

## Effects on what is published

| Item | Effect |
|---|---|
| Format `correspondence` | becomes `/3-draft`, in this folder. The other four formats keep their bytes |
| Control AC08 | superseded by AM03 to AM05: an author's bare objection no longer changes the verdict |
| All other registered controls | expected results unchanged; review inputs carry the new fields |
| Heat record | its two author reviews are written again under these rules, in this folder. The open question stays open |
| Interface page | unchanged; it shows draft 2 until this amendment is reviewed |

## Controls

[controls.json](controls.json) registers 35 controls, AM01 to AM35. Three are mandatory.
