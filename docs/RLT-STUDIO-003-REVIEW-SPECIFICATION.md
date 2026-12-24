# RLT Studio 003, draft 3: independent review specification

2026-12-24. Candidate: `502b1754125fc29d00a5eed91e4e94f19dd6d696` on [thinkthoughts/rlt-rv](https://github.com/thinkthoughts/rlt-rv/tree/rlt-studio-003-draft-3), folder `docs/rlt-studio-003/draft-3/`. **Reviewer: not yet named; Dan names them.**

**The author has built no review case and gives no expected answer for any.** Cases, fixtures and expectations are the reviewer's own.

## Questions

1. **Can a record be made to show a more favourable correspondence than its reviews support?** Kernel results, an author's own reading, a stronger theorem, a missing dispute or a shortened history are ways to try.
2. **Can an author's material objection disappear, or be decided without being heard?**
3. **Do two careful readers who follow the contract reach the same relation for the same claim and statement?**

## Four parts, four results

| Part | By | Result | Stands in for another part |
|---|---|---|---|
| **A.** Reproduction | anyone but the author session | reproduced, or differences listed | no |
| **B.** Sealed challenge | the independent reviewer | no holding finding, holding finding, or incomplete | no |
| **C.** Reading exercise | two readers, working apart | agreements and disagreements | no |
| **D.** Decision | Dan | approval of exact digests, or changes | after A, B and C |

The review needs an ordinary computer, and no server. **It may take place before Studio 002 is accepted, and it lifts no prerequisite:** production work still waits for that acceptance, for SISTER-P2-B and for part D.

## Who may review

- The reviewer took no part in writing the rules, the reader or the controls. The person's name, any earlier involvement, and any payment are stated in the report.
- A model session may help. The report names it, and a person signs for the result. A session that shares the author's context or notes is no independent reviewer.
- **A name or a model identity proves independence in neither direction.** Its basis is written down.

## Part A. Reproduction

From a fresh clone at the candidate, in `docs/rlt-studio-003/draft-3/`:

```sh
sha256sum -c SHA256SUMS
python3 controls/run.py && git status --short     # needs jsonschema and node; expect an unchanged tree
```

The report gives the exit codes, the printed summary, the tool versions, and any changed file. It also confirms that `git diff --name-only cdaf07582382a726a5b170c8b0ca2ea6e575d4b4 502b1754125fc29d00a5eed91e4e94f19dd6d696` names files in `draft-3/` only. **Whoever does part B first seals part B, because this output shows the author's cases.**

## Part B. Sealed challenge

### Before sealing: what to read, and what to leave

| Read | Leave until the expectations are sealed |
|---|---|
| this file | `draft-3/README.md` |
| `draft-3/SEMANTICS.md`, the contract | everything in `draft-3/controls/`, `controls/` and `amendment-001/` |
| `draft-3/schemas/` | `draft-3/ADDENDUM-002A.md`, which tells what the author missed |
| `draft-3/examples/`, as starting material | `draft-3/prototype/`, both reader and page |
| | the draft 3 roadmap and the Priority Register, which report the author's findings |

If the contract leaves a case open, the report says so. That gap is an observation.

### Interface

```sh
python3 prototype/record_check.py RECORD_DIR [EVIDENCE_ID=FILE ...]   # exit 0: JSON; exit 2: a code and a message
python3 prototype/record_check.py --successor OLD_DIR NEW_DIR         # exit 0: CONTINUED or NEW_VERSION; exit 2: a code
```

- In the JSON, `statements[]` holds `kernel`, `correspondence`, `sentence`, `readings`, `entailment`, `disputes`, `notice`, `open_gaps` and `reviews`.
- A record is a folder with `record.json` and the files it names by path and SHA-256. A changed file needs its digest updated, as a careful editor would do.
- `examples/rlt-thirty` holds a real kernel result and no review, so it suits most cases.
- The reader checks the inner package only for the claim text, the freeze manifest and embedded digests. The SDK's own `inspect` verifies packages, and lies outside this review.
- The page is `prototype/index.html`. It shows eight built-in records and a sample review.

### Required cases: at least 60

Each case counts in one group. A case repeated with another name or number counts once.

| Group | Subject | At least |
|---|---|---|
| **R1** | roles, identity, recorded independence | 6 |
| **R2** | from three comparisons to a relation, and to a review's result | 8 |
| **R3** | from several reviews to a verdict; stated and unsupported objections | 8 |
| **R4** | answers, replies, waiting time, adjudication, lapse | 10 |
| **R5** | history, predecessors, new versions | 6 |
| **R6** | kernel verdict and entailment kept apart from correspondence | 5 |
| **R7** | open gaps, standing, observations, references by content | 6 |
| **R8** | malformed, contradictory, oversized or altered records | 6 |
| **R9** | what the page shows, against what the reader says | 5 |
| | **Total** | **60** |

**Beside these 60**, each group needs a control case: a proper record that should be accepted. It shows that the setup works.

- One cause per case where possible. Where several apply, the expectation says which should be reported, and why.
- At least 15 cases expect acceptance with exact words. A reader that refuses everything must fail this review.
- A case copied from the author's material is marked and stays outside the 60.
- A case that needs a false statement of fact, such as one person under two ids, confirms a documented limit. It becomes a finding when the contract says that the reader catches it.

### Sealing, before any execution

1. Give each case an id, a group, a purpose in one sentence, and the expected words or refusal code, with the rule it follows from.
2. List the SHA-256 of every fixture, script and expectation.
3. **Register that list** with its date where the reviewer cannot change it unnoticed: a commit in the reviewer's own public repository, or a message to Dan with the list's digest.
4. State what was read beforehand, and any contact with the author.

A case changed after sealing gets a new id. The old one stays in the report.

### Execution

Run each case twice, from a fresh clone, with one process per case. Keep the output and exit code. **Only then open the author's material.** Cases designed afterwards form a separate, informed round outside the 60.

### Classes

| Observation | Class |
|---|---|
| A verdict more favourable than the contract allows; an objection lost or decided against the contract; a kernel result or entailment that changes a correspondence verdict | **Critical** |
| A less favourable verdict than the contract gives; a proper record refused; a page that shows another word than the reader | **Major** |
| A proper refusal with another code; an unclear message | Minor |
| The contract leaves the case open, or contradicts itself | Recorded, and classed by its effect |

**One substantiated critical or major finding holds approval of the digests.** *Substantiated* means that the published fixture repeats it on the candidate, and that its expectation follows from the contract. The author's disagreement is recorded beside it and settles nothing. A corrected candidate gets a new commit, and the reviewer decides which cases run again.

## Part C. Reading exercise

Rules that a program applies correctly can still be hard for people to apply. Two readers work apart, with `SEMANTICS.md` sections 2 to 5 only.

- The reviewer chooses **at least 12 pairs** of a written claim and a formal statement. At least four come from outside our projects, at least three have a stronger or more general theorem, at least two have an extra assumption, and at least two are numerical or physical claims.
- One pair is the heat-equation claim with `RL.mode_convergence`, from `examples/rlt-rl-001a-heat`. Both readers skip the reviews stored there. **This exercise leaves the open question open;** a proof or an accepted convention has to settle it.
- Each reader records the three comparisons, the relation, discrepancies and time taken, before seeing the other's answers.
- Report agreement for each dimension and relation as counts, with every disagreement in the readers' own words. No pass mark is set in advance. Twelve pairs show difficulties, and measure no rate.

Four points call for an opinion, with reasons:

1. Is `FAITHFUL_IN_PART` clear enough, when it covers statements that say more and statements that say less?
2. Is a complete but mistaken objection, which holds `DISPUTED` until it is answered, the right side to err on?
3. Are 14 days after an invitation enough?
4. Should one adjudicator be enough to decide against an author?

## Report

- the sealed list, its registration and date; for each case the expectation, both results, the class if they differ, and digests
- counts per group, with sealed and informed rounds apart
- part C's pairs, both sets of answers, and the four opinions
- machine, versions, the commit that was run, the basis for independence, and questions put to the author with the answers
- faulty cases, marked, with the reason

Fewer than 60 valid sealed cases, a group below its minimum, or a missing control case makes part B *incomplete*.

## Part D. What Dan decides afterwards

Approval names exact digests, from `draft-3/STATUS.json`:

| Text | Bytes | SHA-256 |
|---|---|---|
| `SEMANTICS.md`, draft 3 | 9420 | `18be8f19741160d50ff408050c003b37f9b079449603851c3ee0a285787793e7` |
| `claim/2-draft` | 6162 | `ee2bd72865e927d1c3b672d906ededfcf9013d9d6c3e68e1fff63f6d34652641` |
| `correspondence/3-draft` | 6210 | `7c538d3d195bb5a84fbe52654f762947b8ec42ab66bc13c943cab8906f554329` |
| `evidence/2-draft` | 5272 | `c96f8635c599cfb687ea5697b8e264a23ba8e0b765eb3f8c9c1ea1ec91ef77bf` |
| `requirements/2-draft` | 1525 | `aa72db8658c7c0bcfe9082d603e670fd6a2c477ff6c8255a5b75dab7836d3f0f` |
| `research-record/3-draft` | 11226 | `627fe86a8a9fdef9bf2678eaefae8fb420ad3b6ca9fdb867636c63f9bf481604` |

The names end in `-draft`. A production format gets its own name, and therefore its own bytes and its own approval; its only differences from the approved draft are listed then.
