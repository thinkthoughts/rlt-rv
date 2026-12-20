# RLT-OXI-001 O2 — Correction 001 registration (acceptance procedure)

2026-12-20. Independent reviewer inspection of developer candidate `1d8b0cec0f26837649d6dae03617533994f4f6ca`, tree `6f1425a339524c1635277b22e0d1ee2ccb72b95d`; developer evidence `26a4ec75683963c213ca91602b9dbb1e8a096fa9`. **Hold VPS execution pending a replacement candidate.** No live O2 kernel verdict is asserted. The accepted O1 adapter, frozen O2 corpus, outcome spec v1.0.0 and prior evidence remain unchanged. This registration is narrower than O3, and concerns the O2 procedure and native companion, not any upstream kernel.

## Reproduction 1: incumbent suite gate false PASS

The pinned `docs/evidence/rlt-oxi-001-integration/o2/vps-acceptance.sh` captures suite subprocess codes in c1/c2/c3 and records them in suite-exits.txt, but S14–S16 call suite_check.py without those codes. suite_check.py does not receive or validate producer exit status; it takes the last Ran count and accepts any OK line. Independently reproduced using the exact pinned checker file, without running any live kernel:

```sh
E=docs/evidence/rlt-oxi-001-integration/o2
D=$(mktemp -d)
rc=0
sh -c 'printf "Ran 285 tests in 1.0s\n\nOK\n"; exit 1' > "$D/suite.log" || rc=$?
echo "PRODUCER_EXIT=$rc"  # 1
python3 -I "$E/suite_check.py" "$D/suite.log" --ran 285 --record "$D/record.json"
echo "CHECK_EXIT=$?"      # 0, PASS (false)
printf 'Ran 1 test in 0.1s\nOK\nRan 285 tests in 1.0s\nOK\n' > "$D/duplicate.log"
python3 -I "$E/suite_check.py" "$D/duplicate.log" --ran 285 --record "$D/duplicate.json"
echo "CHECK_EXIT=$?"      # 0, PASS (false)
```

Both records contain status PASS, no problems, ran 285. This reproduces the class of acceptance-check error already addressed in SDK-004C correction 001; a passing-looking log is not sufficient to establish a passing producer.

## Reproduction 2: native companion vacuous OBSERVED

The native observe function only checks the provided supplement hash, READY label, Lean hash and version-output hash before iterating zip(sources, commands); all([]) yields OBSERVED for zero observations. A synthetic invalid supplement with the correct digest is accepted. Reproduced directly with the pinned native.py, registration.py and util.py and accepted rlt_rv.strictjson:

```python
# Run with the O2 package and accepted rlt_rv on the import path, in a temporary directory.
from pathlib import Path
from o2study import native, registration as R
from o2study.util import sha256_file, write_json
p = Path("lean").resolve()
p.write_text('#!/bin/sh\nprintf "stand-in\\n"\n')
p.chmod(0o755)
doc = {"format": R.SUPPLEMENT_FORMAT, "status": "READY",
       "lean": {"path": str(p), "sha256": sha256_file(p), "version": native._version(str(p))},
       "scope": "synthetic malformed supplement", "sources": [], "commands": []}
write_json("supplement.json", doc)
result = native.observe("native-out", supplement="supplement.json",
                        expect_sha256=sha256_file("supplement.json"))
print(result["status"], len(result["observations"]))  # OBSERVED 0
```

This is not a claim the reviewer would approve that supplement. It is a reproduced structural admission defect: a digest authenticates bytes relative to an expected digest, not the contract that the bytes must satisfy. O2 requires all three exact source observations. Inspection also shows native-observe does not re-check leanexport or release-archive identities, the RLT commit or the exact source roster and commands, and records source SHA after execution without using it in the OBSERVED gate. The report accepts native.json without independent native validation and truncates disagreement diagnostics to 160 characters, despite the registration requiring quoted native diagnostics. These are bounded procedure/record issues; verify them with controls before correction.

## Correction boundary and preregistered expectations

Only O2 harness/procedure code, new O2 controls/tests and documentation/evidence may change. Register controls and reproduce on 1d8b0ce before any correction; keep its 45 registered controls and all original evidence immutable. New procedure controls must cover:

- P01: actual suite exit 1 with otherwise valid log -> FAIL; exit 0 alone with missing/bad log -> FAIL. All three producer codes explicitly bound to their records and status. Exactly one expected Ran summary and terminal OK; conflicting/duplicate summary, explicit failures/errors, inconsistent skip count or unregistered skip reason -> FAIL. Valid incumbent logs remain PASS with expected counts (RV 285, SDK 139, Studio 60; only registered RV skip allowed).
- P02: S00 failed or installation/installed identities failed -> cannot run live comparison or native observation; incomplete stage set can never PASS. Verify exact three inherited RLT commits and executable hashes against O1 acceptance before live gates; mismatch refuses. S02 preflight failure -> no live comparison. Preserve failure evidence.
- P03: supplement with no sources, missing/duplicate source, mismatched zip lengths, changed command, nonregistered source/hash, version check failure, changed lean/leanexport or release archive identity (when supplied), changed RLT root, or input changes during native execution -> cannot OBSERVED/PASS. Require exactly three registered module observations, SHA-256 before = after = registered, exit 0, no timeout. Capture and validate raw native logs independently, bind them to the reviewer-approved supplement and exact native commands. Require leanexport identity for the official companion; the release archive is optional under registration 002, but if supplied its verified digest must match and its extracted executable hashes must be checked by the reviewer before pass 2. Pass 1 remains INCOMPLETE by design; synthetic stand-ins never serve as live evidence.
- P04: native companion still has a 900 s wall timeout and no replay address-space cap, as registration 001 applies that cap to replay engines only. Record resource qualification; no change to replay limits. Do not remove existing sandbox controls.
- P05: complete aggregation/sealing: every required stage and exit reconciled, no omitted/duplicate/unknown stage or contradictory result; outer evidence inventory includes nested SHA256SUMS (only its own manifest excluded), every regular file enumerated and verified, no symlinks, tar/manifest failure cannot print PASS. Verify semantic records as well as manifest. Only pass 2 can PASS; archive failure must be explicit. The current shell excludes every file named SHA256SUMS and does not check the tar exit before announcing result (inspection); register and reproduce these cases before correction.
- P06: summary only from verified comparison and validated native records when supplied; preserve disagreement native diagnostic verbatim (or explicitly link a complete verbatim list, not silent truncation), exact separate matrix counts, no pooling or reinterpretation. Invalid native observation/record cannot be printed as verified native evidence.

The developer evidence is promising. Independent diff inspection confirms no production adapter/spec/SDK/Studio/kernel changes in 1d8b0ce. This does not certify the full O2 implementation or developer archive. Before returning a replacement pin, run new controls on baseline and candidate, rerun 45 O2 controls/10 O2 tests plus the new tests, use the incumbent registered O1/F01 and suite checks, and conduct a non-root dry run. Report exact changed files and all skips. No VPS operator execution, O3, SDK-004D, native-kernel edits or main merge until independent review of replacement candidate.
