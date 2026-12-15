# RLT-SDK-002 — independent failure 001

Operator transcript, December 15 2026. Candidate 9ce83d3cb332e26855137a9ba2d04355cd195451, tree b25ccf19fcb3eef9ec7947004ab9b1cb459c53b0. Ubuntu 22.04.5, uid 1001, Python 3.10.12, Rust 1.97.0.

27 PASS, 1 FAIL, 0 NOT_RUN, 17 skip occurrences. W03 lean-absence-is-explicit failed; W01, W02, W04–W08 passed. Nested SDK-003 all seven gates and 26 stages passed. Both evidence manifests verified; operational dev2 preserved. Exit 1.

## Diagnosis

Both oxilean-verify and rlt-oxi-nanoda-perdecl are discoverable in ~/.local/bin. SDK lean_backends.py falls back to shutil.which after environment-variable lookup. The acceptance script unsets variables but does not isolate PATH. The supposed absent-backend report has optional_not_satisfied=[]; OX-PASS VERIFIED_PASS, OX-WRONG NOT_ESTABLISHED, OX-REDEFINED NOT_ESTABLISHED, OX-INVALID PROOF_REJECTED, OX-SORRY NOT_ESTABLISHED, EN-COMPARE COMPARED, all satisfied. Thus the absent-backend test precondition was not met. The observed verdicts are not evidence of a mathematical failure. The empty failure log reflects the shell assertion.

## Required correction

Preserve failed evidence. Establish explicit backend-absent execution context even on hosts with installed backends; verify discovery absence before running checks and record actual identities. Add regression reproducing ambient PATH discovery, including both executable names. Audit nested SDK-003 and unit tests for the same precondition gap without silently changing historical accepted scripts. Retain all six absent obligations as unresolved; do not weaken W03. Demonstrate corrected absent and present modes and rerun all registered gates at a new pinned candidate. No permanent installation changes.

## Local evidence

~/rlt-sdk-002-source.RF87oB; ~/rlt-sdk-002-acceptance.g63p5e; ~/rlt-sdk-002-acceptance.log; ~/rlt-sdk-002-diagnostic.log. Raw records retained on VPS; this is a summary of supplied transcripts, not authenticated raw evidence. No independent PASS claimed.
