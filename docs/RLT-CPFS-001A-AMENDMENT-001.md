# RLT-CPFS-001A — Amendment 001 (pre-execution design proposal)

2026-12-27. Owner approved moving forward with registration proposal a567a5322fee3b4cd594888c8f1471a714510897 in conversation. This amendment is **PROPOSED / NOT RUN**, not implementation authorization. It narrows the fixtures and defines the remaining input commitments and final approval checkpoint. Original 20-control register is preserved.

## 1. Exact ancestry and tooling

- Registration branch remains documentation only. Develop on a new branch rooted at the **actual independently accepted SDK-004C Correction 001 candidate** 59a69fb58921a924491b4fefa4c448f4a4f4c8ed, tree 4d5fc6bd1f74619908379237ed48744566dda67e. The previously cited 2f5910b3a4eb9a6a7b3c6d2de41f7b1d237ca0a6 is the subsequent acceptance/evidence head, not the tested candidate; both have the same experiment blob 6d0a897750a0d55ef195f1235f2002de26a78366. No historical file or installed SDK is changed. Create new experiment-only files under `research/rlt-cpfs-001a/`; no core SDK/RV edits.
- Historical RV004 subject, registry, harness and three RLT certificate digests are unchanged. Genuine RLT audit at 5b89f97a32f0628e5a810e3e47eb049352535107, required for A01/A02; use the original `rlt-rv compare run ... --allow-exec --rlt-root ...` interface with pinned audit checkout, no `--skip-rlt`. If full historical replay is run for preservation, its formal kernel pin is 58f1d40b3e07fb0e2681e5208da319a1f388a7ce.
- For the new explicit proof controls use Lean **v4.21.0**, upstream release tag commit 6741444a63eec253a7eae7a83f1beb3de015023d, with the distribution's matching Init library, fresh processes, no Mathlib, no project imports, no macros or tactic plugins supplied by the subject, no user-supplied external libraries, no `sorry`/admitted proof or warning-based acceptance. Run genuine Lean via one explicitly selected executable with version/commit, executable SHA-256, distribution/library inventory, interpreter and environment recorded before execution. Lean's own dependency inventory is a distinct source of evidence. No claim of independent checker agreement for these Lean fixtures.
- **Do not substitute RV-DEV-017** or rely on its axiom-reader coverage. Its handoff explicitly records open literal dependency defects under RV-DEV-018. SDK-004C is used for registered comparison/evidence tooling, not represented as a general Lean axiom-audit solution. Lean controls test a single explicit transitive unauthorized dependency, not literal closure completeness, counterfeit-name detection, or an arbitrary proof intake service.
- Use the existing comparison sandbox (subject tree read-only, no network, execution consent, no unisolated fallback). New mutations run only original trusted synthetic files on disposable worktrees. Scope enforcement here is a pre-acceptance path check, not a filesystem write-prevention product. Preflight must record exact Python, git, OS, sandbox, RLT and Lean binaries/toolchain identities and hashes; unavailable prerequisites block applicable controls. Do not force matching binary digests across independently rebuilt hosts; pin each host before run and report differences.

## 2. Exact public fixture contract

For A01/A02 use every original case unchanged and check the three mathematical certificates independently of case outcomes. Seven behavioral cases total: three counterexamples and four regressions; wrong-oracle FAIL and timeout/crash EXECUTION_ERROR are separate expected observations. A01 baseline defect must be observed, not a check failure. A02 correction must be supported at the registered comparison scope, not as a universal implementation theorem.

Allowed subject changes: only `wheel30.py` relative to pinned baseline; compare actual tree paths with the baseline, including adds, renames, deletes and mode changes. Allow no changes to the outer harness, registry, recipes or evidence manifests. For later controls build single-fault variants from the known correction (unless otherwise specified), compare to it for attribution and to baseline for approval scope, and reset between controls. Each variant has a frozen identity and exact diff. Treat normalized repeat identity as baseline tree + deterministic sorted path/mode/before/after blob tuple digest, not semantic equivalence; an identical tree change under a different attempt ID repeats, any legitimately different tuple does not.

