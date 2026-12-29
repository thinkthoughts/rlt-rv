# RLT-RV — Reciprocal Verification

**AI-independent verification infrastructure for mathematics, software and reproducible research.**

A model can generate a proof, write a test or describe a successful experiment. None of those outputs, on its own, establishes that the claim is true. RLT-RV is an independent engineering project within Reading Level Test (RLT) that aims to make the distinction between a claim and its verification explicit, machine-readable and reproducible.

The central principle: **a reviewer's PASS is a claim, not a verification result.** Verification requires an appropriate check of the exact registered requirement, with evidence and limitations carried forward into the result.

[Explore the implementation](https://github.com/thinkthoughts/rlt-rv/tree/5b8a95e3541be478cee18e3a52305681daa41641) · [Independent replay instructions](https://github.com/thinkthoughts/rlt-rv/blob/5b8a95e3541be478cee18e3a52305681daa41641/README.md#independent-replay) · [Development backlog](BACKLOG.md) · [Roadmap](ROADMAP.md)

## What RLT-RV does

| Capability | Purpose |
| --- | --- |
| Reciprocal verification | Register requirements, ingest reviewer submissions, reconcile agreement and disagreement, and distinguish claimed from independently checked results. |
| Evidence integrity | Resolve evidence references, check SHA-256 manifests and record the provenance of artifacts and checks. |
| Comparative software verification | Run registered counterexamples, regression cases and negative controls against pinned baseline and candidate versions. |
| Formal verification | Connect to the RLT proof checker and Lean ecosystem; distinguish statement identity, structural correspondence and kernel acceptance. |
| Research workspaces | Record expectations before execution, bind artifacts to digests, reconcile outcomes, freeze evidence and package it for independent replay. |

The software is domain-neutral. It is designed for researchers, formal-methods engineers, independent reviewers and developers working with AI-generated artifacts, without depending on an AI model to produce verification verdicts.

## How it works

```mermaid
flowchart TD
    A[Register claims and acceptance criteria] --> B[Pin source, inputs and evidence]
    B --> C[Run appropriate independent checks]
    C --> D[Reconcile claims and check results]
    D --> E[Record scoped verdicts and unresolved items]
    E --> F[Freeze evidence for independent replay]
```

Agreement between reviewers does not substitute for a check. A hash match establishes artifact identity, not mathematical truth. A proof establishes a relationship under its stated axioms and assumptions, not automatically the correctness of compiled software or a physical observation.

A timeout, unsupported check, contradiction or missing artifact must remain visible rather than being promoted to a successful verification.

## Explore the software

The repository's `main` branch is the public overview and planning entry point. Implementation and acceptance records are maintained at explicit branch and commit references; start with a pinned checkout rather than assuming that the default branch is an installable release.

| Component | Where to start |
| --- | --- |
| RLT-RV Python CLI and examples | [Technical README](https://github.com/thinkthoughts/rlt-rv/blob/5b8a95e3541be478cee18e3a52305681daa41641/README.md) · [Synthetic comparative experiment](https://github.com/thinkthoughts/rlt-rv/tree/5b8a95e3541be478cee18e3a52305681daa41641/examples/rv004-synthetic) |
| RLT SDK | [SDK documentation](https://github.com/thinkthoughts/rlt-rv/blob/5b8a95e3541be478cee18e3a52305681daa41641/sdk/README.md) · [Research workspace workflow](https://github.com/thinkthoughts/rlt-rv/blob/5b8a95e3541be478cee18e3a52305681daa41641/docs/RLT-SDK-002.md) |
| RLT proof kernel | [thinkthoughts/rlt](https://github.com/thinkthoughts/rlt) — a separate, small Rust proof checker |
| Reconciliation semantics | [Kernel-checked properties and implementation correspondence](https://github.com/thinkthoughts/rlt-rv/blob/5b8a95e3541be478cee18e3a52305681daa41641/formal/README.md) |
| Lean ecosystem backends | [Cross-kernel verification report](https://github.com/thinkthoughts/rlt-rv/blob/3f72ba2dd4d69b3654b0c31f802e10d58ff7e8a8/docs/RLT-OXI-003-REPORT.md) — native Lean, OxiLean and Nanoda have distinct roles and coverage |

### Try a pinned checkout

The RLT-RV package uses Python 3.10+ and has no runtime Python dependencies. The full replay also requires Git, Rust/Cargo, network access for dependency builds and Linux user namespaces for the comparative fixture.

```sh
git clone https://github.com/thinkthoughts/rlt-rv.git
cd rlt-rv
git checkout --detach 5b8a95e3541be478cee18e3a52305681daa41641
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
rlt-rv --version
```

See the [technical README](https://github.com/thinkthoughts/rlt-rv/blob/5b8a95e3541be478cee18e3a52305681daa41641/README.md) for a self-contained two-reviewer example and the [replay script](https://github.com/thinkthoughts/rlt-rv/blob/5b8a95e3541be478cee18e3a52305681daa41641/scripts/replay.sh) for the registered regression demonstrations. Execute only trusted fixtures; the comparative sandbox is **not** a hardened boundary for arbitrary hostile code. The SDK installer is documented separately.

## Evidence and current development status

*Snapshot: December 28, 2026. The backlog is the canonical source for ongoing engineering state.*

| Workstream | Recorded evidence and status |
| --- | --- |
| Comparative verification and sandbox correction (RV-005) | [Independent VPS acceptance summary](https://github.com/thinkthoughts/rlt-rv/blob/5b8a95e3541be478cee18e3a52305681daa41641/docs/RLT-RV-005-INDEPENDENT-ACCEPTANCE.md): replay PASS; 188 tests passed, 7 skipped. |
| SDK-003 | [Independent VPS acceptance summary](https://github.com/thinkthoughts/rlt-rv/blob/5b8a95e3541be478cee18e3a52305681daa41641/docs/RLT-SDK-003-INDEPENDENT-ACCEPTANCE.md): 7/7 gates and 26/26 stages passed; test skips and backend limitations documented. |
| Cross-kernel verification (OXI-003) | [Developer report](https://github.com/thinkthoughts/rlt-rv/blob/3f72ba2dd4d69b3654b0c31f802e10d58ff7e8a8/docs/RLT-OXI-003-REPORT.md): 789/789 corpus outcome cells reproduced; 9/10 live targets matched registered expectations. Frozen candidates awaiting independent acceptance. |
| Axiom identity (RV-DEV-017) | [Independent acceptance handoff](https://github.com/thinkthoughts/rlt-rv/blob/0a175bffe38d54a5dec6198c699b62ff72d259fe/docs/RV-DEV-017-HANDOFF.md): frozen developer candidate; independent acceptance pending, with three OxiLean deviations requiring adjudication. |
| Complete dependency closure (RV-DEV-018) | [Registration](https://github.com/thinkthoughts/rlt-rv/blob/6e07ebea516165b0c1a298c616eb5fc35df7f40f/docs/RV-DEV-018-REGISTRATION.md): approved requirement, unimplemented and blocked pending scope-qualified acceptance of RV-DEV-017. |

The VPS summaries are published records of operator-provided evidence, not independently authenticated logs. Developer reproduction is not independent acceptance. These results refer only to their registered suites and pinned versions, not to unrestricted correctness or a production-ready release.

**Open assurance gaps:** dependency discovery through literals, axiom identity, executable identity and report-to-request correspondence remain active work. The [SDK-002 retrospective assessment](https://github.com/thinkthoughts/rlt-rv/blob/29e5076904db80d4b2d58557d8533f8b34b17fde/docs/RLT-OXI-003-IMPACT-SDK-002.md), awaiting review, identifies 20 historical verification obligations affected by missing stored requests; it reports no evidence of a wrong mathematical result. No unqualified full verification is claimed while these gaps remain.

## Research origins and independent implementations

The December 2026 Euler 1747 reciprocal-verification pilot and Schubert-geometry exchange between Dan Hawkley (RLT-FRO) and Pablo Nogueira Grossi (dm3-lab / G6) were a shared starting point for this collaboration and helped motivate RLT-RV's evidence and reconciliation workflow. Pablo designed the frozen Euler reviewer package and contributed a parser correction and four regression cases to Dan's [upstream PR #42](https://github.com/TOTOGT/DM3-lab/pull/42), later merged on December 21, 2026. The resulting 21/21 tests concern parser behavior; they are separate from mathematical certification.

RLT-RV, RLT-SDK and the RLT kernel remain independently developed RLT software. dm3-lab develops its own research and verification infrastructure. Neither system needs the other to generate a verdict; exchanging evidence is an optional interoperability boundary. The proposed exchange does not transfer ownership, imply joint authorship of unrelated work, or change either project's engineering priorities.

[Reciprocal research page](https://rlt-fro.now/RV/) · [G6 Euler research](https://g6llc.github.io/euler-1747.html) · [DM3 verification register](https://totogt.github.io/geometry/book7/verify/euler.html) · [Proposed evidence-exchange and Euler reconciliation plan](DM3-INTEROPERABILITY.md)

## Collaborate

RLT-RV welcomes independent scrutiny, particularly:

- Reproduction of a registered result on another machine or with independently built checkers.
- Counterexamples and adversarial fixtures that expose false acceptance, incomplete coverage or misleading failure semantics.
- Backend interoperability, evidence formats and source-to-formal-statement correspondence.
- Feedback from researchers who need auditable verification of mathematical claims or software behavior.

[Open an issue](https://github.com/thinkthoughts/rlt-rv/issues) with the relevant commit, registered claim, expected and observed result, and reproducible evidence where possible. Please do not post confidential research material or credentials.

Related project: [RLT — Reading Level Test proof checker](https://github.com/thinkthoughts/rlt).

License: [Apache-2.0](LICENSE).
