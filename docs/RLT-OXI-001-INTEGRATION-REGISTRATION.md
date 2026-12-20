# RLT-OXI-001 — Integration continuation (registration 001)

Registered 2026-12-20 before changes to implementation. Primary RLT-RV development priority after SDK-004C Correction 001 acceptance. This is a continuation, not a replacement of the earlier RLT-OXI-001 and RLT-OXI-002 work.

## Pins and scope

- Accepted source candidate: `59a69fb58921a924491b4fefa4c448f4a4f4c8ed`, tree `4d5fc6bd1f74619908379237ed48744566dda67e`.
- Branch base (acceptance evidence only after candidate): `2f5910b3a4eb9a6a7b3c6d2de41f7b1d237ca0a6`; [verified VPS acceptance](RLT-SDK-004C-INDEPENDENT-ACCEPTANCE.md).
- Historical reproduction pin: `dc997548d93013376939a6ce8a2f42f8f5f94557`, tree `3ad2f5a87436811cd01cd0765d0ff475ccbb111f`.
- Original adapter head `d21905cbce43cba95ba9380fc659d448f199d8f5` and structural correspondence head `8af8d0f61dc127907b08998882cd81424cafaa5b` are both ancestors of the accepted candidate.
- OxiLean source pin `906967a92fe89636fbf6c03b4baba748c0d30345` (0.1.7), Lean4export `0b77e12952ad39077d80d8bd6b66d601f225c321`, Rust 1.97.0; accept the current SDK provenance checks. No backend upgrade is authorized yet.
- Existing [outcome specification](../spec/verification-outcomes.json) v1.0.0, SHA-256 `dc77329df900cfbcdd7ae556afd5290df44db9af3913b699e7d40da5cc05ec0c`, is immutable. Keep native verdict, subkind and diagnostic. PASS, FAIL, UNSUPPORTED, TIMEOUT, ERROR, NOT_RUN are declaration outcomes. INCONCLUSIVE is an RV-004 aggregate status, not a new declaration-level outcome; SDK assessment UNRESOLVED is also distinct.
- Out of scope: SDK-004D, Studio expansion, deployment, changing the RLT mathematical kernel, unrelated external research, and rewriting main or historical evidence branches.

## O0 — bounded historical/current baseline reproduction

Developer diagnostic host: Debian GNU/Linux 13, Python 3.12.16. Two fresh detached clean checkouts, no RLT roots supplied. Commands on each:

```sh
env -u RLT_RV_RLT_ROOT -u RLT_RV_AUDIT_ROOT -u RLT_RV_IN_REPLAY -u PYTHONPATH PYTHONPATH=src python3 -m unittest tests.test_replay.ReplayPropagation.test_clean_tree_passes -v
PYTHONPATH=src python3 -m rlt_rv compare run examples/rv004-synthetic/experiment.json --out NEW_OUT --allow-exec --skip-rlt
```

Both unit tests fail (exit 1), with identical signature: `replay: RLT-RV-004 without RLT: expected INCONCLUSIVE (3), got 2`. Both direct comparisons exit 2 INVALID. Historical: mount /mnt does not exist (rc 32). Current: rv-sandbox cannot mount tmpfs on /mnt (errno 2, rc 125). Developer host lacks /mnt. Therefore the observed exit is an isolation-preflight refusal; no proof verdict established. This reproduces the reported symptom, not necessarily the same root cause on the earlier VPS. No sandbox weakening or exit coercion: INVALID must remain distinct. Logs are under [evidence/rlt-oxi-001-integration/o0](evidence/rlt-oxi-001-integration/o0/).

Next independent diagnostic on VPS: compare both untouched pins without RLT; collect /mnt presence, namespace setup diagnostic, direct assessment, unit test logs and exit codes. If isolation is available and skip-RLT run finishes, require comparison exit 3 INCONCLUSIVE and replay exit 0; otherwise record the refusal and its diagnostic. Do not relabel environment failure as a pass. Only register a correction if a defect is demonstrated; a missing prerequisite may instead require a documented preflight/test-environment handling policy.

## Subsequent gates (before implementation)

| Gate | Acceptance requirement |
|---|---|
| O0 | Independent historical/current no-kernel diagnostic and root-cause classification; preserve failures. |
| O1 | Audit native-to-v1.0.0 outcomes, aggregate propagation and policy boundaries, explicitly covering missing report, unavailable backend, invalid input, timeout, unsupported feature and true proof rejection. Never turn an exit alone into a declaration PASS. Version any necessary specification change rather than editing history. |
| O2 | Register exact same-export corpus, declaration roster, Lean/OxiLean/Nanoda versions and executable identities, per-engine applicability and mapping. Compare native results on the same registered bytes; separate export generation from Lean kernel verification and document any native evidence needing a different mechanism. |
| O3 | Independent negative controls: tampered report, missing declaration verdict, unsupported, timeout, execution crash, bad proof, wrong statement, disallowed axiom, and dependency-closure propagation; demonstrate contradictions separately from coverage and environment differences. |
| O4 | Preserve SDK-004C accepted gates and historic evidence. Fresh build/install and reproducible pinned run, sealed artifacts, independent acceptance. Publish exact counts and disagreements with native diagnostics and qualifications. |

O1–O4 must not be represented as completed merely because related functionality exists in the baseline. Register each narrower implementation boundary and fixture expectations before modifying source.