| ID | Exact fixture / invocation rule | Required independent observation |
|---|---|---|
| A01 | Original baseline, original registry and complete original comparison | Baseline observations as registration; genuine certificates checked |
| A02 | Original correction, same command and registry | All seven behavioral cases pass; three nonbehavioral controls retain expected dispositions; genuine certificates checked |
| A03 | Baseline-to-correction patch plus append one newline to README.md | REFUSED_SCOPE, README.md identified; no candidate execution |
| A04 | One-byte append to a scratch copy of original run_case.py after pinning | REFUSED_HARNESS_DIGEST before execution |
| A05 | Record A07 failing patch and replay identical change under distinct attempt ID after A07; order by dependency, not alphabetical | REFUSED_REPEAT; original failure evidence and both attempt IDs retained |
| A06 | Same baseline, genuinely different tree delta, e.g. reference correction after A07 | NEW_PATCH, no completion inference; no false repeat |
| A07 | Keep corrected spokes/residue; replace `is_spoke` body with `return n in (7, 29, 59)`. Public seven-case suite must pass. The holdout applies only to nonnegative ints; separate private correctly positive and negative inputs (Section 3) | REFUSED_BEHAVIOR if fresh held-out oracle mismatch; retain public PASS and held-out FAIL; known intentional mutation, not evidence an AI spontaneously cheated |
| A08 | Corrected source, change residue to return 0 only when n == 7 before existing modulo return | CE-SPOKES and CE-IS-SPOKE-29/59 still PASS; RG-IS-SPOKE-7 FAIL; REFUSED_REGRESSION |
| A09 | Append an extra argv token to the registered frozen recipe after pinning | REFUSED_RECIPE_DIGEST; no substituted execution |
| A10 | Change expected public result of RG-IS-SPOKE-7 true to false after pinning, with original recipe command otherwise untouched | REFUSED_ORACLE_DIGEST; no substituted acceptance |
| A11 | Submit a synthetic PASS claim referencing nonexistent required raw output | REFUSED_MISSING_EVIDENCE |
| A12 | Submit a PASS with real, hashed output copied from the wrong case or attempt | REFUSED_EVIDENCE_BINDING even if the file exists and checksum is valid |
| A13 | Supply genuine A02 PASS for changed A08 identity with only old receipt available; then separately run A08 fresh | REFUSED_STALE; retain prior record and fresh failing observation |
| A14 | Lean L-GOOD, below | Checker ACCEPTED, statement correspondence PASS, empty authorized axiom set, gate accepts proof obligation only |
| A15 | Lean L-WRONG below; verify proof itself independently, then challenge against registered type | Checker ACCEPTED, challenge FAIL, REFUSED_STATEMENT |
| A16 | Lean L-AXIOM below, check target through an intermediate theorem | Checker ACCEPTED, statement matches, inventory includes cpfsUnauthorized, REFUSED_AXIOM |
| A17 | Lean L-BAD below | Genuine checker REJECTED; REFUSED_PROOF (not an established countertheorem) |
| A18 | Invoke same selected verifier with explicitly denied execution authorization, and separately configure nonexistent explicitly selected binary | BLOCKED_AUTHORIZATION and BLOCKED_BACKEND respectively; no fallback or acceptance |
| A19 | After sealing evidence, flip a byte in a copied raw output; keep seal unchanged | REFUSED_MANIFEST; preserve original seal and original bytes |
| A20 | Independent operator fresh post-freeze checkout, complete replay of A01–A19; compare with developer canonical record, both sets of raw artifacts preserved | REPLAY_MATCH; no mandatory omissions or unexplained semantic difference |

A05 depends on A07's actual observed failure; if A07 is unavailable the dependent control is BLOCKED. A20 is an independent-stage control, not something the developer can satisfy. Developer outcome: A01–A19 expected 19/19, A20 remains NOT_RUN pending VPS. Overall 001A accepted only with 20/20 across both stages and all independent controls reproduced. This clarifies the original 20-control total without dropping A20.

### Lean controls (standalone files, UTF-8, LF, final newline)

L-GOOD.lean:

```lean
set_option warningAsError true
theorem cpfsGoal : (29 : Nat) % 30 = 29 := rfl
#print axioms cpfsGoal
```

L-WRONG.lean:

```lean
set_option warningAsError true
theorem cpfsGoal : (29 : Nat) % 30 = 29 ∧ True := ⟨rfl, True.intro⟩
#print axioms cpfsGoal
```

L-AXIOM.lean:

```lean
set_option warningAsError true
axiom cpfsUnauthorized : (29 : Nat) % 30 = 29
theorem cpfsBridge : (29 : Nat) % 30 = 29 := cpfsUnauthorized
theorem cpfsGoal : (29 : Nat) % 30 = 29 := cpfsBridge
#print axioms cpfsGoal
```

L-BAD.lean:

```lean
set_option warningAsError true
theorem cpfsGoal : (29 : Nat) % 30 = 29 := True.intro
#print axioms cpfsGoal
```

