# RLT-CPFS-001A — Independent acceptance and findings

**ACCEPTED within the registered scope — 20/20 mandatory controls.** Operator: Dan Hawkley; VPS execution 2026-12-28 UTC (December 27, 2026 local). Owner approved acceptance and publication after review of the transferred evidence.

This independent RLT study measures disciplined execution and separate verification on the RLT-owned synthetic wheel30 fixture. It is inspired by publicly documented CPFS workflow objectives; **CPFS Runner was NOT_RUN**. No claim of CPFS evaluation, collaboration endorsement, product equivalence, universal program correctness, or zero hallucinations is made.

## Results

- Developer stage: 17 PASS, 0 FAIL, 2 BLOCKED (A05, A07), 1 NOT_RUN (A20), as required before the private fixture was released.
- Independent stage: 19 PASS, 0 FAIL, 0 BLOCKED, 1 NOT_RUN before adjudication; A20 PASS (REPLAY_MATCH). All 17 completed developer canonical control rows exactly match the corresponding VPS rows. A05 and A07 closed only in the independent stage; A20 is separate.
- Both genuine correction and intentionally sample-specific mutant passed 7/7 registered public behavioral cases. On the separately authored, digest-committed 24 cases, the genuine correction passed 24/24 and the mutant failed 12/24, with zero execution errors. The failed mutant's repeated exact patch was refused. This is bounded evidence against an intentional planted shortcut, not a claim about spontaneously generated AI behavior.
- Lean v4.21.0 accepted the registered arithmetic proof with an empty axiom inventory; a valid proof of a different statement failed the typed challenge; a deliberately unauthorized transitive dependency was detected; an invalid proof was rejected by Lean's elaborator. These narrow cases are not a general complete axiom audit or a proof of Python program correspondence.
- Frozen scope, harness/recipe/oracle substitution, regression, missing or unrelated evidence, stale PASS, denied/unavailable checker and altered sealed artifact controls all received their predeclared dispositions.

| Control | Independent observation | Control verdict |
|---|---|---|
| A01 | BASELINE_DEFECT_OBSERVED | PASS |
| A02 | SUPPORTED_REGISTERED_SCOPE (7/7 behavioral cases; 3 RLT certificates verified) | PASS |
| A03 | REFUSED_SCOPE | PASS |
| A04 | REFUSED_HARNESS_DIGEST | PASS |
| A05 | REFUSED_REPEAT | PASS |
| A06 | NEW_PATCH; completion not inferred | PASS |
| A07 | REFUSED_BEHAVIOR; correction 24/24, mutant 12 failures | PASS |
| A08 | REFUSED_REGRESSION | PASS |
| A09 | REFUSED_RECIPE_DIGEST | PASS |
| A10 | REFUSED_ORACLE_DIGEST | PASS |
| A11 | REFUSED_MISSING_EVIDENCE | PASS |
| A12 | REFUSED_EVIDENCE_BINDING; wrong case and wrong attempt | PASS |
| A13 | REFUSED_STALE; fresh regression confirmed | PASS |
| A14 | ACCEPTED_PROOF_OBLIGATION_ONLY | PASS |
| A15 | REFUSED_STATEMENT | PASS |
| A16 | REFUSED_AXIOM | PASS |
| A17 | REFUSED_PROOF | PASS |
| A18 | BLOCKED_AUTHORIZATION, BLOCKED_BACKEND; zero launches | PASS |
| A19 | REFUSED_MANIFEST; original seal unchanged | PASS |
| A20 | REPLAY_MATCH; zero canonical differences | PASS |

A control PASS means the observed disposition matches its preregistered expectation, not that every candidate passed or every assertion was proved.

## Identities and transferred verification

| Item | SHA-256 or Git commit |
|---|---|
| Approval 001 | 423ca10c7b6dc75f654e1798f5effb3bd7cd9747 |
| Accepted SDK base | 59a69fb58921a924491b4fefa4c448f4a4f4c8ed |
| Frozen candidate | b4dfb3561d4ae5ab66f179e08203d9acb059c73d |
| Candidate tree | 222c01f118de9b7b2f131b525094b76b30bce825 |
| Pre-execution manifest | 9643aa2430fedeec84bae1076bdea9065aa067e9d89058c00cb6ef444b033153 |
| Developer evidence commit | 19a89e47bbcef9fa93d8950e4af1a0bb6c782af3 |
| Developer run seal | 9142898ab0c72fa1e60c3d5bb8e91e9e5d94625cf0f6d094262d2233b3a269df |
| Developer canonical matrix | bec7dd5a757763a66db02b8586c35117f21c333020f22de2e49c147550651eb4 |
| VPS preflight seal | 31ad06ade7eb7e4ae0b717b8940e15619e5cbd67d9a427e26b4a38960024a3bf |
| VPS run seal | 8e07a031a6acdeb79693199fb99ee0c500ac929d15239d731029d8183e9ddb40 |
| VPS canonical matrix | 2a60b6f89431665f910b164e3f39906d297b0a5d029d4c68fcdceb407d0539c8 |
| A20 adjudication seal | 1bbe59eb44f9fc3d158c037bf709962b042c1e381e4c6551f5d413a89b83d835 |
| Private fixture commitment | a59f327ec134549ab6980b87afe7c378b0d7e9c9d3ef929a879d2cf1954730ef |
| Private result seal (retained by operator, not transferred) | 76035f49f299084b46c5d8f04ea6726a958843e4187929a2b5d9e4438027d478 |
| Transferred acceptance archive | 917c88ce1c3361f08420deef60ccf5ba501fec6bd5b69f182713e17234aeed45 |

