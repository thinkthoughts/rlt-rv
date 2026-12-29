# RLT–DM3 reciprocal verification: proposed interoperability and reconciliation

**RLT-DM3-INTEROP-001 · proposal · December 29, 2026.** This is a research collaboration plan proposed by RLT-FRO for discussion with dm3-lab. It records the public history and a recommended experimental boundary, not an agreed protocol, a software dependency, or a certification.

## Origins and attribution

In December 2026 Dan Hawkley (Reading Level Test / RLT-FRO) and Pablo Nogueira Grossi (dm3-lab / G6) established a reciprocal mathematical research pilot: separate independent reviews of Euler 1747 and an exchange concerning Schubert geometry. The pilot helped motivate the engineering of RLT-RV. Dan contributed strict axiom-report parsing; Pablo discovered an order-dependent false rejection and supplied a correction and four regression tests. The recorded VPS result was 21/21 on the corrected parser. [PR #42](https://github.com/TOTOGT/DM3-lab/pull/42) was merged on 2026-12-21; this is acceptance of that parser patch, not acceptance of the Euler theorem. Each original mathematical and software contribution remains attributed to its source.

- [RLT reciprocal research page](https://rlt-fro.now/RV/)
- [G6 Euler research page and attribution](https://g6llc.github.io/euler-1747.html)
- [Principia Orthogona verification register and acknowledgement](https://totogt.github.io/geometry/book7/verify/euler.html)

RLT-RV remains independent of DM3's PHAT, LƎ∀N and SLU implementations. The RLT kernel, RLT-RV and SDK stay in their existing repositories, with RLT-controlled releases and acceptance criteria. No shared server, authorization service, dependency, gate or co-ownership is proposed. Each participant retains its own verdict and can decline or block an unsupported check. The ordinary RLT-RV roadmap continues independently of this pilot.

## Euler 1747: reconciliation before release

Keep the existing frozen reviewer archives, intake, manifests and historical review statuses unchanged. Use the operational edition 1 acceptance criteria and both researchers' approved release text. The two original mathematical subjects are separate:

- Layer A: exact unconditional Lean theorem, statement fidelity, replay, declaration and axiom closure, external dependencies and artifact provenance.
- Layer B: the frozen classical manuscript v13, imported mathematical results and applicability, derivation and finite computations.

The research input is [package d9f068d](https://github.com/TOTOGT/dm3-lab-reciprocal-verification/tree/d9f068dad6aee1ce1f974056aab7cc50c84b88c1/euler1747-reciprocal-verification); the subject is [commit 46c6cae](https://github.com/TOTOGT/DM3-lab/tree/46c6cae37e560ddeb5f666eb1a7a27baafd91767). The [author CI run #10](https://github.com/TOTOGT/DM3-lab/actions/runs/47867017691) is a separate evidence class. Do not silently substitute the current revision for either frozen input.

| Proposed step | Required output |
| --- | --- |
| Reconcile existing evidence | Verify original archives and their registered digests; resolve requirement IDs against the frozen specification; preserve reviewers' original outcomes and independence disclosures. |
| Classify every obligation | Record independent execution, author-reported CI, reading/citation, integrity-only matching, missing evidence and discrepancies separately. Record limitations of each build, theorem and dependency scope. |
| Close or explicitly retain unresolved items | Evidence-backed decisions for full unconditional replay, external dependency/provenance audit, statement correspondence, procedural citation/criterion issues and classical manuscript review. An unavailable result stays incomplete; no forced PASS. |
| Prepare a citable report | Immutable source references, evidence manifest, requirement-by-requirement matrix, separate Layer A and B decisions, unresolved obligations and two researcher approvals of the exact publication bytes. |

The existing private draft and original evidence are to be reviewed by the researchers; confidential findings and unpublished referee materials are **not included here**. Do not publish them until both approve the exact wording and releaseable evidence. The report may document partial progress without claiming completed certification. Future work must not retroactively rewrite original reports.

## Optional evidence exchange experiment

Start with existing formats rather than imposing a new runtime. RLT-RV already provides a [synthetic Euler-shaped example](https://github.com/thinkthoughts/rlt-rv/tree/5b8a95e3541be478cee18e3a52305681daa41641/examples/euler1747) and an `euler1747` adapter. The fixture is synthetic; it does not represent the real pilot or prove interoperability with DM3. Review [the pinned CLI documentation](https://github.com/thinkthoughts/rlt-rv/blob/5b8a95e3541be478cee18e3a52305681daa41641/README.md) and request DM3's equivalent export documentation. Agree on a versioned, data-only exchange mapping before implementing or running it.

Proposed minimum exchange fields (names illustrative, not a released schema):

| Field | Meaning |
| --- | --- |
| Format version and experiment ID | An explicit contract version and registered scope. |
| Requirement identity and specification digest | Stable ID, exact statement, criterion and claim source. |
| Source and environment pins | Repository commit, dependency locks, checker/executable identity, versions and relevant configuration. |
| Evidence manifest | Relative artifact paths, SHA-256, bytes and evidence class; no executable code accepted from a reviewer for automatic execution. |
| Reviewer and check identity | Source of the claim, independence disclosure, check request, raw result and claimed outcome; separately identify the responding checker. |
| Status / reason / scope | Preserve original labels, explain mappings and distinguish missing, blocked, unsupported, timeout, contradiction and substantive failure. |

A signature or digest establishes identity/integrity of the signed bytes, not truth. A submitted PASS is a claim. Receiving a signed or hashed report never, by itself, yields VERIFIED_PASS; only a separately registered, suitable executed check can earn that result. Claims/receipts and verification outcomes stay separate. Any new format must preserve unknown or unsupported states, not coerce them to pass or fail. No arbitrary reviewer-supplied execution; checks are approved locally, and the existing sandbox scope remains trusted fixtures.

### Proposed staged acceptance

1. **Contract:** each team independently specifies its export/import mapping; register version, semantics and expected controls before running tests.
2. **Synthetic round trip:** exchange a small public, non-confidential sample with identical requirement identity, expected scoped outcomes and exact artifact digests. Compare both directions independently; retain disagreements.
3. **Negative controls:** duplicate/missing IDs, changed artifact bytes, wrong source pin, swapped theorem identity, counterfeit PASS or checker identity, unknown status, malformed manifest and path traversal. Require rejection or an explicit nonverified outcome under the registered policy.
4. **Real-data trial:** only after both consent to the release boundary, run the independently pinned tools on approved Euler artifacts. Keep Layer A/B and evidence provenance distinct; publish the actual comparison with all deviations.
5. **Exit:** each system runs on its own with the other absent. Both inspect the other's signed exchange record with no shared verdict authority; separately approve the scope of any public interoperability claim.

The proposal remains **NOT RUN / pending DM3 format agreement**. It is an optional research experiment, not a blocking RLT-RV roadmap item. No new interface, adapter implementation or interoperability result is claimed by this document.
