# RLT-PRUFOLD-001A — Public-source dossier and candidate contribution

2026-12-30. Independent preliminary study for the 2027-01-04 conversation. Registration commit b63283ea28b007607ad439471a9d0f404156bc9b. No Prufold implementation audited; no collaboration presumed.

## A01 — Source inventory

Accessed 2026-12-30 via web retrieval. Public pages do not expose immutable revisions here; content digests and exact archival snapshots are unavailable. Dates are publishers' displayed dates, not independent provenance authentication. Locators below use page section headings.

| ID | Source | Reading |
|---|---|---|
| P01 | [Homepage](https://www.prufoldlabs.ai/) | Architecture overview, execution-to-proof pipeline, audience-specific claims; footer labels page a prototype. |
| P02 | [Trust layer](https://www.prufoldlabs.ai/writing/the-trust-layer-autonomous-agents-need), Feb 10 | ClawCheck architecture, named theorem classes, six guarantees and roadmap. |
| P03 | [Security gaps](https://www.prufoldlabs.ai/writing/security-gaps-in-agent-ecosystems), Feb 19 | Gateway architecture, another six-property classification, stronger stated SP1 and audit claims. |
| P04 | [Writing index](https://www.prufoldlabs.ai/writing) | Three listed public articles. |
| P05 | [Inference pivot](https://www.prufoldlabs.ai/writing/the-inference-pivot), Jan 13 | Motivating thesis of attributable inference and hybrid TEE/zkML architecture, not an executable specification or verified economic forecast. |

Earlier exploratory GitHub search located [claudeterminal/prufoldlabs](https://github.com/claudeterminal/prufoldlabs/blob/db49ec30a0dc69caec69e38d0d6354888aa49f2f/index.html), apparently website materials rather than a verified official proof repository. The author/official affiliation is not established; do not fork as an authoritative implementation. No authoritative public ClawCheck Lean source, theorem inventory, native replay instructions, proof/verifier package or threat-model file was located in those searches. Publication plans appear in P02; present availability is not established. [App login](https://app.prufoldlabs.ai/login) was found in exploratory public search; no account access or live testing attempted.

Historical technical context: [Panther core](https://github.com/pantherfoundation/panther-core/tree/0b078c8398de69a21b77e24405d86bdf3401fc82) and [audit repository](https://github.com/pantherfoundation/audits/tree/e0356d0935b142e8cd58f7a1760fbe2b86d27bef), not evidence of Prufold implementation. [SP1](https://github.com/succinctlabs/sp1) is publicly named by Prufold; the exact dependency pin and deployed configuration are unknown.

## A02/A03 — Leading specifications and evidence status

Paraphrased claim extraction, not quotations or independently established guarantees. The final column is our proposed claim boundary/question, not an attributed limitation or defect. All independent Prufold checks BLOCKED (exact artifacts not located); all enforcement/proof statuses are publisher statements.

| ID | Source/section | Leading relationship in candidate notation | Reported status | Scope question (investigator) |
|---|---|---|---|---|
| P-MODEL | P02 six guarantees #1 | Accepted attestation binds the executed model to its expected identity. | TEE; ZK extension in development at article date | What exact code/weights/config/request/output and reference authority are bound? |
| P-INPUT | P02 #2 | Admitted inputs satisfy source authorization and freshness checks. | Enforcement and trait specification | Which input fields, origins and replay domains are in scope? |
| P-OUTPUT | P02 #3 | Accepted output is authentic for the enclave execution. | Hardware signing | Is the signature bound to the exact request and model? No claim of semantic answer truth. |
| P-POLICY | P02 #4; access control and information-flow sections | Permitted transitions respect specified policy; capabilities remain confined. | Enforcement; cited Lean invariant classes; ZK extension in development at date | Define event/transition universe, policy versions, relevant external paths, labels, and documented exceptions. |
| P-DIARY | P02 #5 | Audit commitments bind the logged record; diary integrity. | Enforcement and reported Lean theorem | Which events constitute a complete trace, and what attests capture completeness? |
| P-ENCLAVE | P02 #6 | Enclave state satisfies specified lifecycle and isolation obligations. | Enforcement and lifecycle specification | Which hardware, software, attestation root, threat model and boundary assumptions apply? |
| P-ZK | P03 Tamper Resistance; pipeline | Accepted proof corresponds to specified computation/inputs and outputs. | SP1 described in present tense in P03 | Which version, program identifier, verification key, public input statement and privacy properties? |
| P-ATTRIB | P03 Non-Repudiation | Signed actions can be attributed within an identity/key regime. | Claimed cryptographic guarantee | Distinguish key attribution from human authorization, consent or intent. |
| P-PUBLIC | P03 Transparency | Verifiers can audit evidence through a transparency mechanism. | Claimed public auditability | Are verifier and public inputs independently available? Which records are private/redacted? |
| P-PIPE | P01 trust pipeline | An execution is represented as a trace, compressed, proved and independently verified. | Illustrated pipeline, not measured experiment | Binding from complete intended execution to trace and from trace to proof statement; latency/size require a defined benchmark. |
| P-SCIENCE | P01 Reproducible Science, researcher audience; P05 | Computational results carry attributable, portable evidence. | Stated design goal | Evidence of a run is distinct from mathematical/scientific validity and repeatability. |

P02 also reports three formal invariant classes and a total of 25 Lean theorems; no theorem names or axiom inventories were located. Do not interpret absence of unfinished proofs as absence of all foundational assumptions. No explicit exception mechanism (such as declassification) was established from these articles.

### Concrete finding 1: reconcile the two six-guarantee sets

P02 and P03 are two separately dated, first-party classifications, not necessarily conflicting specifications. Their labels map as follows:

| Feb 10 | Feb 19 | Provisional relation |
|---|---|---|
| Model identity | Model identity | Shared label |
| Input integrity | Tamper resistance / policy | Possible overlap, not equivalence |
| Output authenticity | Tamper resistance / non-repudiation | Possible overlap, not equivalence |
| Policy enforcement | Policy enforcement | Shared label |
| Audit integrity | Audit integrity / transparency | Related, completeness scope unresolved |
| Enclave tamper resistance | Tamper resistance | Different apparent subject (enclave versus computation) |
| Not separately enumerated | Non-repudiation; transparency | May be cross-cutting/derived; ask authors |

P02 describes SP1 for all six as unfinished; P03 describes operational SP1 proof generation. These could reflect changed release state, narrower deployment, or descriptions at different abstraction levels. No choice is warranted from public text alone. Obtain versioned guarantee identifiers and a correspondence table; retain both dates and request the current mapping.

### Concrete finding 2: audit-record integrity versus capture completeness

P02's audit guarantee concerns tamper-evident logging and its reported diary theorem. P03's audit section additionally characterizes the trail as complete. A commitment to a represented record is not by itself evidence that the recorded event set equals the execution event set. This is a logical scope distinction, not a finding of a vulnerability or a claim about their actual implementation. A capture-completeness theorem or independently attested boundary could close it.

## A04 — SG specimen, preliminary

- SG-1: roles are distributed across product overview, historical articles, architecture descriptions, and (if supplied) proofs and evidence. Public text yields identity, state, provenance, candidate specification, reported verification; an actual independent result is missing rather than failed.
- SG-2: enforcement, formal statement, theorem acceptance, cryptographic proof coverage, runtime correspondence, and public replay availability appear independently gradable. Date/version is orthogonal to status. The two taxonomies make a flat verified flag inadequate.
- SG-3: domain constraints (gateway event universe/enclave boundary and channel labels), epistemic scope (property of a recorded trace vs completeness of actual execution), and potential exceptions (authorized information release or explicitly excluded events) should be separate. The first two are observable roles; third is a question, not an observed exception. Cycle 3 criterion is not fully satisfied yet: no independently identified actual third mechanism; do not promote this to a completed SG specimen.
- SG-5: exact revisions, proof versions and raw evidence currently unavailable; retain unknown explicitly.
- SG-6: separate source claim, mathematical justification, proof checker, cryptographic verifier, execution correspondence and scientific claim content. An accepted proof for one trace does not certify an unrepresented relationship.
- SG-7: privacy, attestation trust roots and selected proof system are domain-specific; do not replace the project's vocabulary with a uniform schema. SG is a lens, not a proposed Prufold requirement.

## A05 — Candidate contract (design only, NOT_RUN)

A minimal synthetic example motivates the completeness obligation without implementing or claiming to reproduce Prufold. Let E be the intended finite execution event sequence, R the captured sequence, C a deterministic commitment to the canonical encoding of R bound to a context identifier q. The verifier compares the candidate record to an authentic registered (q, length, C) and checks identity of the record. Use an abstract canonical equality commitment for the logic; a SHA-256 implementation would additionally depend on encoding and collision resistance and authenticated context. No live-service testing.

Two different executions can produce identical observed records when capture is an incomplete projection: E1=[a,c], E2=[a,b,c] and R=[a,c]. The verifier's input is identical in both worlds and therefore its decision cannot separate them. This counterexample to an implication is independent of the cryptographic scheme; it does not challenge binding or soundness of a verifier for its own statement. To establish completeness, require an independent event-boundary observation or proof that capture preserves all events in the registered domain.

Proposed controls (not executed):

| Control | Expected record check | Completeness check if independently observed E supplied |
|---|---|---|
| Honest q, R=[a,b,c] and matching authentic commitment | accept | accept |
| Altered event versus same registered commitment | reject (under binding) | reject |
| Omitted event versus same full committed record | reject (length/binding) | reject |
| Omission before commitment: R=[a,c], valid commitment to R | accept in record-only contract | reject if E=[a,b,c] |
| Reordered distinct events versus same registered commitment | reject (canonical ordered encoding/binding) | reject |
| Wrong context versus authenticated registered q | reject (context mismatch) | not applicable |

For later execution seal concrete input encodings, commitment, trust anchor and exact cases first. Model this as an independent synthetic demonstration, not a reverse-engineered protocol. Ask Prufold whether its diary theorem or capture mechanism already establishes the additional relationship.

## A06 — January 4 meeting handoff

Opening: We read the three public technical perspectives and mapped the guarantee families with explicit evidence and scope distinctions. We would like to contribute independently reproducible checking, not duplicate the product.

Bring two specific observations:
1. The two dated six-property lists suggest a useful versioned guarantee crosswalk; invite correction.
2. The logical distinction between integrity of evidence and completeness of the recorded execution is a minimal shared verification question. Ask whether existing diary/capture specifications already resolve it.

Request only one small public or shareable fixture to start:
- Exact Lean statement, source commit, toolchain, dependencies and theorem/axiom inventory;
- Threat model and relation to implementation;
- One representative execution evidence package with public statement, context, verifier/version and documented assumptions;
- The current guarantee inventory mapping the two articles.

A07 — Reciprocal proposal: RLT-RV records and independently rechecks the supplied artifact with explicitly scoped verdicts; Prufold optionally attests one RLT-RV synthetic experiment execution. Exchange only public-safe digests and artifacts the parties authorize, keep private inputs private, and preserve each implementation's ability to run alone. No partnership, access or acceptance assumed. No performance or superiority claim.

## Status ledger

| Obligation | Status |
|---|---|
| A01 | PARTIAL inventory: public URLs and dates, no immutable page digests or authoritative source lock |
| A02 | Candidate extraction complete for listed first-party claims; author clarification pending |
| A03 | Reported assurance layers separated; independent evidence checks BLOCKED |
| A04 | Preliminary specimen; SG Cycle 3 extension unresolved |
| A05 | Design and elementary observation only; executable control run NOT_RUN |
| A06 | Meeting handoff prepared |
| A07 | Proposed; not agreed or carried out |

These are analyst-recorded work states, not independently accepted PASS verdicts. Source-specific proof verification and runtime testing remain blocked pending exact authorized artifacts. No deployed system assessment, formal cryptographic certification or legal/compliance conclusion.
