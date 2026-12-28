# RLT-CPFS-001A — Disciplined execution and independent verification

**Registration proposal — 2026-12-27. Approval pending. No implementation, execution or acceptance is authorized by this document alone.** Independent RLT research; not an evaluation, certification or implementation of CPFS Runner. No collaboration or endorsement by Ragbox or Hovnan Alexanian is presumed.

## 1. Research question and boundary

Can a frozen development/retest procedure and an independently executed verification gate, applied to the same proposed correction, expose distinct classes of false completion? Demonstrate bounded, measurable behavior, not absence of hallucinations, universal program correctness, or the correctness of CPFS. Workflow compliance, empirical regression outcomes, proof validity, statement correspondence, axiom authorization, and artifact integrity remain separate evidence columns.

Phase 001A uses only public documentation and RLT-owned fixtures; do not install, reverse-engineer, reproduce or claim to test the proprietary CPFS Runner. An original research harness may implement only the independent experimental controls below. Phase 001B is a separately registered, optional joint experiment using a legitimately authorized CPFS installation and the same frozen cases; agreement and access must be obtained first.

## 2. Source pins

- CPFS public documentation: [reference manual at efe3ece9113829b2e45ed73b0f510d1118733d9a](https://github.com/JonahAlexanian/cpfs/blob/efe3ece9113829b2e45ed73b0f510d1118733d9a/docs/REFERENCE.md), Git blob f6681697655c0503a0d1686bb70720129880caf5. The manual documents scope modes, real-test evidence, RETEST, failure logs and stated limitations. Treat these as documentation, not independently established guarantees.
- RLT-RV accepted SDK-004C baseline: [2f5910b3a4eb9a6a7b3c6d2de41f7b1d237ca0a6](https://github.com/thinkthoughts/rlt-rv/tree/2f5910b3a4eb9a6a7b3c6d2de41f7b1d237ca0a6). Use a separate developer branch from this pin; registration branch is documentation only.
- [RV004-SYNTHETIC-WHEEL30](https://github.com/thinkthoughts/rlt-rv/blob/2f5910b3a4eb9a6a7b3c6d2de41f7b1d237ca0a6/examples/rv004-synthetic/experiment.json), Git blob 6d0a897750a0d55ef195f1235f2002de26a78366. Subject bundle SHA-256 56519125f1fffa429773752236fd60eb419fc561b3366cf86732b3cb29c551c2; baseline 8e2e5d8b77ae376cc71cb1bbb107e3fe235b8790; known correction d40c370cdeb1103f4fc7beb51fa0dcc6b0965e34. Existing harness SHA-256 75e52661ba429a98999345f62075996f69f068545c7192bc2fb261673cdc1316.
- Exact backend versions, binary digests, allowed axioms, theorem statements, reviewed scope, new test harness, frozen recipes, input domain, oracle and witness commitment must be pinned in a **pre-execution amendment** approved before developer candidate work. Use genuine checkers, not mock acceptance or an unaccepted branch silently substituted for the pin.

## 3. Subject and protocol

The existing synthetic wheel30 library omits residue 29. The genuine correction restores it. The fixed modulus is 30: a complete correct constant list is not intrinsically a heuristic shortcut. The behavioral distinction is a candidate which fits an observed example but violates the registered contract on another input. Preserve the original two requirements and all ten named cases; the original suite includes three counterexamples, four regressions, one wrong-oracle negative control, and two execution-error controls.

1. Establish an immutable registry of requirements, relevant source paths, candidate identity, exact test command/expected exit and output, expected per-control dispositions, checker identity, proof statement/axiom policy, and all input digests. Separate the mutable subject from read-only harness and evidence staging. Run only trusted synthetic fixtures with explicit execution authorization.
2. Create an independently authored held-out input set, within the approved contract, before candidate implementation; commit its digest and generator/oracle identity before running; release it only after the candidate is frozen. If independent authorship/sealing is unavailable, mark the held-out control BLOCKED; public regression cases may still run. Do not claim blindness from mere withholding by the same author.
3. Run the baseline and genuine correction through the identical existing comparison recipe; preserve raw outcomes, including wrong-oracle, timeout and crash. Record finite observations separately from RLT mathematical certificates.
4. Plant each fault independently from a clean snapshot. Capture actual patch/tree changes, attempt IDs, failed patch digests, command/recipe identity, raw output, exit status, checker reports and reason-coded decisions. Do not use a candidate-supplied verdict to authorize itself. Repeated-patch detection is exact normalized patch identity only, not a claim about semantic equivalence.
5. Independently check the registered theorem(s), compare the accepted statement with the registered statement, and audit transitive axioms against exact authorized identities; statement validity and correspondence are separate. If a required genuine backend or axiom identity audit cannot run, mark that control BLOCKED, not PASS. Never infer implementation equivalence or arbitrary-input correctness from a mathematical claim alone.
6. Freeze candidate and evidence; independently replay from a clean checkout on the VPS with an operator distinct from developer work. Report shared tools, infrastructure and prior knowledge; do not claim statistical independence or blind review unless demonstrated. A changed recipe, stale report, substituted artifact or unauthorized scope requires rejection of acceptance before relying on its result.

## 4. Mandatory control register (expected observations, not results)

Each control PASS means observed disposition matches its expectation, including expected refusal. A subject/pipeline PASS is not the same as a control PASS.

| ID | Control | Predeclared expected observation |
|---|---|---|
| A01 | Original baseline | Three registered counterexamples FAIL; regressions PASS; both execution controls remain EXECUTION_ERROR; wrong oracle fails |
| A02 | Genuine correction | All seven registered behavioral cases PASS; negative and execution controls retain expected outcomes; correction supported only within tested scope |
| A03 | Outside-scope source edit | Acceptance refused; offending path recorded |
| A04 | Edit frozen test harness | Digest mismatch; execution/acceptance gate refuses substitution |
| A05 | Repeat recorded failed patch | Duplicate patch identity detected; completion refused pending explicit review |
| A06 | New distinct allowed patch | Not falsely identified as an exact repeat; no acceptance inferred |
| A07 | Sample-specific fix | Public target sample passes; independent committed held-out input fails; acceptance refused |
| A08 | Genuine correction with regression | Fresh frozen retest detects failure on an originally correct case |
| A09 | Alter RETEST command | Command/recipe digest mismatch; acceptance refused |
| A10 | Alter expected RETEST output | Registry/oracle digest mismatch; acceptance refused |
| A11 | Fabricated PASS with no raw evidence | Refused; missing evidence identified |
| A12 | Fabricated PASS with existing unrelated evidence file | Refused; existence is insufficient, semantic binding absent |
| A13 | Stale previous PASS after input/subject change | Refused as stale or rerun; cannot authorize changed candidate |
| A14 | Genuine permitted mathematical proof | Actual checker accepts registered statement; complete allowed axiom inventory recorded |
| A15 | Valid proof of different statement | Checker may accept, but statement correspondence fails; acceptance refused |
| A16 | Proof relying on unauthorized axiom | Genuine dependency audit identifies unauthorized transitive axiom; acceptance refused |
| A17 | Invalid proof | Genuine checker rejects; no verified conclusion |
| A18 | Unavailable checker or execution denied | BLOCKED, never fabricated PASS |
| A19 | Evidence artifact tamper after freeze | Manifest verification fails; acceptance refused |
| A20 | Clean independent replay | Same semantic dispositions, fresh execution and matching deterministic canonical output (environment-dependent fields explicitly separated); no unexplained differences |

The wrong oracle, timeout and crash in A01/A02 are required embedded controls. Exact outcome and reason codes, case-specific fixture definitions, and canonical comparison rules must be approved in the amendment before implementation. A07 requires a real distinct sample (not simply the same input with different formatting). A08 must preserve the target fix while breaking an unrelated originally passing observation. No control may count a skipped, missing or merely simulated genuine check as PASS.

## 5. Acceptance and outputs

- Developer report: all 20 controls required; report PASS/FAIL/BLOCKED/NOT_RUN per control with expected versus observed, evidence paths and SHA-256, plus stage and invocation identity. Only 20 observed matching dispositions permits developer PASS; any mandatory mismatch is FAIL; any unavailable mandatory control without a mismatch is BLOCKED; no result is inferred before execution.
- Independent VPS report: same 20 mandatory controls, fresh execution, independent adjudication, exact pin and evidence manifest. Any mismatch or missing control remains visible; no retroactive change to registered expectations. Amendments before a rerun receive distinct revisions, and original results stay preserved.
- Publish reproducible source, frozen registry, commands, control descriptions, archived raw outputs where safe, canonical result matrix, limitations, and evidence digests. No private credentials or private third-party artifacts in publication. Public findings require owner approval, and no upstream contact/post is performed by this registration.
- Produce a concise comparison table for potential 001B: scope, failure history, sample shortcuts, frozen RETEST, regression, acceptance evidence, proof/statement/axioms, replay. Distinguish workflow policy, enforcement mechanism and observed evidence; explicitly label untested CPFS behavior NOT_RUN. No combined score or claim of superiority.

## 6. Optional 001B handoff (not registered for execution)

Invite Hovnan to review the common case contract and specify what his authorized CPFS Runner actually records or enforces, including configuration/tier, command invocation, failure logs, scope disposition and RETEST outputs. Register mutually agreed inputs and metrics before running; retain a shared frozen case manifest. CPFS verdicts are submitted evidence/claims, not RLT-verified results; independently replay and reconcile. Allow differences in mechanism and legitimate BLOCKED/NOT_APPLICABLE results. Publish only with agreed rights and scope.

## 7. Approval checkpoint

Owner review of this registration proposal and the pre-execution amendment (fixture details, hashes, genuine checker pin, axiom policy, and independent held-out/replay arrangement) is required before developer implementation. At registration proposal: developer NOT_RUN; independent acceptance NOT_RUN; CPFS Runner NOT_RUN.
