# RLT-OXI-001 O1 and O1-F01 — Independent acceptance closeout

2026-12-20. Operator: Dan Hawkley (VPS execution). Reviewer: ChatGPT (archive intake and recomputation). **O1 and O1-F01 accepted at `593b31d80ad12a246043ac2abe80a32040ee0778`.** This closes the hold in the [VPS receipt](RLT-OXI-001-O1-VPS-RECEIPT.md). It does not imply acceptance of O2, SDK-004D, native kernels, or a main merge.

## Evidence

- Candidate tree: `f1caba4cb1d55a52ba8be5ecd2e59f9649043902`
- Installed and candidate engines.py SHA-256: `8dbbacecc0c2ad506f2babf995b016858bcdf8e61903d35a1a2d2a6b8a0ac30f`
- Developer evidence: `6e913ac37b863227c0717ec0bbfba6ab25a05181`
- Original VPS archive SHA-256: `e3324ce2c3225e3c5576deea775ed32f70845647818ca6d8e24c2a7525c6ad9e`
- Internal SHA256SUMS digest: `3bb91ee42f8bd10f9adf9c1ab14596bd2fe54e4d4b27260313ca679e7f6906a4` (28 unique entries; exactly the archive files other than SHA256SUMS).
- Original byte-preserving archive copy: [base64 encoding](evidence/rlt-oxi-001-integration/o1/vps-20261220/rlt-oxi-001-o1-vps-20261220.tar.gz.b64), committed at `8150134062c24bb76f6275999ad63774ebd0a3e0`. Read back from GitHub and verified equal to the encoded original; no recompression.

Retrieve the original archive from the checkout:

```sh
base64 -d docs/evidence/rlt-oxi-001-integration/o1/vps-20261220/rlt-oxi-001-o1-vps-20261220.tar.gz.b64 > /tmp/rlt-oxi-001-o1-vps-20261220.tar.gz
printf '%s  %s\n' e3324ce2c3225e3c5576deea775ed32f70845647818ca6d8e24c2a7525c6ad9e /tmp/rlt-oxi-001-o1-vps-20261220.tar.gz | sha256sum -c -
mkdir -p /tmp/rlt-oxi-001-o1-vps-evidence
tar -xzf /tmp/rlt-oxi-001-o1-vps-20261220.tar.gz -C /tmp/rlt-oxi-001-o1-vps-evidence
(cd /tmp/rlt-oxi-001-o1-vps-evidence && sha256sum -c SHA256SUMS)
```

## Reviewer checks

| Gate | Result |
|---|---|
| Archive digest and exact internal file inventory | PASS, 28/28 |
| Stage table | 14/14 expected exits |
| Baseline | 17/46; all 46 row outcomes and summary identical to registered developer baseline |
| Candidate | 46/46; all row outcomes and summary identical to developer replacement candidate |
| M01–M10 | All detected; every registered mutation replacement matched once |
| M11 | Detected; two replacements; reference exit 0, mutated exit 1 with two failures |
| F01 tests | 2/2; registered small-sequence semantics and large-input operation-count controls |
| RLT-RV | 285 run, 284 passed, 1 optional skip |
| SDK | 139 passed, no skips |
| Studio | 60 passed, no skips |
| Recomputed suite records | Three records byte-identical to VPS records using pinned candidate checker |
| Live OxiLean and pinned/patched Nanoda | PASS; confirmed live test outcomes and executable identities |
| Native RLT roots | All three commits and executable digests match the previous SDK-004C identities |

The sole skip is `tests.test_sandbox_mounts.TestInterpreterExposure.test_extra_interpreters`, reason `RLT_RV_EXTRA_PYTHONS not set`. It is an optional extra-interpreter exposure control, not a backend or kernel availability skip. The registered suite checker passed without forbidden skips. No other regression failures or errors were reported. All six replay propagation tests passed, including the O0 historical failure's corresponding clean-tree test.

The reviewer recomputed the suite records from received logs but did not rerun the VPS suites locally. The archive establishes the recorded run, not a proof of kernel correctness or the physical correspondence of any theorem. O1-F01 wall-clock benchmark numbers remain developer-host illustrative measurements; the VPS acceptance criterion is the deterministic operation-count control, not a timing threshold.

## Disposition

O0 remains closed. O1 and O1-F01 are now closed. Next: O2, as defined in the [integration registration](RLT-OXI-001-INTEGRATION-REGISTRATION.md): register exact same-export corpus and declaration roster, backend versions and executable identities, per-engine applicability and mapping before comparative execution. Preserve distinct native outcomes and evidence bases. No speculative implementation or verdict specification change in this closeout. Main, native kernels and SDK-004D remain untouched.
