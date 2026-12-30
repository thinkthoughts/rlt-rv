# RLT-PRUFOLD-001A — Supporting repository study (intake 001)

2026-12-30. Additive independent research record following registration b63283ea28b007607ad439471a9d0f404156bc9b and public-source dossier d542dfb4e691d153531fcc88a64113d15bfd4236. The user created the three public forks. No Prufold implementation or private materials examined. No builds, cryptographic verification, live-system testing, or author agreement claimed. Source reading here is exploratory intake; any later execution requires a prospective registered contract.

## 1. Pinned fork inventory

| Repository | Pin | Role |
|---|---|---|
| [Panther core](https://github.com/thinkthoughts/panther-core/tree/0b078c8398de69a21b77e24405d86bdf3401fc82) | `0b078c8398de69a21b77e24405d86bdf3401fc82` | Historical adjacent project: specification, circuit and contract correspondence |
| [Panther audits](https://github.com/thinkthoughts/audits/tree/e0356d0935b142e8cd58f7a1760fbe2b86d27bef) | `e0356d0935b142e8cd58f7a1760fbe2b86d27bef` | Historical independent auditor evidence |
| [SP1](https://github.com/thinkthoughts/sp1/tree/7534b7c89e2747b42a2b989abc9c2a7518118ab8) | `7534b7c89e2747b42a2b989abc9c2a7518118ab8` | Public proof-system implementation, named in ClawCheck's published design |

The Panther pins match the previously recorded upstream intake pins. SP1 is the user fork's current pin, not a confirmed ClawCheck dependency version. No source modifications to these forks. Source files below were fetched from their pinned revisions. Observed at 2026-12-30; no checkout or execution. Panther core README requires inspecting file-level licensing before redistribution; this study links and paraphrases instead of copying source.

## 2. Panther — discover the leading specifications

Sources: [README](https://github.com/thinkthoughts/panther-core/blob/0b078c8398de69a21b77e24405d86bdf3401fc82/README.md), [UTXO overview](https://github.com/thinkthoughts/panther-core/blob/0b078c8398de69a21b77e24405d86bdf3401fc82/docs/overview.md), [circuits README](https://github.com/thinkthoughts/panther-core/blob/0b078c8398de69a21b77e24405d86bdf3401fc82/circuits/README.md), [crypto README](https://github.com/thinkthoughts/panther-core/blob/0b078c8398de69a21b77e24405d86bdf3401fc82/crypto/README.md), [ZTransaction](https://github.com/thinkthoughts/panther-core/blob/0b078c8398de69a21b77e24405d86bdf3401fc82/contracts/contracts/protocol/v1/core/facets/ZTransaction.sol#L59-L174).

These are analyst-derived formulations from the linked documentation, not claims of completed proofs. UTXO overview carries explicit TODOs and commentary about updating/deprecating documentation, so its status is informative rather than a normative release specification.

| Candidate ID | Leading relationship | Correspondence to inspect later |
|---|---|---|
| PAN-01 Identity | A committed UTXO represents a data package in a Merkle structure. | Commitment construction, opening, root/path identity and accepted public inputs. |
| PAN-02 Authority | Spending requires evidence that the spender has the associated spending authority. | Witness constraints, cryptographic assumptions and public-input binding. |
| PAN-03 State | A spend is admitted only if its relevant nullifiers are permissible in the current state. | Stateful contract checks, multiple-input semantics, successful state transition; distinguish circuit from contract responsibility. |
| PAN-04 Privacy | Only appropriately authorized recipients can recover designated encrypted information. | Key regime, declared adversary and intended access exceptions; a commitment check alone does not establish confidentiality. |
| PAN-05 Accounting | Asset, change and fee accounting obey protocol transaction rules. | Main transaction circuit and contract-level state changes; exact arithmetic/ranges and special cases not extracted here. |
| PAN-06 Compliance | Zone policies and externally supplied certifications apply within specified transaction classes. | Explicit qualifying conditions, exceptions and trust in external providers; source: auditor executive summary, not yet a full Panther normative spec. |

The pinned ZTransaction.main source calls public-input guards including chain/time checks, stateful nullifier handling, and proof verification under a configured circuit ID; successful flow then inserts outputs and emits a note. This is **source-level evidence of composition**, not proof that every parameter is correctly bound, all paths conform, or deployed code matches this source. A cryptographic proof and the state/environment checks serve different roles. The circuits workspace explicitly names Circom 2.0.5 and its own build, inspection, analysis and test entry points. Later replay should separately pin the compiler, exact constraints, verifier, public input order, contract and execution environment.

## 3. Panther — auditor scope and provenance

- Fork artifact: [Veridise Panther Protocol 250425.pdf](https://github.com/thinkthoughts/audits/blob/e0356d0935b142e8cd58f7a1760fbe2b86d27bef/Veridise%20Panther%20Protocol%20250425.pdf). The GitHub connector returned its base64 representation and Git blob SHA `a176b16cc340b8025259f471a4f3339fa11b703e`. No independent SHA-256 or byte-comparison performed.
- Auditor-hosted [V8 PDF](https://veridise.com/wp-content/uploads/2025/11/VAR-PantherProtocol-240926-V8.pdf), dated 2025-04-25, 114 PDF pages. Read its executive summary, methods, scope, caveats and summary table via web retrieval; not a full issue-by-issue audit. Same title/date identifies the candidate corresponding document; byte equality to the fork artifact has not been established.
- Auditor [landing page](https://veridise.com/audits-archive/company/panther-protocol/panther-protocol-2025-04-25/) and Panther [release announcement](https://blog.pantherprotocol.io/panther-protocols-codebase-is-now-open-source/) are separate representations. Publication and audit scope should not be merged with source identity.

PDF executive summary names audit baseline abbreviated commit `a16a43e` and 171 person-days. Section 3 names code review, static analysis and selected formal circuit checks using Picus, including checking functional determinacy under specified inputs. No full proof of the overall protocol is asserted. Staking is explicitly excluded, and cross-network functionality is qualified as incomplete in the executive summary. Section 2 caveat does not guarantee absence of severe issues. Need locate the full baseline SHA and each confirmed-fix commit within the fork history and compare relevant source at current pin before making any fix-regression judgment. Do not re-test historical issues on public deployments.

### Finding R1 — evidence summary reconciliation

The auditor landing page's retrieved representation displays zero total findings and zero mitigated. The V8 PDF table 4.1 (PDF pages 17–18, printed pages 12–13) enumerates 72 distinct historical issues, IDs 001–072. Transcribed aggregate from the summary (not independent security results):

| Severity | Count | PDF-listed fixed | PDF-listed acknowledged |
|---|---:|---:|---:|
| Critical | 7 | 7 | 0 |
| High | 10 | 10 | 0 |
| Medium | 11 | 11 | 0 |
| Low | 14 | 14 | 0 |
| Warning | 28 | 25 | 3 |
| Info | 2 | 2 | 0 |
| Total | 72 | 69 | 3 |

Acknowledged instances: 051, 060, 070. Not a claim that these are open exploitable defects or current vulnerabilities. The landing page also displays duration 177 person-days while its own prose and PDF executive summary say 171. Possible page rendering/default counters, taxonomy differences, or accounting definitions; no cause established. Prefer the versioned auditor document for historical claim extraction and preserve the mismatch instead of silently reconciling. Both aggregate counts require a later complete independent table extraction if promoted to an acceptance result.

Relevance to SG: identity of evidence artifacts, independently graded audit status and current code applicability; a (0) count is not a proof of safety. Relevance to RLT-RV: report-to-source correspondence and revision binding. This is an audit-publication evidence issue, not a finding against Panther's cryptographic soundness or Prufold.

## 4. SP1 — proof and statement interface

Pinned source:
- [README](https://github.com/thinkthoughts/sp1/blob/7534b7c89e2747b42a2b989abc9c2a7518118ab8/README.md)
- [Fibonacci guest](https://github.com/thinkthoughts/sp1/blob/7534b7c89e2747b42a2b989abc9c2a7518118ab8/examples/fibonacci/program/src/main.rs)
- [Host script](https://github.com/thinkthoughts/sp1/blob/7534b7c89e2747b42a2b989abc9c2a7518118ab8/examples/fibonacci/script/src/main.rs)
- [Prover trait](https://github.com/thinkthoughts/sp1/blob/7534b7c89e2747b42a2b989abc9c2a7518118ab8/crates/sdk/src/prover.rs)
- [Proof record](https://github.com/thinkthoughts/sp1/blob/7534b7c89e2747b42a2b989abc9c2a7518118ab8/crates/sdk/src/proof.rs)
- [Environment prover](https://github.com/thinkthoughts/sp1/blob/7534b7c89e2747b42a2b989abc9c2a7518118ab8/crates/sdk/src/env/mod.rs)
- [Mock prover](https://github.com/thinkthoughts/sp1/blob/7534b7c89e2747b42a2b989abc9c2a7518118ab8/crates/sdk/src/mock/mod.rs)

SP1 exemplifies separation of program execution, key setup, proof generation and verification. The guest commits input n, then two modular Fibonacci residues; host prepares input, executes, sets up the ELF, proves and invokes verification with the corresponding verification key. The proof record includes public values, proof/version and optional TEE evidence. These facts are from source inspection, not a verified run; cryptographic soundness and zero-knowledge properties are conditional on the exact backend/proof mode and assumptions.

### Finding R2 — precise claim identity in an educational example

The guest comment describes consecutive Fibonacci numbers. Its actual recurrence starts (a,b)=(0,1) and iterates (a,b)=(b,(a+b) mod 7919) n times, committing n,a,b. Thus the source-derived candidate is (n, F_n mod 7919, F_(n+1) mod 7919) under F_0=0,F_1=1, not unqualified integer Fibonacci values or the comment's index convention. A simple proof by induction could certify the arithmetic relation independently; source-to-compiled-ELF correspondence and cryptographic replay are separate obligations. The example host reads the committed n but does not explicitly compare that decoded value to a separately registered request; its own local input is self-generated. A portable consumer should independently specify and bind the intended n and interpretation of the two values. This is not a security report or a claim about SP1 soundness.

### Finding R3 — explicit separation of testing and assurance modes

The SDK exposes several prover types, including an explicitly documented non-proving mock intended for tests. The environment-selected client supports different modes, and the mock verification interface does not have the same meaning as genuine proof verification. A successful API result alone is not evidence of cryptographic verification. This is expected test behavior, not an SP1 defect. For RLT-RV, record the actual backend, executable/build identity, proof mode, verifier key, public statement and result provenance; do not promote a mock result to genuine acceptance. Treat an externally supplied proof as untrusted until verified with the independently registered program/key and statement. No attempt to generate or pass a mock artifact off as genuine.

## 5. Comparative assurance map for Prufold

| Question | Panther example | SP1 example | Prufold meeting question |
|---|---|---|---|
| What is the specification? | Valid transaction, authority and state | Exact guest relation and public statement | Versioned guarantee crosswalk and theorem names |
| What is checked? | Circuit proof plus contract rules | Proof for identified guest and committed values | Which proof statement represents each guarantee? |
| What is the evidence scope? | Audit of named source scope | Execution evidence conditional on trust assumptions and actual backend | Which runtime/deployment boundaries are covered? |
| What is not thereby established? | Overall current-system security | Intended meaning of a program and external capture completeness | How are policy adequacy, diary completeness and implementation correspondence established? |

Panther's auditor directly distinguishes selected circuit verification from protocol-level review; SP1 distinguishes execution from proofs and proof modes. Both reinforce RLT-RV's layered evidence semantics. These are different technical objects; latency or superiority comparisons without common obligations would be meaningless. No commercial or engineering comparison is proposed.

## 6. Proposed next work (not registered as execution)

For review before implementing:

1. Take SP1's small public arithmetic fixture as the first standalone reference for proof-statement correspondence, using small n, a specified program and independent recurrence oracle. Preserve the upstream example. Register and freeze exact guest/ELF, compiler, key fingerprint, public-value encoding, proof mode and expected outputs before running. Include intended-input mismatch, wrong interpretation, backend identity and unavailable-proof distinctions as local acceptance controls. Use only test fixtures and explicitly reject mock evidence from genuine assurance. No source changes or upstream PR needed initially.
2. Separately seal the synthetic audit trace integrity-versus-completeness contract from the dossier. Keep all evidence public-safe. This does not implement or test Prufold.
3. Later follow Panther audit baseline/fix version reconciliation and extract a bounded specification-to-circuit/contract matrix; use versioned public files only. Do not claim full audit, deployed-code equivalence, or known-finding reproduction.
4. Invite Anish to select one public, representative Prufold statement and evidence fixture and optionally attest an RLT-RV test run in return. Each side retains independent engineering and verification.

All measurements, proof replays and independent acceptance remain NOT_RUN. The specific Prufold obligations remain BLOCKED pending exact authorized evidence. Preserve this intake as the pre-meeting contribution, with no assertion of Prufold agreement.