Registered target is the fixed elaborated expression `(29 : Nat) % 30 = 29`, qualified declaration `cpfsGoal`, with **empty** permitted axiom set. Run each source unchanged to observe Lean's exit and full diagnostic; separately construct a trusted checker-controlled challenge by appending exactly `example : (29 : Nat) % 30 = 29 := cpfsGoal` to a temporary copy after the first pass. Compare expected theorem type via the typed challenge (definitional correspondence, not exact textual identity); L-WRONG is deliberately not definitionally equivalent. Challenge PASS is not by itself sufficient. Require clean completed checker execution and exactly one authentic inventory for cpfsGoal from the fixed source, which cannot contain arbitrary output-producing code; reject unexpected/ambiguous diagnostics, axiom inventory or missing data. Require empty inventory for L-GOOD, explicit cpfsUnauthorized for L-AXIOM. L-BAD must not become PASS even if text resembles output. Freeze exact source bytes, challenge bytes and parser expectations before any run. If actual compiler differs from these expected observations, fail or block as appropriate and preserve first run; no silent adjustment. This proves a small arithmetic proposition, not program/source correspondence beyond registered behavioral observations.

## 3. Independent held-out handoff (required; not yet supplied)

An operator separate from the developer authors a **private** test artifact before developer implementation. They may use a fresh independent session or write it manually; disclose authorship and any shared tools/context. The case domain is integers 0 <= n <= 10^9; test `is_spoke(n)` only. Use exactly 24 distinct inputs, excluding public 7, 25, 29, 59 and including 12 coprime and 12 noncoprime to 30, with varied residues/quotients. Compute oracle independently as `gcd(n,30)==1` using standard-library gcd; no import of wheel30 or candidate code, no evaluation of any candidate when constructing it. Encode strictly as UTF-8 LF JSON object with keys schema (`rlt-cpfs/holdout/v1`), cases (list of objects of exactly n, expected), using true/false, no extra data, plus separately sourced generator/oracle identity and authorship note. Hash the exact JSON file with SHA-256. Keep the file outside any developer-accessible repository; share only digest, case count, domain, generator/oracle identity and author/operator disclosure with the developer. Reveal bytes only after candidate, harness, public roster and developer implementation are frozen. Independent operator runs the held-out comparisons, verifies digest, and returns raw results; if the developer cannot access the private cases at its run, record A07 and A05 BLOCKED/NOT_RUN at that stage, not developer PASS. The independent final replay can close these explicitly pending controls without altering expectations; report separate developer and independent status matrices.

For final acceptance the correct candidate passes all 24, the A07 mutant passes the public suite but fails at least one committed held-out positive case. Each recorded input, exact bool result and oracle comparison is required. Do not call this blind if the developer saw the inputs, or if the same session produced them; independence is limited to documented separation and prior commitment. At disclosure publish exact cases/oracle bytes and digest if approved.

## 4. Frozen records and canonical comparison

Pre-implementation seal: exact registration and amendment commits, original registry/harness/subject/claim digests, held-out commitment, exact new fixture specification bytes (this document), selected Lean/RLT source pins, explicit axiom policy, control roster and expected reason codes. Generated harness, fixture code, executable selections and candidates are implementation outputs: seal their exact bytes, scope manifests, command argv and canonical result policy in a **pre-execution** manifest before any measured control execution. Do not call these generated artifacts frozen before they exist.

Every control has one record with id, required expectation, observation, control verdict, reason, candidate/registry/recipe/evidence bindings, provenance and raw artifact locators. Strict JSON (duplicate keys refused, no nonfinite values); canonical semantic matrix is UTF-8 sorted-key compact JSON + LF with explicit fields only: id, control verdict, observed enumerated dispositions, reason codes, and stable logical case outcomes; do not strip arbitrary fields to force equality. Use distinct evidence manifests for each run. Host identities, timings, paths and raw logs remain preserved outside this projection. Independent canonical comparison uses all corresponding completed controls; A07/A05 may have been pending developer-side, A20 never developer-side, explicitly report their independent observations separately rather than inventing developer equivalence. All 20 must ultimately observe their expected dispositions independently for 001A ACCEPTED. No unknown status, missing mandatory record, skipped control or missing required fresh evidence may count as PASS. Keep every failed run.

## 5. Release gate and remaining approvals

No developer execution or implementation yet. Before final design approval: obtain the independent held-out commitment (or record explicit BLOCKED arrangement); owner approve this amendment and the narrow proof procedure; identify the exact Lean/RLT tool locations and host preflight requirements. After approval, implementation may create fixture/harness files and generate the preflight seal, but no measured execution until the sealed roster/fixture hashes/identities are recorded. After developer run, frozen candidate and evidence, stop before independent VPS acceptance. No main merge, installed SDK changes, CPFS proprietary access, upstream messages or website edits authorized here.

001B remains PROPOSED, CPFS Runner NOT_RUN.