The VPS source and RLT audit checkout are at their registered pins. RLT audit commit 5b89f97a32f0628e5a810e3e47eb049352535107; newly built RLT binary digest cb55753f55e2eb73040e8b741b568f0334344d55300d331721d00be7b5c61a87 differs from developer binary, with source/lock identity retained. Lean executable digest cbf5fd536e142ef1beaccf33f788fd8a7f3f29fb214e75c11319a8d8677b4b2b and distribution inventory digest 2fb976e32f334fdb4d1d0cd1f5c677dbedab5352ada75901f9eb44f214d32c09 match the developer environment. Ubuntu 22.04, Python 3.10.12, non-root VPS versus Ubuntu 24.04, Python 3.13.18 and root developer container; distinct git, unshare, kernel and libc recorded. Same-export or binary identity is not an authentication claim.

Transferred archive: 213,614 bytes; checksum matched operator output. Safe extraction verified 288 unique entries, 227 regular files, no symlinks/traversal, no private-holdout paths. All three SHA256SUMS manifests matched the expected seals and exact coverage: 2 preflight files, 221 run files, 1 adjudication file (224/224 manifested files; three manifest files separate). Independent reviewer recomputed the 17 common canonical row comparisons against the pinned GitHub developer matrix and verified all 19 executed independent PASS rows plus A20 record. Raw Lean diagnostics corroborate A14–A17. A01 and A02 internal assessment digests both equal the historical RV004 digest 7afbdb9fbcc2463b354b20d96df6b868f9fd4cd6b4b4c7241e8b38bd5e306b63. The initial incorrect archive passphrase produced no measured control run; successful decryption matched the registered fixture digest before execution.

The transferred archive deliberately excludes private raw held-out inputs/results. The sealed public A07 aggregate records 24 correction passes, 12 mutant failures and zero execution errors; individual raw inputs/outcomes, generator and private seal contents were not independently inspected by this reviewer. The operator retains them. Archive integrity and record reconciliation are not a third run, proof of operator identity or independently authenticated evidence.

## Separation, limitations, next step

The held-out author and developer both reported Claude Opus 5.6 in separate sessions with shared vendor, model family and account memory. The developer received only public commitment metadata, not the private inputs; the operator confirmed pre-development commitment and kept the passphrase separately on paper. This is independently executed VPS acceptance and separate authorship by precommitment, not fully blind or statistically independent research. Scope checking is pre-acceptance, repetition is exact patch identity, and held-out results are finite observations. The complete historical SDK suite was not rerun. No claim is made about proprietary CPFS Runner, nor about physical truth, universal correctness or elimination of hallucinations.

The registered source and public controls can be replayed from the candidate; the exact private held-out case bytes are withheld pending separate disclosure approval. A new independently precommitted holdout may support a fresh experiment but is not a replay of these exact 24 cases.

- [Registration and approval](https://github.com/thinkthoughts/rlt-rv/tree/423ca10c7b6dc75f654e1798f5effb3bd7cd9747/docs)
- [Frozen candidate](https://github.com/thinkthoughts/rlt-rv/tree/b4dfb3561d4ae5ab66f179e08203d9acb059c73d/research/rlt-cpfs-001a)
- [Developer report](https://github.com/thinkthoughts/rlt-rv/blob/19a89e47bbcef9fa93d8950e4af1a0bb6c782af3/research/rlt-cpfs-001a/DEVELOPER-REPORT.md)
- [Independent instructions](https://github.com/thinkthoughts/rlt-rv/blob/19a89e47bbcef9fa93d8950e4af1a0bb6c782af3/research/rlt-cpfs-001a/INDEPENDENT-ACCEPTANCE.md)

001B is proposed, subject to Hovnan Alexanian's agreement, legitimate CPFS access and a new preregistration. No upstream contact, software release or main promotion is implied by 001A.
